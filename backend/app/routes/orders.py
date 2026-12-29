from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from ..extensions import db
from ..models import CartItem, Order, OrderItem, Product
from ..utils import admin_required, get_current_user

orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")


@orders_bp.get("")
@jwt_required()
def list_my_orders():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404
    orders = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).all()
    return jsonify({"orders": [o.to_dict() for o in orders]}), 200


@orders_bp.get("/<int:order_id>")
@jwt_required()
def get_order(order_id: int):
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404
    order = Order.query.get_or_404(order_id)
    if order.user_id != user.id and user.role != "admin":
        return jsonify({"error": "Access denied."}), 403
    return jsonify({"order": order.to_dict()}), 200


@orders_bp.post("")
@jwt_required()
def place_order():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    shipping_address = (data.get("shipping_address") or user.address or "").strip()
    phone = (data.get("phone") or user.phone or "").strip()
    payment_method = (data.get("payment_method") or "Cash on Delivery").strip()
    notes = (data.get("notes") or "").strip()

    if not shipping_address or not phone:
        return jsonify({"error": "Shipping address and contact phone are required."}), 400

    cart_items = CartItem.query.filter_by(user_id=user.id).all()
    if not cart_items:
        return jsonify({"error": "Your shopping cart is empty."}), 400

    # Verify stock for every item before creating the order
    total_amount = 0.0
    for ci in cart_items:
        product = Product.query.get(ci.product_id)
        if not product or not product.is_active:
            return jsonify({"error": f"Product #{ci.product_id} is no longer available."}), 400
        if ci.quantity > product.stock:
            return (
                jsonify(
                    {
                        "error": f"Insufficient stock for '{product.name}'. Available: {product.stock}."
                    }
                ),
                400,
            )
        total_amount += float(product.price) * ci.quantity

    order = Order(
        user_id=user.id,
        total_amount=round(total_amount, 2),
        status="Pending",
        payment_method=payment_method,
        shipping_address=shipping_address,
        phone=phone,
        notes=notes,
    )
    db.session.add(order)
    db.session.flush()

    for ci in cart_items:
        product = Product.query.get(ci.product_id)
        subtotal = round(float(product.price) * ci.quantity, 2)
        db.session.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                unit_price=float(product.price),
                size=ci.size,
                color=ci.color,
                quantity=ci.quantity,
                subtotal=subtotal,
            )
        )
        product.stock -= ci.quantity

    CartItem.query.filter_by(user_id=user.id).delete()
    db.session.commit()
    return jsonify({"order": order.to_dict()}), 201


@orders_bp.post("/<int:order_id>/cancel")
@jwt_required()
def cancel_order(order_id: int):
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    order = Order.query.get_or_404(order_id)
    if order.user_id != user.id and user.role != "admin":
        return jsonify({"error": "Access denied."}), 403
    if order.status != "Pending":
        return jsonify({"error": "Only pending orders can be cancelled."}), 400

    for item in order.items:
        if item.product_id:
            product = Product.query.get(item.product_id)
            if product:
                product.stock += item.quantity

    order.status = "Cancelled"
    db.session.commit()
    return jsonify({"order": order.to_dict()}), 200


@orders_bp.patch("/<int:order_id>/status")
@admin_required
def update_order_status(order_id: int):
    order = Order.query.get_or_404(order_id)
    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip()
    if new_status not in Order.VALID_STATUSES:
        return jsonify({"error": f"Invalid status. Choose from {', '.join(Order.VALID_STATUSES)}."}), 400

    # Restore stock if transitioning to Cancelled from a non-cancelled status
    if new_status == "Cancelled" and order.status != "Cancelled":
        for item in order.items:
            if item.product_id:
                product = Product.query.get(item.product_id)
                if product:
                    product.stock += item.quantity

    order.status = new_status
    db.session.commit()
    return jsonify({"order": order.to_dict()}), 200
