"""数据模型：食材 / 菜单(含食材明细) / 点餐记录 / 月度预算"""
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def money(amount):
    return Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class Ingredient(db.Model):
    """食材：unit 为计量单位（克/毫升/个…），price 为每个单位的价格（元）。"""
    __tablename__ = "ingredients"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    unit = db.Column(db.String(16), nullable=False, default="份")
    # 单价支持小单位（如 元/克）的 4 位小数精度
    price = db.Column(db.Numeric(10, 4), nullable=False, default=0)
    # 库存允许为负：点餐扣减后为负表示"还缺多少"，提示需要采购
    stock = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    @property
    def value(self):
        return self.price * self.stock

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "unit": self.unit,
            "price": float(self.price or 0),
            "stock": float(self.stock or 0),
            "value": float(money(self.value)),
            "updated_at": self.updated_at.strftime("%m-%d %H:%M") if self.updated_at else "",
        }


class DishIngredient(db.Model):
    """菜品-食材用量关联：做一份菜需要多少某食材。"""
    __tablename__ = "dish_ingredients"
    __table_args__ = (db.UniqueConstraint("dish_id", "ingredient_id", name="uq_dish_ingredient"),)

    id = db.Column(db.Integer, primary_key=True)
    dish_id = db.Column(db.Integer, db.ForeignKey("dishes.id", ondelete="CASCADE"), nullable=False)
    ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False)
    quantity = db.Column(db.Numeric(10, 2), nullable=False, default=0)

    ingredient = db.relationship("Ingredient", lazy="joined")


class Dish(db.Model):
    """菜单菜品，成本由食材明细实时算出。"""
    __tablename__ = "dishes"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    category = db.Column(db.String(16), nullable=False, default="其他")
    description = db.Column(db.Text)
    steps = db.Column(db.Text)  # 做法步骤，一行一步
    image = db.Column(db.String(120))  # 菜品照片文件名（存在 uploads/ 目录）
    created_at = db.Column(db.DateTime, default=datetime.now)

    links = db.relationship(
        "DishIngredient", backref="dish", cascade="all, delete-orphan", lazy="selectin"
    )

    @property
    def cost(self):
        return sum(link.quantity * link.ingredient.price for link in self.links)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "description": self.description or "",
            "steps": self.steps or "",
            "image": self.image,
            "cost": float(money(self.cost)),
            "ingredients": [
                {
                    "ingredient_id": l.ingredient_id,
                    "name": l.ingredient.name,
                    "unit": l.ingredient.unit,
                    "quantity": float(l.quantity or 0),
                    "price": float(l.ingredient.price or 0),
                    "subtotal": float(money(l.quantity * l.ingredient.price)),
                    "stock": float(l.ingredient.stock or 0),
                }
                for l in self.links
            ],
        }


class Order(db.Model):
    """点餐记录，下单时快照单价，不受菜价日后调整影响。"""
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    dish_id = db.Column(db.Integer, db.ForeignKey("dishes.id", ondelete="SET NULL"))
    dish_name = db.Column(db.String(64), nullable=False)  # 快照，菜品删除后记录仍可读
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    cost = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    note = db.Column(db.String(200))
    ordered_at = db.Column(db.DateTime, default=datetime.now, nullable=False, index=True)
    usage = db.relationship("OrderUsage", lazy="selectin", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "dish_id": self.dish_id,
            "dish_name": self.dish_name,
            "has_snapshot": bool(self.usage),
            "quantity": self.quantity,
            "unit_cost": float(self.unit_cost or 0),
            "cost": float(self.cost or 0),
            "note": self.note or "",
            "ordered_at": self.ordered_at.strftime("%Y-%m-%d %H:%M"),
        }


class OrderUsage(db.Model):
    """按订单记录实际扣减量。删除食材时保留记录，避免 ID 复用导致误补。"""
    __tablename__ = "order_usage"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredients.id", ondelete="SET NULL"))
    unit = db.Column(db.String(16))
    quantity = db.Column(db.Numeric(12, 2), nullable=False)


class Budget(db.Model):
    """每月预算，month 形如 '2026-09'。"""
    __tablename__ = "budgets"

    month = db.Column(db.String(7), primary_key=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
