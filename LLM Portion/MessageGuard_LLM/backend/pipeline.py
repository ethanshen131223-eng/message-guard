import re
from typing import Any

from llm_analysis import analyse_text_with_llm


URL_PATTERN = re.compile(
    r"\b(?:https?://|www\.)[^\s<>()]+|\b(?:bit\.ly|t\.co|tinyurl\.com)/[^\s<>()]+",
    re.IGNORECASE,
)


def analyze_message(text: str) -> dict[str, Any]:
    urls = extract_urls(text)
    llm_result = analyse_text_with_llm(text)
    url_results = [_neutral_url_result(url) for url in urls]
    verdict = _determine_verdict(url_results, llm_result["text_risk_score"])
    confidence = _confidence_for(verdict, llm_result["text_risk_score"], url_results)

    return {
        "verdict": verdict,
        "confidence": confidence,
        "explanation": llm_result["explanation"],
        "recommendation": llm_result["recommendation"],
        "urls_found": url_results,
        "flags": llm_result["flags"],
        "text_risk_score": llm_result["text_risk_score"],
    }


def extract_urls(text: str) -> list[str]:
    found = URL_PATTERN.findall(text)
    deduped = []
    seen = set()

    for url in found:
        cleaned = url.rstrip(".,;:!?)]}")
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            deduped.append(cleaned)

    return deduped


def _neutral_url_result(url: str) -> dict[str, Any]:
    return {
        "url": url,
        "threat_feed_hit": False,
        "classifier_score": 0.0,
        "status": "SAFE",
    }


def _determine_verdict(url_results: list[dict[str, Any]], text_risk_score: float) -> str:
    if any(url["threat_feed_hit"] for url in url_results):
        return "SCAM"
    if any(url["classifier_score"] > 0.7 for url in url_results):
        return "SCAM"
    if any(url["classifier_score"] > 0.4 for url in url_results) or text_risk_score > 0.5:
        return "SUSPICIOUS"
    return "SAFE"


def _confidence_for(
    verdict: str,
    text_risk_score: float,
    url_results: list[dict[str, Any]],
) -> float:
    highest_url_score = max((url["classifier_score"] for url in url_results), default=0.0)

    if verdict == "SCAM":
        return round(max(0.8, highest_url_score, text_risk_score), 2)
    if verdict == "SUSPICIOUS":
        return round(max(0.55, highest_url_score, text_risk_score), 2)
    return round(max(0.55, 1.0 - max(highest_url_score, text_risk_score)), 2)
