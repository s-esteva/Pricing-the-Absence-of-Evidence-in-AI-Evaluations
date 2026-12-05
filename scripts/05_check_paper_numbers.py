"""Check every number printed in the paper against an independent re-implementation of the model.

Usage:   python scripts/05_check_paper_numbers.py        (exit code 1 if anything fails)

The re-implementation shares no code with src/spark/pricing.py: upper bounds are found by bisection on the
binomial CDF (not the Beta inverse), and the audit test is written out from the hypergeometric tail. It also
reads the outputs of steps 01 and 04 (results/npdb/summary.json, results/figure2/figure2_data.csv).
"""
import csv
import json
import sys
from pathlib import Path

from scipy.stats import beta, binom, hypergeom

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from spark import load_params, policy_kwargs, settle  # noqa: E402

P = load_params()
fails = 0


def check(label, got, paper, tol):
    """PASS if the computed value rounds to the printed one (tol is half the last printed digit)."""
    global fails
    ok = abs(got - paper) <= tol + 1e-12
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {label}: computed {got:,.6g}, paper {paper:,}")


def upper(x, n, level):
    """Largest p with P(X <= x | n, p) >= 1 - level, by bisection. Fractional x, n use the Beta form."""
    if n == 0:
        return 1.0
    if x != int(x) or n != int(n):
        return float(beta.ppf(level, x + 1, n - x))
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if binom.cdf(x, n, mid) > 1 - level else (lo, mid)
    return (lo + hi) / 2


def settle_independent(x, n, xa, na, level, rc, k):
    est = upper(x, n, level) * rc * k
    p = 1.0 if n == 0 else float(hypergeom.sf(xa - 1, n + na, x + xa, na))
    g = 0.0 if n == 0 else (1.0 if p >= 0.20 else 0.0 if p <= 0.05 else (p - 0.05) / 0.15)
    ua = upper(g * x + xa, g * n + na, level)
    real = ua * rc * k
    if est > real:
        return dict(est=est, p=p, g=g, ua=ua, real=real, final=est - 0.90 * (est - real))
    m = min(2.0, 1 + (1 - g) * 0.25 * (real / est - 1))
    return dict(est=est, p=p, g=g, ua=ua, real=real, final=est + m * (real - est))


s = {"temporary": 159882, "permanent": 608527, "death": 420739}
mix = {name: cat["mix"] for name, cat in P["categories"].items()}
C = {name: sum(m[o] * s[o] for o in s) for name, m in mix.items()}
rc = {name: P["categories"][name]["reach"] * C[name] for name in C}

print("--- Inputs (Sections 3.3, 4.1) ---")
check("params payouts match the paper", sum(abs(P["payouts"][o] - s[o]) for o in s), 0, 0)
check("C, medication check", C["medication_check"], 290719.74, 0.005)
check("r x C, medication check", rc["medication_check"], 2616.48, 0.005)
check("cost per test", 25 + 0.25 * 15 + 0.05, 28.80, 0.005)
check("audit cost, 20,000 answers", 20000 * (0.25 * 15 + 0.05), 76000, 0.5)
check("audit cost per answer at 1M answers (under $0.08)", 20000 * 3.80 / 1e6, 0.076, 0.0005)

npdb = REPO / "results" / "npdb" / "summary.json"
if npdb.exists():
    j = json.loads(npdb.read_text())
    check("NPDB records with severity 1-9", j["record_counts"]["with severity 1-9"], 14567, 0)
    for o in s:
        check(f"NPDB mean payout, {o}", j["payout_means_2026_usd"][o], s[o], 0.5)
    for o, pct in [("temporary", 31), ("permanent", 27), ("death", 41)]:
        check(f"paid-claim mix, {o} (%)", 100 * j["paid_claim_mix"][o], pct, 0.5)
else:
    print("SKIP  NPDB checks (results/npdb/summary.json not found)")

print("--- Appendix B, medication check, k = 1 ---")
r = settle_independent(3, 3000, 20, 20000, 0.975, rc["medication_check"], 1.0)
check("U (%)", 100 * upper(3, 3000, 0.975), 0.2920, 0.00005)
check("estimated risk cost", r["est"], 7.64, 0.005)
check("one-sided Fisher p", r["p"], 0.648, 0.0005)
check("gamma", r["g"], 1, 0)
check("U_a (%)", 100 * r["ua"], 0.1500, 0.00005)
check("real-world risk cost", r["real"], 3.93, 0.005)
check("reality adjustment", r["final"] - r["est"], -3.34, 0.005)
check("risk cost", r["final"], 4.30, 0.005)

