# Pricing the Absence of Evidence in AI Evaluations: code

Reproduction pipeline for "Pricing the Absence of Evidence in AI Evaluations" (SPARK: Score, Price, Audit,
Recalibrate, Knowledge). One command rebuilds every computed number, table and figure in the paper and checks
them against the printed values.

Code for the CS 283 / COMM 252A (Stanford, Fall 2026) final paper "Pricing the Absence of Evidence in AI
Evaluations" by Sebastian Esteva. The paper proposes SPARK, a per-answer tax on clinical AI. Each answer pays
U × r × C × k:

- U is the pessimistic harm rate the developer's published tests can support.
- r is the chance a harmful answer reaches a patient.
- C is what that harm costs.
- k is a public opinion multiplier.

An audit of real answers then trues the price up. This repository reproduces every number, table and figure
in the paper that came from computation:

- the malpractice payouts behind C, from the National Practitioner Data Bank;
- the worked examples and Table 1;
- the Appendix B step-by-step example;
- Figure 2.

A final script checks each printed number against an independent re-implementation.

## Repository structure

```
README.md                  this file: setup, how to run, runtime, result map
requirements.txt           Python packages (pinned versions)
configs/params.json        every model input, with its source; placeholders are labeled
data/cpi_u_annual.csv      BLS CPI-U, used to put payouts in 2026 dollars
data/raw/README.md         how to download the NPDB file (not included, see Data)
src/spark/pricing.py       the model: U, Fisher test, trust number, cost of harm, true-up
scripts/01_npdb_payments.py        NPDB payouts by severity (preprocessing + analysis)
scripts/02_verify_npdb.py          independent re-derivation and sensitivity checks of step 01
scripts/03_worked_examples.py      Table 1, the three question types, untested system, audit cost, Appendix B
scripts/04_figure2.py              Figure 2 data and plot
scripts/figure1.py                 Figure 1 diagram (no data)
scripts/05_check_paper_numbers.py  checks every printed number (PASS/FAIL)
scripts/reproduce_all.sh           runs steps 01-05 in order
results/                   outputs of each step (committed, so every claim can be traced)
docs/figure1.md            text of the Figure 1 boxes
```

## Setup

Python 3.10 or newer (tested with 3.10.12).

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Data

- **NPDB Public Use Data File** (HRSA). This gives the malpractice payments by injury severity.
  - It is not included because of the NPDB Data Use Agreement.
  - Download steps and terms are in `data/raw/README.md`. The file used is `NPDB_ALLPROFS_MMPR_2607.CSV`.
  - Steps 01 and 02 need it. Without it they skip, and the committed aggregate results in `results/npdb/` are used.
- **BLS CPI-U** (series CUUR0000SA0, U.S. city average, 1982-84 = 100). This is a public U.S. government
  statistic, included as `data/cpi_u_annual.csv`. Annual values are averages of the two BLS half-year averages;
  2026 is the January–October average.
- **Everything else** is in `configs/params.json`, with its source listed under `sources`:
  - Reach: 0.9% (Bates et al., 1995). No clear studies were found for chart reviews or patient messages, so the
    same 0.9% is used for all three question types.
  - Confidence levels and testing costs.
  - Placeholders: the test and audit counts, and the outcome mix.

## Reproduce the paper

```
bash scripts/reproduce_all.sh                                       # without the NPDB file
bash scripts/reproduce_all.sh --npdb data/raw/NPDB_ALLPROFS_MMPR_2607.CSV   # full run
```

The last line printed should be `ALL CHECKS PASSED`. Steps can also be run one at a time, in order:
`python scripts/03_worked_examples.py`, and so on. For a small usage example,
`python src/spark/pricing.py` prints the Appendix B medication check.

**Runtime, hardware, storage.**
- The full run took about 17 seconds on a 4-core CPU, with peak memory around 320 MB. The NPDB steps take
  about 6 seconds, Figure 2 about 10 seconds, and the rest about 1 second each. No GPU is needed.
