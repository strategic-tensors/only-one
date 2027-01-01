#!/usr/bin/env python3
"""Generate the sample data. Synthetic and seeded, so the numbers in the README never move.
usage: python scripts/make_data.py   (run from the repo root)"""
import csv
import datetime
import random

AS_OF = datetime.date(2026, 12, 1)
rnd = random.Random(1)


def days_ago(lo, hi):
    return (AS_OF - datetime.timedelta(days=rnd.randint(lo, hi))).isoformat()


rows = []
for i in range(1, 2001):
    status = rnd.choices(["lead", "trial", "active", "paused", "churned"], [22, 8, 49, 6, 15])[0]
    plan, last_paid, last_order = "none", "", ""
    if status == "trial":
        plan = "trial"
        last_order = days_ago(1, 29) if rnd.random() < 0.5 else days_ago(31, 60)
    elif status == "active":
        plan = rnd.choices(["monthly", "annual"], [70, 30])[0]
        last_paid = days_ago(1, 88) if rnd.random() < 0.92 else days_ago(95, 200)
        last_order = days_ago(1, 29) if rnd.random() < 0.80 else days_ago(31, 90)
    elif status == "paused":
        plan = "monthly"
        last_paid = days_ago(40, 88) if rnd.random() < 0.25 else days_ago(95, 300)
        last_order = days_ago(45, 200)
    elif status == "churned":
        last_paid, last_order = days_ago(120, 700), days_ago(120, 700)
    ticket_odds = {"lead": 0.05, "trial": 0.20, "active": 0.30, "paused": 0.15, "churned": 0.10}[status]
    news_odds = {"lead": 0.70, "trial": 0.60, "active": 0.52, "paused": 0.45, "churned": 0.40}[status]
    rows.append({
        "id": f"P{i:04d}",
        "joined": days_ago(5, 1400),
        "status": status,
        "plan": plan,
        "last_paid": last_paid,
        "last_order": last_order,
        "newsletter": "yes" if rnd.random() < news_odds else "no",
        "tickets": rnd.randint(1, 3) if rnd.random() < ticket_odds else 0,
    })
for i in range(1, 13):
    rows.append({"id": f"S{i:04d}", "joined": days_ago(200, 1400), "status": "supplier", "plan": "none",
                 "last_paid": "", "last_order": "", "newsletter": "no", "tickets": 0})

with open("data/parties.csv", "w", newline="", encoding="utf-8") as fh:
    writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print(f"wrote data/parties.csv with {len(rows)} rows")
