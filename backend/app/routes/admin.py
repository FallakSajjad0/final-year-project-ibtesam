from functools import wraps
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy import func
from ..extensions import db
from ..models import Category, Order, OrderItem, Product, User
from ..utils import save_uploaded_image

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_session_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        admin_id = session.get("admin_user_id")
        if not admin_id:
            return redirect(url_for("admin.login"))
        user = User.query.get(admin_id)
        if not user or user.role != "admin":
            session.pop("admin_user_id", None)
            return redirect(url_for("admin.login"))
        return fn(*args, **kwargs)

    return wrapper


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        user = User.query.filter_by(email=email, role="admin").first()
        if user and user.check_password(password):
            session["admin_user_id"] = user.id
            session["admin_name"] = user.name
            return redirect(url_for("admin.dashboard"))
        flash("Invalid administrator email or password.", "danger")
    return render_template("admin/login.html")


@admin_bp.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("admin.login"))


@admin_bp.get("/")
@admin_session_required
def dashboard():
    total_products = Product.query.filter_by(is_active=True).count()
    total_categories = Category.query.count()
    total_orders = Order.query.count()
    total_customers = User.query.filter_by(role="customer").count()

    total_revenue = (
        db.session.query(func.coalesce(func.sum(Order.total_amount), 0.0))
        .filter(Order.status != "Cancelled")
        .scalar()
        or 0.0
    )

    low_stock_products = (
        Product.query.filter(Product.is_active.is_(True), Product.stock <= 5)
        .order_by(Product.stock.asc())
        .limit(10)
        .all()
    )
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(8).all()

    # Real sales by category computed from non-cancelled order items
    cat_sales_rows = (
        db.session.query(Category.name, func.coalesce(func.sum(OrderItem.subtotal), 0.0))
        .join(Product, Product.category_id == Category.id)
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(Order.status != "Cancelled")
        .group_by(Category.name)
        .all()
    )

    return render_template(
        "admin/dashboard.html",
        total_products=total_products,
        total_categories=total_categories,
        total_orders=total_orders,
        total_customers=total_customers,
        total_revenue=round(float(total_revenue), 2),
        low_stock_products=low_stock_products,
        recent_orders=recent_orders,
        sales_labels=[row[0] for row in cat_sales_rows],
        sales_values=[round(float(row[1]), 2) for row in cat_sales_rows],
    )


@admin_bp.route("/categories", methods=["GET", "POST"])
@admin_session_required
def categories():
    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "create":
            name = (request.form.get("name") or "").strip()
            description = (request.form.get("description") or "").strip()
            if not name:
                flash("Category name is required.", "danger")
            elif Category.query.filter(func.lower(Category.name) == name.lower()).first():
                flash("Category already exists.", "warning")
            else:
                db.session.add(Category(name=name, description=description))
                db.session.commit()
                flash("Category created successfully.", "success")
        elif action == "delete":
            cat = Category.query.get_or_404(int(request.form.get("category_id")))
            if cat.products:
                flash("Cannot delete a category that has products.", "danger")
            else:
                db.session.delete(cat)
                db.session.commit()
                flash("Category deleted.", "success")
        return redirect(url_for("admin.categories"))

    all_categories = Category.query.order_by(Category.name.asc()).all()
    return render_template("admin/categories.html", categories=all_categories)


@admin_bp.route("/products", methods=["GET", "POST"])
@admin_session_required
def products():
    if request.method == "POST":
        action = request.form.get("action", "create")
        if action in ("create", "update"):
            name = (request.form.get("name") or "").strip()
            category_id = request.form.get("category_id")
            price = request.form.get("price")
            stock = request.form.get("stock", 0)
            if not name or not category_id or not price:
                flash("Product name, category, and price are required.", "danger")
                return redirect(url_for("admin.products"))

            image_url = (request.form.get("image_url") or "").strip()
            thumbnail_url = image_url
            if "image" in request.files and request.files["image"].filename:
                try:
                    saved_img, saved_thumb = save_uploaded_image(request.files["image"])
                    if saved_img:
                        image_url = saved_img
                        thumbnail_url = saved_thumb or saved_img
                except ValueError as exc:
                    flash(str(exc), "danger")
                    return redirect(url_for("admin.products"))

            if action == "create":
                product = Product(
                    name=name,
                    category_id=int(category_id),
                    description=(request.form.get("description") or "").strip(),
                    price=float(price),
                    stock=max(0, int(stock)),
                    sizes=(request.form.get("sizes") or "S,M,L,XL").strip(),
                    colors=(request.form.get("colors") or "Black").strip(),
                    occasion=(request.form.get("occasion") or "Casual").strip(),
                    style=(request.form.get("style") or "Regular").strip(),
                    image_url=image_url,
                    thumbnail_url=thumbnail_url,
                )
                db.session.add(product)
                db.session.commit()
                flash("Product added to catalog.", "success")
            else:
                product = Product.query.get_or_404(int(request.form.get("product_id")))
                product.name = name
                product.category_id = int(category_id)
                product.description = (request.form.get("description") or "").strip()
                product.price = float(price)
                product.stock = max(0, int(stock))
                product.sizes = (request.form.get("sizes") or "S,M,L,XL").strip()
                product.colors = (request.form.get("colors") or "Black").strip()
                product.occasion = (request.form.get("occasion") or "Casual").strip()
                product.style = (request.form.get("style") or "Regular").strip()
                if image_url:
                    product.image_url = image_url
                    product.thumbnail_url = thumbnail_url
                db.session.commit()
                flash("Product updated.", "success")

        elif action == "delete":
            product = Product.query.get_or_404(int(request.form.get("product_id")))
            product.is_active = False
            db.session.commit()
            flash("Product archived.", "info")

        return redirect(url_for("admin.products"))

    all_products = (
        Product.query.filter_by(is_active=True).order_by(Product.created_at.desc()).all()
    )
    all_categories = Category.query.order_by(Category.name.asc()).all()
    return render_template(
        "admin/products.html", products=all_products, categories=all_categories
    )


@admin_bp.route("/orders", methods=["GET", "POST"])
@admin_session_required
def orders():
    if request.method == "POST":
        order = Order.query.get_or_404(int(request.form.get("order_id")))
        new_status = (request.form.get("status") or "").strip()
        if new_status in Order.VALID_STATUSES:
            if new_status == "Cancelled" and order.status != "Cancelled":
                for item in order.items:
                    if item.product_id:
                        prod = Product.query.get(item.product_id)
                        if prod:
                            prod.stock += item.quantity
            order.status = new_status
            db.session.commit()
            flash(f"Order #{order.id} updated to {new_status}.", "success")
        else:
            flash("Invalid order status.", "danger")
        return redirect(url_for("admin.orders"))

    all_orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template(
        "admin/orders.html", orders=all_orders, valid_statuses=Order.VALID_STATUSES
    )
