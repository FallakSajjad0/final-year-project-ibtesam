import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import secrets
import time
import urllib.parse
from flask import Blueprint, current_app, flash, jsonify, redirect, request, session, url_for
from flask_jwt_extended import create_access_token, jwt_required
from ..extensions import db
from ..models import OAuthLoginCode, User, UserPreference
from ..services.oauth_service import (
    build_authorization_url,
    exchange_code_for_profile,
    is_provider_configured,
    verify_google_id_token,
    verify_microsoft_access_token,
)
from ..utils import get_current_user

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _admin_oauth_emails() -> set[str]:
    emails = [os.environ.get("ADMIN_EMAIL", ""), os.environ.get("ADMIN_OAUTH_EMAIL", "")]
    return {e.strip().lower() for e in emails if e and e.strip()}


def _upsert_oauth_user(provider: str, profile: dict[str, str]) -> User:
    email = profile["email"]
    is_admin_email = email.strip().lower() in _admin_oauth_emails()
    user = User.query.filter_by(email=email).first()
    if user:
        if user.auth_provider == "local" and not user.provider_user_id:
            user.provider_user_id = profile.get("provider_user_id")
        if profile.get("avatar_url") and not user.avatar_url:
            user.avatar_url = profile["avatar_url"]
        if is_admin_email and user.role != "admin":
            user.role = "admin"
        db.session.commit()
        return user

    user = User(
        name=profile["name"],
        email=email,
        auth_provider=provider,
        provider_user_id=profile.get("provider_user_id"),
        avatar_url=profile.get("avatar_url", ""),
        role="admin" if is_admin_email else "customer",
    )
    db.session.add(user)
    db.session.commit()
    return user


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    phone = (data.get("phone") or "").strip()
    address = (data.get("address") or "").strip()

    if not name or not email or not password:
        return jsonify({"error": "Name, email, and password are required."}), 400
    if "@" not in email or "." not in email:
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    user = User(name=name, email=email, phone=phone, address=address, role="customer", auth_provider="local")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    return jsonify({"token": token, "user": user.to_dict()}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "Invalid email or password."}), 401
    if not user.password_hash:
        return jsonify({"error": f"This account uses {user.auth_provider.title()} sign-in. Please continue with {user.auth_provider.title()}."}), 400
    if not user.check_password(password):
        return jsonify({"error": "Invalid email or password."}), 401

    token = create_access_token(identity=str(user.id))
    return jsonify({"token": token, "user": user.to_dict()}), 200


@auth_bp.get("/oauth/providers")
def oauth_providers():
    return (
        jsonify(
            {
                "google": {
                    "enabled": is_provider_configured("google"),
                    "client_id": current_app.config.get("GOOGLE_CLIENT_ID", ""),
                },
                "microsoft": {
                    "enabled": is_provider_configured("microsoft"),
                    "client_id": current_app.config.get("MICROSOFT_CLIENT_ID", ""),
                    "tenant_id": current_app.config.get("MICROSOFT_TENANT_ID", "common"),
                },
            }
        ),
        200,
    )


