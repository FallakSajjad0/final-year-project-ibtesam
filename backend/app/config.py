import os
import socket
import time
from datetime import timedelta
from urllib.parse import urlparse

from dotenv import load_dotenv

# Load backend/.env before reading any environment variables into Config.
load_dotenv(os.path.join(os.path.abspath(os.path.dirname(__file__)), "..", ".env"))


def _warm_dns(raw_url: str) -> None:
    """Retry DNS resolution once for PostgreSQL hosts to survive transient Windows DNS errors."""
    if not raw_url.startswith(("postgres://", "postgresql://")):
        return
    parsed = urlparse(raw_url)
    if not parsed.hostname:
        return
    port = parsed.port or 5432
    for attempt in range(3):
        try:
            socket.getaddrinfo(parsed.hostname, port)
            return
        except socket.gaierror:
            if attempt == 2:
                raise
            time.sleep(0.5)


def _normalize_db_url(raw_url: str) -> str:
    """Normalize Supabase/PostgreSQL URLs for SQLAlchemy + psycopg2."""
    _warm_dns(raw_url)
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg2://", 1)
    if raw_url.startswith("postgresql://") and "+psycopg2" not in raw_url:
        return raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return raw_url


class Config:
    """Base configuration loaded from environment variables."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=7)

    SQLALCHEMY_DATABASE_URI = _normalize_db_url(
        os.environ.get(
            "DATABASE_URL",
            f"sqlite:///{os.path.join(os.path.abspath(os.path.dirname(__file__)), '..', 'smart_garments.db')}",
        )
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TEMPLATES_AUTO_RELOAD = True
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 240,
    }
    if SQLALCHEMY_DATABASE_URI.startswith(("postgresql://", "postgres://")):
        SQLALCHEMY_ENGINE_OPTIONS["connect_args"] = {"connect_timeout": 10}

    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
    UPLOAD_FOLDER = os.environ.get(
        "UPLOAD_FOLDER",
        os.path.join(os.path.abspath(os.path.dirname(__file__)), "static", "uploads"),
    )
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024))
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # OAuth2 Providers (Google & Microsoft)
    OAUTH_REDIRECT_BASE_URL = os.environ.get("OAUTH_REDIRECT_BASE_URL", "http://127.0.0.1:5000").rstrip("/")
    FRONTEND_WEB_CALLBACK_URL = os.environ.get(
        "FRONTEND_WEB_CALLBACK_URL", "http://localhost:7357/auth/callback"
    ).strip()
    ALLOWED_WEB_CALLBACK_ORIGINS = [
        o.strip().rstrip("/")
        for o in os.environ.get("ALLOWED_WEB_CALLBACK_ORIGINS", "").split(",")
        if o.strip()
    ]
    MOBILE_OAUTH_DEEP_LINK_URL = os.environ.get(
        "MOBILE_OAUTH_DEEP_LINK_URL", "smartgarments://auth"
    ).strip()
    GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
    MICROSOFT_CLIENT_ID = os.environ.get("MICROSOFT_CLIENT_ID", "").strip()
    MICROSOFT_CLIENT_SECRET = os.environ.get("MICROSOFT_CLIENT_SECRET", "").strip()
    MICROSOFT_TENANT_ID = os.environ.get("MICROSOFT_TENANT_ID", "common").strip()


class TestConfig(Config):
    """Configuration for automated pytest runs."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "test-secret-key"
    JWT_SECRET_KEY = "test-jwt-secret-key"
    WTF_CSRF_ENABLED = False
