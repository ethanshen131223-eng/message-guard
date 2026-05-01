from __future__ import annotations

import os
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode
from uuid import uuid4

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - python-dotenv is in requirements.
    load_dotenv = None


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
OUTBOX_DIR = DATA_DIR / "email_outbox"
DEFAULT_DEMO_RECIPIENT = "demo@example.com"


def _load_env_files() -> None:
    if load_dotenv is None:
        return

    load_dotenv(PROJECT_ROOT / ".env")
    load_dotenv(PROJECT_ROOT / "LLM Portion" / "MessageGuard_LLM" / ".env")


def _env_bool(name: str, default: bool = True) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() not in {"0", "false", "no", "off"}


def _email_config() -> dict[str, Any]:
    _load_env_files()
    recipient = os.getenv("MESSAGEGUARD_DEMO_EMAIL", DEFAULT_DEMO_RECIPIENT).strip()
    host = os.getenv("SMTP_HOST", "").strip()
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    from_email = os.getenv("SMTP_FROM_EMAIL", username).strip()

    return {
        "delivery_mode": os.getenv("EMAIL_DELIVERY_MODE", "smtp").strip().lower(),
        "recipient": recipient,
        "host": host,
        "port": int(os.getenv("SMTP_PORT", "587")),
        "username": username,
        "password": password,
        "from_email": from_email,
        "use_tls": _env_bool("SMTP_USE_TLS", True),
        "allow_no_auth": _env_bool("SMTP_ALLOW_NO_AUTH", False),
    }


def send_registration_email(account: dict[str, Any]) -> dict[str, Any]:
    subject = "MessageGuard account registered"
    body = "\n".join(
        [
            "A new MessageGuard account was registered.",
            "",
            f"Account owner: {account.get('full_name', '')}",
            f"Account email: {account.get('email', '')}",
            f"Protected adult: {account.get('protected_adult_name', '')}",
            f"Protected adult age: {account.get('protected_adult_age', '')}",
            f"Adult-child email: {account.get('adult_child_email', '')}",
            f"Adult-child phone: {account.get('adult_child_contact', '')}",
            f"Plan: {account.get('plan', '')}",
            "",
            "This is a MessageGuard demo notification.",
        ]
    )
    return send_email(subject, body)


def send_analysis_alert(text: str, result: dict[str, Any], source: str) -> dict[str, Any]:
    verdict = str(result.get("verdict", "SAFE")).upper()
    if verdict not in {"SCAM", "SUSPICIOUS", "MALICIOUS"}:
        return {"enabled": True, "sent": False, "reason": "No alert needed for safe verdict."}

    subject = f"MessageGuard alert: {verdict.title()} {source.lower()}"
    preview = " ".join(text.split())[:500]
    flags = ", ".join(str(flag) for flag in result.get("flags", []) if str(flag).strip()) or "None"
    body = "\n".join(
        [
            f"MessageGuard detected a {verdict.lower()} item.",
            "",
            f"Source: {source}",
            f"Confidence: {result.get('confidence', '')}",
            f"Flags: {flags}",
            "",
            "Message preview:",
            preview,
            "",
            "This is a MessageGuard demo alert.",
        ]
    )
    return send_email(subject, body)


def send_email(subject: str, body: str) -> dict[str, Any]:
    config = _email_config()
    message = _build_message(subject, body, config)

    if config["delivery_mode"] == "outbox":
        return _write_outbox_message(message, config, "EMAIL_DELIVERY_MODE is set to outbox.")

    if config["delivery_mode"] == "browser":
        return _browser_compose_response(
            message,
            config,
            "Open your default mail app to send this email.",
        )

    if not _has_required_config(config):
        return _write_outbox_message(
            message,
            config,
            "SMTP sender is not configured. Email was saved to the local outbox instead.",
        )

    try:
        with smtplib.SMTP(config["host"], config["port"], timeout=15) as server:
            if config["use_tls"]:
                context = ssl.create_default_context()
                server.starttls(context=context)

            if config["username"] and config["password"]:
                server.login(config["username"], config["password"])
            server.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        return {
            "enabled": True,
            "sent": False,
            "recipient": config["recipient"],
            "error": str(error),
            "compose_url": _compose_url(message),
        }

    return {
        "enabled": True,
        "sent": True,
        "recipient": config["recipient"],
    }


def _has_required_config(config: dict[str, Any]) -> bool:
    required_values = [
        config["recipient"],
        config["host"],
        config["from_email"],
    ]
    if not config["allow_no_auth"]:
        required_values.extend([config["username"], config["password"]])

    return all(required_values) and not any(_is_placeholder(value) for value in required_values)


def _is_placeholder(value: str) -> bool:
    normalized = value.strip().lower()
    return normalized.startswith("your_") or normalized.endswith("_here") or "app_password_here" in normalized


def _build_message(subject: str, body: str, config: dict[str, Any]) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = config["from_email"] or "messageguard@example.local"
    message["To"] = config["recipient"]
    message.set_content(body)
    return message


def _write_outbox_message(message: EmailMessage, config: dict[str, Any], reason: str) -> dict[str, Any]:
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    path = OUTBOX_DIR / f"{timestamp}-{uuid4().hex[:8]}.eml"
    path.write_text(message.as_string(), encoding="utf-8")
    return {
        "enabled": False,
        "sent": False,
        "saved": True,
        "recipient": config["recipient"],
        "outbox_path": str(path),
        "reason": reason,
        "compose_url": _compose_url(message),
    }


def _browser_compose_response(message: EmailMessage, config: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "enabled": True,
        "sent": False,
        "saved": False,
        "recipient": config["recipient"],
        "reason": reason,
        "compose_url": _compose_url(message),
    }


def _compose_url(message: EmailMessage) -> str:
    query = urlencode(
        {
            "su": message["Subject"],
            "body": message.get_content(),
        }
    )
    recipient = quote(str(message["To"] or ""), safe="@")
    return f"mailto:{recipient}?{query}"
