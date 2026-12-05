"""Independent check of 01_npdb_payments.py, plus sensitivity analyses (paper, Section 3.3).

Usage:   python scripts/02_verify_npdb.py [--npdb PATH_TO_CSV]
Output:  results/npdb/verification.md

Uses only the standard library (csv, statistics) and shares no code with step 01: it re-derives the counts,
medians and means by severity, then shows how much the three group means move under other reasonable choices.
"""
import argparse
import csv
import statistics as st
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_CSV = REPO / "data" / "raw" / "NPDB_ALLPROFS_MMPR_2607.CSV"
OUT = REPO / "results" / "npdb"
GROUPS = {"temporary (3-4)": [3, 4], "permanent (5-8)": [5, 6, 7, 8], "death (9)": [9]}
PHYSICIANS = {"10", "15", "20", "25"}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--npdb", type=Path, default=DEFAULT_CSV, help="path to NPDB_ALLPROFS_MMPR_2607.CSV")
    args = ap.parse_args()
    if not args.npdb.exists():
        print(f"[02] NPDB file not found at {args.npdb}. Skipping (see data/raw/README.md).")
        return 0
    if not (OUT / "by_severity_all.csv").exists():
        print("[02] Run scripts/01_npdb_payments.py first.")
        return 1

    cpi = {int(d["year"]): float(d["cpi_u"]) for d in csv.DictReader(open(REPO / "data" / "cpi_u_annual.csv"))}
    year_counts, recs = Counter(), []
    with open(args.npdb, newline="") as f:
        for d in csv.DictReader(f):
            year_counts[int(d["ORIGYEAR"])] += 1
            if d["RECTYPE"] == "P" and d["ALGNNATR"] == "30" and d["OUTCOME"] in {str(i) for i in range(1, 10)}:
                y = int(d["ORIGYEAR"])
                recs.append(dict(o=int(d["OUTCOME"]), y=y, pay=float(d["PAYMENT"].strip("$")),
                                 tot=float(d["TOTALPMT"].strip("$")), f=cpi[2026] / cpi[y],
                                 lic=d["LICNFELD"], nprs=d["NUMBPRSN"]))

    lines = ["# Verification and sensitivity checks", ""]
    script = {int(d["group"].split()[0]): d for d in csv.DictReader(open(OUT / "by_severity_all.csv"))}
    match = True
    for o in range(1, 10):
        x = [r["pay"] * r["f"] for r in recs if r["o"] == o]
        s = script[o]
        if (len(x) != int(s["n"]) or abs(st.mean(x) - float(s["mean"])) > 0.01
                or abs(st.median(x) - float(s["median"])) > 0.01):
            match = False
    lines += [f"1. Independent re-derivation of counts, medians and means by severity matches step 01: **{match}** "
              f"(n = {len(recs):,}).", ""]
    share = year_counts[2026] / year_counts[2025]
    lines += [f"2. Data cutoff: 2026 has {year_counts[2026]:,} reports vs {year_counts[2025]:,} in 2025 ({share:.0%}), "
              "so the file most likely runs through Sept 30, 2026.", ""]
    multi = sum(1 for r in recs if r["nprs"] not in ("", "1")) / len(recs)
    lines += [f"3. {multi:.1%} of reports involve more than one practitioner, so per-incident costs are higher than "
              "these per-report means.", ""]

    def means(sel, val):
        return [round(st.mean([val(r) for r in recs if sel(r) and r["o"] in c])) for c in GROUPS.values()]

    def trimmed(c, p=0.05):
        x = sorted(r["pay"] * r["f"] for r in recs if r["o"] in c)
        k = int(len(x) * p)
        return round(st.mean(x[k:len(x) - k]))

    rows = [
        ("Baseline (PAYMENT, CPI-adjusted, all professions)", means(lambda r: True, lambda r: r["pay"] * r["f"])),
        ("TOTALPMT instead of PAYMENT", means(lambda r: True, lambda r: r["tot"] * r["f"])),
        ("Exclude partial-year 2026", means(lambda r: r["y"] <= 2025, lambda r: r["pay"] * r["f"])),
        ("Recent decade only (2016-2026)", means(lambda r: r["y"] >= 2016, lambda r: r["pay"] * r["f"])),
        ("Physicians only", means(lambda r: r["lic"] in PHYSICIANS, lambda r: r["pay"] * r["f"])),
        ("No inflation adjustment", means(lambda r: True, lambda r: r["pay"])),
        ("5% trimmed mean", [trimmed(c) for c in GROUPS.values()]),
        ("Median (for comparison)", [round(st.median([r["pay"] * r["f"] for r in recs if r["o"] in c]))
                                     for c in GROUPS.values()]),
    ]
    lines += ["4. Sensitivity of the three group means (2026 dollars):", "",
              "| Variant | " + " | ".join(GROUPS) + " |", "|---|" + "---|" * len(GROUPS)]
    lines += [f"| {name} | " + " | ".join(f"${v:,}" for v in vals) + " |" for name, vals in rows]
    OUT.joinpath("verification.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if match else 1


if __name__ == "__main__":
    sys.exit(main())
