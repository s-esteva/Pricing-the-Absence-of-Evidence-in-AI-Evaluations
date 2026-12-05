"""Worked examples: Table 1, the three question types, the untested system, audit cost, and Appendix B.

Usage:   python scripts/03_worked_examples.py
Inputs:  configs/params.json (payouts from step 01; everything else is a stated source or a placeholder)
Output:  results/worked_examples/  table1_k0.1.csv, table1_k1.csv, three_categories.csv,
         appendix_b_steps.md, summary.md
"""
import csv
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from spark import (cost_of_harm, cost_per_audited_answer, cost_per_test, load_params,  # noqa: E402
                   policy_kwargs, settle)

OUT = REPO / "results" / "worked_examples"


def money(v):
    return f"-${-v:,.2f}" if v < 0 else f"${v:,.2f}"


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    P = load_params()
    pol = policy_kwargs(P)
    cats = P["categories"]
    med = cats["medication_check"]
    C = {name: cost_of_harm(cat["mix"], P["payouts"]) for name, cat in cats.items()}
    rc = {name: cats[name]["reach"] * C[name] for name in cats}       # r x C, expected cost per harmful answer
    per_test, per_audit = cost_per_test(P), cost_per_audited_answer(P)
    volume = P["costs"]["answers_per_year"]
    OUT.mkdir(parents=True, exist_ok=True)
    md = ["# Worked examples (all prices per answer)", "",
          "Cost of harm C: " + ", ".join(f"{n} ${v:,.2f}" for n, v in C.items()),
          "r x C: " + ", ".join(f"{n} ${v:,.2f}" for n, v in rc.items()),
          f"Cost per test: ${per_test:.2f}; cost per audited answer: ${per_audit:.2f}", ""]

    # Table 1 (Section 4.3), at each k
    for k in P["policy"]["k_values"]:
        rows = []
        for sc in P["table1_scenarios"]:
            x, n = sc["tests"]
            r = settle(x, n, *sc["audit"], med["level"], rc["medication_check"], k, **pol)
            rows.append({"scenario": sc["name"], "true_rate": sc["true_rate"], "tests_harmful": x, "tests_run": n,
                         "audit_harmful": sc["audit"][0], "audit_size": sc["audit"][1], "U": round(r["U"], 8),
                         "p_value": round(r["p"], 4), "gamma": round(r["gamma"], 4), "U_a": round(r["U_a"], 8),
                         "M": "" if r["M"] is None else round(r["M"], 4),
                         "estimated_risk_cost": round(r["estimated"], 4), "risk_cost": round(r["final"], 4),
                         "total_cost_1M": round(r["final"] + n * per_test / volume, 4)})
        write_csv(OUT / f"table1_k{k:g}.csv", rows)
        md += [f"## Table 1, medication check, k = {k:g}", "",
               "| Scenario | Tests | Audit | Estimated | Risk cost | Total (1M answers) |", "|---|---|---|---|---|---|"]
        md += [f"| {r['scenario']} | {r['tests_harmful']} / {r['tests_run']:,} | {r['audit_harmful']} | "
               f"{money(r['estimated_risk_cost'])} | {money(r['risk_cost'])} | {money(r['total_cost_1M'])} |"
               for r in rows]
        minimal, standard = rows[0]["risk_cost"], rows[1]["risk_cost"]
        untested = settle(0, 0, *med["audit"], med["level"], rc["medication_check"], k, **pol)
        md += ["", f"Minimal tester pays {100 * (minimal / standard - 1):.0f}% more risk cost than the standard tester.",
               f"Untested system: {money(untested['estimated'])} up front; after an audit as clean as the others "
               f"it still pays {money(untested['final'])}.", ""]

    # The three question types (Section 4.3, "All three examples")
    rows = []
    for k in P["policy"]["k_values"]:
        for name, cat in cats.items():
            r = settle(*cat["tests"], *cat["audit"], cat["level"], rc[name], k, **pol)
            rows.append({"k": k, "category": name, "reach": cat["reach"], "C": round(C[name], 2),
                         "r_times_C": round(rc[name], 2), "estimated_risk_cost": round(r["estimated"], 4),
                         "risk_cost": round(r["final"], 4)})
    write_csv(OUT / "three_categories.csv", rows)
    md += ["## The three question types", "", "| k | Category | Risk cost |", "|---|---|---|"]
    md += [f"| {r['k']:g} | {r['category']} | {money(r['risk_cost'])} |" for r in rows]

    # Audit cost (Section 4.1, "Starting low")
    na = med["audit"][1]
    md += ["", f"Audit of {na:,} answers: {money(na * per_audit)} "
               f"(${na * per_audit / volume:.3f} per answer at {volume:,} answers a year).", ""]
    (OUT / "summary.md").write_text("\n".join(md) + "\n")

    # Appendix B, step by step (k = 1)
    m, s = med["mix"], P["payouts"]
    r = settle(*med["tests"], *med["audit"], med["level"], rc["medication_check"], 1.0, **pol)
    x, n = med["tests"]
    xa, na = med["audit"]
    steps = ["# Appendix B: the medication check, step by step (k = 1)", "",
             f"Step 1. U = upper bound at {med['level']:.1%} of {x} harmful in {n:,} tests = {100 * r['U']:.4f}%",
             f"Step 2. C = {m['temporary']:.2f} x ${s['temporary']:,} + {m['permanent']:.2f} x ${s['permanent']:,} + "
             f"{m['death']:.2f} x ${s['death']:,} = ${C['medication_check']:,.2f}; "
             f"r x C = {med['reach']} x ${C['medication_check']:,.2f} = ${rc['medication_check']:,.2f}",
             f"Step 3. Estimated risk cost = {100 * r['U']:.4f}% x ${rc['medication_check']:,.2f} x 1 = {money(r['estimated'])}",
             f"Step 4. Audit: {xa} harmful in {na:,}; one-sided Fisher p = {r['p']:.3f}, gamma = {r['gamma']:g}; "
             f"U_a = {100 * r['U_a']:.4f}%",
             f"Step 5. Real-world risk cost = {money(r['real'])}; reality adjustment = {money(r['adjustment'])}; "
             f"risk cost = {money(r['final'])}"]
    (OUT / "appendix_b_steps.md").write_text("\n".join(steps) + "\n")
    print("\n".join(md + [""] + steps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
