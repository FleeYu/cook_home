"""家常点餐后端。提供 /api 和 /uploads 两组 HTTP 接口。"""
import json
import os
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from io import BytesIO
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from PIL import Image, ImageOps
from sqlalchemy import event
from werkzeug.exceptions import HTTPException

if __package__:
    from . import config
    from .models import Budget, Dish, DishIngredient, Ingredient, Order, OrderUsage, db, money
else:
    import config
    from models import Budget, Dish, DishIngredient, Ingredient, Order, OrderUsage, db, money

app = Flask(__name__, static_folder=None)
app.config.from_object(config)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024  # 上传图片上限 12MB
db.init_app(app)

UPLOAD_DIR = config.DATA_DIR / "uploads"
IMAGE_EXTS = {"jpg", "jpeg", "png", "webp"}

CATEGORIES = ["荤菜", "素菜", "汤类", "主食", "其他"]


def to_month_range(month: str):
    """'2026-09' -> (该月第一天, 下月第一天)，用于按月汇总订单。"""
    if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month):
        raise ValueError
    y, m = map(int, month.split("-"))
    start = date(y, m, 1)
    end = date(y + (m == 12), m % 12 + 1, 1)
    return datetime.combine(start, datetime.min.time()), datetime.combine(end, datetime.min.time())


def bad(msg, code=400):
    return jsonify({"error": msg}), code


class InputError(ValueError):
    pass


@app.errorhandler(InputError)
def invalid_input(error):
    db.session.rollback()
    return bad(str(error))


def number(value, label, places=2, negative=False):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or (amount < 0 and not negative):
            raise InvalidOperation
        amount = amount.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
        if abs(amount) >= 10 ** (10 - places):
            raise InvalidOperation
        return amount
    except InvalidOperation:
        raise InputError(f"{label}无效或超出范围") from None


def positive_id(value):
    if not re.fullmatch(r"[1-9][0-9]{0,9}", str(value)):
        raise InputError("请选择有效的菜品或食材")
    return int(value)


def fmt_number(value):
    """库存提示里去掉整数后面的 .00，显示成 3 而不是 3.00。"""
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


@app.after_request
def allow_configured_origins(response):
    """仅在直接跨域访问时需要。OPTIONS 由 Flask 自动响应。"""
    origins = app.config["ALLOWED_ORIGINS"]
    if origins:
        response.vary.add("Origin")
        origin = request.headers.get("Origin")
        if origin in origins:
            response.headers["Access-Control-Allow-Origin"] = origin
            if request.method == "OPTIONS":
                response.headers["Access-Control-Allow-Methods"] = response.headers.get("Allow", "GET")
                response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.errorhandler(HTTPException)
def http_error(error):
    response = error.get_response()
    messages = {404: "请求的资源不存在", 405: "该接口不支持此请求方式"}
    response.data = app.json.dumps({"error": messages.get(error.code, error.name)})
    response.content_type = "application/json"
    return response


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


# ---------- 食材 ----------
@app.get("/api/ingredients")
def list_ingredients():
    items = Ingredient.query.order_by(Ingredient.name).all()
    return jsonify({"items": [i.to_dict() for i in items]})


@app.post("/api/ingredients")
def create_ingredient():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return bad("食材名称不能为空")
    if Ingredient.query.filter_by(name=name).first():
        return bad(f"食材「{name}」已存在")
    item = Ingredient(
        name=name,
        unit=(data.get("unit") or "份").strip(),
        price=number(data.get("price", 0), "单价", 4),
        stock=number(data.get("stock", 0), "库存", negative=True),
    )
    db.session.add(item)
    db.session.commit()
    return jsonify(item.to_dict()), 201


@app.put("/api/ingredients/<int:iid>")
def update_ingredient(iid):
    item = Ingredient.query.get_or_404(iid)
    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = (data["name"] or "").strip()
        dup = Ingredient.query.filter(Ingredient.name == name, Ingredient.id != iid).first()
        if dup:
            return bad(f"食材「{name}」已存在")
        if name:
            item.name = name
    if "unit" in data:
        item.unit = (data["unit"] or "").strip() or "份"
    if "price" in data:
        item.price = number(data["price"], "单价", 4)
    if "stock" in data:
        item.stock = number(data["stock"], "库存", negative=True)
    db.session.commit()
    return jsonify(item.to_dict())


@app.delete("/api/ingredients/<int:iid>")
def delete_ingredient(iid):
    item = Ingredient.query.get_or_404(iid)
    db.session.delete(item)  # 关联的菜品用量随之删除，菜品成本自动重算
    db.session.commit()
    return jsonify({"ok": True})