print("--- Table 1 (k = 0.1) and the k = 1 figures quoted in the text ---")
paper_t1 = {"Minimal tester": (3.20, 0.68, 0.69), "Standard tester": (0.76, 0.43, 0.52),
            "Rigorous tester": (0.37, 0.35, 1.21), "Safer in real use": (0.76, 0.30, 0.39),
            "Somewhat worse": (0.76, 1.03, 1.12), "Much worse": (0.76, 4.64, 4.73)}
res = {}
for sc in P["table1_scenarios"]:
    x, n = sc["tests"]
    xa, na = sc["audit"]
    r = settle_independent(x, n, xa, na, 0.975, rc["medication_check"], 0.1)
    res[sc["name"]] = r
    est, risk, total = paper_t1[sc["name"]]
    check(f"{sc['name']}: estimated", r["est"], est, 0.005)
    check(f"{sc['name']}: risk cost", r["final"], risk, 0.005)
    check(f"{sc['name']}: total at 1M answers", r["final"] + n * 28.80 / 1e6, total, 0.005)
    # the packaged implementation must agree with this independent one
    mine = settle(x, n, xa, na, 0.975, rc["medication_check"], 0.1, **policy_kwargs(P))
    check(f"{sc['name']}: src/spark matches independent code", abs(mine["final"] - r["final"]), 0, 1e-9)
check("minimal pays more than standard (%)", 100 * (res["Minimal tester"]["final"] / res["Standard tester"]["final"] - 1), 58, 0.5)
mn = res["Minimal tester"]
check("10% paragraph: minimal overpays", mn["est"] - mn["real"], 2.80, 0.005)
check("10% paragraph: kept share", 0.10 * (mn["est"] - mn["real"]), 0.28, 0.005)
check("10% paragraph: minimal without the kept share", mn["real"], 0.40, 0.005)
check("10% paragraph: standard real-world cost", res["Standard tester"]["real"], 0.39, 0.005)
check("standard tester at k = 1", settle_independent(3, 3000, 20, 20000, 0.975, rc["medication_check"], 1)["final"], 4.30, 0.005)
check("much worse at k = 1", settle_independent(3, 3000, 200, 20000, 0.975, rc["medication_check"], 1)["final"], 46.44, 0.005)
ut = settle_independent(0, 0, 20, 20000, 0.975, rc["medication_check"], 0.1)
check("untested, up front at k = 0.1", ut["est"], 261.65, 0.005)
check("untested, up front at k = 1", 10 * ut["est"], 2616.48, 0.005)
check("untested, after a clean audit at k = 0.1", ut["final"], 26.53, 0.005)

print("--- The three question types (Section 4.3), k = 0.1 ---")
for name, paper in [("medication_check", 0.43), ("chart_review", 0.51), ("patient_message", 0.19)]:
    cat = P["categories"][name]
    r = settle_independent(*cat["tests"], *cat["audit"], cat["level"], rc[name], 0.1)
    check(f"{name}", r["final"], paper, 0.005)

print("--- Figure 2 (Appendix B) ---")
fig = REPO / "results" / "figure2" / "figure2_data.csv"
if fig.exists():
    rows = {int(d["tests"]): d for d in csv.DictReader(open(fig))}
    for n, paper in [(100, 13.58), (300, 7.30), (3000, 4.41), (10000, 4.23), (30000, 4.50)]:
        check(f"k = 1 total at {n:,} tests", float(rows[n]["total_k1"]), paper, 0.005)
    best1 = min(rows, key=lambda n: float(rows[n]["total_k1"]))
    best01 = min(rows, key=lambda n: float(rows[n]["total_k0.1"]))
    check("k = 1 lowest point on the grid (tests)", best1, 10000, 0)
    check("k = 0.1 lowest point is in 2,000-3,000 tests", 2000 <= best01 <= 3000, 1, 0)
    check("k = 0.1 total at the lowest point", float(rows[best01]["total_k0.1"]), 0.51, 0.005)
    check("k = 0.1 total at 30,000 tests", float(rows[30000]["total_k0.1"]), 1.23, 0.005)
else:
    print("SKIP  Figure 2 checks (run scripts/04_figure2.py first)")

print(f"\n{'ALL CHECKS PASSED' if fails == 0 else f'{fails} CHECK(S) FAILED'}")
sys.exit(1 if fails else 0)
