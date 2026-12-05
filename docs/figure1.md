# Figure 1

Figure 1 in the paper ("who does what, before launch, in use, and after the audit") is a conceptual diagram
drawn by the author. It contains no data. `scripts/figure1.py` draws it (`results/figure1/figure1.png`). Its content, row by row:

A government agency sets k, the confidence level L and the risk categories, licenses every third party,
and runs the fund.

**Before launch (the developer's job)**

- A. Test set: questions like those clinicians really ask.
- B. Developer's tests: run in-house or by a hired outside firm.
- C. Graders: AI and physicians label harmful answers.
- D. Estimated risk cost: k × U × r × C per answer; results and methods made public.

**In use**

- E. Clinician asks a question.
- F. Question classifier: sorts it by risk; kept apart from the developer.
- G. Developer's AI answers the question.
- H. The fund holds each answer's estimated risk cost.

**After the audit (the government's job)**

- I. Auditors grade a sample of 20,000 real answers.
- J. Trust number γ: how much the tests still count.
- K. Real-world risk cost: k × Uₐ × r × C, per answer.
- L. Reality adjustment: refund or extra; results made public.

The math behind D, J, K and L is in `src/spark/pricing.py`.
