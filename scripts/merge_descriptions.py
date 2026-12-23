"""Merge agent shard outputs into the main YRP CSV (see plan.md).

- Validates every worklist key appears exactly once across data/descriptions/out/shard_*.csv
- Appends Description and Sources columns to the main CSV (existing values untouched, CRLF kept)
- Writes data/descriptions/review.csv: discrepancies, scope flags and not-found rows

Usage: python scripts/merge_descriptions.py [--check]   (--check validates only, writes nothing)
Then commit with:  git -c core.autocrlf=false add "data/YRP Data vehicle accidents 2023 - now.csv"
"""
import argparse
import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_description_worklist import MAIN_CSV, OUT_DIR, WORKLIST, row_key  # noqa: E402

SHARD_DIR = OUT_DIR / "out"
REVIEW = OUT_DIR / "review.csv"
NEW_COLS = ["Description", "Sources"]
STATUSES = {"found", "partial", "not_found", "scope_flag"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    with open(WORKLIST, newline="", encoding="utf-8") as f:
        expected = [r["Key"] for r in csv.DictReader(f)]

    results, problems = {}, []
    for p in sorted(SHARD_DIR.glob("shard_*.csv")):
        with open(p, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                k = (r.get("Key") or "").strip()
                if k in results:
                    problems.append(f"duplicate key {k} ({p.name})")
                if r.get("Status") not in STATUSES:
                    problems.append(f"{k}: bad Status {r.get('Status')!r} ({p.name})")
                results[k] = r

    missing = [k for k in expected if k not in results]
    extra = [k for k in results if k not in set(expected)]
    problems += [f"missing key {k}" for k in missing] + [f"unknown key {k}" for k in extra]

    counts = {}
    for r in results.values():
        counts[r.get("Status")] = counts.get(r.get("Status"), 0) + 1
    print(f"{len(results)}/{len(expected)} keys, status: {counts}")
    if problems:
        print("NOT MERGING - fix these first:")
        for p in problems:
            print("  " + p)
        sys.exit(1)
    if args.check:
        print("check passed")
        return

    raw = MAIN_CSV.read_bytes().decode("utf-8")
    rows = list(csv.reader(io.StringIO(raw)))
    header = rows[0]
    for c in NEW_COLS:
        if c not in header:
            header.append(c)
    ix = {c: header.index(c) for c in header}
    dict_header = rows[0]
    for row in rows[1:]:
        row += [""] * (len(header) - len(row))
        r = results[row_key(dict(zip(dict_header, row)))]
        row[ix["Description"]] = (r.get("Description") or "").strip() or "NA"
        row[ix["Sources"]] = (r.get("Sources") or "").strip() or "NA"

    buf = io.StringIO()
    csv.writer(buf, lineterminator="\r\n").writerows(rows)
    MAIN_CSV.write_bytes(buf.getvalue().encode("utf-8"))

    with open(REVIEW, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Key", "Status", "Discrepancies", "Notes", "Description", "Sources"])
        for k in expected:
            r = results[k]
            if r.get("Discrepancies", "").strip() or r.get("Status") in ("scope_flag", "not_found"):
                w.writerow([k, r.get("Status"), r.get("Discrepancies", ""), r.get("Notes", ""),
                            r.get("Description", ""), r.get("Sources", "")])
    print(f"merged into {MAIN_CSV.name}; review list -> {REVIEW}")


if __name__ == "__main__":
    main()
