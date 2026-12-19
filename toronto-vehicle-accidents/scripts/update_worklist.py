"""Refresh data/research_worklist.csv: mark each row's research status from the 2016 CSV.

Status: done = Gender, Mobility Scooter and Single Vehicle all filled; partial = some filled;
searched-no-info = in data/searched_no_info.csv (searched, nothing found); todo = nothing yet.
Usage: python scripts/update_worklist.py
"""
import csv
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "data"
FIELDS = ("Gender", "Mobility Scooter", "Single Vehicle")


def rd(p):
    return list(csv.DictReader(open(p, newline="", encoding="utf-8-sig"))) if p.exists() else []


def filled(v):
    return any(x.strip() not in ("", "NA") for x in v.split(","))


data = {r["ID"]: r for r in rd(D / "Toronto fatal collisions 2016 - now.csv")}
searched = {r["ID"] for r in rd(D / "searched_no_info.csv")}
work = rd(D / "research_worklist.csv")
# Add collisions that arrived in a data refresh since the worklist was built.
known = {w["ID"] for w in work}
for i, r in data.items():
    if i not in known:
        search = f'{r["Date"]},{r["Time"]},{r["Main Street"]},{r["Main Street 2"]}, {r["Age"]} fatal'
        work.append({"ID": i, "Search": search, "Done": ""})
work.sort(key=lambda w: w["ID"], reverse=True)
counts = {}
for w in work:
    n = sum(filled(data[w["ID"]][f]) for f in FIELDS) if w["ID"] in data else 0
    w["Done"] = "done" if n == 3 else "partial" if n else "searched-no-info" if w["ID"] in searched else "todo"
    counts[w["Done"]] = counts.get(w["Done"], 0) + 1
with open(D / "research_worklist.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["ID", "Search", "Done"])
    w.writeheader()
    w.writerows(work)
print(counts)
