"""Build the Toronto fatal-collisions CSV from the City of Toronto KSI open dataset.

Source: City of Toronto Open Data, "Motor Vehicle Collisions involving Killed or
Seriously Injured Persons" (Toronto Police Service data, refreshed daily).
https://open.toronto.ca/dataset/motor-vehicle-collisions-involving-killed-or-seriously-injured-persons/

The file is person-level. This script keeps rows with injury == 'Fatal', collapses
them to one row per collision, and writes the same column schema as the York Region
CSV so the analysis notebook can be reused. Gender, Single Vehicle and Mobility
Scooter are not published and are written as NA (research from news coverage).

Usage: python scripts/fetch_fatal_collisions.py
"""
import csv
import io
import json
import math
import urllib.request
from collections import OrderedDict
from datetime import date, datetime, time, timedelta
from pathlib import Path

PACKAGE_URL = (
    "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show"
    "?id=motor-vehicle-collisions-involving-killed-or-seriously-injured-persons"
)
USER_AGENT = "toronto-fatal-collisions-research/1.0"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUT_PATH = DATA_DIR / "Toronto fatal collisions 2006 - now.csv"
OUT_PATH_2016 = DATA_DIR / "Toronto fatal collisions 2016 - now.csv"
OVERRIDES_PATH = DATA_DIR / "overrides.csv"    # ID,Field,Value,Note - manual fixes from news research
EXCLUSIONS_PATH = DATA_DIR / "exclusions.csv"  # ID,Reason - collisions with no motor vehicle
ADDITIONS_PATH = DATA_DIR / "manual_additions.csv"  # COLUMNS + Note - news-reported deaths not yet in city data
COLUMNS = ["ID", "Date", "Time", "Main Street", "Main Street 2", "Municipality", "Intersection",
           "Motorcycle", "Age", "Gender", "Mobility Scooter", "Pedestrian", "Single Vehicle",
           "Night", "Cyclist"]


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}))


def ksi_csv_url():
    pkg = json.load(get(PACKAGE_URL))["result"]
    for r in pkg["resources"]:
        if r["name"] == "Motor Vehicle Collisions with KSI Data - 4326.csv":
            return r["url"]
    raise RuntimeError("KSI 4326 CSV resource not found")


def yn(b):
    return "Y" if b else "N"


INTERSECTION_TYPES = ("at intersection", "intersection-related", "four-way", "t intersection", "y intersection")


def intersection_flag(accloc):
    """Y/N from the police 'accloc' field; NA when it is blank (many older records)."""
    a = accloc.strip().lower()
    if not a:
        return "NA"
    return yn(a in INTERSECTION_TYPES)


TORONTO_LAT, TORONTO_LON = 43.6532, -79.3832


def _nth_weekday(year, month, weekday, n):
    """n-th (1-based) weekday of a month; n=-1 means the last one. weekday: Mon=0..Sun=6."""
    if n > 0:
        d = date(year, month, 1)
        d += timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))
        return d
    d = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def utc_offset_hours(dt):
    """Ontario offset from UTC for a local clock time (no tz database needed).
    DST: 2nd Sun Mar -> 1st Sun Nov from 2007; 1st Sun Apr -> last Sun Oct before that.
    Both changes happen at 02:00 local."""
    y = dt.year
    if y >= 2007:
        start = datetime.combine(_nth_weekday(y, 3, 6, 2), time(2))
        end = datetime.combine(_nth_weekday(y, 11, 6, 1), time(2))
    else:
        start = datetime.combine(_nth_weekday(y, 4, 6, 1), time(2))
        end = datetime.combine(_nth_weekday(y, 10, 6, -1), time(2))
    return -4 if start <= dt < end else -5


def sunrise_sunset_utc_minutes(d):
    """NOAA sunrise equation: (sunrise, sunset) in minutes after 00:00 UTC on date d,
    for Toronto, using the standard 90.833 degree zenith (includes refraction)."""
    n = d.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                       - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
            - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
            - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    lat = math.radians(TORONTO_LAT)
    cos_ha = (math.cos(math.radians(90.833)) / (math.cos(lat) * math.cos(decl))
              - math.tan(lat) * math.tan(decl))
    ha = math.degrees(math.acos(max(-1, min(1, cos_ha))))
    solar_noon = 720 - 4 * TORONTO_LON - eqtime
    return solar_noon - 4 * ha, solar_noon + 4 * ha


