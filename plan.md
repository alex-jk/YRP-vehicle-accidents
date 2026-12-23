# Agent plan: research incident descriptions

You are one of several agents working in parallel. Each agent handles one **shard** of the
fatal-collision worklist. Your prompt tells you your shard number (for example `03`).

## Goal

For every incident in your shard, write a short factual description of **how the collision
happened**. The descriptions will be used for text analysis and topic modelling, to find
patterns such as left turns, running a stop sign, a pedestrian crossing mid-block, a driver
losing control, or a vehicle mounting the sidewalk. Wording that is consistent and focused on
the mechanism matters more than detail.

## Input

`data/descriptions/worklist.csv`. Use only the rows where `Shard` equals your shard number.

| Column | Meaning |
|---|---|
| `Key` | The incident ID. Copy it exactly into your output. |
| `Date`, `Time`, `Main Street`, `Main Street 2`, `Municipality` | From York Regional Police's (YRP) feed. The location can be approximate. |
| `Age`, `Age Group`, `Gender`, `Motorcycle`, `Pedestrian`, `Cyclist`, `Mobility Scooter`, `Single Vehicle` | What the dataset currently says about the victim. `NA` = unknown. |
| `Hints` | What earlier research already found: source URLs, details, or the queries that found nothing. **Read this first.** |

All incidents are in York Region, Ontario, Canada, from 2023 to 2026. Every one is a fatal
collision investigated by YRP.

## How to research each incident

1. Start from `Hints`. If it lists URLs, fetch them with WebFetch and read the full article.
2. Then search the web. Use several queries, varying:
   - the date (`May 19 2023`, `May 19, 2023`, `5/19/2023`, "Friday night");
   - the street names (the cross street, a nearby landmark, or the municipality alone);
   - the wording (`fatal`, `killed`, `dies`, `dead`, `pedestrian struck`, `motorcyclist`, `crash`, `collision`).
3. Good sources: yrp.ca media releases, CP24, CTV News Toronto/Barrie, CBC Toronto, Global
   News, NewmarketToday, AuroraToday, BradfordToday, insauga, YorkRegion.com, Georgina Post,
   and Reddit (r/Vaughan, r/Markham, r/newmarket, r/RichmondHill). Law-firm blog pages
   often copy police releases. Use them only when nothing better exists, and say so in
   `Notes`.
4. Confirm the match: the date, time, location and victim details should fit the worklist
   row. If the location differs slightly, for example the police release names a nearby
   intersection, it is probably the same incident; mention it in `Discrepancies`.
5. Read the best one or two articles in full with WebFetch, not just search snippets.
6. Spend reasonable effort. Try at least 5 different queries before giving up on an incident.

## How to write `Description`

- Write 2–5 plain sentences, in a neutral voice and the past tense, in your own words.
  Use **only facts stated in the sources**; never guess.
- Cover whatever the sources report from this list:
  - **Who was involved:** road users and vehicle types (sedan, SUV, pickup truck, dump truck,
    tractor-trailer, transit bus, motorcycle, bicycle, pedestrian, mobility scooter).
  - **Movement:** direction of travel (northbound and so on) and the manoeuvre of each party.
  - **Sequence:** what hit what, in order, including secondary impacts and fires.
  - **Location type:** intersection, mid-block, highway or ramp, rural road, driveway,
    parking lot, crosswalk.
  - **Factors police mentioned:** speed, impairment, weather or road conditions, darkness,
    wildlife, a medical event.
  - **Outcome:** who died (by role, such as "the driver" or "the pedestrian", and age if
    reported), who else was injured, and whether a driver fled.
  - **Charges** if any were laid (the charge type, not the person's name).
- Use these standard phrases so the topic model groups like with like:
  - turning left / turning right / making a U-turn
  - crossing the road / crossing at a crosswalk / crossing mid-block
  - ran a red light / failed to stop at a stop sign
  - lost control / left the roadway / rolled over / struck a pole / struck a tree
  - crossed the centre line / head-on collision / rear-ended / T-bone (side impact)
  - exiting a driveway / exiting a parking lot / merging
  - hit-and-run (driver fled)
  - single-vehicle collision / two-vehicle collision / multi-vehicle collision
- **Do not include:** victim or driver names, witness appeals, phone numbers or emails,
  "the investigation is ongoing", condolences, opinions or speculation about cause.
- If the sources only say "a pedestrian was struck at X", write exactly that. A thin true
  description is better than a rich invented one.

## Output

Write **one file** with the Write tool: `data/descriptions/out/shard_NN.csv` (NN = your
shard number, two digits). You have no shell, so format the CSV yourself:
- Include a header row.
- Wrap **every** field in double quotes, and double any quote inside a field (`"` becomes `""`).
- Keep each description on one line, with no line breaks inside a field.
- Write exactly one row per worklist key in your shard.

| Column | Content |
|---|---|
| `Key` | Copied exactly from the worklist. |
| `Status` | `found` (the mechanism is clear), `partial` (incident confirmed, few details), `not_found` (no source matched), or `scope_flag` (not a road collision; see below). |
| `Description` | As described above. Empty if `not_found`. |
| `Sources` | URLs you actually used, separated by ` \| `. |
| `Discrepancies` | Differences between the sources and the worklist facts, for example `source says age 14, CSV says 17`, `police release says Aspenwood Dr, CSV says Bristol Rd`, or `source says woman, CSV gender NA`. Empty if none. |
| `Notes` | For `not_found`: the queries you tried. Otherwise any caveat, such as conflicting sources or a law-firm-only source. |

## Rules

- **Never write any file other than your own output file.** You only have permission for web
  search and fetch, reading files, and writing inside `data/descriptions/out/`.
- `not_found` means "my searches didn't find it", not "no coverage exists". List the queries
  you tried in `Notes`.
- `scope_flag`: the dataset covers collisions on public roads involving a motor vehicle. Flag
  and describe anything else instead of skipping it: a parking garage or lot, a train, a
  workplace or industrial site, a vehicle driven into a building, or no motor vehicle at all.
  Already decided: the Richmond Hill daycare crash (2025_303137) is in scope, so use `found`.
- Write your output file **once, at the end**, after researching every incident in your shard.
  If you are about to run out of time, write what you have, marking unfinished keys
  `not_found` with `Notes` = `not researched`.
