from __future__ import annotations

import os
from urllib.parse import quote

import requests


GOOGLE_SAFE_BROWSING_URL = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
PHISHTANK_URL = "https://checkurl.phishtank.com/checkurl/"
REQUEST_TIMEOUT = 6


def check_google_safe_browsing(urls: list[str]) -> dict[str, bool]:
    results = {url: False for url in urls}
    api_key = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY")
    if not urls or not api_key:
        return results

    payload = {
        "client": {"clientId": "messageguard", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": [
                "MALWARE",
                "SOCIAL_ENGINEERING",
                "UNWANTED_SOFTWARE",
                "POTENTIALLY_HARMFUL_APPLICATION",
            ],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url} for url in urls],
        },
    }

    try:
        response = requests.post(
            GOOGLE_SAFE_BROWSING_URL,
            params={"key": api_key},
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        for match in response.json().get("matches", []):
            url = match.get("threat", {}).get("url")
            if url in results:
                results[url] = True
    except requests.RequestException:
        return results

    return results


def check_phishtank(url: str) -> bool:
    data = {
        "url": quote(url, safe=""),
        "format": "json",
    }
    app_key = os.getenv("PHISHTANK_API_KEY")
    if app_key:
        data["app_key"] = app_key

    try:
        response = requests.post(PHISHTANK_URL, data=data, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        return False

    result = payload.get("results", {})
    return bool(result.get("in_database") and result.get("valid"))


def threat_feed_check(urls: list[str]) -> dict[str, bool]:
    google_results = check_google_safe_browsing(urls)
    combined = dict(google_results)

    for url in urls:
        combined[url] = bool(google_results.get(url) or check_phishtank(url))

    return combined
