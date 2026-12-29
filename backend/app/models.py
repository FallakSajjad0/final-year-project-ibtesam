from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash
from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=True)
    auth_provider = db.Column(db.String(30), nullable=False, default="local")  # local | google | microsoft
    provider_user_id = db.Column(db.String(255), nullable=True, index=True)
    avatar_url = db.Column(db.String(500), default="")
    phone = db.Column(db.String(30), default="")
    address = db.Column(db.Text, default="")
    role = db.Column(db.String(20), nullable=False, default="customer")  # customer | admin
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    cart_items = db.relationship("CartItem", backref="user", lazy=True, cascade="all, delete-orphan")
    orders = db.relationship("Order", backref="user", lazy=True)
    preference = db.relationship("UserPreference", backref="user", uselist=False, cascade="all, delete-orphan")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "auth_provider": self.auth_provider,
            "avatar_url": self.avatar_url or "",
            "phone": self.phone or "",
            "address": self.address or "",
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    products = db.relationship("Product", backref="category", lazy=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description or "",
            "product_count": sum(1 for p in self.products if p.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False, default="")
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    sizes = db.Column(db.String(120), nullable=False, default="S,M,L,XL")
    colors = db.Column(db.String(160), nullable=False, default="Black")
    occasion = db.Column(db.String(80), nullable=False, default="Casual", index=True)
    style = db.Column(db.String(80), nullable=False, default="Regular")
    image_url = db.Column(db.String(500), default="")
    thumbnail_url = db.Column(db.String(500), default="")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    @property
    def size_list(self) -> list[str]:
        return [s.strip() for s in (self.sizes or "").split(",") if s.strip()]

    @property
    def color_list(self) -> list[str]:
        return [c.strip() for c in (self.colors or "").split(",") if c.strip()]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else "",
            "name": self.name,
            "description": self.description,
            "price": round(float(self.price), 2),
            "stock": self.stock,
            "sizes": self.size_list,
            "colors": self.color_list,
            "occasion": self.occasion,
            "style": self.style,
            "image_url": self.image_url or "",
            "thumbnail_url": self.thumbnail_url or self.image_url or "",
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class CartItem(db.Model):
    __tablename__ = "cart_items"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    size = db.Column(db.String(20), nullable=False, default="M")
    color = db.Column(db.String(40), nullable=False, default="Black")
    quantity = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    product = db.relationship("Product", lazy=True)

    __table_args__ = (
        db.UniqueConstraint("user_id", "product_id", "size", "color", name="uq_cart_user_product_variant"),
    )

    def to_dict(self) -> dict:
        unit_price = float(self.product.price) if self.product else 0.0
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product": self.product.to_dict() if self.product else None,
            "size": self.size,
            "color": self.color,
            "quantity": self.quantity,
            "subtotal": round(unit_price * self.quantity, 2),
        }


class Order(db.Model):
    __tablename__ = "orders"

    VALID_STATUSES = ("Pending", "Confirmed", "Shipped", "Delivered", "Cancelled")

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    payment_method = db.Column(db.String(60), nullable=False, default="Cash on Delivery")
    shipping_address = db.Column(db.Text, nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    items = db.relationship("OrderItem", backref="order", lazy=True, cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "customer_name": self.user.name if self.user else "",
            "customer_email": self.user.email if self.user else "",
            "total_amount": round(float(self.total_amount), 2),
            "status": self.status,
            "payment_method": self.payment_method,
            "shipping_address": self.shipping_address,
            "phone": self.phone,
            "notes": self.notes or "",
            "items": [item.to_dict() for item in self.items],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True)
    product_name = db.Column(db.String(160), nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    size = db.Column(db.String(20), nullable=False)
    color = db.Column(db.String(40), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)

    product = db.relationship("Product", lazy=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product_name": self.product_name,
            "unit_price": round(float(self.unit_price), 2),
            "size": self.size,
            "color": self.color,
            "quantity": self.quantity,
            "subtotal": round(float(self.subtotal), 2),
            "image_url": self.product.image_url if self.product else "",
        }


class UserPreference(db.Model):
    __tablename__ = "user_preferences"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    preferred_category = db.Column(db.String(100), default="")
    preferred_occasion = db.Column(db.String(80), default="")
    preferred_color = db.Column(db.String(80), default="")
    min_budget = db.Column(db.Float, default=0.0)
    max_budget = db.Column(db.Float, default=10000.0)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "preferred_category": self.preferred_category or "",
            "preferred_occasion": self.preferred_occasion or "",
            "preferred_color": self.preferred_color or "",
            "min_budget": float(self.min_budget or 0),
            "max_budget": float(self.max_budget or 10000),
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class OAuthLoginCode(db.Model):
    """Short-lived, single-use authorization code for exchanging OAuth web logins for JWTs."""

    __tablename__ = "oauth_login_codes"

    id = db.Column(db.Integer, primary_key=True)
    code_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    provider = db.Column(db.String(30), nullable=False)
    state_binding = db.Column(db.String(64), nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    consumed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    user = db.relationship("User", lazy=True)
