"""接口自测：用 SQLite 临时库跑通全部 API，验证业务逻辑（不依赖数据库密码）。
运行：python smoke_test.py
"""
import os
import tempfile
from io import BytesIO
from urllib.parse import quote

from PIL import Image

os.environ["COOK_DATABASE_URL"] = "sqlite:///:memory:"
os.environ["COOK_ALLOWED_ORIGINS"] = "https://menu.example.test, http://localhost:5173"

import app as backend  # noqa: E402
from app import app, db  # noqa: E402
from models import OrderUsage  # noqa: E402

client = app.test_client()
uploads = tempfile.TemporaryDirectory()
backend.UPLOAD_DIR = uploads.name
passed, failed = 0, 0


def call(method, path, body=None, expect=200):
    global passed, failed
    resp = client.open(path, method=method, json=body)
    ok = resp.status_code == expect
    data = resp.get_json(silent=True) or {}
    passed += ok
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'} {method:6} {path:34} -> {resp.status_code}  {str(data)[:90]}")
    return data


# ---- 后端独立运行、跨域白名单与预检 ----
assert call("GET", "/api/health") == {"status": "ok"}
for path in ("/", "/index.html", "/assets/app.js", "/api/not-found"):
    assert call("GET", path, expect=404)["error"]
origin = "https://menu.example.test"
headers = {"Origin": origin, "Access-Control-Request-Method": "PUT",
           "Access-Control-Request-Headers": "Content-Type"}
preflight = client.options("/api/budget", headers=headers)
assert preflight.headers["Access-Control-Allow-Origin"] == origin
assert "PUT" in preflight.headers["Access-Control-Allow-Methods"]
assert "Content-Type" in preflight.headers["Access-Control-Allow-Headers"]
assert "Origin" in preflight.vary
for path in ("/api/ingredients", "/api/not-found", "/uploads/missing.jpg"):
    assert client.get(path, headers={"Origin": origin}).headers["Access-Control-Allow-Origin"] == origin
    denied = client.get(path, headers={"Origin": origin + ".other.test"})
    assert "Access-Control-Allow-Origin" not in denied.headers
assert "Access-Control-Allow-Origin" not in client.get("/api/health").headers

# ---- 食材 CRUD ----
call("GET", "/api/ingredients")
ing = call("POST", "/api/ingredients", {"name": "鸡蛋", "unit": "个", "price": 0.9, "stock": 10}, expect=201)
call("POST", "/api/ingredients", {"name": "鸡蛋"}, expect=400)  # 重名
tomato = call("POST", "/api/ingredients", {"name": "番茄", "unit": "个", "price": 1.5, "stock": 8}, expect=201)
call("PUT", f"/api/ingredients/{ing['id']}", {"stock": 20, "price": 1.0})
call("GET", "/api/ingredients")

# ---- 菜品 CRUD（含食材明细）----
dish = call("POST", "/api/dishes", {
    "name": "番茄炒蛋", "category": "素菜", "description": "酸甜下饭",
    "ingredients": [{"ingredient_id": ing["id"], "quantity": 3}],
}, expect=201)
assert dish["cost"] == 3.0, f"成本应为 3.0（3个×1.0元），实际 {dish['cost']}"
photo = BytesIO()
Image.new("RGB", (1600, 800)).save(photo, "JPEG")
photo.seek(0)
url = f"/api/dishes/{dish['id']}/image"
res = client.post(url, data={"file": (photo, "food.jpg")})
assert res.status_code == 200
filename = res.get_json()["image"]
assert client.post(url, data={"file": (BytesIO(b"bad"), "bad.jpg")}).status_code == 400
with client.get("/uploads/" + filename) as res:
    assert Image.open(BytesIO(res.data)).size == (1280, 640)
call("DELETE", url)
assert not os.listdir(uploads.name)
call("POST", "/api/dishes", {"name": "番茄炒蛋"}, expect=400)  # 重名
call("PUT", f"/api/dishes/{dish['id']}", {"ingredients": [{"ingredient_id": ing["id"], "quantity": 4}]})
call("GET", "/api/dishes")

# ---- 菜谱库搜索与做法步骤 ----
search = lambda q, extra="": call("GET", f"/api/recipes/search?q={quote(q)}{extra}")
found = search("番茄")
assert found["total"] > 0 and found["items"][0]["ingredients"]
assert all({"name", "category", "description", "steps", "ingredients"} <= set(r) for r in found["items"])
assert all({"name", "quantity", "unit"} == set(i) for r in found["items"] for i in r["ingredients"])
assert 0 < len(search("番茄 鸡蛋", "&limit=3")["items"]) <= 3
assert search("西红柿炒鸡蛋")["items"][0]["name"] == "西红柿炒鸡蛋"
assert search("西红柿炒鸡蛋")["items"][0]["steps"]
assert search("红烧肉")["items"][0]["name"].endswith("红烧肉")
assert search("zzzznothing") == {"items": [], "total": 0}
call("GET", "/api/recipes/search", expect=400)
call("GET", "/api/recipes/search?q=%20", expect=400)
call("GET", f"/api/recipes/search?q={'长' * 31}", expect=400)

steps = "番茄切块\n鸡蛋打散\n下锅翻炒"
step_dish = call("POST", "/api/dishes", {
    "name": "番茄炒蛋（步骤）", "category": "素菜", "description": "测试步骤",
    "steps": steps, "ingredients": [{"ingredient_id": ing["id"], "quantity": 1}],
}, expect=201)
assert step_dish["steps"] == steps
assert call("PUT", f"/api/dishes/{step_dish['id']}", {"steps": "  "})["steps"] == ""
call("PUT", f"/api/dishes/{step_dish['id']}", {"steps": 123}, expect=400)
call("PUT", f"/api/dishes/{step_dish['id']}", {"steps": "长" * 5001}, expect=400)
call("DELETE", f"/api/dishes/{step_dish['id']}")

