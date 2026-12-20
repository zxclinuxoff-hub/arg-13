import hashlib
import hmac
import os
import time
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="ARG 13 Verification API", version="1.0.0")
origins = [v.strip() for v in os.getenv("ARG_ALLOWED_ORIGINS", "").split(",") if v.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

attempts = defaultdict(deque)
WINDOW = 300
LIMIT = 8

class Submission(BaseModel):
    password: str = Field(min_length=1, max_length=256)

def verify(value: str, encoded: str) -> bool:
    try:
        salt_hex, digest_hex = encoded.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", value.encode(), salt, 310000)
    return hmac.compare_digest(actual, expected)

@app.get("/health")
async def health():
    return {"status": "ok", "project": "ARG 13"}

@app.post("/api/final/verify")
async def final_verify(payload: Submission, request: Request):
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = attempts[ip]
    while bucket and now - bucket[0] > WINDOW:
        bucket.popleft()
    if len(bucket) >= LIMIT:
        raise HTTPException(status_code=429, detail="RATE_LIMITED")
    bucket.append(now)
    encoded = os.getenv("ARG_FINAL_PASSWORD_HASH", "")
    if not encoded:
        raise HTTPException(status_code=503, detail="FINAL_GATE_NOT_CONFIGURED")
    if not verify(payload.password.strip(), encoded):
        return {"accepted": False, "message": "ACCESS DENIED"}
    return {"accepted": True, "message": "по3дравляю чт0 ты тут.\\nТы од1н 1з н3мног1х кто ока3алсR зд3сь.\\n\\nНап1ши вл@дельцу в л1чку @morphynne и п0луч1 награду."}