def night_flag(dt):
    """Y when the collision time falls between sunset and sunrise in Toronto, else N."""
    utc = dt - timedelta(hours=utc_offset_hours(dt))
    minutes = utc.hour * 60 + utc.minute
    # Compare against the sun times of the UTC date and its neighbours (the local evening can
    # fall on the next UTC date).
    for shift in (-1, 0, 1):
        sr, ss = sunrise_sunset_utc_minutes(utc.date() + timedelta(days=shift))
        m = minutes - shift * 1440
        if sr <= m < ss:
            return "N"
    return "Y"


def build_rows(person_rows):
    collisions = OrderedDict()
    for p in person_rows:
        if p["injury"] != "Fatal":
            continue
        collisions.setdefault(p["collision_id"], []).append(p)
    out = []
    for cid, victims in collisions.items():
        p = victims[0]
        dt = datetime.fromisoformat(p["accdate"])
        users = {v["road_user"] for v in victims}
        out.append({
            "ID": cid.replace(":", "_"),
            "Date": f"{dt.month}/{dt.day}/{dt.year}",
            "Time": f"{dt.hour}:{dt.minute:02d}",
            "Main Street": p["stname1"].title(),
            "Main Street 2": p["stname2"].title(),
            "Municipality": p["neighbourhood"],
            "Intersection": intersection_flag(p["accloc"]),
            "Motorcycle": yn("motorcyclist" in users),
            "Age": ", ".join(v["invage"] or "NA" for v in victims),
            "Gender": ", ".join("NA" for _ in victims),
            "Mobility Scooter": "NA",
            "Pedestrian": yn("pedestrian" in users),
            "Single Vehicle": "NA",
            "Night": night_flag(dt),
            "Cyclist": yn("cyclist" in users),
        })
    return out


def read_csv(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _street_keys(row):
    """First word of each street name, lowercased ('Queen St W' -> 'queen'); house numbers skipped."""
    keys = set()
    for s in (row["Main Street"], row["Main Street 2"]):
        words = [w for w in s.lower().split() if not w.isdigit()]
        if words:
            keys.add(words[0])
    return keys


def add_manual_rows(rows):
    """Append provisional rows from manual_additions.csv. A manual row is skipped (with a
    message) once the city data has a collision on the same date sharing a street name,
    so it can then be deleted from manual_additions.csv."""
    for m in read_csv(ADDITIONS_PATH):
        match = next((r for r in rows if r["Date"] == m["Date"] and _street_keys(r) & _street_keys(m)), None)
        if match:
            print(f"manual addition {m['ID']} now in city data as {match['ID']}; remove it from manual_additions.csv")
            continue
        rows.append({c: m[c] for c in COLUMNS})
    return rows


def apply_manual_fixes(rows):
    """Drop rows listed in exclusions.csv, then apply cell fixes from overrides.csv."""
    excluded = {r["ID"] for r in read_csv(EXCLUSIONS_PATH)}
    rows = [r for r in rows if r["ID"] not in excluded]
    by_id = {r["ID"]: r for r in rows}
    for o in read_csv(OVERRIDES_PATH):
        if o["Field"] not in COLUMNS:
            raise ValueError(f"overrides.csv: unknown field {o['Field']!r}")
        row = by_id.get(o["ID"])
        if row is None:
            print(f"warning: override for {o['ID']} not found in data")
            continue
        row[o["Field"]] = o["Value"]
    return rows


def write_rows(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)


def main():
    text = get(ksi_csv_url()).read().decode("utf-8-sig")
    rows = apply_manual_fixes(add_manual_rows(build_rows(csv.DictReader(io.StringIO(text)))))
    rows.sort(key=lambda r: datetime.strptime(r["Date"], "%m/%d/%Y"))
    write_rows(OUT_PATH, rows)
    print(f"Wrote {len(rows)} fatal collisions to {OUT_PATH}")
    rows_2016 = [r for r in rows if int(r["Date"].split("/")[-1]) >= 2016]
    write_rows(OUT_PATH_2016, rows_2016)
    print(f"Wrote {len(rows_2016)} fatal collisions (2016 onward) to {OUT_PATH_2016}")


if __name__ == "__main__":
    main()
