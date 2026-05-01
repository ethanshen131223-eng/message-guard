# MessageGuard — Developer Guide
**Aegis Family Safety · AIEC 2026 · Internal Team Document**

---

## What MessageGuard Does

MessageGuard lets a user paste a suspicious text message or URL and get back a verdict:
**SAFE**, **SUSPICIOUS**, or **SCAM / MALICIOUS** — with a plain-English explanation.

The pipeline is:
```
Text input (paste)
    → Extract URLs from text  (regex)
    → Check URLs against threat feeds  (Google Safe Browsing + PhishTank)
    → Score URL features with GBT classifier  (our trained ML model)
    → LLM analyses full message text  (GPT-4o-mini)
    → Combine signals → final verdict + explanation
    → Display result on frontend
```

---

## Who Does What

### Coders
| Task | Notes |
|------|-------|
| Build the FastAPI backend | Text/URL input endpoint, pipeline orchestration |
| Implement URL extraction | Regex to pull all URLs from pasted text |
| Integrate threat feed lookups | Google Safe Browsing API + PhishTank public API |
| Train the GBT URL classifier | Uses the PhishTank dataset (download instructions below) |
| Integrate LLM for explanation | GPT-4o-mini — JSON-mode |
| Build the MessageGuard portal page | The "Paste & Analyse" interface |

### Non-Coders (UI/UX Design)
Design the two pages MessageGuard needs:

**Page 1 — Landing Page** (`/`)
- Hero section: headline + one-sentence description + "Try MessageGuard" button
- "How it works": 3 steps (Paste → Analyse → Get Verdict)
- What it checks: 3 tiles — Text messages / URLs & Links / QR code screenshots
- Stats: "91% accuracy on detecting phishing URLs" / "Results in under 1 second"
- Footer with Aegis branding

**Page 2 — Analysis Portal** (`/analyze`)
- Large text area: "Paste the suspicious message or URL here"
- Below: optional file upload for QR code image (label it "QR Code Screenshot — coming soon" if not implemented yet)
- "Analyse" button
- Results card: verdict badge + URL breakdown table + full explanation
- Each detected URL shown with its individual threat status

Deliver your designs as Figma frames or wireframes. Share with coders before they build.

---

## File Structure

```
messageguard/
├── backend/
│   ├── main.py          ← FastAPI app, routes
│   ├── pipeline.py      ← orchestration: extract → feeds → classifier → LLM
│   ├── url_extractor.py ← regex URL extraction
│   ├── threat_feeds.py  ← Google Safe Browsing + PhishTank integration
│   ├── classifier.py    ← GBT model: training + inference
│   └── requirements.txt
├── frontend/
│   ├── index.html       ← Landing page
│   ├── analyze.html     ← Paste + results portal
│   ├── style.css
│   └── app.js
├── data/
│   ├── phishtank.csv    ← downloaded phishing URL dataset
│   └── benign_urls.txt  ← list of known-good URLs for training
└── README.md
```

---

## Training Data — How to Get It (Coders)

You need two datasets before you can train the GBT classifier:

