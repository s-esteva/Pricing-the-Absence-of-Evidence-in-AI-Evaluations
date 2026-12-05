"""Average NPDB malpractice payments for medication-related claims, by injury severity (paper, Section 3.3).

Usage:   python scripts/01_npdb_payments.py [--npdb PATH_TO_CSV]
Input:   data/raw/NPDB_ALLPROFS_MMPR_2607.CSV (NPDB Public Use Data File; not in this repo, see data/raw/README.md)
         data/cpi_u_annual.csv (BLS CPI-U, series CUUR0000SA0, 1982-84 = 100)
Output:  results/npdb/  (counts, payouts for the paper's three outcome groups, paid-claim mix, tables, chart)

Code meanings follow the NPDB PUF Format Specifications (npdb.hrsa.gov/resources/puf/pufFormatSpecifications.jsp).
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
DEFAULT_CSV = REPO / "data" / "raw" / "NPDB_ALLPROFS_MMPR_2607.CSV"
CPI = REPO / "data" / "cpi_u_annual.csv"
OUT = REPO / "results" / "npdb"
SEED, N_BOOT, BASE_YEAR = 283, 2000, 2026   # bootstrap seed and resamples; dollars are 2026 dollars

# OUTCOME codes (severity of the alleged malpractice injury)
NAIC = {1: "Emotional injury only", 2: "Insignificant injury", 3: "Minor temporary injury",
        4: "Major temporary injury", 5: "Minor permanent injury", 6: "Significant permanent injury",
        7: "Major permanent injury", 8: "Quadriplegic, brain damage, lifelong care", 9: "Death"}
# The paper's three outcome groups (matched to NCC MERP harm categories E-F, G-H, I)
PAPER_GROUPS = {"temporary": [3, 4], "permanent": [5, 6, 7, 8], "death": [9]}
PHYSICIAN_LICNFELD = {10, 15, 20, 25}  # MD, MD resident, DO, DO resident


def load(csv_path: Path):
    """Read the public use file and apply the paper's filters; returns the records and the count after each filter."""
    df = pd.read_csv(csv_path, usecols=["RECTYPE", "ORIGYEAR", "ALGNNATR", "OUTCOME", "PAYMENT", "LICNFELD"], dtype=str)
    counts = {"all MMPR records": len(df)}
    df = df[df.RECTYPE == "P"]                          # new-format reports (2004+), the only ones with OUTCOME
    counts["new-format (RECTYPE P)"] = len(df)
    df = df[df.ALGNNATR == "30"]                        # allegation group 30 = medication related
    counts["medication-related (ALGNNATR 30)"] = len(df)
    df = df[df.OUTCOME.isin([str(k) for k in NAIC])]    # drop 10 = cannot be determined
    counts["with severity 1-9"] = len(df)
    df = df.assign(year=df.ORIGYEAR.astype(int), outcome=df.OUTCOME.astype(int),
                   licnfeld=pd.to_numeric(df.LICNFELD, errors="coerce"),
                   payment=df.PAYMENT.str.replace(r"[$,]", "", regex=True).astype(float))
    cpi = pd.read_csv(CPI).set_index("year")["cpi_u"]
    df["payment_2026"] = df.payment * cpi[BASE_YEAR] / df.year.map(cpi)   # NPDB recommends CPI adjustment
    return df, counts


def boot_ci(x, rng):
    """95% bootstrap confidence interval of the mean (seeded; reruns with another seed move the third digit)."""
    x = np.asarray(x)
    means = rng.choice(x, size=(N_BOOT, len(x)), replace=True).mean(axis=1)
    return np.percentile(means, [2.5, 97.5])


def summarize(df, groups, rng):
    rows = []
    for label, codes in groups:
        x = df.loc[df.outcome.isin(codes), "payment_2026"]
        lo, hi = boot_ci(x, rng) if len(x) > 1 else (np.nan, np.nan)
        rows.append({"group": label, "n": len(x), "median": x.median(), "mean": x.mean(),
                     "mean_ci_low": lo, "mean_ci_high": hi})
    return pd.DataFrame(rows)


