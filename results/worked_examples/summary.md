# Worked examples (all prices per answer)

Cost of harm C: medication_check $290,719.74, chart_review $245,855.24, patient_message $182,314.25
r x C: medication_check $2,616.48, chart_review $2,212.70, patient_message $1,640.83
Cost per test: $28.80; cost per audited answer: $3.80

## Table 1, medication check, k = 0.1

| Scenario | Tests | Audit | Estimated | Risk cost | Total (1M answers) |
|---|---|---|---|---|---|
| Minimal tester | 0 / 300 | 20 | $3.20 | $0.68 | $0.69 |
| Standard tester | 3 / 3,000 | 20 | $0.76 | $0.43 | $0.52 |
| Rigorous tester | 30 / 30,000 | 20 | $0.37 | $0.35 | $1.21 |
| Safer in real use | 3 / 3,000 | 10 | $0.76 | $0.30 | $0.39 |
| Somewhat worse | 3 / 3,000 | 60 | $0.76 | $1.03 | $1.12 |
| Much worse | 3 / 3,000 | 200 | $0.76 | $4.64 | $4.73 |

Minimal tester pays 58% more risk cost than the standard tester.
Untested system: $261.65 up front; after an audit as clean as the others it still pays $26.53.

## Table 1, medication check, k = 1

| Scenario | Tests | Audit | Estimated | Risk cost | Total (1M answers) |
|---|---|---|---|---|---|
| Minimal tester | 0 / 300 | 20 | $31.98 | $6.78 | $6.79 |
| Standard tester | 3 / 3,000 | 20 | $7.64 | $4.30 | $4.38 |
| Rigorous tester | 30 / 30,000 | 20 | $3.73 | $3.48 | $4.34 |
| Safer in real use | 3 / 3,000 | 10 | $7.64 | $3.04 | $3.13 |
| Somewhat worse | 3 / 3,000 | 60 | $7.64 | $10.30 | $10.38 |
| Much worse | 3 / 3,000 | 200 | $7.64 | $46.44 | $46.53 |

Minimal tester pays 58% more risk cost than the standard tester.
Untested system: $2,616.48 up front; after an audit as clean as the others it still pays $265.28.

## The three question types

| k | Category | Risk cost |
|---|---|---|
| 0.1 | medication_check | $0.43 |
| 0.1 | chart_review | $0.51 |
| 0.1 | patient_message | $0.19 |
| 1 | medication_check | $4.30 |
| 1 | chart_review | $5.07 |
| 1 | patient_message | $1.90 |

Audit of 20,000 answers: $76,000.00 ($0.076 per answer at 1,000,000 answers a year).

