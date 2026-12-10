"""Run once daily at 08:00 Asia/Tashkent using a scheduler."""
from datetime import timedelta
from collections import defaultdict
from common import db_get, today, fmt, send
import requests

def main():
    day = today() - timedelta(days=1)
    rows = db_get("select=tg_id,kind,amount,date&order=id")
    totals = defaultdict(lambda: [0, 0])
    for row in rows:
        total = totals[row["tg_id"]]
        if row["date"] == str(day) and row["kind"] in ("in", "out"):
            total[int(row["kind"] == "out")] += float(row["amount"])
    for uid, (income, expense) in totals.items():
        try:
            send(uid, f"<b>Kecha: {day}</b>\nKirim: {fmt(income)} so‘m\nChiqim: {fmt(expense)} so‘m\nFarq: {fmt(income-expense)} so‘m")
        except requests.RequestException as exc:
            print(type(exc).__name__, flush=True)

if __name__ == "__main__":
    main()
