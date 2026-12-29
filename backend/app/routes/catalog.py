from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from sqlalchemy import or_
from ..extensions import db
from ..models import Category, Product
from ..utils import admin_required, save_uploaded_image

catalog_bp = Blueprint("catalog", __name__, url_prefix="/api")


@catalog_bp.get("/categories")
def list_categories():
    categories = Category.query.order_by(Category.name.asc()).all()
    return jsonify({"categories": [c.to_dict() for c in categories]}), 200


@catalog_bp.post("/categories")
@admin_required
def create_category():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    description = (data.get("description") or "").strip()
    if not name:
        return jsonify({"error": "Category name is required."}), 400
    if Category.query.filter(db.func.lower(Category.name) == name.lower()).first():
        return jsonify({"error": "Category already exists."}), 409

    cat = Category(name=name, description=description)
    db.session.add(cat)
    db.session.commit()
    return jsonify({"category": cat.to_dict()}), 201


@catalog_bp.put("/categories/<int:category_id>")
@admin_required
def update_category(category_id: int):
    cat = Category.query.get_or_404(category_id)
    data = request.get_json(silent=True) or {}
    if "name" in data and (data["name"] or "").strip():
        cat.name = data["name"].strip()
    if "description" in data:
        cat.description = (data["description"] or "").strip()
    db.session.commit()
    return jsonify({"category": cat.to_dict()}), 200


@catalog_bp.delete("/categories/<int:category_id>")
@admin_required
def delete_category(category_id: int):
    cat = Category.query.get_or_404(category_id)
    if cat.products:
        return jsonify({"error": "Cannot delete category that still has products."}), 400
    db.session.delete(cat)
    db.session.commit()
    return jsonify({"message": "Category deleted."}), 200


@catalog_bp.get("/products")
def list_products():
    query = Product.query.filter(Product.is_active.is_(True))

    q = (request.args.get("q") or "").strip()
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Product.name.ilike(pattern),
                Product.description.ilike(pattern),
                Product.occasion.ilike(pattern),
                Product.style.ilike(pattern),
                Product.colors.ilike(pattern),
            )
        )

    category_id = request.args.get("category_id", type=int)
    if category_id:
        query = query.filter(Product.category_id == category_id)

    occasion = (request.args.get("occasion") or "").strip()
    if occasion:
        query = query.filter(Product.occasion.ilike(f"%{occasion}%"))

    color = (request.args.get("color") or "").strip()
    if color:
        query = query.filter(Product.colors.ilike(f"%{color}%"))

    min_price = request.args.get("min_price", type=float)
    if min_price is not None:
        query = query.filter(Product.price >= min_price)

    max_price = request.args.get("max_price", type=float)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    sort = request.args.get("sort", "newest")
    if sort == "price_asc":
        query = query.order_by(Product.price.asc())
    elif sort == "price_desc":
        query = query.order_by(Product.price.desc())
    else:
        query = query.order_by(Product.created_at.desc())

    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(50, max(1, request.args.get("per_page", 20, type=int)))
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    # Also return distinct filter metadata derived from real active products
    all_active = Product.query.filter(Product.is_active.is_(True)).all()
    occasions = sorted({p.occasion for p in all_active if p.occasion})
    colors = sorted({c for p in all_active for c in p.color_list})

    return (
        jsonify(
            {
                "products": [p.to_dict() for p in pagination.items],
                "total": pagination.total,
                "page": pagination.page,
                "pages": pagination.pages,
                "filters": {
                    "occasions": occasions,
                    "colors": colors,
                },
            }
        ),
        200,
    )


@catalog_bp.get("/products/<int:product_id>")
def get_product(product_id: int):
    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()
    return jsonify({"product": product.to_dict()}), 200


@catalog_bp.post("/products")
@admin_required
def create_product():
    data = request.form if request.form else (request.get_json(silent=True) or {})
    name = (data.get("name") or "").strip()
    category_id = data.get("category_id")
    price = data.get("price")
    stock = data.get("stock", 0)

    if not name or not category_id or price is None:
        return jsonify({"error": "Name, category_id, and price are required."}), 400

    category = Category.query.get(int(category_id))
    if not category:
        return jsonify({"error": "Selected category does not exist."}), 404

    image_url = (data.get("image_url") or "").strip()
    thumbnail_url = image_url
    if "image" in request.files and request.files["image"].filename:
        try:
            saved_img, saved_thumb = save_uploaded_image(request.files["image"])
            if saved_img:
                image_url = saved_img
                thumbnail_url = saved_thumb or saved_img
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    product = Product(
        category_id=category.id,
        name=name,
        description=(data.get("description") or "").strip(),
        price=float(price),
        stock=max(0, int(stock)),
        sizes=(data.get("sizes") or "S,M,L,XL").strip(),
        colors=(data.get("colors") or "Black").strip(),
        occasion=(data.get("occasion") or "Casual").strip(),
        style=(data.get("style") or "Regular").strip(),
        image_url=image_url,
        thumbnail_url=thumbnail_url,
    )
    db.session.add(product)
    db.session.commit()
    return jsonify({"product": product.to_dict()}), 201


