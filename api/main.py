import logging
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import gate

log = logging.getLogger("gate")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Gate", version="2.0.0", docs_url=None, redoc_url=None, openapi_url=None)
origins = [v.strip() for v in os.getenv("ARG_ALLOWED_ORIGINS", "").split(",") if v.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["POST", "GET"],
                   allow_headers=["Content-Type"])

limiter = gate.Limiter(per_key=10, window=300, global_limit=300)


class Submission(BaseModel):
    password: str = Field(min_length=1, max_length=512)


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    return request.client.host if request.client else "unknown"


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/final/verify")
async def final_verify(payload: Submission, request: Request):
    if not limiter.allow(client_key(request)):
        raise HTTPException(status_code=429, detail="RATE_LIMITED")
    encoded = os.getenv("ARG_FINAL_PASSWORD_HASH", "")
    if not encoded:
        log.error("ARG_FINAL_PASSWORD_HASH is not configured")
        raise HTTPException(status_code=503, detail="FINAL_GATE_NOT_CONFIGURED")
    ok = await run_in_threadpool(gate.verify, payload.password, encoded)
    if not ok:
        return {"accepted": False}
    log.info("final gate: correct answer submitted")
    return {"accepted": True, "message": gate.SUCCESS_TEXT}
