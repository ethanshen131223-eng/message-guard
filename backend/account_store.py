from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
ACCOUNTS_PATH = DATA_DIR / "accounts.json"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_accounts() -> dict[str, Any]:
    if not ACCOUNTS_PATH.exists():
        return {"accounts": []}

    try:
        return json.loads(ACCOUNTS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"accounts": []}


def _save_accounts(payload: dict[str, Any]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    ACCOUNTS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _hash_password(password: str, salt: str | None = None) -> dict[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return {"salt": salt, "hash": digest.hex()}


def _public_account(account: dict[str, Any]) -> dict[str, Any]:
    return {
        "email": account["email"],
        "full_name": account["full_name"],
        "protected_adult_name": account["protected_adult_name"],
        "protected_adult_age": account["protected_adult_age"],
        "adult_child_email": account["adult_child_email"],
        "adult_child_contact": account["adult_child_contact"],
        "plan": account["plan"],
        "reason": account.get("reason", ""),
        "created_at": account["created_at"],
    }


def create_account(account_data: dict[str, Any]) -> dict[str, Any]:
    payload = _load_accounts()
    email = _normalize_email(account_data["email"])

    if any(account["email"] == email for account in payload["accounts"]):
        raise ValueError("An account with this email already exists.")

    password_record = _hash_password(account_data["password"])
    account = {
        "email": email,
        "full_name": account_data["full_name"].strip(),
        "protected_adult_name": account_data["protected_adult_name"].strip(),
        "protected_adult_age": int(account_data["protected_adult_age"]),
        "adult_child_email": _normalize_email(account_data["adult_child_email"]),
        "adult_child_contact": account_data["adult_child_contact"].strip(),
        "plan": account_data["plan"],
        "reason": account_data.get("reason", "").strip(),
        "password_salt": password_record["salt"],
        "password_hash": password_record["hash"],
        "created_at": _utc_now(),
    }

    payload["accounts"].append(account)
    _save_accounts(payload)
    return _public_account(account)


def authenticate_account(email: str, password: str) -> dict[str, Any] | None:
    payload = _load_accounts()
    normalized_email = _normalize_email(email)

    for account in payload["accounts"]:
        if account["email"] != normalized_email:
            continue

        password_record = _hash_password(password, account["password_salt"])
        if secrets.compare_digest(password_record["hash"], account["password_hash"]):
            return _public_account(account)
        return None

    return None


def get_account(email: str) -> dict[str, Any] | None:
    payload = _load_accounts()
    normalized_email = _normalize_email(email)

    for account in payload["accounts"]:
        if account["email"] == normalized_email:
            return _public_account(account)

    return None
