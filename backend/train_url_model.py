from __future__ import annotations

import argparse
import csv
from pathlib import Path

import requests

try:
    from .classifier import DATA_DIR, train_model
except ImportError:
    from classifier import DATA_DIR, train_model


PHISHTANK_CSV_URL = "http://data.phishtank.com/data/online-valid.csv"
DEFAULT_BENIGN_URLS = [
    "https://www.google.com",
    "https://www.wikipedia.org",
    "https://www.bbc.com",
    "https://www.amazon.com",
    "https://www.youtube.com",
    "https://www.apple.com",
    "https://www.microsoft.com",
    "https://www.cdc.gov",
    "https://www.usa.gov",
    "https://www.ed.gov",
    "https://www.reuters.com",
    "https://www.nytimes.com",
    "https://www.github.com",
    "https://www.stackoverflow.com",
    "https://www.python.org",
    "https://www.fastapi.tiangolo.com",
    "https://www.openai.com",
    "https://www.cloudflare.com",
    "https://www.chase.com",
    "https://www.bankofamerica.com",
]


def download_phishtank_csv(destination: Path) -> Path:
    destination.parent.mkdir(exist_ok=True)
    response = requests.get(PHISHTANK_CSV_URL, timeout=30)
    response.raise_for_status()
    destination.write_bytes(response.content)
    return destination


def load_phishtank_urls(csv_path: Path, limit: int) -> list[str]:
    all_urls: list[str] = []
    with csv_path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for row in reader:
            url = row.get("url")
            if url:
                all_urls.append(url)

    if len(all_urls) <= limit:
        return all_urls

    step = len(all_urls) / limit
    return [all_urls[int(index * step)] for index in range(limit)]


def load_benign_urls(path: Path | None, limit: int) -> list[str]:
    if not path or not path.exists():
        return DEFAULT_BENIGN_URLS[:limit]

    urls = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    return urls[:limit]


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the MessageGuard URL classifier.")
    parser.add_argument("--phishtank-csv", type=Path, default=DATA_DIR / "phishtank.csv")
    parser.add_argument("--benign-urls", type=Path, default=DATA_DIR / "benign_urls.txt")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--download", action="store_true", help="Download the latest PhishTank CSV before training.")
    args = parser.parse_args()

    if args.download or not args.phishtank_csv.exists():
        download_phishtank_csv(args.phishtank_csv)

    phishing_urls = load_phishtank_urls(args.phishtank_csv, args.limit)
    benign_urls = load_benign_urls(args.benign_urls, len(phishing_urls))

    urls = phishing_urls + benign_urls
    labels = [1] * len(phishing_urls) + [0] * len(benign_urls)
    train_model(urls, labels)

    print(f"Trained URL classifier with {len(phishing_urls)} phishing and {len(benign_urls)} benign URLs.")


if __name__ == "__main__":
    main()