def _sign_oauth_state(payload: str) -> str:
    key = str(current_app.config["SECRET_KEY"]).encode("utf-8")
    return hmac.new(key, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def _make_oauth_state(next_target: str, web_origin: str = "") -> str:
    """Self-contained signed state so redirects work even if session cookies are dropped."""
    encoded_origin = base64.urlsafe_b64encode(web_origin.encode("utf-8")).decode("ascii") if web_origin else ""
    payload = f"{next_target}|{encoded_origin}|{int(time.time())}|{secrets.token_urlsafe(16)}"
    return f"{payload}|{_sign_oauth_state(payload)}"


def _read_oauth_state(state: str | None) -> tuple[str, str] | None:
    if not state:
        return None
    parts = state.split("|")
    if len(parts) != 5:
        return None
    payload = "|".join(parts[:4])
    if not hmac.compare_digest(parts[4], _sign_oauth_state(payload)):
        return None
    try:
        issued_at = int(parts[2])
    except ValueError:
        return None
    if time.time() - issued_at > 900 or issued_at - time.time() > 60:
        return None
    web_origin = ""
    if parts[1]:
        try:
            web_origin = base64.urlsafe_b64decode(parts[1].encode("ascii")).decode("utf-8")
        except Exception:
            web_origin = ""
    return parts[0], web_origin


def _resolve_web_callback_url(web_origin: str) -> str:
    """Return validated Flutter Web callback URL from env config or allowed origin."""
    configured = current_app.config.get("FRONTEND_WEB_CALLBACK_URL", "http://localhost:7357/auth/callback")
    if not web_origin:
        return configured

    parsed = urllib.parse.urlparse(web_origin)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return configured

    allowed_origins = current_app.config.get("ALLOWED_WEB_CALLBACK_ORIGINS") or []
    is_local_dev = parsed.hostname in ("localhost", "127.0.0.1")
    if "*" in allowed_origins or web_origin in allowed_origins or is_local_dev:
        configured_path = urllib.parse.urlparse(configured).path or "/auth/callback"
        return f"{parsed.scheme}://{parsed.netloc}{configured_path}"
    return configured


@auth_bp.get("/oauth/<provider>/login")
def oauth_login(provider: str):
    if provider not in ("google", "microsoft"):
        return jsonify({"error": "Unsupported OAuth provider."}), 404

    next_target = request.args.get("next", "").strip().lower()
    web_origin = (request.args.get("web_origin") or "").strip().rstrip("/")
    if not next_target:
        referer = (request.headers.get("Referer") or "").strip()
        if web_origin:
            next_target = "web"
        elif referer.startswith(("http://localhost:", "http://127.0.0.1:", "https://")) and "/admin" not in referer:
            parsed_ref = urllib.parse.urlparse(referer)
            web_origin = f"{parsed_ref.scheme}://{parsed_ref.netloc}"
            next_target = "web"
        else:
            next_target = "mobile"

    if not is_provider_configured(provider):
        msg = f"{provider.title()} OAuth is not configured yet. Set {provider.upper()}_CLIENT_ID and {provider.upper()}_CLIENT_SECRET in backend .env."
        if next_target == "admin":
            flash(msg, "warning")
            return redirect(url_for("admin.login"))
        if next_target == "web":
            cb = _resolve_web_callback_url(web_origin)
            return redirect(f"{cb}?" + urllib.parse.urlencode({"error": msg}))
        return jsonify({"error": msg}), 503

    state = _make_oauth_state(next_target, web_origin)
    configured_base = current_app.config.get("OAUTH_REDIRECT_BASE_URL", "").rstrip("/")
    if not configured_base or "127.0.0.1" in configured_base or "localhost" in configured_base:
        configured_base = request.host_url.rstrip("/")
    redirect_uri = f"{configured_base}/api/auth/oauth/{provider}/callback"
    return redirect(build_authorization_url(provider, state, redirect_uri))


def _hash_value(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _create_one_time_code(user_id: int, provider: str, state: str, ttl_seconds: int = 120) -> str:
    raw_code = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    record = OAuthLoginCode(
        code_hash=_hash_value(raw_code),
        user_id=user_id,
        provider=provider,
        state_binding=_hash_value(state or ""),
        expires_at=now + timedelta(seconds=ttl_seconds),
    )
    db.session.add(record)
    db.session.commit()
    return raw_code


@auth_bp.get("/oauth/<provider>/callback")
def oauth_callback(provider: str):
    if provider not in ("google", "microsoft"):
        return jsonify({"error": "Unsupported OAuth provider."}), 404

    state = request.args.get("state")
    code = request.args.get("code")
    parsed_state = _read_oauth_state(state)
    next_target, web_origin = parsed_state if parsed_state else ("mobile", "")
    err = request.args.get("error_description") or request.args.get("error")

    def _error_response(message: str, status_code: int = 400):
        current_app.logger.warning("OAuth callback failed (provider=%s, flow=%s): %s", provider, next_target, message)
        if next_target == "admin":
            flash(message, "danger")
            return redirect(url_for("admin.login"))
        if next_target == "web":
            cb = _resolve_web_callback_url(web_origin)
            return redirect(f"{cb}?" + urllib.parse.urlencode({"error": message}))
        return jsonify({"error": message}), status_code

    if err:
        return _error_response(f"Sign-in cancelled or failed: {err}" if next_target == "admin" else err, 400)

    if not parsed_state or not code:
        return _error_response("Invalid OAuth state or authorization code.", 400)

    redirect_uri = f"{current_app.config['OAUTH_REDIRECT_BASE_URL']}/api/auth/oauth/{provider}/callback"
    try:
        profile = exchange_code_for_profile(provider, code, redirect_uri)
    except ValueError as exc:
        return _error_response(str(exc), 400)

    user = _upsert_oauth_user(provider, profile)
    if next_target == "admin":
        admin_oauth_email = os.environ.get("ADMIN_OAUTH_EMAIL", "").strip().lower()
        is_allowed_admin = user.role == "admin" or (admin_oauth_email and user.email == admin_oauth_email)
        if not is_allowed_admin:
            return _error_response("Your account does not have administrator privileges.", 403)
        if user.role != "admin":
            user.role = "admin"
            db.session.commit()
        session["admin_user_id"] = user.id
        session["admin_name"] = user.name
        current_app.logger.info("OAuth admin login succeeded (provider=%s, user_id=%s)", provider, user.id)
        return redirect(url_for("admin.dashboard"))

    if next_target == "web":
        one_time_code = _create_one_time_code(user.id, provider, state or "")
        cb = _resolve_web_callback_url(web_origin)
        current_app.logger.info("OAuth web login issued one-time code (provider=%s, user_id=%s)", provider, user.id)
        return redirect(f"{cb}?" + urllib.parse.urlencode({"code": one_time_code, "state": state or ""}))

    token = create_access_token(identity=str(user.id))
    current_app.logger.info("OAuth mobile login succeeded (provider=%s, user_id=%s)", provider, user.id)
    deep_link_base = current_app.config.get("MOBILE_OAUTH_DEEP_LINK_URL", "smartgarments://auth")
    separator = "&" if "?" in deep_link_base else "?"
    return redirect(f"{deep_link_base}{separator}" + urllib.parse.urlencode({"token": token}))


@auth_bp.post("/oauth/exchange")
def oauth_exchange_code():
    """Exchange a single-use, short-lived OAuth web authorization code for a JWT."""
    data = request.get_json(silent=True) or {}
    raw_code = (data.get("code") or "").strip()
    state = (data.get("state") or "").strip()

    if not raw_code:
        return jsonify({"error": "Authorization code is required."}), 400

    record = OAuthLoginCode.query.filter_by(code_hash=_hash_value(raw_code)).first()
    if not record:
        current_app.logger.warning("OAuth code exchange failed: unknown code")
        return jsonify({"error": "Invalid authorization code."}), 401

    if record.consumed_at is not None:
        current_app.logger.warning("OAuth code exchange rejected: code already consumed (user_id=%s)", record.user_id)
        return jsonify({"error": "Authorization code has already been used."}), 401

    now = datetime.now(timezone.utc)
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        current_app.logger.warning("OAuth code exchange rejected: code expired (user_id=%s)", record.user_id)
        return jsonify({"error": "Authorization code has expired."}), 401

    if not hmac.compare_digest(record.state_binding, _hash_value(state)):
        current_app.logger.warning("OAuth code exchange rejected: state mismatch (user_id=%s)", record.user_id)
        return jsonify({"error": "Invalid login transaction state."}), 401

    record.consumed_at = now
    db.session.commit()

    user = User.query.get(record.user_id)
    if not user:
        return jsonify({"error": "User account not found."}), 404

    token = create_access_token(identity=str(user.id))
    current_app.logger.info("OAuth code exchange succeeded (provider=%s, user_id=%s)", record.provider, user.id)
    return jsonify({"token": token, "user": user.to_dict()}), 200


@auth_bp.post("/oauth/google")
def oauth_google_token():
    data = request.get_json(silent=True) or {}
    id_token = (data.get("id_token") or "").strip()
    if not id_token:
        return jsonify({"error": "Google id_token is required."}), 400
    try:
        profile = verify_google_id_token(id_token)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 401

    user = _upsert_oauth_user("google", profile)
    token = create_access_token(identity=str(user.id))
    return jsonify({"token": token, "user": user.to_dict()}), 200


@auth_bp.post("/oauth/microsoft")
def oauth_microsoft_token():
    data = request.get_json(silent=True) or {}
    access_token = (data.get("access_token") or "").strip()
    if not access_token:
        return jsonify({"error": "Microsoft access_token is required."}), 400
    try:
        profile = verify_microsoft_access_token(access_token)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 401

    user = _upsert_oauth_user("microsoft", profile)
    token = create_access_token(identity=str(user.id))
    return jsonify({"token": token, "user": user.to_dict()}), 200


@auth_bp.get("/me")
@jwt_required()
def get_profile():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404
    pref = user.preference.to_dict() if user.preference else None
    return jsonify({"user": user.to_dict(), "preferences": pref}), 200


@auth_bp.put("/me")
@jwt_required()
def update_profile():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data and (data["name"] or "").strip():
        user.name = data["name"].strip()
    if "phone" in data:
        user.phone = (data["phone"] or "").strip()
    if "address" in data:
        user.address = (data["address"] or "").strip()

    db.session.commit()
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.route("/preferences", methods=["GET", "PUT"])
@jwt_required()
def handle_preferences():
    user = get_current_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    if request.method == "GET":
        pref = user.preference
        return jsonify({"preferences": pref.to_dict() if pref else None}), 200

    data = request.get_json(silent=True) or {}
    pref = user.preference
    if not pref:
        pref = UserPreference(user_id=user.id)
        db.session.add(pref)

    pref.preferred_category = (data.get("preferred_category") or "").strip()
    pref.preferred_occasion = (data.get("preferred_occasion") or "").strip()
    pref.preferred_color = (data.get("preferred_color") or "").strip()
    if data.get("min_budget") is not None:
        pref.min_budget = float(data["min_budget"])
    if data.get("max_budget") is not None:
        pref.max_budget = float(data["max_budget"])

    db.session.commit()
    return jsonify({"preferences": pref.to_dict()}), 200
