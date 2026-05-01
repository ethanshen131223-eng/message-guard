# MessageGuard LLM Backend

This repo contains the LLM analysis slice of MessageGuard. It implements the FastAPI `/analyze` endpoint and the GPT-based social-engineering analysis from the developer guide.

The machine-learning URL classifier is intentionally not implemented here. URL entries currently use neutral placeholder scores so the LLM flow can be tested independently.

## Setup

1. Install dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```

2. Create your environment file:
   ```bash
   cp .env.example .env
   ```

3. Add your OpenAI API key to `.env`.

4. Start the backend:
   ```bash
   cd backend
   uvicorn main:app --reload
   ```

5. Test the health endpoint:
   ```bash
   curl http://127.0.0.1:8000/health
   ```

## Example Request

```bash
curl -X POST http://127.0.0.1:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"text":"Your package is held at customs. Pay the $3.50 fee here: http://canada-post-delivery.tk/pay"}'
```

## QR Code Request

Upload a QR code screenshot or image. PNG, JPG, JPEG, and WebP images are supported. The backend reads the QR payload, then analyzes the decoded text or URL with the same LLM pipeline.

```bash
curl -X POST http://127.0.0.1:8000/analyze/qr \
  -F "file=@/path/to/qr-code.png"
```

You can also open `frontend/qr-upload.html` in your browser and upload a QR image from the page.
