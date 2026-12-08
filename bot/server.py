"""Telegram Mini App and API on one origin. Run with uvicorn bot.server:app."""
import hashlib
import hmac
import json
import os
import time
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path
from urllib.parse import parse_qsl
from zoneinfo import ZoneInfo

import requests
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal

app = FastAPI()
root = Path(__file__).resolve().parents[1]


@app.get("/health")
def health():
    return {"ready": True}


def telegram_send(chat_id: int, text: str, markup=None):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if markup:
        payload["reply_markup"] = markup
    response = requests.post(f"https://api.telegram.org/bot{os.environ['BOT_TOKEN']}/sendMessage",
                             json=payload, timeout=15)
    response.raise_for_status()


@app.post("/telegram")
async def telegram_webhook(request: Request, x_telegram_bot_api_secret_token: str = Header(default="")):
    expected = hmac.new(os.environ["BOT_TOKEN"].encode(), b"fintrack-webhook-v1", hashlib.sha256).hexdigest()
    if not hmac.compare_digest(x_telegram_bot_api_secret_token, expected):
        raise HTTPException(403, "Webhook tasdiqlanmadi.")
    update = await request.json()
    if "update_id" in update and not db("POST", "rpc/claim_telegram_update", json={"update_id": update["update_id"]}):
        return {"ok": True, "duplicate": True}
    message = update.get("message") or {}
    chat = message.get("chat") or {}
    if chat.get("type") != "private":
        return {"ok": True}
    chat_id = int(chat["id"])
    user_id = int((message.get("from") or {})["id"])
    text = (message.get("text") or "").strip()
    args = text.split()
    command = args[0].split("@")[0].lower() if args else ""
    webapp = os.environ.get("WEBAPP_URL", "")
    keyboard = {"inline_keyboard": [[{"text": "📱 Ilovani ochish", "web_app": {"url": webapp}}]]} if webapp.startswith("https://") else None
    help_text = ("/balans — balansni ko‘rish\n/qarzlar — ochiq qarzlar\n"
                 "/kirim 50000 izoh\n/chiqim 15000 izoh\n"
                 "/menga Ism 50000 2026-12-20\n/qarzman Ism 50000 2026-12-20")
    try:
        if command == "/start":
            telegram_send(chat_id, "Salom! FinTrack’ga xush kelibsiz.\n\n" + help_text, keyboard)
        elif command == "/balans":
            rows = db("GET", "records", params={"tg_id": f"eq.{user_id}", "order": "id"}) or []
            income = sum(float(row["amount"]) for row in rows if row["kind"] == "in")
            expense = sum(float(row["amount"]) for row in rows if row["kind"] == "out")
            to_me = sum(float(row.get("remaining_amount") or row["amount"]) for row in rows if row["kind"] == "to_me" and not row["paid"])
            i_owe = sum(float(row.get("remaining_amount") or row["amount"]) for row in rows if row["kind"] == "i_owe" and not row["paid"])
            fmt = lambda amount: f"{round(amount):,}".replace(",", " ")
            telegram_send(chat_id, f"💰 Balans: <b>{fmt(income-expense)} so‘m</b>\n⬆️ Kirim: {fmt(income)}\n⬇️ Chiqim: {fmt(expense)}\n🤝 Menga qarzdor: {fmt(to_me)}\n📌 Men qarzman: {fmt(i_owe)}")
        elif command == "/qarzlar":
            rows = db("GET", "records", params={"tg_id": f"eq.{user_id}", "paid": "eq.false", "kind": "in.(to_me,i_owe)", "order": "date,id"}) or []
            lines = [f"{'🟢 Menga' if row['kind']=='to_me' else '🔴 Men'} · {escape(row.get('note') or '')} · {row.get('remaining_amount') or row['amount']} so‘m · {row['date']}" for row in rows]
            telegram_send(chat_id, "\n".join(lines) or "Ochiq qarz yo‘q ✅")
        elif command in ("/kirim", "/chiqim"):
            amount = int(args[1])
            if amount <= 0:
                raise ValueError
            db("POST", "records", json={"tg_id": user_id, "kind": "in" if command == "/kirim" else "out", "amount": amount, "category": "Boshqa", "note": " ".join(args[2:]), "date": str(datetime.now(ZoneInfo("Asia/Tashkent")).date())})
            telegram_send(chat_id, "✅ Saqlandi.")
        elif command in ("/menga", "/qarzman"):
            due = date.fromisoformat(args[3]) if len(args) > 3 else datetime.now(ZoneInfo("Asia/Tashkent")).date()
            amount = int(args[2])
            if amount <= 0 or not args[1]:
                raise ValueError
            db("POST", "records", json={"tg_id": user_id, "kind": "to_me" if command == "/menga" else "i_owe", "amount": amount, "remaining_amount": amount, "category": "Qarz", "note": args[1], "date": str(due)})
            telegram_send(chat_id, "✅ Qarz saqlandi.")
        else:
            telegram_send(chat_id, help_text)
    except (IndexError, ValueError):
        telegram_send(chat_id, "Ma’lumot formati noto‘g‘ri.\n\n" + help_text)
    return {"ok": True}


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
    headers.update(kwargs.pop("headers", {}))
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
    category: str = Field(default="Boshqa", max_length=80)