- Storage: about 70 MB with the NPDB file, under 1 MB without it.
- Tested from a fresh copy in a new virtual environment built from `requirements.txt`, both with and without
  the NPDB file. Every rerun reproduced the committed `results/` exactly.

**Randomness.**
- The only random step is the bootstrap confidence interval in step 01: seed 283, 2,000 resamples. Rerunning
  with a different seed can move the third significant digit of an interval, but it never changes a mean.
- Figure 2 is an exact expectation over the test and audit draws (cut off at a tail probability of 1e-9), not a
  simulation.
- Everything else is deterministic.

## Result map

| Paper | Value(s) | Produced by | Output |
|---|---|---|---|
| §3.3 NPDB records and payouts | 14,567 payments; $159,882 temporary, $608,527 permanent, $420,739 death (2026 $) | `01_npdb_payments.py` (checked by `02_verify_npdb.py`) | `results/npdb/summary.md`, `payouts_three_groups.csv` |
| §6 paid-claim mix | 31% temporary, 27% permanent, 41% death | `01_npdb_payments.py` | `results/npdb/summary.json` |
| §4.1 cost of harm | C = $290,719.74; r × C = $2,616.48 (medication check) | `03_worked_examples.py` | `results/worked_examples/summary.md` |
| §4.1 audit cost ("Starting low") | $76,000 per 20,000-answer audit; under $0.08 per answer at 1M answers | `03_worked_examples.py` | `results/worked_examples/summary.md` |
| §4.1 reality adjustment example | minimal tester overpays $2.80; $0.28 kept; $0.68 vs. $0.40; standard $0.39 | `03_worked_examples.py` | `results/worked_examples/table1_k0.1.csv` |
| Table 1, §4.3, abstract, memo (k = 0.1) | $0.68 vs. $0.43 (58% more), all six columns; untested $261.65, then $26.53 after the audit | `03_worked_examples.py` | `results/worked_examples/table1_k0.1.csv` |
| k = 1 figures in §5 and the memo | $4.30 standard; $46.44 worst case; $2,616.48 untested | `03_worked_examples.py` | `results/worked_examples/table1_k1.csv` |
| §4.3 three question types | k = 0.1: $0.43 medication, $0.51 chart review, $0.19 patient message | `03_worked_examples.py` | `results/worked_examples/three_categories.csv` |
| Appendix B, Steps 1–5 (medication check, k = 1) | Step 1 U = 0.2920%; Step 2 C = $290,719.74, r × C = $2,616.48; Step 3 estimated $7.64; Step 4 p = 0.648, γ = 1, Uₐ = 0.1500%; Step 5 real-world $3.93, adjustment −$3.34, risk cost $4.30 | `03_worked_examples.py` | `results/worked_examples/appendix_b_steps.md` |
| Appendix B, Figure 2 paragraph (costs) | $28.80 per test; $3.80 per audited answer; $76,000 per 20,000-answer audit | `03_worked_examples.py` | `results/worked_examples/summary.md` |
| Figure 2 (k = 1) and the Appendix B note (k = 0.1) | $13.58 / $7.30 / $4.41 / $4.23 (lowest, 10,000 tests) / $4.50; k = 0.1 lowest ≈ $0.51 near 2,000 tests, $1.23 at 30,000 | `04_figure2.py` | `results/figure2/figure2_data.csv`, `figure2.png` |
| Figure 1 | diagram, no data | `figure1.py` | `results/figure1/figure1.png` (box text in `docs/figure1.md`) |
| Every number above | checked against an independent implementation | `05_check_paper_numbers.py` | printed PASS/FAIL |

Notes:
- The paper's Figure 2 was restyled for layout. Its values are the ones in `results/figure2/figure2_data.csv`.
- Table 1's "total cost" adds the developer's testing cost ($28.80 per test, spread over 1 million answers) to
  the risk cost.

## Citation

Esteva, S. (2026). *Pricing the absence of evidence in AI evaluations* [Final paper, CS 283 / COMM 252A, Stanford University].
