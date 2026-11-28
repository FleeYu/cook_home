"""接口自测：用 SQLite 临时库跑通全部 API，验证业务逻辑（不依赖数据库密码）。
运行：python smoke_test.py
"""
import os
import tempfile

os.environ["COOK_DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".db")

from app import app  # noqa: E402

client = app.test_client()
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


# ---- 食材 CRUD ----
call("GET", "/api/ingredients")
ing = call("POST", "/api/ingredients", {"name": "鸡蛋", "unit": "个", "price": 0.9, "stock": 10}, expect=201)
call("POST", "/api/ingredients", {"name": "鸡蛋"}, expect=400)  # 重名
call("POST", "/api/ingredients", {"name": "番茄", "unit": "个", "price": 1.5, "stock": 8}, expect=201)
call("PUT", f"/api/ingredients/{ing['id']}", {"stock": 20, "price": 1.0})
call("GET", "/api/ingredients")

# ---- 菜品 CRUD（含食材明细）----
dish = call("POST", "/api/dishes", {
    "name": "番茄炒蛋", "category": "素菜", "description": "酸甜下饭",
    "ingredients": [{"ingredient_id": ing["id"], "quantity": 3}],
}, expect=201)
assert dish["cost"] == 3.0, f"成本应为 3.0（3个×1.0元），实际 {dish['cost']}"
call("POST", "/api/dishes", {"name": "番茄炒蛋"}, expect=400)  # 重名
call("PUT", f"/api/dishes/{dish['id']}", {"ingredients": [{"ingredient_id": ing["id"], "quantity": 4}]})
call("GET", "/api/dishes")

# ---- 点餐：快照成本 + 扣库存 ----
order = call("POST", "/api/orders", {"dish_id": dish["id"], "quantity": 2, "note": "少放葱"}, expect=201)
assert order["cost"] == 8.0, f"订单成本应为 8.0（4元×2），实际 {order['cost']}"
stock_after = next(i for i in call("GET", "/api/ingredients")["items"] if i["id"] == ing["id"])["stock"]
assert stock_after == 12.0, f"库存应为 20-4×2=12，实际 {stock_after}"

# ---- 预算：本月已花 = 8.0 ----
month = order["ordered_at"][:7]
bud = call("GET", f"/api/budget?month={month}")
assert bud["spent"] == 8.0 and bud["budget"] == 0, f"spent={bud['spent']} budget={bud['budget']}"
call("PUT", "/api/budget", {"month": month, "amount": 100})
bud = call("GET", f"/api/budget?month={month}")
assert bud["remaining"] == 92.0, f"剩余应为 92，实际 {bud['remaining']}"
call("PUT", "/api/budget", {"month": "bad", "amount": 1}, expect=400)

# ---- 撤销订单：回补库存、已花费归零 ----
call("DELETE", f"/api/orders/{order['id']}")
stock_restored = next(i for i in call("GET", "/api/ingredients")["items"] if i["id"] == ing["id"])["stock"]
assert stock_restored == 20.0, f"库存应回补到 20，实际 {stock_restored}"
bud = call("GET", f"/api/budget?month={month}")
assert bud["spent"] == 0.0, f"撤销后已花应为 0，实际 {bud['spent']}"

# ---- 清理接口 ----
call("DELETE", f"/api/dishes/{dish['id']}")
call("DELETE", f"/api/ingredients/{ing['id']}")
call("DELETE", "/api/ingredients/999", expect=404)

print(f"\n结果：{passed} 通过，{failed} 失败")
raise SystemExit(1 if failed else 0)
