from __future__ import annotations

import json
import os
import unicodedata
from typing import Any

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv() -> None:
        return None

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


load_dotenv()

LLM_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
LLM_TIMEOUT_SECONDS = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "20"))

SYSTEM_PROMPT = """You are a scam detection assistant analysing text messages for social engineering.
Look for: urgency pressure, prize/lottery claims, impersonation of banks/government,
requests for personal information, suspicious payment requests, fear tactics.
Respond in JSON with keys:
  text_risk_score (float 0.0-1.0),
  explanation (string, 2-3 plain-English sentences, write for a 70-year-old),
  recommendation (string, one specific action),
  flags (list of strings, specific suspicious phrases found in the text)"""

FALLBACK_RESPONSE = {
    "text_risk_score": 0.0,
    "explanation": (
        "I could not reach the AI analysis service, so this result is based on simple "
        "safety checks only. Be careful with messages that ask you to click links, pay "
        "money, or share personal information."
    ),
    "recommendation": "Do not click any links until you confirm the message with the sender directly.",
    "flags": [],
}

SUSPICIOUS_PHRASES = {
    "urgent": 0.18,
    "act now": 0.22,
    "held at customs": 0.28,
    "customs": 0.12,
    "delivery": 0.1,
    "verify": 0.18,
    "password": 0.18,
    "account suspended": 0.28,
    "bank": 0.12,
    "pay": 0.14,
    "fee": 0.12,
    "gift card": 0.25,
    "send the codes": 0.25,
    "codes": 0.08,
    "grandson": 0.08,
    "granddaughter": 0.08,
    "in trouble": 0.18,
    "lottery": 0.25,
    "prize": 0.18,
    "click": 0.12,
    "login": 0.18,
    "http://": 0.08,
    ".tk": 0.25,
    ".xyz": 0.2,
    "personal information": 0.25,
    "sin": 0.2,
    "social insurance": 0.2,
    "urgente": 0.18,
    "cuenta bancaria": 0.22,
    "suspendida": 0.18,
    "verifique": 0.18,
    "contrasena": 0.18,
    "pague": 0.14,
    "tarifa": 0.12,
    "nieto": 0.08,
    "nieta": 0.08,
    "problemas": 0.18,
    "tarjetas de regalo": 0.25,
    "envie los codigos": 0.25,
}


def analyse_text_with_llm(text: str) -> dict[str, Any]:
    """Analyze message text with OpenAI JSON mode, falling back safely on errors."""
    if OpenAI is None or not os.getenv("OPENAI_API_KEY"):
        return _fallback_analysis(text)

    try:
        client = OpenAI(timeout=LLM_TIMEOUT_SECONDS)
        response = client.chat.completions.create(
            model=LLM_MODEL,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            temperature=0.2,
        )
        content = response.choices[0].message.content or "{}"
        return _normalise_llm_json(json.loads(content), text)
    except Exception:
        return _fallback_analysis(text)


def analyze_text_with_llm(text: str) -> dict[str, Any]:
    """US-spelling alias for existing backend callers."""
    return analyse_text_with_llm(text)


def _normalise_llm_json(raw: dict[str, Any], text: str) -> dict[str, Any]:
    score = _clamp_float(raw.get("text_risk_score", 0.0))
    explanation = str(raw.get("explanation") or FALLBACK_RESPONSE["explanation"]).strip()
    recommendation = str(raw.get("recommendation") or FALLBACK_RESPONSE["recommendation"]).strip()
    flags = raw.get("flags", [])

    if not isinstance(flags, list):
        flags = []

    cleaned_flags = []
    lower_text = text.lower()
    for flag in flags:
        flag_text = str(flag).strip()
        if flag_text and flag_text.lower() in lower_text:
            cleaned_flags.append(flag_text)
        elif flag_text:
            cleaned_flags.append(flag_text)

    return {
        "text_risk_score": score,
        "explanation": explanation,
        "recommendation": recommendation,
        "flags": cleaned_flags,
    }


def _fallback_analysis(text: str) -> dict[str, Any]:
    lower_text = text.lower()
    normalized_text = _normalize_text(lower_text)
    flags = [
        phrase
        for phrase in SUSPICIOUS_PHRASES
        if phrase in lower_text or _normalize_text(phrase) in normalized_text
    ]
    score = min(sum(SUSPICIOUS_PHRASES[phrase] for phrase in flags), 1.0)

    if score >= 0.5:
        explanation = (
            "This message has warning signs that are common in scams, such as pressure "
            "to act or requests involving accounts, payments, or links. Treat it as "
            "suspicious until you can confirm it another way."
        )
    else:
        explanation = (
            "I do not see strong scam language in this message from the simple fallback "
            "checks. Still, be cautious with unexpected links or requests for personal information."
        )

    return {
        "text_risk_score": score,
        "explanation": explanation,
        "recommendation": FALLBACK_RESPONSE["recommendation"],
        "flags": flags,
    }


def _clamp_float(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return round(max(0.0, min(number, 1.0)), 2)


def _normalize_text(value: str) -> str:
    without_accents = unicodedata.normalize("NFKD", value)
    return "".join(char for char in without_accents if not unicodedata.combining(char))
