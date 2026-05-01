from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

try:
    from .account_store import authenticate_account, create_account, get_account
    from .email_service import send_analysis_alert, send_registration_email
    from .history_store import get_history, record_analysis
    from .pipeline import analyze_message
    from .qr_extractor import extract_qr_text
except ImportError:
    from account_store import authenticate_account, create_account, get_account
    from email_service import send_analysis_alert, send_registration_email
    from history_store import get_history, record_analysis
    from pipeline import analyze_message
    from qr_extractor import extract_qr_text


app = FastAPI(title="MessageGuard API", version="1.0.0")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = PROJECT_ROOT / "frontend"

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

if FRONTEND_DIR.exists():
    app.mount("/frontend", StaticFiles(directory=FRONTEND_DIR), name="frontend")


class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    protected_adult_name: str = Field(..., min_length=1, max_length=120)
    protected_adult_age: int = Field(..., ge=18, le=120)
    adult_child_email: str = Field(..., min_length=3, max_length=254)
    adult_child_contact: str = Field(..., min_length=7, max_length=40)
    plan: str = Field(..., min_length=1, max_length=40)
    reason: str = Field("", max_length=1000)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def home():
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        return {"status": "ok", "message": "MessageGuard API is running."}

    return FileResponse(index_path)


@app.post("/register")
def register(request: RegisterRequest):
    try:
        account = create_account(request.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    email_status = send_registration_email(account)
    return {"status": "registered", "account": account, "email": email_status}


@app.post("/login")
def login(request: LoginRequest):
    account = authenticate_account(request.email, request.password)
    if not account:
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    return {"status": "signed_in", "account": account}


@app.get("/account/{email}")
def account(email: str):
    account_data = get_account(email)
    if not account_data:
        raise HTTPException(status_code=404, detail="Account not found.")

    return {"account": account_data}


@app.post("/analyze")
def analyze(request: AnalyzeRequest):
    text = request.text.strip()
    if len(text) < 1:
        raise HTTPException(status_code=400, detail="Text is required")
    result = analyze_message(text)
    record_analysis(text, result, "Text message")
    result["email"] = send_analysis_alert(text, result, "Text message")
    return result


@app.post("/analyze/qr")
async def analyze_qr(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")

    image_bytes = await file.read()
    try:
        qr_text = extract_qr_text(image_bytes)
    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error

    if not qr_text:
        raise HTTPException(status_code=400, detail="No QR code could be read from this image.")

    result = analyze_message(qr_text)
    result["qr_text"] = qr_text
    record_analysis(qr_text, result, "QR code")
    result["email"] = send_analysis_alert(qr_text, result, "QR code")
    return result


@app.get("/history")
def history():
    return get_history()