# ---------- 菜单 ----------
def save_dish_links(dish, items):
    """items: [{ingredient_id, quantity}]，整体替换菜品的食材明细。"""
    if items is not None and not isinstance(items, list):
        raise InputError("食材明细应为列表")
    amounts = {}
    for row in items or []:
        if not isinstance(row, dict):
            raise InputError("食材明细无效")
        iid = positive_id(row.get("ingredient_id"))
        qty = number(row.get("quantity"), "食材用量")
        if qty <= 0:
            raise InputError("食材用量至少为 0.01")
        if iid in amounts:
            raise InputError("同一种食材只能添加一次")
        amounts[iid] = qty
    if amounts and Ingredient.query.filter(Ingredient.id.in_(amounts)).count() != len(amounts):
        raise InputError("食材已删除，请重新选择")
    for link in list(dish.links):
        if link.ingredient_id in amounts:
            link.quantity = amounts.pop(link.ingredient_id)
        else:
            dish.links.remove(link)
    for iid, qty in amounts.items():
        dish.links.append(DishIngredient(ingredient_id=iid, quantity=qty))


def clean_steps(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise InputError("做法步骤应为文本")
    value = value.strip()
    if len(value) > 5000:
        raise InputError("做法步骤最多 5000 字")
    return value or None


@app.get("/api/dishes")
def list_dishes():
    dishes = Dish.query.order_by(Dish.id).all()
    return jsonify({"items": [d.to_dict() for d in dishes], "categories": CATEGORIES})


@app.post("/api/dishes")
def create_dish():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return bad("菜名不能为空")
    if Dish.query.filter_by(name=name).first():
        return bad(f"菜品「{name}」已存在")
    dish = Dish(
        name=name,
        category=data.get("category") if data.get("category") in CATEGORIES else "其他",
        description=(data.get("description") or "").strip(),
        steps=clean_steps(data.get("steps")),
    )
    db.session.add(dish)
    db.session.flush()
    save_dish_links(dish, data.get("ingredients"))
    db.session.commit()
    return jsonify(dish.to_dict()), 201


@app.put("/api/dishes/<int:did>")
def update_dish(did):
    dish = Dish.query.get_or_404(did)
    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = (data["name"] or "").strip()
        dup = Dish.query.filter(Dish.name == name, Dish.id != did).first()
        if dup:
            return bad(f"菜品「{name}」已存在")
        if name:
            dish.name = name
    if data.get("category") in CATEGORIES:
        dish.category = data["category"]
    if "description" in data:
        dish.description = (data["description"] or "").strip()
    if "steps" in data:
        dish.steps = clean_steps(data["steps"])
    if "ingredients" in data:
        save_dish_links(dish, data["ingredients"])
    db.session.commit()
    return jsonify(dish.to_dict())


@app.delete("/api/dishes/<int:did>")
def delete_dish(did):
    dish = Dish.query.get_or_404(did)
    db.session.delete(dish)
    db.session.commit()
    _remove_dish_images(did)
    return jsonify({"ok": True})


# ---------- 菜品照片 ----------
def _remove_dish_images(did, keep=None):
    """删除某菜品在 uploads/ 下的旧照片（保留指定文件）。"""
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    for name in os.listdir(UPLOAD_DIR):
        if name.startswith(f"dish_{did}_") and name != keep:
            try:
                os.remove(os.path.join(UPLOAD_DIR, name))
            except OSError:
                pass


def _prepare_image(stream, ext):
    """按手机拍摄方向纠正照片，先在内存完成解码、压缩，失败时保留原图。"""
    buffer = BytesIO()
    with Image.open(stream, formats=["JPEG", "PNG", "WEBP"]) as source:
        source.thumbnail((1280, 1280))
        img = ImageOps.exif_transpose(source)
        if ext in ("jpg", "jpeg"):
            img.convert("RGB").save(buffer, "JPEG", quality=85)
        else:
            img.save(buffer, ext.upper())
    return buffer.getvalue()


@app.errorhandler(413)
def too_large(_):
    return bad("照片太大，请选择小于 12 MB 的照片", 413)


@app.post("/api/dishes/<int:did>/image")
def upload_dish_image(did):
    dish = Dish.query.get_or_404(did)
    f = request.files.get("file")
    if not f or not f.filename:
        return bad("没有收到图片")
    ext = f.filename.rsplit(".", 1)[-1].lower()
    if ext not in IMAGE_EXTS:
        return bad("只支持 jpg / png / webp 图片")
    try:
        image = _prepare_image(f.stream, ext)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return bad("无法读取照片，请换一张有效的 JPG、PNG 或 WebP 图片")
    filename = f"dish_{did}_{datetime.now().strftime('%Y%m%d%H%M%S%f')}.{ext}"
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with open(os.path.join(UPLOAD_DIR, filename), "wb") as output:
        output.write(image)
    dish.image = filename
    db.session.commit()
    _remove_dish_images(did, keep=filename)
    return jsonify({"image": filename})


@app.delete("/api/dishes/<int:did>/image")
def remove_dish_image(did):
    dish = Dish.query.get_or_404(did)
    _remove_dish_images(did)
    dish.image = None
    db.session.commit()
    return jsonify({"ok": True})


@app.get("/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(UPLOAD_DIR, filename, max_age=3600 * 24 * 30)


# ---------- 本地菜谱库 ----------
RECIPE_FILE = Path(__file__).resolve().parent / "data" / "recipes.json"
RECIPE_SYNONYMS = {"番茄": "西红柿", "西红柿": "番茄", "土豆": "马铃薯", "马铃薯": "土豆"}
_recipes = None


def load_recipes():
    global _recipes
    if _recipes is None:
        try:
            _recipes = json.loads(RECIPE_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _recipes = []
    return _recipes


def recipe_score(recipe, terms):
    """每个关键词都要命中菜名、食材或简介之一，按命中位置加权求和。"""
    name = (recipe.get("name") or "").lower()
    ingredients = [(item.get("name") or "").lower() for item in recipe.get("ingredients") or []]
    description = (recipe.get("description") or "").lower()
    total = 0
    for term in terms:
        best = 0
        for word in {term, RECIPE_SYNONYMS.get(term, term)}:
            if name == word:
                best = max(best, 100)
            elif name.startswith(word):
                best = max(best, 70)
            elif word in name:
                best = max(best, 50)
            elif any(word in item for item in ingredients):
                best = max(best, 20)
            elif word in description:
                best = max(best, 5)
        if not best:
            return 0
        total += best
    return total


@app.get("/api/recipes/search")
def search_recipes():
    q = (request.args.get("q") or "").strip()
    if not q:
        return bad("请输入菜名或食材")
    if len(q) > 30:
        return bad("搜索词最多 30 字")
    try:
        limit = int(request.args.get("limit", 8))
    except (TypeError, ValueError):
        limit = 8
    limit = max(1, min(limit, 20))
    terms = [t for t in re.split(r"[\s,，、]+", q.lower()) if t]
    if not terms:
        return bad("请输入菜名或食材")
    scored = [
        (score, recipe)
        for recipe in load_recipes()
        if (score := recipe_score(recipe, terms)) > 0
    ]
    scored.sort(key=lambda pair: (-pair[0], len(pair[1].get("name") or ""), pair[1].get("id") or 0))
    items = [
        {
            "id": r.get("id"),
            "name": r.get("name") or "",
            "category": r.get("category") or "其他",
            "description": r.get("description") or "",
            "difficulty": r.get("difficulty"),
            "calories": r.get("calories"),
            "steps": r.get("steps") or [],
            "ingredients": [
                {"name": i.get("name") or "", "quantity": i.get("quantity"), "unit": i.get("unit") or ""}
                for i in r.get("ingredients") or []
            ],
            "source": r.get("source") or "HowToCook",
        }
        for _, r in scored[:limit]
    ]
    return jsonify({"items": items, "total": len(scored)})


# ---------- 点餐 ----------
def parse_order_items(data):
    """单个 dish_id 或购物车 items 都归一化为 [(dish, qty)]，同菜品合并份数。"""
    raw_items = data.get("items") if "items" in data else [data]
    if not isinstance(raw_items, list) or not raw_items:
        raise InputError("请先添加菜品到购物车")
    if len(raw_items) > 30:
        raise InputError("一次最多点 30 道菜")
    merged = {}
    for row in raw_items:
        if not isinstance(row, dict):
            raise InputError("点餐明细无效")
        dish = db.session.get(Dish, positive_id(row.get("dish_id")))
        if not dish:
            raise InputError("菜品不存在或已删除")
        if not re.fullmatch(r"[1-9][0-9]?", str(row.get("quantity", 1))):
            raise InputError("点餐份数应为 1 到 99 的整数")
        qty = int(row.get("quantity", 1))
        if dish.id in merged:
            merged[dish.id][1] += qty
            if merged[dish.id][1] > 99:
                raise InputError("点餐份数应为 1 到 99 的整数")
        else:
            merged[dish.id] = [dish, qty]
    return list(merged.values())


@app.post("/api/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    note = data.get("note") or ""
    if not isinstance(note, str) or len(note) > 200:
        return bad("备注最多 200 字")
    batch = "items" in data
    ordered = parse_order_items(data)

    # 先汇总整单食材需求再改库存：没配食材或任一食材不足时，整单都不成立。
    needs = {}
    for dish, qty in ordered:
        if not dish.links:
            return bad(f"「{dish.name}」还没配食材，无法下单", 409)
        for link in dish.links:
            entry = needs.setdefault(link.ingredient_id, [link.ingredient, Decimal(0)])
            entry[1] += link.quantity * qty
    shortages = []
    for item, need in needs.values():
        stock = Decimal(item.stock or 0)
        if stock < need:
            shortages.append(
                f"{item.name}（需 {fmt_number(need)} {item.unit}，"
                f"现有 {fmt_number(stock)} {item.unit}）"
            )
    if shortages:
        return bad("食材不足，无法下单：" + "；".join(shortages), 409)

    orders = []
    for dish, qty in ordered:
        unit_cost = dish.cost
        order = Order(
            dish_id=dish.id,
            dish_name=dish.name,
            quantity=qty,
            unit_cost=money(unit_cost),
            cost=number(unit_cost * qty, "点餐金额"),
            note=note.strip() or None,
        )
        for link in dish.links:
            order.usage.append(
                OrderUsage(ingredient_id=link.ingredient_id, quantity=link.quantity * qty, unit=link.ingredient.unit)
            )
        db.session.add(order)
        orders.append(order)
    # 按整单合计用量扣减库存，扣成负数表示缺口
    for item, need in needs.values():
        number(item.stock - need, "剩余库存", negative=True)
        item.stock = Ingredient.stock - need
    db.session.commit()

    if batch:
        total_cost = sum((order.cost for order in orders), Decimal(0))
        return jsonify(
            {
                "items": [order.to_dict() for order in orders],
                "count": sum(order.quantity for order in orders),
                "cost": float(money(total_cost)),
            }
        ), 201
    return jsonify(orders[0].to_dict()), 201


@app.delete("/api/orders/<int:oid>")
def delete_order(oid):
    order = db.get_or_404(Order, oid)
    usage = [(row.ingredient_id, row.unit, row.quantity) for row in order.usage if row.ingredient_id]
    if not order.usage and order.dish_id:  # 升级前的记录仍采用旧逻辑
        dish = db.session.get(Dish, order.dish_id)
        if dish:
            usage = [(l.ingredient_id, l.ingredient.unit, l.quantity * order.quantity) for l in dish.links]
    # 只有实际删除了订单的请求能补库存。用量明细由外键级联删除。
    if Order.query.filter_by(id=oid).delete(synchronize_session=False) != 1:
        db.session.rollback()
        return bad("这笔记录已撤销", 404)
    for iid, unit, amount in usage:
        Ingredient.query.filter_by(id=iid, unit=unit).update(
            {Ingredient.stock: Ingredient.stock + amount}, synchronize_session=False
        )
    db.session.commit()
    return jsonify({"ok": True})


# ---------- 预算 ----------
@app.get("/api/budget")
def get_budget():
    month = request.args.get("month") or datetime.now().strftime("%Y-%m")
    try:
        start, end = to_month_range(month)
    except ValueError:
        return bad("月份格式应为 YYYY-MM")

    spent = (
        db.session.query(db.func.coalesce(db.func.sum(Order.cost), 0))
        .filter(Order.ordered_at >= start, Order.ordered_at < end)
        .scalar()
    )
    budget_row = db.session.get(Budget, month)
    budget = float(budget_row.amount) if budget_row else 0
    orders = (
        Order.query.filter(Order.ordered_at >= start, Order.ordered_at < end)
        .order_by(Order.ordered_at.desc(), Order.id.desc())
        .all()
    )
    return jsonify(
        {
            "month": month,
            "budget": budget,
            "spent": round(float(spent), 2),
            "remaining": round(budget - float(spent), 2),
            "orders": [o.to_dict() for o in orders],
        }
    )


@app.put("/api/budget")
def set_budget():
    data = request.get_json(silent=True) or {}
    month, amount = data.get("month"), data.get("amount")
    try:
        to_month_range(month)
    except (ValueError, AttributeError, TypeError):
        return bad("月份格式应为 YYYY-MM")
    amount = number(amount, "预算金额")
    row = db.session.get(Budget, month)
    if row:
        row.amount = amount
    else:
        db.session.add(Budget(month=month, amount=amount))
    db.session.commit()
    return jsonify({"month": month, "budget": float(amount)})


# ---------- 初始化 ----------
def _ensure_columns():
    """轻量迁移：给老库补上后加的列（create_all 不会改已有表）。"""
    inspector = db.inspect(db.engine)
    dish_cols = {c["name"] for c in inspector.get_columns("dishes")}
    if "image" not in dish_cols:
        with db.engine.begin() as conn:
            conn.exec_driver_sql("ALTER TABLE dishes ADD COLUMN image VARCHAR(120)")
    if "steps" not in dish_cols:
        with db.engine.begin() as conn:
            conn.exec_driver_sql("ALTER TABLE dishes ADD COLUMN steps TEXT")


def enable_foreign_keys(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")


with app.app_context():
    if db.engine.dialect.name == "sqlite":
        event.listen(db.engine, "connect", enable_foreign_keys)
    db.create_all()
    _ensure_columns()


def run():
    app.run(host=config.HOST, port=config.PORT)


if __name__ == "__main__":
    run()
