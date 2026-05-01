from __future__ import annotations

import json
import threading
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
HISTORY_PATH = DATA_DIR / "request_history.json"
MAX_HISTORY_ITEMS = 100

_LOCK = threading.Lock()


def record_analysis(text: str, result: dict[str, Any], source: str) -> dict[str, Any]:
    entry = _build_entry(text, result, source)

    with _LOCK:
        payload = _read_history()
        requests = payload.get("requests", [])
        requests.insert(0, entry)
        payload["requests"] = requests[:MAX_HISTORY_ITEMS]
        _write_history(payload)

    return entry


def get_history() -> dict[str, Any]:
    with _LOCK:
        payload = _read_history()

    requests = payload.get("requests", [])
    return {
        "summary": _build_summary(requests),
        "requests": requests,
        "notifications": _build_notifications(requests),
        "patterns": _build_patterns(requests),
    }


def _build_entry(text: str, result: dict[str, Any], source: str) -> dict[str, Any]:
    verdict = str(result.get("verdict", "SAFE")).upper()
    flags = [str(flag) for flag in result.get("flags", []) if str(flag).strip()]
    notification_sent = verdict in {"SCAM", "SUSPICIOUS"}

    return {
        "id": str(uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "request": _summarize_request(text, result),
        "preview": _preview(text),
        "verdict": verdict,
        "confidence": round(float(result.get("confidence", 0.0)), 2),
        "action": _action_for(verdict, notification_sent),
        "notification_sent": notification_sent,
        "notification_recipient": "Adult child" if notification_sent else "",
        "notification_message": _notification_message(verdict, text) if notification_sent else "",
        "flags": flags,
        "urls_found": result.get("urls_found", []),
    }


def _read_history() -> dict[str, Any]:
    if not HISTORY_PATH.exists():
        return {"requests": []}

    try:
        with HISTORY_PATH.open(encoding="utf-8") as file:
            payload = json.load(file)
    except (OSError, ValueError):
        return {"requests": []}

    if not isinstance(payload, dict) or not isinstance(payload.get("requests"), list):
        return {"requests": []}
    return payload


def _write_history(payload: dict[str, Any]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    temp_path = HISTORY_PATH.with_suffix(".tmp")
    with temp_path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)
    temp_path.replace(HISTORY_PATH)


def _build_summary(requests: list[dict[str, Any]]) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    seven_days_ago = now - timedelta(days=7)
    recent_count = sum(1 for item in requests if _parse_datetime(item.get("created_at")) >= seven_days_ago)
    scam_count = sum(1 for item in requests if item.get("verdict") == "SCAM")
    safe_count = sum(1 for item in requests if item.get("verdict") == "SAFE")
    notifications = _build_notifications(requests)

    return {
        "requests_checked": len(requests),
        "requests_last_7_days": recent_count,
        "scams_blocked": scam_count,
        "scams_last_7_days": sum(
            1
            for item in requests
            if item.get("verdict") == "SCAM" and _parse_datetime(item.get("created_at")) >= seven_days_ago
        ),
        "adult_child_alerts": len(notifications),
        "last_notification_at": notifications[0]["created_at"] if notifications else "",
        "safe_requests": safe_count,
    }


def _build_notifications(requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    notifications = []
    for item in requests:
        if not item.get("notification_sent"):
            continue
        notifications.append(
            {
                "id": item.get("id", ""),
                "created_at": item.get("created_at", ""),
                "verdict": item.get("verdict", ""),
                "title": "High-risk scam detected" if item.get("verdict") == "SCAM" else "Suspicious request reviewed",
                "message": item.get("notification_message", ""),
                "recipient": item.get("notification_recipient", "Adult child"),
            }
        )
    return notifications


def _build_patterns(requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counter: Counter[str] = Counter()
    for item in requests:
        for flag in item.get("flags", []):
            counter[str(flag)] += 1
        for url in item.get("urls_found", []):
            status = str(url.get("status", "")).upper() if isinstance(url, dict) else ""
            if status in {"MALICIOUS", "SUSPICIOUS"}:
                counter["Suspicious link"] += 1

    return [
        {"label": label, "count": count}
        for label, count in counter.most_common(4)
    ]


def _summarize_request(text: str, result: dict[str, Any]) -> str:
    urls = result.get("urls_found", [])
    if urls:
        first_url = urls[0].get("url", "") if isinstance(urls[0], dict) else str(urls[0])
        if first_url:
            return f"Link check: {first_url[:54]}"

    words = " ".join(text.split())
    return words[:58] + ("..." if len(words) > 58 else "")


def _preview(text: str) -> str:
    compact = " ".join(text.split())
    return compact[:180] + ("..." if len(compact) > 180 else "")


def _action_for(verdict: str, notification_sent: bool) -> str:
    if notification_sent:
        return "Alert sent"
    if verdict == "SAFE":
        return "No action"
    return "Reviewed"


def _notification_message(verdict: str, text: str) -> str:
    if verdict == "SCAM":
        return f"Adult child notified about a likely scam: {_preview(text)}"
    return f"Adult child notified for review of a suspicious request: {_preview(text)}"


def _parse_datetime(value: Any) -> datetime:
    if not value:
        return datetime.min.replace(tzinfo=timezone.utc)

    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed
