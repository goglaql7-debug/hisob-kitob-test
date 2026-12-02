"""Har kuni GitHub Actions orqali ishga tushadi: muddati yaqin/o'tgan qarzlarni eslatadi."""
from datetime import date, timedelta
from collections import defaultdict
from common import *

limit = today() + timedelta(days=1)
rows = db_get(f"paid=eq.false&kind=in.(to_me,i_owe)&date=lte.{limit}&order=date,id")
by = defaultdict(list)
for r in rows: by[r["tg_id"]].append(r)
for uid, L in by.items():
    if not uid: continue
    out = ["🔔 <b>Bugungi eslatmalar</b>"]
    for r in L:
        late = (today() - date.fromisoformat(r["date"])).days
        st = f"{late} kun kechikdi" if late > 0 else ("bugun" if late == 0 else "ertaga")
        who = "🟢 Menga to‘lashi kerak" if r["kind"] == "to_me" else "🔴 Men to‘lashim kerak"
        out.append(f"{who}: {escape(r['note'] or '')} — {fmt(r['amount'])} so‘m ({st})")
    try:
        message = ""
        for line in out:
            if len(message) + len(line) > 3800:
                send(uid, message.rstrip())
                message = ""
            message += line + "\n"
        if message:
            send(uid, message.rstrip())
    except requests.HTTPError as error:
        if error.response.status_code != 403:
            raise