**Phishing URLs (malicious examples):**
1. Go to [phishtank.com/developer_info.php](https://phishtank.com/developer_info.php)
2. Download the free public dataset (CSV format, no account needed for basic access)
3. Use the `url` column and label all rows as `1` (malicious)
4. Alternatively: download from [openphish.com/feed.txt](https://openphish.com/feed.txt) — plain text, one URL per line

**Benign URLs (safe examples):**
- Use the Alexa/Majestic top-1M list, or simply take 500–1000 URLs from well-known domains:
  `google.com, wikipedia.org, cbc.ca, bbc.com, amazon.com, youtube.com` etc.
- Label all as `0` (safe)

**Target size:** 50–100 URLs total (balanced: ~50% malicious, ~50% benign) — enough to demonstrate training, not production scale

---

## Claude Code Starter Prompt

Copy and paste this into Claude Code to scaffold the entire project. Run it from inside your `messageguard/` folder.

```
Build a web application called MessageGuard — one component of the Aegis Family Safety
product. MessageGuard analyses pasted text messages and URLs to detect phishing and scam
content, returning a clear verdict to the user.

PROJECT STRUCTURE
Create the following layout:
- backend/ (FastAPI Python app)
- frontend/ (plain HTML/CSS/JS — no React, no build tools)
- data/ (empty folder for datasets)

BACKEND — backend/main.py
Use FastAPI with CORS enabled for localhost. Create these endpoints:

POST /analyze
  - Accepts: JSON body {"text": "the message or URL pasted by user"}
  - Pipeline:
    1. Extract all URLs from the text using regex
    2. For each URL: run threat_feed_check() and url_classifier_score()
    3. Run the full text through the LLM for social-engineering analysis
    4. Combine signals into a final verdict
    5. Return structured JSON response
  - Returns JSON:
    {
      "verdict": "SAFE" | "SUSPICIOUS" | "SCAM",
      "confidence": 0.0-1.0,
      "explanation": "plain-English explanation",
      "urls_found": [
        {
          "url": "https://...",
          "threat_feed_hit": true/false,
          "classifier_score": 0.0-1.0,
          "status": "SAFE" | "SUSPICIOUS" | "MALICIOUS"
        }
      ],
      "flags": ["list of suspicious text patterns found"]
    }

Verdict logic:
- If ANY url has threat_feed_hit = true → verdict = "SCAM"
- If ANY url has classifier_score > 0.7 → verdict = "SCAM"  
- If ANY url has classifier_score > 0.4 OR text_risk_score > 0.5 → verdict = "SUSPICIOUS"
- Otherwise → verdict = "SAFE"

GET /health
  - Returns {"status": "ok"}

BACKEND — backend/url_extractor.py
Function extract_urls(text: str) -> list[str]:
Use regex to find all URLs in the text. Handle:
- Full URLs: https://... and http://...
- URLs without protocol: www.something.com
- Shortened URLs: bit.ly/..., t.co/..., tinyurl.com/...
Return a deduplicated list of URLs found.

BACKEND — backend/threat_feeds.py
Implement two threat feed checks:

Function check_google_safe_browsing(urls: list[str]) -> dict[str, bool]:
Use the Google Safe Browsing Lookup API v4.
API endpoint: POST https://safebrowsing.googleapis.com/v4/threatMatches:find
Threat types to check: MALWARE, SOCIAL_ENGINEERING, UNWANTED_SOFTWARE, POTENTIALLY_HARMFUL_APPLICATION
Use the GOOGLE_SAFE_BROWSING_API_KEY environment variable.
Return a dict mapping each URL to True (threat found) or False (clean).
If the API key is missing or the call fails, return all False (safe fallback).

Function check_phishtank(url: str) -> bool:
Use the PhishTank free lookup API:
POST https://checkurl.phishtank.com/checkurl/
Parameters: url (URL-encoded), format=json, app_key (optional, use PHISHTANK_API_KEY env var)
Return True if the URL is in PhishTank's database, False otherwise.
If the call fails, return False.

Function threat_feed_check(urls: list[str]) -> dict[str, bool]:
Combines both checks. Returns True for a URL if either feed flags it.

BACKEND — backend/classifier.py
Build a gradient-boosted tree URL classifier using scikit-learn.

Feature extraction function extract_url_features(url: str) -> list[float]:
Extract exactly these 18 features:

Lexical features:
1. URL length (normalized: len(url) / 200, capped at 1.0)
2. Number of dots in the URL
3. Number of hyphens in the URL
4. Number of underscores in the URL
5. Number of forward slashes in the URL
6. Number of digits in the URL / total URL length
7. Has IP address instead of domain (binary: 1/0, check with regex for xxx.xxx.xxx.xxx)
8. URL contains "@" symbol (binary)
9. URL contains "//" after the protocol (double slash, binary)
10. Number of subdomains (count dots in hostname, minus 1)
11. Length of the hostname part
12. Length of the path part
13. Number of URL parameters (count "&" symbols in query string)
14. Has common phishing keywords: (binary) "login", "signin", "verify", "update", 
    "secure", "account", "banking", "confirm" in the URL

TLD features:
15. Uses a suspicious TLD (binary): .tk, .ml, .ga, .cf, .gq, .xyz, .top, .club
16. Uses a common legitimate TLD (binary): .com, .org, .net, .gov, .edu, .ca, .co.uk

Domain features:
17. Domain contains numbers (binary)
18. Domain length (normalized: len(domain) / 50, capped at 1.0)

Build these functions:
- extract_url_features(url: str) -> list[float]
- train_model(urls: list[str], labels: list[int]) -> None  
  (trains GradientBoostingClassifier, saves to data/url_model.pkl)
- load_model() -> sklearn model
- classify_url(url: str) -> float  
  (returns probability 0-1; if no model file, use rule-based fallback based on features 7, 8, 15, 14)

Rule-based fallback score (when no model file exists):
score = (feature_7 * 0.3) + (feature_8 * 0.2) + (feature_15 * 0.25) + (feature_14 * 0.25)

BACKEND — LLM integration in pipeline.py
Use the OpenAI Python SDK (openai.OpenAI()).
Model: gpt-4o-mini
Use response_format={"type": "json_object"} to enforce JSON output.

System prompt:
"You are a scam detection assistant analysing text messages for social engineering.
Look for: urgency pressure, prize/lottery claims, impersonation of banks/government,
requests for personal information, suspicious payment requests, fear tactics.
Respond in JSON with keys:
  text_risk_score (float 0.0-1.0),
  explanation (string, 2-3 plain-English sentences, write for a 70-year-old),
  recommendation (string, one specific action),
  flags (list of strings, specific suspicious phrases found in the text)"

User prompt: the full message text.

Use OPENAI_API_KEY env var. Return fallback JSON if the API call fails.

BACKEND — backend/requirements.txt
fastapi
uvicorn
python-multipart
openai
scikit-learn
numpy
requests
python-dotenv

FRONTEND — frontend/index.html (Landing Page)
Design a clean, professional landing page for MessageGuard. Color scheme: deep navy 
(#0D1F3C) background for header, white body, teal accent (#007B6E) for MessageGuard.

Sections:
1. Navigation bar: "Aegis Family Safety" logo left, "MessageGuard" center, "Try It →" right
2. Hero: headline "Is that text message really from your bank?"
   Subheading: "MessageGuard checks suspicious texts and links in under a second."
   Stat badge: "1 in 4 seniors clicked a phishing link last year"
   CTA button: "Check a Message →" linking to analyze.html
3. What we check: 3 feature cards with teal icons
   "Text messages" / "Links & URLs" / "QR code screenshots"
4. How it works: 3 steps
   Step 1: Paste the suspicious text or link (💬)
   Step 2: We check threat databases and analyse the language (🔍)
   Step 3: Get a verdict with a plain-English explanation (✅)
5. Footer: "Aegis Family Safety · AIEC 2026 · MessageGuard"

FRONTEND — frontend/analyze.html (Analysis Portal)
Color scheme matches landing page: navy header, white body, teal accents.

Layout:
1. Header bar: "← Back to Home" | "MessageGuard" | teal accent
2. Input card (center, max-width 640px):
   - Large textarea (min 4 rows): placeholder "Paste the suspicious message or URL here..."
   - Character count display
   - "Analyse Message" button (teal, disabled until text entered, min 10 characters)
3. Loading state: spinner + rotating messages:
   "Extracting links...", "Checking threat databases...", "Analysing message content..."
4. Results card (shown after response):
   - Verdict badge: large, color-coded
     SAFE → green (#1A7F4B)
     SUSPICIOUS → amber (#B86C00)
     SCAM → red (#A62020)
   - Explanation text (16px+, readable)
   - Recommendation box (light background, bold action text)
   - URLs Found section (only if URLs were detected):
     Table with columns: URL | Status | Threat Feed Hit
     Each row color-coded by status
   - Flagged phrases: small teal tag badges
   - "Check Another Message" button to reset
5. Error state with friendly message

JAVASCRIPT — frontend/app.js
Handle text input, POST to /analyze (localhost:8000) with JSON body,
show/hide loading and results states, populate all result fields.
Use fetch() API. No external libraries.
Disable the Analyse button while a request is in progress.

ENVIRONMENT
Create .env.example:
OPENAI_API_KEY=your_openai_key_here
GOOGLE_SAFE_BROWSING_API_KEY=your_gsb_key_here
PHISHTANK_API_KEY=your_phishtank_key_here  (optional — works without it)

Create README.md with:
1. pip install -r backend/requirements.txt
2. Copy .env.example to .env and fill in keys
3. Get a free Google Safe Browsing API key at console.cloud.google.com
4. cd backend && uvicorn main:app --reload
5. Open frontend/index.html in browser
```

---

## After Running the Prompt

1. **Add your API keys** to `.env`
2. **Get a free Google Sa   fe Browsing API key**: go to [console.cloud.google.com](https://console.cloud.google.com), enable the Safe Browsing API, create a key — it is free and takes 5 minutes
3. **Run the backend**: `cd backend && uvicorn main:app --reload`
4. **Test immediately** with a known phishing URL — try pasting `http://paypa1-security-alert.tk/login` (fake example) to see the classifier in action
5. **Download PhishTank data and train the model** once data is ready

---

## What a Good Demo Looks Like

For the semi-final, be ready to:
1. Open `analyze.html`
2. Paste a real phishing SMS example (e.g. "Your package is held at customs. Pay the $3.50 fee here: http://canada-post-delivery.tk/pay")
3. Show the URL being flagged in the threat feed, the verdict badge, and the explanation
4. Show a SAFE result too — paste something like "Hi, this is Dr. Chen's office calling to confirm your appointment tomorrow at 2pm." to show it correctly identifies safe messages

The rule-based fallback means you can demo the URL classifier even before training data is loaded.