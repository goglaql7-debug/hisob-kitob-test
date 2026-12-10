"""Telegram bot (long polling). Istalgan serverda yoki kompyuteringizda ishlaydi: python bot/bot.py"""
import os, time, requests
from datetime import date, timedelta
import re
from common import *

WEBAPP = os.environ.get("WEBAPP_URL", "")
HELP = ("/balans - hisob holati\n/qarzlar - ochiq qarzlar\n"
        "/kirim 500000 izoh\n/chiqim 200000 izoh\n"
        "/menga Ism 500000 2026-12-20 - menga qarz\n/qarzman Ism 500000 2026-12-20 - men qarzman")

MENU = {"keyboard":[[{"text":"Balans"},{"text":"Kirim"},{"text":"Chiqim"}],[{"text":"Qarzlar"},{"text":"Haftalik hisobot"},{"text":"Oylik hisobot"}]],"resize_keyboard":True}
VOICE_ALLOWED = set()
def handle(m):
    if m.get("chat", {}).get("type") != "private":
        return
    chat, uid, txt = m["chat"]["id"], m["from"]["id"], (m.get("text") or "").strip()
    txt = {"Balans":"/balans","Qarzlar":"/qarzlar","Haftalik hisobot":"/hafta","Oylik hisobot":"/oy"}.get(txt,txt)
    match = re.fullmatch(r"(kirim|chiqim)\s+([0-9]+)(?:\s+(.*))?", txt, re.I)
    if match:
        txt = "/" + txt
    if m.get("voice"):
        send(chat, "Ovozli xabarni Google Gemini orqali matnga aylantirish uchun /ovoz buyrug‘i bilan rozilik bildiring, keyin ovozni qayta yuboring.")
        if uid not in VOICE_ALLOWED:
            return
        try:
            from voice import transcribe
            transcript = transcribe(m["voice"])
            send(chat, "Aniqlangan matn: "+escape(transcript)+"\nTasdiqlash uchun kirim yoki chiqim va summani matn ko‘rinishida yuboring.")
        except Exception:
            send(chat, "Ovozli xizmat ishlamadi. Matn orqali kiriting.")
        return
    if txt == "/ovoz":
        VOICE_ALLOWED.add(uid)
        send(chat, "Rozilik qabul qilindi. Ovozli xabar yuboring. /ovoz_off orqali bekor qiling.")
        return
    if txt == "/ovoz_off":
        VOICE_ALLOWED.discard(uid)
        send(chat, "Ovozli xizmat o‘chirildi.")
        return
    p = txt.split(); cmd = p[0].split("@")[0].lower() if p else ""
    try:
        if cmd == "/start":
            mk = {"inline_keyboard": [[{"text": "📱 Ilovani ochish", "web_app": {"url": WEBAPP}}]]} if WEBAPP else None
            send(chat, "FinTrack — moliyaviy yordamchingiz.\n\n" + HELP, MENU)
            if mk: send(chat, "Mini App", mk)
        elif cmd in ("/hafta", "/oy"):
            _, _, _, _, rows = summary(uid)
            start = today() - timedelta(days=6) if cmd == "/hafta" else today().replace(day=1)
            i = sum(float(r["amount"]) for r in rows if r["kind"] == "in" and str(start) <= r["date"] <= str(today()))
            o = sum(float(r["amount"]) for r in rows if r["kind"] == "out" and str(start) <= r["date"] <= str(today()))
            send(chat, f"<b>Hisobot: {start} — {today()}</b>\nKirim: {fmt(i)}\nChiqim: {fmt(o)}\nFarq: {fmt(i-o)}")
        elif txt in ("Kirim", "Chiqim"):
            send(chat, f"Namuna: {txt.lower()} 25000 izoh")
        elif cmd == "/admin":
            admins = {x.strip() for x in os.environ.get("ADMIN_IDS","").split(",")}
            if str(uid) not in admins:
                send(chat, "Ruxsat yo‘q.")
                return
            rows = db_get("select=tg_id,date&order=id")
            users = {r["tg_id"] for r in rows}
            start = str(today() - timedelta(days=6))
            active = {r["tg_id"] for r in rows if start <= r["date"] <= str(today())}
            send(chat, f"<b>Statistika</b>\nYozuv kiritgan foydalanuvchilar: {len(users)}\n7 kunlik faol: {len(active)}\nJami yozuvlar: {len(rows)}")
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
            send(chat, HELP)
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