# ---- 点餐：快照成本 + 扣库存 ----
order = call("POST", "/api/orders", {"dish_id": dish["id"], "quantity": 2, "note": "少放葱"}, expect=201)
assert order["cost"] == 8.0, f"订单成本应为 8.0（4元×2），实际 {order['cost']}"
stock_after = next(i for i in call("GET", "/api/ingredients")["items"] if i["id"] == ing["id"])["stock"]
assert stock_after == 12.0, f"库存应为 20-4×2=12，实际 {stock_after}"

# 食材不足时整笔订单失败，库存不能被扣成负数
short = call("POST", "/api/orders", {"dish_id": dish["id"], "quantity": 4}, expect=409)
assert "鸡蛋" in short["error"] and "食材不足" in short["error"]
assert next(i for i in call("GET", "/api/ingredients")["items"] if i["id"] == ing["id"])["stock"] == 12.0
no_recipe = call("POST", "/api/dishes", {"name": "现成菜"}, expect=201)
call("POST", "/api/orders", {"dish_id": no_recipe["id"]}, expect=409)
call("DELETE", f"/api/dishes/{no_recipe['id']}")

# ---- 预算：本月已花 = 8.0 ----
month = order["ordered_at"][:7]
bud = call("GET", f"/api/budget?month={month}")
assert bud["spent"] == 8.0 and bud["budget"] == 0, f"spent={bud['spent']} budget={bud['budget']}"
call("PUT", "/api/budget", {"month": month, "amount": 100})
bud = call("GET", f"/api/budget?month={month}")
assert bud["remaining"] == 92.0, f"剩余应为 92，实际 {bud['remaining']}"
call("PUT", "/api/budget", {"month": "bad", "amount": 1}, expect=400)
call("PUT", "/api/budget", {"month": "2026-2", "amount": 1}, expect=400)
call("PUT", "/api/budget", {"month": month, "amount": "NaN"}, expect=400)
call("POST", "/api/orders", {"dish_id": dish["id"], "quantity": 0}, expect=400)
call("POST", "/api/orders", {"dish_id": dish["id"], "quantity": 1.2}, expect=400)
call("POST", "/api/orders", {"dish_id": dish["id"], "quantity": 100}, expect=400)

# ---- 改菜谱后，撤销仍应按原用量回补 ----
recipe = [{"ingredient_id": ing["id"], "quantity": 1}]
call("PUT", f"/api/dishes/{dish['id']}", {"ingredients": recipe * 2}, expect=400)
assert call("GET", "/api/dishes")["items"][0]["cost"] == 4.0
call("PUT", f"/api/dishes/{dish['id']}", {"ingredients": recipe})
call("DELETE", f"/api/orders/{order['id']}")
call("DELETE", f"/api/orders/{order['id']}", expect=404)
stock_restored = next(i for i in call("GET", "/api/ingredients")["items"] if i["id"] == ing["id"])["stock"]
assert stock_restored == 20.0, f"库存应回补到 20，实际 {stock_restored}"
bud = call("GET", f"/api/budget?month={month}")
assert bud["spent"] == 0.0, f"撤销后已花应为 0，实际 {bud['spent']}"

# ---- 旧订单无快照，按当前菜谱回补 ----
legacy = call("POST", "/api/orders", {"dish_id": dish["id"]}, expect=201)
with app.app_context():
    OrderUsage.query.filter_by(order_id=legacy["id"]).delete()
    db.session.commit()
call("DELETE", f"/api/orders/{legacy['id']}")


def stock(iid):
    return next(i["stock"] for i in call("GET", "/api/ingredients")["items"] if i["id"] == iid)


assert stock(ing["id"]) == 20
# ---- 单价精度、食材删除后 ID 复用、不足一分时先乘份数再舍入 ----
call("PUT", f"/api/ingredients/{ing['id']}", {"price": 0.005})
assert call("GET", "/api/dishes")["items"][0]["cost"] == 0.01
fractional = call("POST", "/api/orders", {"dish_id": dish["id"], "quantity": 2}, expect=201)
assert fractional["cost"] == 0.01
call("DELETE", f"/api/orders/{fractional['id']}")
recipe.append({"ingredient_id": tomato["id"], "quantity": 2})
call("PUT", f"/api/dishes/{dish['id']}", {"ingredients": recipe})
order = call("POST", "/api/orders", {"dish_id": dish["id"]}, expect=201)
assert stock(tomato["id"]) == 6
call("DELETE", f"/api/ingredients/{tomato['id']}")
assert len(call("GET", "/api/dishes")["items"][0]["ingredients"]) == 1
new = call("POST", "/api/ingredients", {"name": "黄瓜", "unit": "个", "stock": 3}, expect=201)
call("DELETE", f"/api/dishes/{dish['id']}")
call("DELETE", f"/api/orders/{order['id']}")
assert stock(ing["id"]) == 20 and stock(new["id"]) == 3
with app.app_context():
    assert OrderUsage.query.count() == 0
call("DELETE", f"/api/ingredients/{ing['id']}")
call("DELETE", "/api/ingredients/999", expect=404)

uploads.cleanup()
print(f"\n结果：{passed} 通过，{failed} 失败")
raise SystemExit(1 if failed else 0)
