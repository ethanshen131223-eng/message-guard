# MessageGuard

MessageGuard is a FastAPI and static frontend webapp for analysing pasted text messages, URLs, and QR code screenshots. It extracts links, checks threat feeds, scores URL features, asks GPT-4o-mini for plain-English scam analysis, and returns a `SAFE`, `SUSPICIOUS`, or `SCAM` verdict.

## Run Locally

1. Install dependencies:

   ```powershell
   pip install -r backend/requirements.txt
   ```

2. Copy `.env.example` to `.env` and fill in any keys you have:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Start the backend:

   ```powershell
   cd backend
   uvicorn main:app --reload
   ```

4. Open `frontend/index.html` in your browser and use the analysis page.

The app still works without API keys by using safe fallbacks, but Google Safe Browsing, PhishTank, and GPT-4o-mini results require network access and valid credentials.

## API

`GET /health`

```json
{ "status": "ok" }
```

`POST /analyze`

```json
{ "text": "Your bank account is locked. Verify here: http://paypa1-security-alert.tk/login" }
```

Returns:

```json
{
  "verdict": "SAFE | SUSPICIOUS | SCAM",
  "confidence": 0.0,
  "explanation": "Plain-English explanation",
  "recommendation": "One concrete action",
  "urls_found": [],
  "flags": [],
  "text_risk_score": 0.0
}
```

`POST /analyze/qr`

Upload an image file as multipart form data under the `file` field. The API decodes QR content, analyzes the decoded text, and returns the normal analysis response plus:

```json
{ "qr_text": "Decoded QR content" }
```

## Train The URL Classifier

Download and train from the latest public PhishTank CSV:

```powershell
python backend/train_url_model.py --download --limit 50
```

Or place a PhishTank CSV at `data/phishtank.csv` and run:

```powershell
python backend/train_url_model.py --limit 50
```

The trained model is saved to `data/url_model.pkl`. If no model exists, MessageGuard uses the rule-based URL fallback from the developer guide.
