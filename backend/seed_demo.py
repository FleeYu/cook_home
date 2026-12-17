"""写入演示数据（先建库）：python seed_demo.py"""
from datetime import datetime

from app import app, db
from models import Budget, Dish, DishIngredient, Ingredient

INGREDIENTS = [
    # 名称, 单位, 单价(元), 库存
    ("鸡蛋", "个", 0.9, 20),
    ("番茄", "个", 1.5, 8),
    ("五花肉", "克", 0.032, 1000),
    ("土豆", "个", 1.2, 10),
    ("青椒", "个", 1.0, 6),
    ("大米", "克", 0.008, 5000),
    ("排骨", "克", 0.045, 800),
    ("豆腐", "块", 1.5, 4),
    ("小葱", "根", 0.3, 10),
    ("生姜", "块", 0.8, 3),
]

DISHES = [
    ("番茄炒蛋", "素菜", "酸甜下饭，家常年菜", [("番茄", 2), ("鸡蛋", 3), ("小葱", 1)]),
    ("红烧肉", "荤菜", "肥而不腻，炖足一小时", [("五花肉", 500), ("生姜", 1)]),
    ("青椒土豆丝", "素菜", "爽脆快手菜", [("青椒", 2), ("土豆", 2)]),
    ("糖醋排骨", "荤菜", "小朋友最爱", [("排骨", 400), ("生姜", 1)]),
    ("麻婆豆腐", "素菜", "下饭神器", [("豆腐", 2)]),
    ("白米饭", "主食", "电饭煲一键搞定", [("大米", 300)]),
]

with app.app_context():
    if Ingredient.query.first():
        print("数据库已有数据，跳过演示数据写入")
    else:
        ing_map = {}
        for name, unit, price, stock in INGREDIENTS:
            item = Ingredient(name=name, unit=unit, price=price, stock=stock)
            db.session.add(item)
            ing_map[name] = item
        db.session.flush()
        for name, cat, desc, recipe in DISHES:
            dish = Dish(name=name, category=cat, description=desc)
            db.session.add(dish)
            db.session.flush()
            for ing_name, qty in recipe:
                db.session.add(
                    DishIngredient(dish_id=dish.id, ingredient_id=ing_map[ing_name].id, quantity=qty)
                )
        db.session.add(Budget(month=datetime.now().strftime("%Y-%m"), amount=2000))
        db.session.commit()
        print(f"演示数据写入完成：10 种食材、6 道菜、本月预算 2000 元")