@catalog_bp.put("/products/<int:product_id>")
@admin_required
def update_product(product_id: int):
    product = Product.query.get_or_404(product_id)
    data = request.form if request.form else (request.get_json(silent=True) or {})

    if "name" in data and (data["name"] or "").strip():
        product.name = data["name"].strip()
    if "category_id" in data and data["category_id"]:
        cat = Category.query.get(int(data["category_id"]))
        if not cat:
            return jsonify({"error": "Category not found."}), 404
        product.category_id = cat.id
    if "description" in data:
        product.description = (data["description"] or "").strip()
    if "price" in data and data["price"] is not None:
        product.price = float(data["price"])
    if "stock" in data and data["stock"] is not None:
        product.stock = max(0, int(data["stock"]))
    if "sizes" in data and data["sizes"]:
        product.sizes = data["sizes"].strip()
    if "colors" in data and data["colors"]:
        product.colors = data["colors"].strip()
    if "occasion" in data and data["occasion"]:
        product.occasion = data["occasion"].strip()
    if "style" in data and data["style"]:
        product.style = data["style"].strip()
    if "image_url" in data:
        product.image_url = (data["image_url"] or "").strip()

    if "image" in request.files and request.files["image"].filename:
        try:
            saved_img, saved_thumb = save_uploaded_image(request.files["image"])
            if saved_img:
                product.image_url = saved_img
                product.thumbnail_url = saved_thumb or saved_img
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    db.session.commit()
    return jsonify({"product": product.to_dict()}), 200


@catalog_bp.delete("/products/<int:product_id>")
@admin_required
def delete_product(product_id: int):
    product = Product.query.get_or_404(product_id)
    product.is_active = False
    db.session.commit()
    return jsonify({"message": "Product archived."}), 200


@catalog_bp.get("/sync/catalog")
def sync_catalog():
    """Incremental catalog sync endpoint for efficient mobile loading of 100+ products."""
    since_raw = (request.args.get("since") or "").strip()
    limit = min(100, max(1, request.args.get("limit", 100, type=int)))
    offset = max(0, request.args.get("offset", 0, type=int))

    query = Product.query
    if since_raw:
        try:
            since_dt = datetime.fromisoformat(since_raw.replace("Z", "+00:00"))
            query = query.filter(Product.updated_at >= since_dt)
        except ValueError:
            return jsonify({"error": "Invalid 'since' ISO8601 timestamp."}), 400
    else:
        query = query.filter(Product.is_active.is_(True))

    total = query.count()
    items = (
        query.order_by(Product.updated_at.asc(), Product.id.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    categories = Category.query.order_by(Category.name.asc()).all()

    return (
        jsonify(
            {
                "server_time": datetime.now(timezone.utc).isoformat(),
                "total": total,
                "has_more": (offset + len(items)) < total,
                "categories": [c.to_dict() for c in categories],
                "products": [p.to_dict() for p in items],
            }
        ),
        200,
    )


@catalog_bp.post("/media/batch-upload")
@admin_required
def batch_upload_images():
    """Upload up to 100 product images in one request with automatic thumbnail compression."""
    files = request.files.getlist("images")
    if not files:
        return jsonify({"error": "No image files provided under 'images' field."}), 400
    if len(files) > 100:
        return jsonify({"error": "Maximum 100 images per batch upload."}), 400

    uploaded = []
    errors = []
    for f in files:
        if not f or not f.filename:
            continue
        try:
            img_url, thumb_url = save_uploaded_image(f)
            uploaded.append(
                {
                    "filename": f.filename,
                    "image_url": img_url,
                    "thumbnail_url": thumb_url,
                }
            )
        except ValueError as exc:
            errors.append({"filename": f.filename, "error": str(exc)})

    return jsonify({"uploaded": uploaded, "errors": errors}), 200
