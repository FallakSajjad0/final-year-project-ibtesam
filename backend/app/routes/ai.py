from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from ..models import User
from ..services.recommender import (
    fashion_assistant_reply,
    get_similar_products,
    recommend_by_preferences,
)

ai_bp = Blueprint("ai", __name__, url_prefix="/api")


@ai_bp.route("/recommendations", methods=["GET", "POST"])
def recommendations():
    data = request.get_json(silent=True) if request.method == "POST" else request.args

    category = (data.get("category") or "").strip()
    occasion = (data.get("occasion") or "").strip()
    color = (data.get("color") or "").strip()
    style = (data.get("style") or "").strip()

    min_budget = data.get("min_budget")
    max_budget = data.get("max_budget")
    min_b = float(min_budget) if min_budget not in (None, "") else None
    max_b = float(max_budget) if max_budget not in (None, "") else None

    # Fall back to authenticated user's saved preferences if no explicit filters were sent
    if not any([category, occasion, color, style, min_b is not None, max_b is not None]):
        verify_jwt_in_request(optional=True)
        identity = get_jwt_identity()
        if identity:
            user = User.query.get(int(identity))
            if user and user.preference:
                pref = user.preference
                category = pref.preferred_category or ""
                occasion = pref.preferred_occasion or ""
                color = pref.preferred_color or ""
                min_b = pref.min_budget
                max_b = pref.max_budget

    limit = min(20, max(1, int(data.get("limit", 10))))
    items = recommend_by_preferences(
        category=category,
        occasion=occasion,
        color=color,
        style=style,
        min_budget=min_b,
        max_budget=max_b,
        limit=limit,
    )
    return jsonify({"recommendations": items}), 200


@ai_bp.get("/recommendations/similar/<int:product_id>")
def similar_products(product_id: int):
    limit = min(12, max(1, request.args.get("limit", 6, type=int)))
    items = get_similar_products(product_id=product_id, limit=limit)
    return jsonify({"similar_products": items}), 200


@ai_bp.post("/assistant/chat")
def assistant_chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    limit = min(10, max(1, int(data.get("limit", 5))))
    result = fashion_assistant_reply(message=message, limit=limit)
    return jsonify(result), 200
