"""家庭点餐系统 Flask 后端（纯 API）。
开发模式：前端 `cd frontend && npm run dev`（Vite 代理 /api 到本服务）
生产模式：`cd frontend && npm run build` 后由本服务托管 frontend/dist
启动：python app.py
"""
import mimetypes
import os
from datetime import date, datetime

from flask import Flask, jsonify, request, send_from_directory

import config
from models import Budget, Dish, DishIngredient, Ingredient, Order, db

# Windows 注册表可能把 .js 映射成 text/plain，ES module 会因 MIME 校验拒绝执行
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("application/json", ".json")

app = Flask(__name__, static_folder=None)
app.config.from_object(config)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024  # 上传图片上限 12MB
db.init_app(app)

FRONTEND_DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "dist")
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
IMAGE_EXTS = {"jpg", "jpeg", "png", "webp"}

CATEGORIES = ["荤菜", "素菜", "汤类", "主食", "其他"]


def to_month_range(month: str):
    """'2026-09' -> (该月第一天, 下月第一天)，用于按月汇总订单。"""
    y, m = map(int, month.split("-"))
    start = date(y, m, 1)
    end = date(y + (m == 12), m % 12 + 1, 1)
    return datetime.combine(start, datetime.min.time()), datetime.combine(end, datetime.min.time())


def bad(msg, code=400):
    return jsonify({"error": msg}), code


# ---------- 前端托管（生产模式） ----------
@app.get("/")
def index():
    if os.path.isdir(FRONTEND_DIST):
        return send_from_directory(FRONTEND_DIST, "index.html")
    return "前端尚未构建：请先执行 cd frontend && npm install && npm run build"


@app.get("/<path:path>")
def frontend_assets(path):
    if os.path.isdir(FRONTEND_DIST):
        target = os.path.join(FRONTEND_DIST, path)
        if os.path.isfile(target):
            return send_from_directory(FRONTEND_DIST, path)
        return send_from_directory(FRONTEND_DIST, "index.html")  # SPA 回退
    return bad("前端未构建，请先 cd frontend && npm run build", 404)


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
        price=data.get("price") or 0,
        stock=data.get("stock") or 0,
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
    for key in ("unit", "price", "stock"):
        if key in data and data[key] is not None:
            setattr(item, key, data[key])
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
    dish.links.clear()
    for row in items or []:
        iid, qty = int(row["ingredient_id"]), float(row.get("quantity") or 0)
        if qty <= 0:
            continue
        Ingredient.query.get_or_404(iid)
        dish.links.append(DishIngredient(ingredient_id=iid, quantity=qty))


@app.get("/api/dishes")
def list_dishes():
    dishes = Dish.query.order_by(Dish.category, Dish.name).all()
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


def _shrink_image(path):
    """手机照片太大时压缩到长边 1280px（装了 Pillow 才生效）。"""
    try:
        from PIL import Image
    except ImportError:
        return
    ext = path.rsplit(".", 1)[-1].lower()
    if ext == "gif":
        return
    with Image.open(path) as img:
        img.thumbnail((1280, 1280))
        if ext in ("jpg", "jpeg"):
            img.convert("RGB").save(path, "JPEG", quality=85)
        else:
            img.save(path)


@app.post("/api/dishes/<int:did>/image")
def upload_dish_image(did):
    dish = Dish.query.get_or_404(did)
    f = request.files.get("file")
    if not f or not f.filename:
        return bad("没有收到图片")
    ext = f.filename.rsplit(".", 1)[-1].lower()
    if ext not in IMAGE_EXTS:
        return bad("只支持 jpg / png / webp 图片")
    filename = f"dish_{did}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{ext}"
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    _remove_dish_images(did, keep=filename)
    f.save(os.path.join(UPLOAD_DIR, filename))
    try:
        _shrink_image(os.path.join(UPLOAD_DIR, filename))
    except Exception:
        pass
    dish.image = filename
    db.session.commit()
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


# ---------- 点餐 ----------
@app.post("/api/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    dish = Dish.query.get_or_404(int(data.get("dish_id") or 0))
    qty = max(1, int(data.get("quantity") or 1))
    unit_cost = dish.cost

    order = Order(
        dish_id=dish.id,
        dish_name=dish.name,
        quantity=qty,
        unit_cost=round(unit_cost, 2),
        cost=round(unit_cost * qty, 2),
        note=(data.get("note") or "").strip() or None,
    )
    # 按菜谱扣减库存，扣成负数表示缺口
    for link in dish.links:
        link.ingredient.stock -= link.quantity * qty
    db.session.add(order)
    db.session.commit()
    return jsonify(order.to_dict()), 201


@app.delete("/api/orders/<int:oid>")
def delete_order(oid):
    order = Order.query.get_or_404(oid)
    dish = Dish.query.get(order.dish_id)
    if dish:  # 按当前菜谱尽力回补库存
        for link in dish.links:
            link.ingredient.stock += link.quantity * order.quantity
    db.session.delete(order)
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
        .order_by(Order.ordered_at.desc())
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
    if amount is None or float(amount) < 0:
        return bad("预算金额无效")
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


with app.app_context():
    db.create_all()
    _ensure_columns()


if __name__ == "__main__":
    # 局域网内手机可直接访问 http://<电脑IP>:5000
    app.run(host="0.0.0.0", port=5000, debug=True)
