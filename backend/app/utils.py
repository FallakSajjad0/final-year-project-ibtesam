import mimetypes
import os
import urllib.request
import uuid
from functools import wraps
from pathlib import Path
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


def _upload_to_supabase_storage(filename: str, data: bytes, mime: str) -> str | None:
    """Upload to the free Supabase Storage bucket so images survive cloud restarts."""
    base = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_ANON_KEY") or os.environ.get("SUPABASE_PUBLISHABLE_KEY", "")
    bucket = os.environ.get("SUPABASE_STORAGE_BUCKET", "product-images")
    if not (base and key and bucket):
        return None
    try:
        req = urllib.request.Request(
            f"{base}/storage/v1/object/{bucket}/{filename}",
            data=data,
            headers={
                "apikey": key,
                "Authorization": f"Bearer {key}",
                "Content-Type": mime,
                "x-upsert": "true",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status in (200, 201):
                return f"{base}/storage/v1/object/public/{bucket}/{filename}"
    except Exception as exc:
        current_app.logger.warning("Supabase Storage upload failed: %s", exc)
    return None


def save_uploaded_image(file_storage) -> tuple[str, str] | tuple[None, None]:
    """Save an uploaded image (and optional thumbnail), returning (image_url, thumbnail_url).

    When Supabase credentials are configured, images are stored in Supabase Storage so
    they persist across ephemeral cloud deployments; local disk is used as fallback.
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

    mime = mimetypes.guess_type(dest_name)[0] or "application/octet-stream"
    remote_image = _upload_to_supabase_storage(dest_name, Path(dest_path).read_bytes(), mime)
    image_url = remote_image or f"/static/uploads/{dest_name}"
    thumb_url = image_url

    if _HAS_PIL:
        try:
            with Image.open(dest_path) as img:
                img = img.convert("RGB")
                # Compress full image if oversized (>1400px)
                if max(img.size) > 1400:
                    img.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
                    img.save(dest_path, optimize=True, quality=85)
                    if remote_image:
                        remote_image = _upload_to_supabase_storage(
                            dest_name, Path(dest_path).read_bytes(), mime
                        )
                        image_url = remote_image or image_url
                        thumb_url = image_url

                # Generate lightweight 420px WebP thumbnail for fast catalog loading
                thumb = img.copy()
                thumb.thumbnail((420, 420), Image.Resampling.LANCZOS)
                thumb_name = f"thumb_{stem}.webp"
                thumb_path = os.path.join(current_app.config["UPLOAD_FOLDER"], thumb_name)
                thumb.save(thumb_path, format="WEBP", quality=78, method=4)
                if remote_image:
                    thumb_url = _upload_to_supabase_storage(
                        thumb_name, Path(thumb_path).read_bytes(), "image/webp"
                    ) or remote_image
                else:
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
