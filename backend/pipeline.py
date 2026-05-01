from __future__ import annotations

from typing import Any

from dotenv import load_dotenv

try:
    from .classifier import classify_url
    from .llm_analysis import analyse_text_with_llm
    from .threat_feeds import threat_feed_check
    from .url_extractor import extract_urls
except ImportError:
    from classifier import classify_url
    from llm_analysis import analyse_text_with_llm
    from threat_feeds import threat_feed_check
    from url_extractor import extract_urls


load_dotenv()

def _url_status(threat_feed_hit: bool, classifier_score: float) -> str:
    if threat_feed_hit or classifier_score > 0.7:
        return "MALICIOUS"
    if classifier_score > 0.4:
        return "SUSPICIOUS"
    return "SAFE"


def _combine_verdict(url_results: list[dict[str, Any]], text_risk_score: float) -> tuple[str, float]:
    if any(url["threat_feed_hit"] for url in url_results):
        return "SCAM", 0.95
    if any(url["classifier_score"] > 0.7 for url in url_results):
        return "SCAM", max(url["classifier_score"] for url in url_results)
    if any(url["classifier_score"] > 0.4 for url in url_results) or text_risk_score > 0.5:
        return "SUSPICIOUS", max([text_risk_score, *[url["classifier_score"] for url in url_results]], default=text_risk_score)
    return "SAFE", max(0.75, 1 - text_risk_score)


def analyze_message(text: str) -> dict[str, Any]:
    urls = extract_urls(text)
    feed_results = threat_feed_check(urls)
    url_results = []

    for url in urls:
        classifier_score = classify_url(url)
        threat_feed_hit = bool(feed_results.get(url, False))
        url_results.append(
            {
                "url": url,
                "threat_feed_hit": threat_feed_hit,
                "classifier_score": classifier_score,
                "status": _url_status(threat_feed_hit, classifier_score),
            }
        )

    llm_result = analyse_text_with_llm(text)
    text_risk_score = float(llm_result.get("text_risk_score", 0.0))
    verdict, confidence = _combine_verdict(url_results, text_risk_score)

    return {
        "verdict": verdict,
        "confidence": round(min(max(confidence, 0.0), 1.0), 2),
        "explanation": llm_result["explanation"],
        "recommendation": llm_result["recommendation"],
        "urls_found": url_results,
        "flags": llm_result.get("flags", []),
        "text_risk_score": round(text_risk_score, 2),
    }
