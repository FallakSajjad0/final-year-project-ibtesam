import os
import click
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, redirect, send_from_directory, url_for
from sqlalchemy import inspect, text
from .config import Config
from .extensions import cors, db, jwt
from .models import User
from .seed import seed_demo_data
from .routes.admin import admin_bp
from .routes.ai import ai_bp
from .routes.auth import auth_bp
from .routes.cart import cart_bp
from .routes.catalog import catalog_bp
from .routes.orders import orders_bp


def create_app(config_class=Config) -> Flask:
    load_dotenv()
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/*": {"origins": app.config["CORS_ORIGINS"]}})

    app.register_blueprint(auth_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(admin_bp)

    web_build_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "mobile_app", "build", "web")
    )
    web_index = os.path.join(web_build_dir, "index.html")

    @app.get("/")
    def root():
        if os.environ.get("ROOT_ADMIN", "").lower() == "true" or not os.path.isfile(web_index):
            return redirect(url_for("admin.dashboard"))
        return send_from_directory(web_build_dir, "index.html")

    @app.get("/<path:filename>")
    def web_static(filename: str):
        if os.path.isfile(os.path.join(web_build_dir, filename)):
            return send_from_directory(web_build_dir, filename)
        abort(404)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "smart-garments-api"}), 200

    @app.cli.command("init-admin")
    @click.option("--email", envvar="ADMIN_EMAIL", default="admin@smartgarments.com")
    @click.option("--password", envvar="ADMIN_PASSWORD", default="ChangeMe123!")
    @click.option("--name", envvar="ADMIN_NAME", default="Store Administrator")
    def init_admin(email: str, password: str, name: str):
        """Create or update the initial administrator account."""
        with app.app_context():
            db.create_all()
            existing = User.query.filter_by(email=email.strip().lower()).first()
            if existing:
                existing.role = "admin"
                existing.name = name
                existing.set_password(password)
                db.session.commit()
                click.echo(f"Updated administrator account: {existing.email}")
            else:
                admin = User(name=name, email=email.strip().lower(), role="admin")
                admin.set_password(password)
                db.session.add(admin)
                db.session.commit()
                click.echo(f"Created administrator account: {admin.email}")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Populate starter categories and sample products (idempotent)."""
        with app.app_context():
            result = seed_demo_data()
        click.echo(f"Demo catalog ready: {result['categories_created']} categories, {result['products_created']} products added.")

    @app.after_request
    def add_media_cache_headers(response):
        from flask import request as flask_request

        if flask_request.path.startswith("/static/uploads/") and response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response

    with app.app_context():
        db.create_all()
        _ensure_schema_columns()
        # Bootstrap admin from environment variables if no admin exists yet (skip in tests)
        if not app.config.get("TESTING") and not User.query.filter_by(role="admin").first():
            admin_email = os.environ.get("ADMIN_EMAIL", "admin@smartgarments.com").strip().lower()
            admin_password = os.environ.get("ADMIN_PASSWORD", "ChangeMe123!")
            admin_name = os.environ.get("ADMIN_NAME", "Store Administrator")
            admin = User(name=admin_name, email=admin_email, role="admin")
            admin.set_password(admin_password)
            db.session.add(admin)
            db.session.commit()

    return app


def _ensure_schema_columns() -> None:
    """Safely add new columns to existing tables when upgrading an existing database."""
    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())
    alter_statements = []

    if "users" in tables:
        existing_user_cols = {col["name"] for col in inspector.get_columns("users")}
        if "auth_provider" not in existing_user_cols:
            alter_statements.append("ALTER TABLE users ADD COLUMN auth_provider VARCHAR(30) NOT NULL DEFAULT 'local'")
        if "provider_user_id" not in existing_user_cols:
            alter_statements.append("ALTER TABLE users ADD COLUMN provider_user_id VARCHAR(255)")
        if "avatar_url" not in existing_user_cols:
            alter_statements.append("ALTER TABLE users ADD COLUMN avatar_url VARCHAR(500) DEFAULT ''")

    if "products" in tables:
        existing_prod_cols = {col["name"] for col in inspector.get_columns("products")}
        if "thumbnail_url" not in existing_prod_cols:
            alter_statements.append("ALTER TABLE products ADD COLUMN thumbnail_url VARCHAR(500) DEFAULT ''")
        if "updated_at" not in existing_prod_cols:
            alter_statements.append("ALTER TABLE products ADD COLUMN updated_at TIMESTAMP")

    if alter_statements:
        with db.engine.begin() as conn:
            for stmt in alter_statements:
                conn.execute(text(stmt))
