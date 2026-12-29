import pytest
from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import User


@pytest.fixture()
def client():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        admin = User(name="Admin", email="admin@test.com", role="admin")
        admin.set_password("adminpass")
        db.session.add(admin)
        db.session.commit()
    with app.test_client() as test_client:
        yield test_client


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_full_real_world_ecommerce_and_ai_flow(client):
    # 1. Health check
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"

    # 2. Admin login & create category + products (real DB writes, no pre-seeded dummy data)
    res = client.post("/api/auth/login", json={"email": "admin@test.com", "password": "adminpass"})
    assert res.status_code == 200
    admin_token = res.get_json()["token"]

    res = client.post(
        "/api/categories",
        headers=_auth_header(admin_token),
        json={"name": "Men's Clothing", "description": "Shirts, trousers, and jackets"},
    )
    assert res.status_code == 201
    cat_id = res.get_json()["category"]["id"]

    res = client.post(
        "/api/products",
        headers=_auth_header(admin_token),
        json={
            "category_id": cat_id,
            "name": "Black Slim Fit Casual Shirt",
            "description": "Breathable cotton casual shirt for daily wear",
            "price": 3500,
            "stock": 5,
            "sizes": "M,L,XL",
            "colors": "Black,Navy",
            "occasion": "Casual",
            "style": "Slim Fit",
        },
    )
    assert res.status_code == 201
    shirt_id = res.get_json()["product"]["id"]

    res = client.post(
        "/api/products",
        headers=_auth_header(admin_token),
        json={
            "category_id": cat_id,
            "name": "Charcoal Formal Blazer",
            "description": "Tailored formal blazer for office and events",
            "price": 9500,
            "stock": 3,
            "sizes": "M,L",
            "colors": "Charcoal",
            "occasion": "Formal",
            "style": "Classic",
        },
    )
    assert res.status_code == 201

    # 3. Customer registration & login
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Ali Khan",
            "email": "ali@example.com",
            "password": "password123",
            "phone": "03001234567",
            "address": "House 12, Gulberg, Lahore",
        },
    )
    assert res.status_code == 201
    cust_token = res.get_json()["token"]

    # 4. Product browsing & filtering
    res = client.get("/api/products?occasion=Casual&max_price=4000")
    assert res.status_code == 200
    products = res.get_json()["products"]
    assert len(products) == 1
    assert products[0]["id"] == shirt_id

    # 5. AI Recommendation by preferences
    res = client.post(
        "/api/recommendations",
        json={
            "category": "Men's Clothing",
            "occasion": "Casual",
            "color": "Black",
            "min_budget": 3000,
            "max_budget": 5000,
        },
    )
    assert res.status_code == 200
    recs = res.get_json()["recommendations"]
    assert recs[0]["id"] == shirt_id
    assert recs[0]["match_score"] > 50

    # 6. AI Similar Products & Fashion Assistant
    res = client.get(f"/api/recommendations/similar/{shirt_id}")
    assert res.status_code == 200
    assert len(res.get_json()["similar_products"]) == 1

    res = client.post("/api/assistant/chat", json={"message": "I want a black casual shirt under 4000"})
    assert res.status_code == 200
    assert res.get_json()["recommendations"][0]["id"] == shirt_id

    # 7. Cart & Order placement with real stock deduction
    res = client.post(
        "/api/cart",
        headers=_auth_header(cust_token),
        json={"product_id": shirt_id, "size": "M", "color": "Black", "quantity": 2},
    )
    assert res.status_code == 200
    assert res.get_json()["total"] == 7000.0

    res = client.post(
        "/api/orders",
        headers=_auth_header(cust_token),
        json={"payment_method": "Cash on Delivery"},
    )
    assert res.status_code == 201
    order = res.get_json()["order"]
    assert order["total_amount"] == 7000.0
    assert order["status"] == "Pending"

    # Verify stock was decremented from 5 to 3
    res = client.get(f"/api/products/{shirt_id}")
    assert res.get_json()["product"]["stock"] == 3

    # 8. Admin updates order status
    res = client.patch(
        f"/api/orders/{order['id']}/status",
        headers=_auth_header(admin_token),
        json={"status": "Shipped"},
    )
    assert res.status_code == 200
    assert res.get_json()["order"]["status"] == "Shipped"


