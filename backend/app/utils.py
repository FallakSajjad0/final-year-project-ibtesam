import os
import uuid
from functools import wraps
from flask import current_app, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from werkzeug.utils import secure_filename
from .models import User

try:
    from PIL import Image

    _HAS_PIL = True
except ImportError:
    _HAS_PIL = False


def allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_uploaded_image(file_storage) -> tuple[str, str] | tuple[None, None]:
    """Save an uploaded image and generate an optimized thumbnail for fast catalog sync.

    Returns (image_url, thumbnail_url).
    """
    if not file_storage or not file_storage.filename:
        return None, None
    if not allowed_file(file_storage.filename):
        raise ValueError("Unsupported image format. Allowed: png, jpg, jpeg, webp.")

    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
    safe_name = secure_filename(file_storage.filename)
    stem = uuid.uuid4().hex
    dest_name = f"{stem}_{safe_name}"
    dest_path = os.path.join(current_app.config["UPLOAD_FOLDER"], dest_name)
    file_storage.save(dest_path)

    image_url = f"/static/uploads/{dest_name}"
    thumb_url = image_url

    if _HAS_PIL:
        try:
            with Image.open(dest_path) as img:
                img = img.convert("RGB")
                # Compress full image if oversized (>1400px)
                if max(img.size) > 1400:
                    img.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
                    img.save(dest_path, optimize=True, quality=85)

                # Generate lightweight 420px WebP thumbnail for 100-item grid sync
                thumb = img.copy()
                thumb.thumbnail((420, 420), Image.Resampling.LANCZOS)
                thumb_name = f"thumb_{stem}.webp"
                thumb_path = os.path.join(current_app.config["UPLOAD_FOLDER"], thumb_name)
                thumb.save(thumb_path, format="WEBP", quality=78, method=4)
                thumb_url = f"/static/uploads/{thumb_name}"
        except Exception:
            thumb_url = image_url

    return image_url, thumb_url


def get_current_user() -> User | None:
    identity = get_jwt_identity()
    if identity is None:
        return None
    return User.query.get(int(identity))


def admin_required(fn):
    """Decorator enforcing JWT authentication and admin role."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user = get_current_user()
        if not user or user.role != "admin":
            return jsonify({"error": "Administrator access required."}), 403
        return fn(*args, **kwargs)

    return wrapper
