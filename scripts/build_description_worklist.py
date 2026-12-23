"""Build data/descriptions/worklist.csv for the parallel description agents (see plan.md).

Reads the main YRP CSV, gives every row a Key (its ID, or a synthetic key when the ID is
blank), assigns shards round-robin, and attaches hints from earlier research sessions.

Usage: python scripts/build_description_worklist.py [--shards 10]
"""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN_CSV = ROOT / "data" / "YRP Data vehicle accidents 2023 - now.csv"
OUT_DIR = ROOT / "data" / "descriptions"
WORKLIST = OUT_DIR / "worklist.csv"

FACT_COLS = [
    "Date", "Time", "Main Street", "Main Street 2", "Municipality", "Age", "Age Group",
    "Gender", "Motorcycle", "Pedestrian", "Cyclist", "Mobility Scooter", "Single Vehicle",
]

NOTHING_FOUND = (
    "Earlier searches found NO coverage. Already tried: '<date> <street> <street> fatal', "
    "'<street> <municipality> fatal crash <month year>', exact-date phrasing, YRP X posts. "
    "Try new angles: nearby landmarks, 'dies in hospital' days later, Reddit, "
    "YorkRegion.com, local papers, police 'Major Collision' appeals."
)

# What earlier sessions (Dec 2026) already learned. Agents read these first.
HINTS = {
    "2023_35339": "Red Toyota Corolla and dark maroon Mercedes SUV collided ~6:30am; two Markham men in the Corolla died; Mercedes driver (woman) seriously hurt. https://www.newmarkettoday.ca/police-beat/driver-passenger-killed-in-morning-collision-in-stouffville-6458424",
    "2023_170962": "Pedestrian fatality per a Jan 2026 YorkRegion.com analysis of YRP road-safety data; no news article found yet.",
    "2023_183025": "Southbound motorcyclist (man in his 30s) collided with a pickup truck hauling a trailer that was exiting a private driveway onto Jane St, between Lloydtown-Aurora Rd and Davis Dr W.",
    "2023_238781": NOTHING_FOUND,
    "2023_269592": NOTHING_FOUND,
    "2023_307937": "Police release places it on Davis Drive near Centre St, 4:40am: Chevrolet sedan westbound crossed into eastbound lane, struck an embankment, flipped against a hydro pole and caught fire; lone occupant died, not identified. https://www.newmarkettoday.ca/police-beat/driver-killed-after-vehicle-flips-bursts-into-flames-on-davis-7480625",
    "2023_346748": NOTHING_FOUND,
    "2023_356007": "14-year-old boy (CSV age corrected 17->14): had been in the Canada's Wonderland parking lot, a YRP paid-duty officer exited a cruiser and followed him, he crossed a berm onto Jane St and was struck by vehicles (likely SIU case).",
    "2024_20632": "White Hyundai Elantra and white Ford Explorer on Yonge St near Kirk Dr (sources say Richmond Hill or Markham); 35-year-old Hyundai driver died, woman passenger seriously hurt. https://www.newmarkettoday.ca/police-beat/driver-35-killed-in-two-vehicle-collision-in-richmond-hill-8144115",
    "2024_65346": "Dump truck and van collided at Highway 404 / Queensville Sideroad ~1:30pm; adult male died. https://www.newmarkettoday.ca/police-beat/man-killed-in-highway-404-collision-between-dump-truck-and-van-8387598",
    "2024_175248": "Collision involving a Zum transit bus at Highway 7 / Pine Valley Dr ~6:55pm; r/Vaughan thread says victim over 80 died. Unknown whether victim was pedestrian or vehicle occupant - try to establish this.",
    "2025_35158": "Police release: black Honda Civic northbound on Kennedy Rd struck a pedestrian crossing west to east near Kennedy Rd / Denison St at 5:49pm; pedestrian later died. https://www.newmarkettoday.ca/police-beat/pedestrian-in-life-threatening-condition-after-being-struck-in-markham-10161346",
    "2025_49725": "Youth (boy) riding a sled towed behind a pickup truck near Sassafras Circle / Sugarforest Dr ~9:50pm; 17-year-old driver charged with dangerous driving causing death. https://www.cp24.com/local/york/2025/02/28/teen-charged-after-youth-dies-while-being-towed-on-sled-by-pickup-truck-police/",
    "2025_133978": NOTHING_FOUND,
    "2025_160689": NOTHING_FOUND + " Victoria Day Monday 2025.",
    "2025_184610": "Motorcyclist collided with a transit bus at Jane St / Ahmadiyya Ave ~12:56pm Saturday; off-duty nurse gave first aid; died en route to hospital. https://www.barrietoday.com/police-beat/deadly-weekend-crashes-have-york-police-searching-for-witnesses-10782480",
    "2025_185865": "Volkswagen SUV and BMW SUV collided at Jane St / 16th Sideroad 2:16pm; 93-year-old VW passenger died, 95-year-old VW driver seriously hurt, 5 BMW occupants injured. Gender not in sources (CSV says Male). https://www.newmarkettoday.ca/police-beat/2-deaths-multiple-serious-injuries-occur-in-deadly-weekend-on-york-region-roads-10781029",
    "2025_303137": "IN SCOPE (decided). Vehicle drove into First Roots Early Education Academy daycare near Yonge St / Nottingham Dr ~3pm; 1.5-year-old boy died, children and staff hurt; driver in his 70s charged with dangerous driving causing death; police say not deliberate. https://www.cp24.com/local/york/2025/09/11/driver-charged-in-richmond-hill-daycare-crash-that-left-toddler-dead-another-child-critically-injured/",
    "2025_357297": NOTHING_FOUND,
    "2025_374224": NOTHING_FOUND,
    "2026_40911": "White Dodge work van and blue Toyota RAV4 at Woodbine Ave / Highway 407 eastbound off-ramp 2:15pm; woman in her 60s died. https://yrp.ca.evidence.com/axon/community-request/public/26-40911 | https://www.cp24.com/local/york/2026/02/03/woman-dead-after-two-vehicle-collision-in-markham/",
    "2026_56278": "Woman pedestrian struck ~2:30am on Goulding Ave south of Wellington St E; driver remained. https://www.cp24.com/local/toronto/2026/02/16/pedestrian-struck-and-killed-in-aurora-york-regional-police-say/",
    "2026_80978": "SUV and motorcycle collided at Highway 7 E / Bayview Ave ~1pm; motorcyclist taken to trauma centre with life-threatening injuries (later died). https://www.newmarkettoday.ca/police-beat/motorcyclist-critically-injured-in-richmond-hill-collision-11977601",
    "2026_140789": "Single vehicle with five teens westbound on Doane Rd left the roadway near Leslie St ~12:30am, went down an embankment into a pond; one teen died. https://www.yrp.ca/news/appeal-witnesses-after-fatal-collision-east-gwillimbury",
    "2026_292027": "Pedestrian (64-year-old woman) struck at Davis Dr / Parkside Dr ~7:20pm; 22-year-old driver charged with dangerous operation causing death. https://www.yrp.ca/node/847 | https://www.cp24.com/local/york/2026/08/25/driver-charged-in-fatal-pedestrian-involved-collision-in-newmarket-police/",
    "2026_323147": "Yellow vintage sport coupe struck a black SUV at Jane St / Brandon Gate Dr ~7:40pm; 34-year-old coupe passenger died; others hospitalized. https://www.yrp.ca/news/fatal-motor-vehicle-collision-vaughan",
    "2026_327172": "32-year-old woman crossing the street at Major Mackenzie Dr E / Spadina Rd ~7:45am was struck; driver remained. https://www.cbc.ca/news/canada/toronto/fatal-pedestrian-struck-richmond-hill-york-police-9.7364993",
    "2026_341272": "Hit-and-run: 60-year-old woman walking northbound on Pine Valley Dr north of Major Mackenzie ~8:30pm, struck by a northbound vehicle that fled; found two days later; 41-year-old man charged with failure to stop. https://www.yrp.ca/news/fatal-hit-and-run-collison-vaughan | https://www.cp24.com/local/york/2026/10/07/woman-killed-in-vaughan-hit-and-run-was-live-in-caregiver-on-her-way-to-work-police/",
    "2026_359712": "White sedan eastbound on Davis Dr collided with a blue pickup at Jane St ~4:38am and caught fire; 20-year-old sedan driver died. CBC says 3 vehicles and a Tesla caught fire - sources conflict. https://www.yrp.ca/news/fatal-collision-king-0 | https://www.cbc.ca/lite/story/9.7391279",
    "2026_363548": NOTHING_FOUND,
    "2026_365975": "Silver sedan struck a deer at Ravenshoe Rd / Miles Rd ~6:50pm; the deer was thrown into an oncoming black pickup, whose driver (a man) died. https://georginapost.com/2026/10/28/pickup-driver-killed-after-deer-struck-by-car-goes-airborne/ | https://www.cbc.ca/news/canada/toronto/airborne-deer-kills-pickup-truck-driver-georgina-9.7399963",
    "2026_367394": "27-year-old man struck by two vehicles on Yonge St near Tower Hill Rd / north of Jefferson Forest Dr in the evening; one driver fled (red Lexus RX); arrest reported Dec 2026. https://www.cp24.com/local/york/2026/10/29/pedestrian-killed-in-richmond-hill-hit-and-run-1-motorist-outstanding/ | https://www.cp24.com/local/york/2026/11/27/police-release-image-of-vehicle-in-fatal-richmond-hit-and-run/",
    "2026_370708": "83-year-old woman pedestrian struck at 16th Ave / Markham Rd ~5:40pm Oct 31; driver remained. https://www.auroratoday.ca/police-beat/woman-dies-after-being-struck-by-vehicle-in-markham-12969962",
    "2026_375062": "20-year-old woman pedestrian struck at Davis Dr / Bathurst St ~6pm; driver remained, no charges. Case 26-375062. https://www.yrp.ca/news/pedestrian-fatally-struck-newmarket",
    "2026_383983": "80-year-old man pedestrian struck at Warren Bradley St / Stonebridge Dr ~5:15pm; driver remained; later died. https://www.yrp.ca/news/pedestrian-struck-markham-0 | https://www.auroratoday.ca/police-beat/pedestrian-80-remains-in-life-threatening-condition-after-markham-collision-13014804",
    "2026_407130": "Two-vehicle collision near McNaughton Rd / Keele St just after 9am; adult female driver died; other driver minor injuries, a third person seriously hurt. https://www.cp24.com/local/york/2026/12/03/3-hospitalized-following-vaughan-crash-roads-in-area-closed/",
    "2026_427126": "Police say Aspenwood Dr / Yonge St (CSV says Bristol Rd). 71-year-old man pedestrian struck by a westbound vehicle, then struck again by an eastbound vehicle whose driver fled (silver 2016 Mazda CX-5). https://www.yrp.ca/news/fatal-fail-remain-collision-involving-pedestrian-newmarket",
}


def row_key(r):
    if r["ID"].strip():
        return r["ID"].strip()
    d = r["Date"].split("/")
    return f"NOID_{d[2]}-{int(d[0]):02d}-{int(d[1]):02d}_{r['Time'].replace(':', '').zfill(4)}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", type=int, default=10)
    args = ap.parse_args()

    with open(MAIN_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    keys = [row_key(r) for r in rows]
    assert len(keys) == len(set(keys)), "duplicate keys"
    unknown = set(HINTS) - set(keys)
    assert not unknown, f"hints for keys not in CSV: {unknown}"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(WORKLIST, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Key", "Shard"] + FACT_COLS + ["Hints"])
        for i, (k, r) in enumerate(zip(keys, rows)):
            w.writerow([k, f"{i % args.shards + 1:02d}"] + [r[c] for c in FACT_COLS] + [HINTS.get(k, "")])

    print(f"{len(rows)} rows, {args.shards} shards, {sum(k in HINTS for k in keys)} with hints -> {WORKLIST}")


if __name__ == "__main__":
    main()