class RecurringRecord(BaseModel):
    amount: int = Field(gt=0, le=9007199254740991)
    note: str = Field(default="", max_length=500)
    category: str = Field(default="Boshqa", max_length=80)
    frequency: Literal["weekly", "monthly"]
    next_date: date


class Budget(BaseModel):
    month: date
    category: str = Field(min_length=1, max_length=80)
    amount: int = Field(gt=0, le=9007199254740991)


class Repayment(BaseModel):
    amount: int = Field(gt=0, le=9007199254740991)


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
    payload = {**record.model_dump(mode="json"), "tg_id": uid}
    if record.kind in ("to_me", "i_owe"):
        payload["remaining_amount"] = record.amount
    db("POST", "records", headers={"Prefer": "return=representation"}, json=payload)
    return {"ok": True}


@app.put("/api/records/{record_id}")
def update(record_id: int, record: Record, uid: int = Depends(owner)):
    if record.kind in ("to_me", "i_owe") and not record.note.strip():
        raise HTTPException(422, "Qarz uchun ismni kiriting.")
    db("PATCH", "records", params={"id": f"eq.{record_id}", "tg_id": f"eq.{uid}", "kind": "in.(in,out)", "source_debt_id": "is.null"},
       json=record.model_dump(mode="json"))
    return {"ok": True}


@app.post("/api/records/{record_id}/settle")
def settle(record_id: int, uid: int = Depends(owner)):
    today = datetime.now(ZoneInfo("Asia/Tashkent")).date()
    db("POST", "rpc/settle_debt", json={"owner_id": uid, "debt_id": record_id, "payment_date": str(today)})
    return {"ok": True}


@app.post("/api/records/{record_id}/repay")
def repay(record_id: int, payment: Repayment, uid: int = Depends(owner)):
    today = datetime.now(ZoneInfo("Asia/Tashkent")).date()
    db("POST", "rpc/repay_debt", json={"owner_id": uid, "debt_id": record_id,
                                       "pay_amount": payment.amount, "payment_date": str(today)})
    return {"ok": True}


@app.delete("/api/records/{record_id}")
def delete(record_id: int, uid: int = Depends(owner)):
    db("DELETE", "records", params={"id": f"eq.{record_id}", "tg_id": f"eq.{uid}", "kind": "in.(in,out)", "source_debt_id": "is.null"})
    return {"ok": True}


@app.get("/api/recurring")
def recurring(uid: int = Depends(owner)):
    return db("GET", "recurring_records", params={"tg_id": f"eq.{uid}", "order": "next_date,id"})


