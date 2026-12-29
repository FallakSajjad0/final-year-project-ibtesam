import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any
from flask import current_app


def _http_json(url: str, data: dict | None = None, headers: dict | None = None) -> dict[str, Any]:
    req_headers = {"Accept": "application/json", **(headers or {})}
    encoded_data = None
    if data is not None:
        encoded_data = urllib.parse.urlencode(data).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")

    req = urllib.request.Request(url, data=encoded_data, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise ValueError(f"OAuth provider error ({exc.code}): {body or exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise ValueError(f"Unable to reach OAuth provider: {exc.reason}") from exc


def is_provider_configured(provider: str) -> bool:
    if provider == "google":
        return bool(current_app.config.get("GOOGLE_CLIENT_ID") and current_app.config.get("GOOGLE_CLIENT_SECRET"))
    if provider == "microsoft":
        return bool(current_app.config.get("MICROSOFT_CLIENT_ID") and current_app.config.get("MICROSOFT_CLIENT_SECRET"))
    return False


def build_authorization_url(provider: str, state: str, redirect_uri: str) -> str:
    if provider == "google":
        params = {
            "client_id": current_app.config["GOOGLE_CLIENT_ID"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "select_account",
        }
        return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)

    if provider == "microsoft":
        tenant = current_app.config.get("MICROSOFT_TENANT_ID", "common")
        params = {
            "client_id": current_app.config["MICROSOFT_CLIENT_ID"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile User.Read",
            "state": state,
            "prompt": "select_account",
        }
        return f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize?" + urllib.parse.urlencode(params)

    raise ValueError("Unsupported OAuth provider.")


def exchange_code_for_profile(provider: str, code: str, redirect_uri: str) -> dict[str, str]:
    if provider == "google":
        token_resp = _http_json(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": current_app.config["GOOGLE_CLIENT_ID"],
                "client_secret": current_app.config["GOOGLE_CLIENT_SECRET"],
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        access_token = token_resp.get("access_token")
        if not access_token:
            raise ValueError("Google did not return an access token.")
        profile = _http_json(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        email = (profile.get("email") or "").strip().lower()
        if not email or not profile.get("email_verified", True):
            raise ValueError("Verified Google email is required.")
        return {
            "provider_user_id": str(profile.get("sub", "")),
            "email": email,
            "name": (profile.get("name") or email.split("@")[0]).strip(),
            "avatar_url": profile.get("picture") or "",
        }

    if provider == "microsoft":
        tenant = current_app.config.get("MICROSOFT_TENANT_ID", "common")
        token_resp = _http_json(
            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            data={
                "code": code,
                "client_id": current_app.config["MICROSOFT_CLIENT_ID"],
                "client_secret": current_app.config["MICROSOFT_CLIENT_SECRET"],
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
                "scope": "openid email profile User.Read",
            },
        )
        access_token = token_resp.get("access_token")
        if not access_token:
            raise ValueError("Microsoft did not return an access token.")
        return verify_microsoft_access_token(access_token)

    raise ValueError("Unsupported OAuth provider.")


def verify_google_id_token(id_token: str) -> dict[str, str]:
    info = _http_json(
        "https://oauth2.googleapis.com/tokeninfo?" + urllib.parse.urlencode({"id_token": id_token})
    )
    expected_cid = current_app.config.get("GOOGLE_CLIENT_ID", "")
    if expected_cid and info.get("aud") != expected_cid:
        raise ValueError("Google token audience mismatch.")
    email = (info.get("email") or "").strip().lower()
    if not email:
        raise ValueError("Google token did not contain an email.")
    return {
        "provider_user_id": str(info.get("sub", "")),
        "email": email,
        "name": (info.get("name") or email.split("@")[0]).strip(),
        "avatar_url": info.get("picture") or "",
    }


def verify_microsoft_access_token(access_token: str) -> dict[str, str]:
    profile = _http_json(
        "https://graph.microsoft.com/v1.0/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    email = (profile.get("mail") or profile.get("userPrincipalName") or "").strip().lower()
    if not email or "@" not in email:
        raise ValueError("Microsoft account did not return a valid email.")
    return {
        "provider_user_id": str(profile.get("id", "")),
        "email": email,
        "name": (profile.get("displayName") or email.split("@")[0]).strip(),
        "avatar_url": "",
    }
