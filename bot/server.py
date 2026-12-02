"""Telegram Mini App and API on one origin. Run with uvicorn bot.server:app."""
import hashlib
import hmac
import json
import os
import time
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qsl
from zoneinfo import ZoneInfo

import requests
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal

app = FastAPI()
root = Path(__file__).resolve().parents[1]


def owner(x_telegram_init_data: str = Header(default="")) -> int:
    try:
        pairs = parse_qsl(x_telegram_init_data, strict_parsing=True)
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError()
        signature = fields.pop("hash")
        message = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
        key = hmac.digest(b"WebAppData", os.environ["BOT_TOKEN"].encode(), "sha256")
        valid = hmac.compare_digest(hmac.new(key, message.encode(), hashlib.sha256).hexdigest(), signature)
        age = time.time() - int(fields["auth_date"])
        uid = int(json.loads(fields["user"])["id"])
        if not valid or not -30 <= age <= 86400 or uid <= 0:
            raise ValueError()
        return uid
    except (ValueError, TypeError, KeyError):
        raise HTTPException(401, "Ilovani Telegram orqali qayta oching.")


def db(method, path, **kwargs):
    key = os.environ["SUPABASE_SERVICE_KEY"]
    headers = {"apikey": key, "Authorization": "Bearer " + key}
    try:
        response = requests.request(method, os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/" + path,
                                    headers=headers, timeout=15, **kwargs)
        response.raise_for_status()
    except requests.RequestException:
        raise HTTPException(502, "Bazaga ulanish amalga oshmadi.")
    return response.json() if response.content else None


class Record(BaseModel):
    kind: Literal["in", "out", "to_me", "i_owe"]
    amount: int = Field(gt=0, le=9007199254740991)
    note: str = Field(max_length=500)
    date: date


@app.get("/api/records")
def records(uid: int = Depends(owner)):
    result = []
    after = 0
    while True:
        page = db("GET", "records", params={"tg_id": f"eq.{uid}", "id": f"gt.{after}", "order": "id", "limit": 500})
        if not page:
            return result
        result.extend(page)
        after = page[-1]["id"]


@app.post("/api/records")
def add(record: Record, uid: int = Depends(owner)):
    if record.kind in ("to_me", "i_owe") and not record.note.strip():
        raise HTTPException(422, "Ismni kiriting.")
    db("POST", "records", json={**record.model_dump(mode="json"), "tg_id": uid})


@app.post("/api/records/{record_id}/settle")
def settle(record_id: int, uid: int = Depends(owner)):
    today = datetime.now(ZoneInfo("Asia/Tashkent")).date()
    db("POST", "rpc/settle_debt", json={"owner_id": uid, "debt_id": record_id, "payment_date": str(today)})


@app.delete("/api/records/{record_id}")
def delete(record_id: int, uid: int = Depends(owner)):
    db("DELETE", "records", params={"id": f"eq.{record_id}", "tg_id": f"eq.{uid}", "kind": "in.(in,out)"})


@app.get("/config.js")
def config():
    from fastapi.responses import Response
    return Response("window.APP_CONFIG={server:true};", media_type="application/javascript")


app.mount("/", StaticFiles(directory=root / "web", html=True), name="web")
