"""一次性迁移：SQLite(cook_home.db) -> MySQL(cook_home 库)。用法：python migrate_sqlite_to_mysql.py"""
import os
from pathlib import Path

from flask import Flask
from sqlalchemy import inspect
from sqlalchemy.orm import lazyload

import config
from models import Budget, Dish, DishIngredient, Ingredient, Order, OrderUsage, db

source = Path(os.environ.get("COOK_SQLITE_PATH", config.SQLITE_PATH)).resolve(strict=True)
SRC = "sqlite:///" + source.as_posix()
if not config.SQLALCHEMY_DATABASE_URI.startswith("mysql"):
    raise SystemExit("请将目标数据库配置为 MySQL")

app_src = Flask(__name__)
app_src.config["SQLALCHEMY_DATABASE_URI"] = SRC
app_src.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app_src)

app_dst = Flask(__name__)
app_dst.config["SQLALCHEMY_DATABASE_URI"] = config.SQLALCHEMY_DATABASE_URI
app_dst.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app_dst)

with app_src.app_context():
    ingredients = Ingredient.query.all()
    dishes = Dish.query.all()
    links = DishIngredient.query.all()
    # 旧版 SQLite 文件没有用量表。
    orders = Order.query.options(lazyload(Order.usage)).all()
    usage = OrderUsage.query.all() if inspect(db.engine).has_table("order_usage") else []
    budgets = Budget.query.all()
    print(f"SQLite 读出：{len(ingredients)} 食材 / {len(dishes)} 菜品 / {len(links)} 菜谱项 / {len(orders)} 订单 / {len(budgets)} 预算")

with app_dst.app_context():
    db.create_all()
    # 清空目标表（按外键依赖顺序），保证可重复执行
    Budget.query.delete()
    OrderUsage.query.delete()
    Order.query.delete()
    DishIngredient.query.delete()
    Dish.query.delete()
    Ingredient.query.delete()
    db.session.commit()

    for i in ingredients:
        db.session.add(Ingredient(id=i.id, name=i.name, unit=i.unit, price=i.price, stock=i.stock,
                                  updated_at=i.updated_at))
    for d in dishes:
        dish = Dish(id=d.id, name=d.name, category=d.category, description=d.description, created_at=d.created_at, image=d.image)
        db.session.add(dish)
        db.session.flush()
        for l in (x for x in links if x.dish_id == d.id):
            db.session.add(DishIngredient(id=l.id, dish_id=l.dish_id, ingredient_id=l.ingredient_id,
                                          quantity=l.quantity))
    for o in orders:
        db.session.add(Order(id=o.id, dish_id=o.dish_id, dish_name=o.dish_name, quantity=o.quantity,
                             unit_cost=o.unit_cost, cost=o.cost, note=o.note, ordered_at=o.ordered_at))
    db.session.flush()
    for row in usage:
        db.session.add(OrderUsage(id=row.id, order_id=row.order_id, ingredient_id=row.ingredient_id,
                                  unit=row.unit, quantity=row.quantity))
    for b in budgets:
        db.session.add(Budget(month=b.month, amount=b.amount))
    db.session.commit()
    print("MySQL 写入完成")

    print("校验：", Ingredient.query.count(), "食材 /", Dish.query.count(), "菜品 /",
          Order.query.count(), "订单 /", Budget.query.count(), "预算")
