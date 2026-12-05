"""SPARK: the pricing model from "Pricing the Absence of Evidence in AI Evaluations" (CS 283, Fall 2026)."""
from .pricing import (cost_of_harm, cost_per_audited_answer, cost_per_test, fisher_one_sided_p, load_params,
                      policy_kwargs, settle, trust_weight, upper_bound)

__all__ = ["cost_of_harm", "cost_per_audited_answer", "cost_per_test", "fisher_one_sided_p", "load_params",
           "policy_kwargs", "settle", "trust_weight", "upper_bound"]
