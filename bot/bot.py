"""Telegram bot (long polling). Istalgan serverda yoki kompyuteringizda ishlaydi: python bot/bot.py"""
import os, time, requests, re
from decimal import Decimal
from datetime import date
from common import *

WEBAPP = os.environ.get("WEBAPP_URL", "")
HELP = ("/balans - hisob holati\n/qarzlar - ochiq qarzlar\n"
        "/kirim 500000 izoh\n/chiqim 200000 izoh\n"
        "/menga Ism 500000 2026-12-20 - menga qarz\n/qarzman Ism 500000 2026-12-20 - men qarzman")

def track_user(uid):
    url = SB.rsplit("/", 1)[0] + "/bot_users"
    response = requests.post(url, headers={**H, "Prefer": "resolution=merge-duplicates"}, json={"tg_id": uid, "last_seen": datetime.now(ZoneInfo("UTC")).isoformat()}, timeout=10)
    response.raise_for_status()

def handle(m):
    if m.get("chat", {}).get("type") != "private":
        return
    chat, uid, txt = m["chat"]["id"], m["from"]["id"], (m.get("text") or "").strip()
    p = txt.split(); cmd = p[0].split("@")[0].lower() if p else ""
    try:
        track_user(uid)
    except requests.RequestException:
        print("Analytics unavailable", flush=True)
    try:
        if cmd == "/admin":
            if str(uid) not in {x.strip() for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}:
                send(chat, "Bu bo‘lim faqat administrator uchun.")
                return
            response = requests.post(SB.rsplit("/", 1)[0] + "/rpc/bot_stats", headers=H, json={}, timeout=15)
            response.raise_for_status()
            stats = response.json()
            send(chat, "FinTrack statistikasi\n" + "\n".join(f"{label}: {stats[key]}" for key, label in [("known_users","Ma’lum foydalanuvchilar"),("active_today","Bugun faol"),("active_7d","7 kun"),("active_30d","30 kun"),("record_users","Hisob yuritganlar"),("records","Yozuvlar")]))
        elif cmd == "/start":
            mk = {"inline_keyboard": [[{"text": "📱 Ilovani ochish", "web_app": {"url": WEBAPP}}]]} if WEBAPP else None
            send(chat, "Salom! Hisob-kitob botiga xush kelibsiz.\n\n" + HELP, mk)
        elif cmd == "/balans":
            i, o, tm, io, _ = summary(uid)
            send(chat, f"💰 Balans: <b>{fmt(i-o)}</b> so‘m\n⬆️ Kirim: {fmt(i)}\n⬇️ Chiqim: {fmt(o)}\n"
                       f"🤝 Menga qarzdor: {fmt(tm)}\n📌 Mening qarzim: {fmt(io)}")
        elif cmd == "/qarzlar":
            _, _, _, _, rows = summary(uid)
            L = [f"{'🟢 menga' if r['kind']=='to_me' else '🔴 men'} · {escape(r['note'] or '')} · {fmt(r['amount'])} · {r['date']}"
                 for r in sorted(rows, key=lambda r: r["date"]) if r["kind"] in ("to_me", "i_owe") and not r["paid"]]
            send(chat, "\n".join(L) or "Ochiq qarz yo‘q ✅")
        elif cmd in ("/kirim", "/chiqim"):
            db_add(tg_id=uid, kind="in" if cmd == "/kirim" else "out", amount=int(p[1]),
                   note=" ".join(p[2:]), date=str(today()), paid=False)
            send(chat, "✅ Saqlandi")
        elif cmd in ("/menga", "/qarzman"):
            due = p[3] if len(p) > 3 else str(today())
            db_add(tg_id=uid, kind="to_me" if cmd == "/menga" else "i_owe", amount=int(p[2]),
                   note=p[1], date=date.fromisoformat(due).isoformat(), paid=False)
            send(chat, "✅ Qarz saqlandi")
        else:
            match = re.fullmatch(r"(kirim|chiqim)\s+(\d{1,15}(?:[.,]\d{1,3})?)\s*(ming|mln|million)?\s*(.*)", txt, re.IGNORECASE)
            if match:
                kind, number, unit, note = match.groups()
                amount = Decimal(number.replace(",", ".")) * {"ming": 1000, "mln": 1000000, "million": 1000000, "": 1}[(unit or "").lower()]
                if amount != amount.to_integral_value():
                    raise ValueError("Summa")
                db_add(tg_id=uid, kind="in" if kind.lower()=="kirim" else "out", amount=int(amount), note=note, date=str(today()), paid=False)
                send(chat, f"✅ Saqlandi: {fmt(amount)} so‘m")
            else:
                send(chat, HELP + "\n\nOddiy matn: chiqim 25 ming transport")
    except (IndexError, ValueError):
        send(chat, "Format noto‘g‘ri. Namuna:\n" + HELP)

def setup_menu():
    if not WEBAPP.startswith("https://"):
        raise ValueError("WEBAPP_URL HTTPS manzil bo‘lishi kerak")
    settings = {
        "setChatMenuButton": {"menu_button": {"type": "web_app", "text": "Hisob-kitob", "web_app": {"url": WEBAPP}}},
        "setMyCommands": {"commands": [
            {"command": cmd, "description": desc} for cmd, desc in [
                ("start","Ilovani ochish"),("balans","Balansni ko‘rish"),("qarzlar","Ochiq qarzlar"),
                ("kirim","Kirim qo‘shish"),("chiqim","Chiqim qo‘shish"),
                ("menga","Berilgan qarz"),("qarzman","Olingan qarz")]]}
    }
    for method, payload in settings.items():
        response = requests.post(f"https://api.telegram.org/bot{TOKEN}/{method}", json=payload, timeout=20)
        if not response.ok:
            raise RuntimeError(f"{method} bajarilmadi ({response.status_code})")

def main():
    setup_menu()
    off = 0
    while True:
        try:
            r = requests.get(f"https://api.telegram.org/bot{TOKEN}/getUpdates",
                             params={"offset": off, "timeout": 30}, timeout=40).json()
            if not r.get("ok"):
                raise RuntimeError("Telegram polling failed")
            for u in r.get("result", []):
                off = u["update_id"] + 1
                if "message" in u: handle(u["message"])
        except Exception as e:
            print(type(e).__name__, flush=True); time.sleep(5)

if __name__ == "__main__": main()
