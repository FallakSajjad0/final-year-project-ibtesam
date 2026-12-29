from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from ..extensions import db
from ..models import CartItem, Product
from ..utils import get_current_user

cart_bp = Blueprint("cart", __name__, url_prefix="/api/cart")


def _cart_payload(user_id: int) -> dict:
    items = CartItem.query.filter_by(user_id=user_id).order_by(CartItem.created_at.desc()).all()
    serialized = [item.to_dict() for item in items if item.product and item.product.is_active]
    total = round(sum(i["subtotal"] for i in serialized), 2)
    count = sum(i["quantity"] for i in serialized)
    return {"items": serialized, "total": total, "item_count": count}


@cart_bp.get("")
@jwt_required()
def get_cart():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404
    return jsonify(_cart_payload(user.id)), 200


@cart_bp.post("")
@jwt_required()
def add_to_cart():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    quantity = int(data.get("quantity", 1))
    if not product_id or quantity < 1:
        return jsonify({"error": "Valid product_id and positive quantity are required."}), 400

    product = Product.query.filter_by(id=int(product_id), is_active=True).first()
    if not product:
        return jsonify({"error": "Product not found."}), 404

    size = (data.get("size") or (product.size_list[0] if product.size_list else "M")).strip()
    color = (data.get("color") or (product.color_list[0] if product.color_list else "Black")).strip()

    existing = CartItem.query.filter_by(
        user_id=user.id, product_id=product.id, size=size, color=color
    ).first()

    new_qty = (existing.quantity + quantity) if existing else quantity
    if new_qty > product.stock:
        return jsonify({"error": f"Only {product.stock} unit(s) available in stock."}), 400

    if existing:
        existing.quantity = new_qty
    else:
        db.session.add(
            CartItem(
                user_id=user.id,
                product_id=product.id,
                size=size,
                color=color,
                quantity=quantity,
            )
        )
    db.session.commit()
    return jsonify(_cart_payload(user.id)), 200


@cart_bp.put("/<int:item_id>")
@jwt_required()
def update_cart_item(item_id: int):
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    item = CartItem.query.filter_by(id=item_id, user_id=user.id).first_or_404()
    data = request.get_json(silent=True) or {}
    quantity = int(data.get("quantity", 1))

    if quantity <= 0:
        db.session.delete(item)
        db.session.commit()
        return jsonify(_cart_payload(user.id)), 200

    if quantity > item.product.stock:
        return jsonify({"error": f"Only {item.product.stock} unit(s) available in stock."}), 400

    item.quantity = quantity
    db.session.commit()
    return jsonify(_cart_payload(user.id)), 200


@cart_bp.delete("/<int:item_id>")
@jwt_required()
def remove_cart_item(item_id: int):
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    item = CartItem.query.filter_by(id=item_id, user_id=user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return jsonify(_cart_payload(user.id)), 200


@cart_bp.delete("")
@jwt_required()
def clear_cart():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    CartItem.query.filter_by(user_id=user.id).delete()
    db.session.commit()
    return jsonify(_cart_payload(user.id)), 200
