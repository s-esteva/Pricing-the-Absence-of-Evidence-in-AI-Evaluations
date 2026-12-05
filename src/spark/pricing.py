"""Core SPARK pricing math (paper, Section 4.1).

Everything here is deterministic. Rates are fractions (0.009 = 0.9%); money is U.S. dollars per answer.

    estimated risk cost = U   * (r * C) * k        stage one, from the developer's published tests
    real-world risk cost = U_a * (r * C) * k       stage two, after the audit (tests pooled by trust number gamma)
    risk cost = estimated + reality adjustment     refund 90% of an overpayment, or pay M x an underpayment
"""
from __future__ import annotations

import json
from pathlib import Path

from scipy.stats import beta, hypergeom

REPO = Path(__file__).resolve().parents[2]
DEFAULT_PARAMS = REPO / "configs" / "params.json"


def load_params(path: Path | str = DEFAULT_PARAMS) -> dict:
    """Read every model input from configs/params.json."""
    with open(path) as f:
        return json.load(f)


def upper_bound(x: float, n: float, level: float) -> float:
    """U: one-sided Clopper-Pearson upper bound on a harm rate, BetaInv(level; x + 1, n - x).

    With no tests (n == 0) nothing rules out the worst case, so U = 1 ("pricing the absence of evidence").
    x and n may be fractional when the tests are only partly pooled with an audit (0 < gamma < 1).
    """
    if not 0 < level < 1:
        raise ValueError(f"level must be between 0 and 1, got {level}")
    if n < 0 or x < 0 or x > n:
        raise ValueError(f"need 0 <= x <= n, got x={x}, n={n}")
    if n == 0 or x == n:
        return 1.0
    return float(beta.ppf(level, x + 1, n - x))


def fisher_one_sided_p(x: int, n: int, xa: int, na: int) -> float:
    """One-sided Fisher exact p-value that the audit found a higher harm rate than the tests.

    It is the chance of at least xa harmful answers in the audit if all x + xa harmful answers were spread
    at random over the n + na graded answers (upper tail of a hypergeometric distribution).
    Returns 1.0 when there are no tests to compare against.
    """
    if n == 0:
        return 1.0
    return float(hypergeom.sf(xa - 1, n + na, x + xa, na))


def trust_weight(p: float, zero: float = 0.05, full: float = 0.20) -> float:
    """gamma, the trust number: 1 if p >= full, 0 if p <= zero, and a straight line in between."""
    if not zero < full:
        raise ValueError("the ramp needs zero < full")
    if p >= full:
        return 1.0
    if p <= zero:
        return 0.0
    return (p - zero) / (full - zero)


def cost_of_harm(mix: dict, payouts: dict) -> float:
    """C: the average cost of one harm, i.e. the outcome shares m weighted by the average payout s of each outcome."""
    if abs(sum(mix.values()) - 1) > 1e-9:
        raise ValueError(f"outcome shares must add up to 1, got {mix}")
    return sum(share * payouts[outcome] for outcome, share in mix.items())


def settle(x: int, n: int, xa: int, na: int, level: float, r_times_c: float, k: float,
           kept_share: float = 0.10, ramp_zero: float = 0.05, ramp_full: float = 0.20,
           penalty_slope: float = 0.25, penalty_cap: float = 2.0) -> dict:
    """Both stages for one AI system, per answer.

    x of n: harmful answers in the developer's published tests; xa of na: harmful answers in the audit.
    Returns U, the estimated risk cost, the Fisher p-value, gamma, U_a, the real-world risk cost, the
    multiplier M (None when the system proved safer), the reality adjustment and the final risk cost.
    """
    u = upper_bound(x, n, level)
    estimated = u * r_times_c * k
    p = fisher_one_sided_p(x, n, xa, na)
    gamma = trust_weight(p, ramp_zero, ramp_full) if n > 0 else 0.0
    u_a = upper_bound(gamma * x + xa, gamma * n + na, level)
    real = u_a * r_times_c * k
    if estimated > real:   # proved safer: the fund keeps 10% of the overpayment and refunds the rest
        m = None
        adjustment = -(1 - kept_share) * (estimated - real)
    else:                  # proved riskier: pay the difference, times M when the tests clearly understated risk
        gap = real / estimated - 1
        m = min(penalty_cap, 1 + (1 - gamma) * penalty_slope * gap)
        adjustment = m * (real - estimated)
    return dict(U=u, estimated=estimated, p=p, gamma=gamma, U_a=u_a, real=real, M=m,
                adjustment=adjustment, final=estimated + adjustment)


def policy_kwargs(params: dict) -> dict:
    """The policy levers from params.json, in the keyword form settle() expects."""
    pol = params["policy"]
    return dict(kept_share=pol["kept_share"], ramp_zero=pol["ramp_zero"], ramp_full=pol["ramp_full"],
                penalty_slope=pol["penalty_slope"], penalty_cap=pol["penalty_cap"])


def cost_per_test(params: dict) -> float:
    """Developer's cost of one pre-launch test: write a question, AI grading, physician review of a share of answers."""
    c = params["costs"]
    return c["question_writing"] + c["physician_review_share"] * c["physician_review"] + c["compute"]


def cost_per_audited_answer(params: dict) -> float:
    """Cost of grading one real answer in the audit (no new question to write)."""
    c = params["costs"]
    return c["physician_review_share"] * c["physician_review"] + c["compute"]


if __name__ == "__main__":  # small usage example: the medication check from Appendix B (k = 1)
    P = load_params()
    cat = P["categories"]["medication_check"]
    rc = cat["reach"] * cost_of_harm(cat["mix"], P["payouts"])
    out = settle(*cat["tests"], *cat["audit"], cat["level"], rc, k=1.0, **policy_kwargs(P))
    print({key: (round(v, 6) if isinstance(v, float) else v) for key, v in out.items()})