def to_markdown(t):
    f = t.copy()
    for c in ["median", "mean", "mean_ci_low", "mean_ci_high"]:
        f[c] = f[c].map(lambda v: f"${v:,.0f}" if pd.notna(v) else "")
    f["mean (95% CI)"] = f["mean"] + " (" + f.mean_ci_low + " to " + f.mean_ci_high + ")"
    f = f[["group", "n", "median", "mean (95% CI)"]]
    lines = ["| " + " | ".join(f.columns) + " |", "|" + "---|" * len(f.columns)]
    return "\n".join(lines + ["| " + " | ".join(str(v) for v in r) + " |" for r in f.values])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--npdb", type=Path, default=DEFAULT_CSV, help="path to NPDB_ALLPROFS_MMPR_2607.CSV")
    args = ap.parse_args()
    if not args.npdb.exists():
        print(f"[01] NPDB file not found at {args.npdb}. Skipping (the committed results/npdb/ files are used).\n"
              "     To rerun this step, download the file as described in data/raw/README.md.")
        return 0

    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    df, counts = load(args.npdb)
    phys = df[df.licnfeld.isin(PHYSICIAN_LICNFELD)]

    sev_groups = [(f"{k} {v}", [k]) for k, v in NAIC.items()]
    paper_groups = list(PAPER_GROUPS.items())
    t_sev = summarize(df, sev_groups, rng)
    t_paper = summarize(df, paper_groups, rng)
    t_paper_phys = summarize(phys, paper_groups, rng)
    t_sev.to_csv(OUT / "by_severity_all.csv", index=False)
    t_paper.to_csv(OUT / "payouts_three_groups.csv", index=False)
    t_paper_phys.to_csv(OUT / "payouts_three_groups_physicians.csv", index=False)

    n_paper = t_paper.set_index("group")["n"]
    mix = (n_paper / n_paper.sum()).round(4).to_dict()          # Section 6: spread of paid claims across outcomes
    summary = {"record_counts": counts, "physician_records": int(len(phys)),
               "payout_means_2026_usd": t_paper.set_index("group")["mean"].round(0).astype(int).to_dict(),
               "group_counts": n_paper.astype(int).to_dict(), "paid_claim_mix": mix}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    with open(OUT / "summary.md", "w") as fh:
        fh.write(f"# NPDB medication-related malpractice payments ({BASE_YEAR} dollars)\n\n")
        fh.write("Records after each filter: " + "; ".join(f"{k}: {v:,}" for k, v in counts.items()) + "\n\n")
        fh.write("## The paper's three outcome groups (Section 3.3)\n\n" + to_markdown(t_paper) + "\n\n")
        fh.write("Paid-claim mix (Section 6): " + ", ".join(f"{g} {100 * s:.0f}%" for g, s in mix.items()) + "\n\n")
        fh.write("## By NAIC severity code\n\n" + to_markdown(t_sev) + "\n\n")
        fh.write(f"## Physicians only (sensitivity check, {len(phys):,} records)\n\n" + to_markdown(t_paper_phys) + "\n")

    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(t_sev))
    ax.bar(x - 0.2, t_sev["median"] / 1e3, 0.4, label="Median")
    ax.bar(x + 0.2, t_sev["mean"] / 1e3, 0.4, label="Mean",
           yerr=[(t_sev["mean"] - t_sev.mean_ci_low) / 1e3, (t_sev.mean_ci_high - t_sev["mean"]) / 1e3], capsize=3)
    ax.set_xticks(x, [str(k) for k in NAIC])
    ax.set_xlabel("NAIC severity of injury (1 = emotional only ... 9 = death)")
    ax.set_ylabel(f"Payment per report (thousands of {BASE_YEAR} $)")
    ax.set_title("Medication-related malpractice payments by injury severity (NPDB, 2004-2026)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "payments_by_severity.png", dpi=150)
    print(open(OUT / "summary.md").read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
