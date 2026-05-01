from __future__ import annotations

import csv
import ipaddress
import pickle
import re
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
MODEL_PATH = DATA_DIR / "url_model.pkl"

PHISHING_KEYWORDS = (
    "login",
    "signin",
    "verify",
    "update",
    "secure",
    "account",
    "banking",
    "confirm",
)
SUSPICIOUS_TLDS = (".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top", ".club")
LEGITIMATE_TLDS = (".com", ".org", ".net", ".gov", ".edu", ".ca", ".co.uk")


def _parse_url(url: str):
    return urlparse(url if re.match(r"^https?://", url, re.I) else f"https://{url}")


def _registered_domain(hostname: str) -> str:
    parts = hostname.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) == "uk":
        return ".".join(parts[-3:])
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return hostname


def _has_ip_hostname(hostname: str) -> int:
    try:
        ipaddress.ip_address(hostname)
        return 1
    except ValueError:
        return 0


def extract_url_features(url: str) -> list[float]:
    parsed = _parse_url(url)
    hostname = (parsed.hostname or "").lower()
    domain = _registered_domain(hostname)
    path = parsed.path or ""
    query = parsed.query or ""
    normalized_url = parsed.geturl().lower()
    raw_without_protocol = re.sub(r"^https?://", "", url, flags=re.I)

    subdomain_count = max(hostname.count(".") - 1, 0) if hostname else 0
    digit_ratio = sum(char.isdigit() for char in url) / max(len(url), 1)
    double_slash_after_protocol = 1 if "//" in raw_without_protocol else 0
    has_phishing_keyword = int(any(keyword in normalized_url for keyword in PHISHING_KEYWORDS))

    return [
        min(len(url) / 200, 1.0),
        float(url.count(".")),
        float(url.count("-")),
        float(url.count("_")),
        float(url.count("/")),
        digit_ratio,
        float(_has_ip_hostname(hostname)),
        float("@" in url),
        float(double_slash_after_protocol),
        float(subdomain_count),
        float(len(hostname)),
        float(len(path)),
        float(query.count("&") + (1 if query else 0)),
        float(has_phishing_keyword),
        float(any(hostname.endswith(tld) for tld in SUSPICIOUS_TLDS)),
        float(any(hostname.endswith(tld) for tld in LEGITIMATE_TLDS)),
        float(any(char.isdigit() for char in domain)),
        min(len(domain) / 50, 1.0),
    ]


def train_model(urls: list[str], labels: list[int]) -> GradientBoostingClassifier:
    if len(urls) != len(labels):
        raise ValueError("urls and labels must be the same length")
    if len(set(labels)) < 2:
        raise ValueError("training requires both benign and malicious labels")

    DATA_DIR.mkdir(exist_ok=True)
    features = np.array([extract_url_features(url) for url in urls], dtype=float)
    model = GradientBoostingClassifier(random_state=42)
    model.fit(features, labels)

    with MODEL_PATH.open("wb") as model_file:
        pickle.dump(model, model_file)

    return model


def load_model() -> GradientBoostingClassifier | None:
    if not MODEL_PATH.exists():
        return None
    with MODEL_PATH.open("rb") as model_file:
        return pickle.load(model_file)


def classify_url(url: str) -> float:
    features = extract_url_features(url)
    model = load_model()
    if model:
        probability = model.predict_proba(np.array([features], dtype=float))[0][1]
        return round(float(probability), 4)

    score = (
        features[6] * 0.30
        + features[7] * 0.20
        + features[14] * 0.25
        + features[13] * 0.25
    )
    return round(min(float(score), 1.0), 4)


def load_training_csv(csv_path: Path) -> tuple[list[str], list[int]]:
    urls: list[str] = []
    labels: list[int] = []

    with csv_path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for row in reader:
            url = row.get("url") or row.get("URL") or row.get("phish_detail_url")
            label = row.get("label") or row.get("target") or row.get("is_phishing")
            if not url:
                continue
            urls.append(url)
            labels.append(1 if label is None else int(label))

    return urls, labels