def test_admin_panel_and_order_cancel_restores_stock(client):
    # Admin web login
    res = client.post(
        "/admin/login",
        data={"email": "admin@test.com", "password": "adminpass"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Store Overview" in res.data

    # Create category & product via Admin web panel
    res = client.post(
        "/admin/categories",
        data={"action": "create", "name": "Women's Clothing", "description": "Kurtis and dresses"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Women&#39;s Clothing" in res.data or b"Women's Clothing" in res.data

    res = client.post(
        "/admin/products",
        data={
            "action": "create",
            "name": "Embroidered Lawn Kurti",
            "category_id": 1,
            "price": 4200,
            "stock": 4,
            "occasion": "Party",
            "style": "Traditional",
            "sizes": "S,M,L",
            "colors": "Emerald,White",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Embroidered Lawn Kurti" in res.data

    # Customer places order then cancels while Pending -> stock must restore from 3 back to 4
    reg = client.post(
        "/api/auth/register",
        json={"name": "Sara", "email": "sara@example.com", "password": "password123", "phone": "03001112233", "address": "Islamabad"},
    )
    token = reg.get_json()["token"]
    client.post("/api/cart", headers=_auth_header(token), json={"product_id": 1, "size": "M", "color": "Emerald", "quantity": 1})
    order_res = client.post("/api/orders", headers=_auth_header(token), json={})
    assert order_res.status_code == 201
    order_id = order_res.get_json()["order"]["id"]

    assert client.get("/api/products/1").get_json()["product"]["stock"] == 3

    cancel_res = client.post(f"/api/orders/{order_id}/cancel", headers=_auth_header(token))
    assert cancel_res.status_code == 200
    assert cancel_res.get_json()["order"]["status"] == "Cancelled"
    assert client.get("/api/products/1").get_json()["product"]["stock"] == 4


def test_oauth_providers_and_admin_login_ui(client):
    # OAuth providers endpoint reports configuration state honestly
    res = client.get("/api/auth/oauth/providers")
    assert res.status_code == 200
    data = res.get_json()
    assert "google" in data and "microsoft" in data
    from flask import current_app
    assert data["google"]["enabled"] is bool(
        current_app.config["GOOGLE_CLIENT_ID"] and current_app.config["GOOGLE_CLIENT_SECRET"]
    )
    assert data["microsoft"]["enabled"] is bool(
        current_app.config["MICROSOFT_CLIENT_ID"] and current_app.config["MICROSOFT_CLIENT_SECRET"]
    )

    # Missing token validation on mobile OAuth endpoints
    assert client.post("/api/auth/oauth/google", json={}).status_code == 400
    assert client.post("/api/auth/oauth/microsoft", json={}).status_code == 400

    # Admin login page renders Continue with Google & Continue with Microsoft
    login_page = client.get("/admin/login")
    assert login_page.status_code == 200
    assert b"Continue with Google" in login_page.data
    assert b"Continue with Microsoft" in login_page.data


def test_incremental_catalog_sync_endpoint(client):
    res = client.post("/api/auth/login", json={"email": "admin@test.com", "password": "adminpass"})
    admin_token = res.get_json()["token"]
    cat_res = client.post("/api/categories", headers=_auth_header(admin_token), json={"name": "Outerwear"})
    cat_id = cat_res.get_json()["category"]["id"]

    client.post(
        "/api/products",
        headers=_auth_header(admin_token),
        json={"category_id": cat_id, "name": "Denim Jacket", "price": 6500, "stock": 10},
    )

    sync_res = client.get("/api/sync/catalog?limit=100")
    assert sync_res.status_code == 200
    payload = sync_res.get_json()
    assert payload["total"] == 1
    assert payload["has_more"] is False
    assert payload["products"][0]["name"] == "Denim Jacket"
    assert "server_time" in payload


def test_oauth_web_and_mobile_callbacks(monkeypatch):
    from datetime import datetime, timedelta, timezone
    import urllib.parse
    from app import create_app
    from app.config import TestConfig
    from app.extensions import db
    from app.models import OAuthLoginCode

    class OAuthTestConfig(TestConfig):
        GOOGLE_CLIENT_ID = "test-google-client-id"
        GOOGLE_CLIENT_SECRET = "test-google-secret"
        FRONTEND_WEB_CALLBACK_URL = "http://localhost:7357/auth/callback"
        MOBILE_OAUTH_DEEP_LINK_URL = "smartgarments://auth"

    app = create_app(OAuthTestConfig)
    with app.app_context():
        db.create_all()

    monkeypatch.setattr(
        "app.routes.auth.exchange_code_for_profile",
        lambda provider, code, redirect_uri: {
            "provider_user_id": "google-uid-123",
            "email": "webcustomer@example.com",
            "name": "Web Customer",
            "avatar_url": "",
        },
    )

    with app.test_client() as client:
        # 1. Flutter Web OAuth login -> callback redirects with ?code=&state= (no JWT in URL)
        login_res = client.get("/api/auth/oauth/google/login?next=web&web_origin=http://localhost:7357")
        assert login_res.status_code == 302
        auth_url = urllib.parse.urlparse(login_res.headers["Location"])
        state = urllib.parse.parse_qs(auth_url.query)["state"][0]

        cb_res = client.get(f"/api/auth/oauth/google/callback?state={state}&code=mock-code")
        assert cb_res.status_code == 302
        cb_loc = urllib.parse.urlparse(cb_res.headers["Location"])
        assert f"{cb_loc.scheme}://{cb_loc.netloc}{cb_loc.path}" == "http://localhost:7357/auth/callback"
        cb_params = urllib.parse.parse_qs(cb_loc.query)
        assert "token" not in cb_params
        one_time_code = cb_params["code"][0]
        returned_state = cb_params["state"][0]

        # 2. Exchange single-use code for JWT
        ex_res = client.post("/api/auth/oauth/exchange", json={"code": one_time_code, "state": returned_state})
        assert ex_res.status_code == 200
        jwt_token = ex_res.get_json()["token"]
        assert ex_res.get_json()["user"]["email"] == "webcustomer@example.com"

        me_res = client.get("/api/auth/me", headers=_auth_header(jwt_token))
        assert me_res.status_code == 200
        assert me_res.get_json()["user"]["email"] == "webcustomer@example.com"

        # 3. Reused code must fail
        reuse_res = client.post("/api/auth/oauth/exchange", json={"code": one_time_code, "state": returned_state})
        assert reuse_res.status_code == 401

        # 4. Invalid code must fail
        bad_res = client.post("/api/auth/oauth/exchange", json={"code": "nonexistent-code", "state": returned_state})
        assert bad_res.status_code == 401

        # 5. Expired code must fail
        cb_res2 = client.get(f"/api/auth/oauth/google/callback?state={state}&code=mock-code")
        cb_params2 = urllib.parse.parse_qs(urllib.parse.urlparse(cb_res2.headers["Location"]).query)
        exp_code = cb_params2["code"][0]
        with app.app_context():
            rec = OAuthLoginCode.query.order_by(OAuthLoginCode.id.desc()).first()
            rec.expires_at = datetime.now(timezone.utc) - timedelta(seconds=10)
            db.session.commit()
        exp_res = client.post("/api/auth/oauth/exchange", json={"code": exp_code, "state": cb_params2["state"][0]})
        assert exp_res.status_code == 401

        # 6. Flutter Web OAuth error -> redirects to callback with ?error=...
        err_cb = client.get(f"/api/auth/oauth/google/callback?state={state}&error=access_denied")
        assert err_cb.status_code == 302
        err_loc = urllib.parse.urlparse(err_cb.headers["Location"])
        assert err_loc.path == "/auth/callback"
        assert "error" in urllib.parse.parse_qs(err_loc.query)

        # 7. Native Mobile OAuth login -> preserves smartgarments://auth?token=...
        mob_login = client.get("/api/auth/oauth/google/login?next=mobile")
        assert mob_login.status_code == 302
        mob_state = urllib.parse.parse_qs(urllib.parse.urlparse(mob_login.headers["Location"]).query)["state"][0]

        mob_cb = client.get(f"/api/auth/oauth/google/callback?state={mob_state}&code=mock-code")
        assert mob_cb.status_code == 302
        assert mob_cb.headers["Location"].startswith("smartgarments://auth?token=")