@app.post("/api/recurring")
def add_recurring(item: RecurringRecord, uid: int = Depends(owner)):
    if not item.category.strip():
        raise HTTPException(422, "Toifani tanlang.")
    db("POST", "recurring_records", json={**item.model_dump(mode="json"), "tg_id": uid})
    return {"ok": True}


@app.patch("/api/recurring/{item_id}")
def toggle_recurring(item_id: int, active: bool, uid: int = Depends(owner)):
    db("PATCH", "recurring_records", params={"id": f"eq.{item_id}", "tg_id": f"eq.{uid}"}, json={"active": active})
    return {"ok": True}


@app.delete("/api/recurring/{item_id}")
def delete_recurring(item_id: int, uid: int = Depends(owner)):
    db("DELETE", "recurring_records", params={"id": f"eq.{item_id}", "tg_id": f"eq.{uid}"})
    return {"ok": True}


@app.get("/api/budgets")
def budgets(month: date, uid: int = Depends(owner)):
    first = month.replace(day=1)
    return db("GET", "monthly_budgets", params={"tg_id": f"eq.{uid}", "month": f"eq.{first}", "order": "category"})


@app.put("/api/budgets")
def set_budget(item: Budget, uid: int = Depends(owner)):
    if not item.category.strip():
        raise HTTPException(422, "Toifani kiriting.")
    first = item.month.replace(day=1)
    db("POST", "monthly_budgets", params={"on_conflict": "tg_id,month,category"},
       headers={"Prefer": "resolution=merge-duplicates"},
       json={"tg_id": uid, "month": str(first), "category": item.category.strip(), "amount": item.amount})
    return {"ok": True}


@app.post("/api/jobs/daily")
def daily_job(x_job_secret: str = Header(default="")):
    if not os.environ.get("JOB_SECRET") or not hmac.compare_digest(x_job_secret, os.environ["JOB_SECRET"]):
        raise HTTPException(401, "Ruxsat yo‘q.")
    today = datetime.now(ZoneInfo("Asia/Tashkent")).date()
    cutoff = datetime.now(ZoneInfo("Asia/Tashkent")) - timedelta(days=35)
    db("DELETE", "processed_telegram_updates", params={"created_at": f"lt.{cutoff.isoformat()}"})
    due = db("GET", "recurring_records", params={"active": "eq.true", "next_date": f"lte.{today}", "order": "next_date,id"}) or []
    for item in due:
        db("POST", "rpc/process_recurring_record", json={"recurring_id": item["id"], "run_date": str(today)})
    debts = db("GET", "records", params={"paid": "eq.false", "kind": "in.(to_me,i_owe)", "date": f"lte.{today + timedelta(days=1)}", "order": "date,id"}) or []
    by_user = {}
    for row in debts:
        by_user.setdefault(row["tg_id"], []).append(row)
    token = os.environ["BOT_TOKEN"]
    sent = 0
    for uid, rows in by_user.items():
        lines = ["🔔 <b>Qarz eslatmasi</b>"]
        for row in rows:
            late = (today - date.fromisoformat(row["date"])).days
            status = f"{late} kun kechikdi" if late > 0 else ("bugun" if late == 0 else "ertaga")
            label = "Menga to‘lashi kerak" if row["kind"] == "to_me" else "Men to‘lashim kerak"
            lines.append(f"{label}: {escape(row.get('note') or 'Ismsiz')} — {row.get('remaining_amount') or row['amount']} so‘m ({status})")
        response = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                                 json={"chat_id": uid, "text": "\n".join(lines), "parse_mode": "HTML"}, timeout=20)
        if response.ok:
            sent += 1
    return {"ok": True, "recurring_processed": len(due), "reminders_sent": sent}


@app.get("/config.js")
def config():
    from fastapi.responses import Response
    return Response("window.APP_CONFIG={server:true};", media_type="application/javascript")


app.mount("/", StaticFiles(directory=root / "web", html=True), name="web")
