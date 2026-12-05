"""Figure 2: average cost per answer against the number of pre-launch tests (paper, Appendix B).

Usage:   python scripts/04_figure2.py
Output:  results/figure2/figure2_data.csv and figure2.png

For a medication-check system whose true harm rate is 0.10%, the risk cost is averaged over the luck of the
draw in both the tests (x ~ Binomial(n, q)) and the audit (xa ~ Binomial(20,000, q)). This is an exact
expectation over both distributions, cut off where the remaining probability is below 1e-9, so there is no
random seed. The developer's testing cost (n x $28.80, spread over 1 million answers) is added on top.
Risk cost scales with k and testing cost does not, so k = 0.1 is the k = 1 risk cost times 0.1.
"""
import csv
import sys
from pathlib import Path

import matplotlib
import numpy as np
from scipy.stats import binom

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from spark import cost_of_harm, cost_per_test, load_params, policy_kwargs, settle  # noqa: E402

OUT = REPO / "results" / "figure2"


def expected_risk_cost(n, q, na, level, r_times_c, pol, tail):
    """Exact expected risk cost at k = 1 over test and audit results for a system with true harm rate q."""
    xs = np.arange(0, int(binom.isf(tail, n, q)) + 1)
    xas = np.arange(int(binom.ppf(tail, na, q)), int(binom.isf(tail, na, q)) + 1)
    wx, wa = binom.pmf(xs, n, q), binom.pmf(xas, na, q)
    total = weight = 0.0
    for x, px in zip(xs, wx):
        for xa, pa in zip(xas, wa):
            total += px * pa * settle(int(x), n, int(xa), na, level, r_times_c, 1.0, **pol)["final"]
            weight += px * pa
    return total / weight


def main():
    P = load_params()
    cfg, med, pol = P["figure2"], P["categories"]["medication_check"], policy_kwargs(P)
    rc = med["reach"] * cost_of_harm(med["mix"], P["payouts"])
    per_test, volume = cost_per_test(P), P["costs"]["answers_per_year"]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in cfg["tests_grid"]:
        risk1 = expected_risk_cost(n, cfg["true_rate"], cfg["audit_size"], med["level"], rc, pol, cfg["tail_cutoff"])
        testing = n * per_test / volume
        rows.append({"tests": n, "testing_cost": round(testing, 4),
                     "risk_cost_k1": round(risk1, 4), "total_k1": round(risk1 + testing, 4),
                     "risk_cost_k0.1": round(0.1 * risk1, 4), "total_k0.1": round(0.1 * risk1 + testing, 4)})
        print(f"{n:>7,} tests: total ${rows[-1]['total_k1']:.2f} at k = 1, ${rows[-1]['total_k0.1']:.2f} at k = 0.1")
    with open(OUT / "figure2_data.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    n = np.array([r["tests"] for r in rows])
    total = np.array([r["total_k1"] for r in rows])
    best = int(np.argmin(total))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(n, total, lw=2.5, label="Total")
    ax.plot(n, [r["risk_cost_k1"] for r in rows], ls="--", label="Tax after the audit")
    ax.plot(n, [r["testing_cost"] for r in rows], ls=":", label="Testing cost")
    ax.scatter([n[best]], [total[best]], zorder=3)
    ax.annotate(f"Lowest: ${total[best]:.2f} at {n[best]:,} tests", (n[best], total[best]),
                textcoords="offset points", xytext=(-40, 12))
    ax.set_xscale("log")
    ax.set_xlabel("Tests run before launch (log scale)")
    ax.set_ylabel("Average cost per answer ($)")
    ax.set_title("Testing too little costs a lot; testing more costs little (k = 1, true harm rate 0.10%)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "figure2.png", dpi=150)
    return 0


if __name__ == "__main__":
    sys.exit(main())
