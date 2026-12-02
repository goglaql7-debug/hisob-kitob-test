import os, requests
from datetime import datetime
from zoneinfo import ZoneInfo
from html import escape

def today(): return datetime.now(ZoneInfo("Asia/Tashkent")).date()
SB = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/records"
KEY = os.environ["SUPABASE_SERVICE_KEY"]
TOKEN = os.environ["BOT_TOKEN"]
H = {"apikey": KEY, "Authorization": "Bearer " + KEY, "Content-Type": "application/json"}

def fmt(n): return f"{round(float(n)):,}".replace(",", " ")
def db_get(q):
    rows = []
    offset = 0
    while True:
        response = requests.get(f"{SB}?{q}", params={"limit": 500, "offset": offset}, headers=H, timeout=20)
        response.raise_for_status()
        page = response.json()
        if not page:
            return rows
        rows.extend(page)
        offset += len(page)
def db_add(**r):
    if not 0 < r["amount"] <= 9007199254740991:
        raise ValueError("Summa")
    requests.post(SB, headers=H, json=r, timeout=20).raise_for_status()
def send(chat, text, markup=None):
    d = {"chat_id": chat, "text": text, "parse_mode": "HTML"}
    if markup: d["reply_markup"] = markup
    requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage", json=d, timeout=20).raise_for_status()
def summary(uid):
    rows = db_get(f"tg_id=eq.{uid}&order=id")
    i = sum(float(r["amount"]) for r in rows if r["kind"] == "in")
    o = sum(float(r["amount"]) for r in rows if r["kind"] == "out")
    tm = sum(float(r["amount"]) for r in rows if r["kind"] == "to_me" and not r["paid"])
    io = sum(float(r["amount"]) for r in rows if r["kind"] == "i_owe" and not r["paid"])
    return i, o, tm, io, rows
