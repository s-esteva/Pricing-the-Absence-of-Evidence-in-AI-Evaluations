#!/usr/bin/env bash
# Reproduce every number, table and figure in the paper, in order.
# Usage: bash scripts/reproduce_all.sh [--npdb PATH_TO_NPDB_CSV]
# Steps 01-02 need the NPDB file (see data/raw/README.md); without it they skip and the committed
# results/npdb/ files are used. Steps 03-05 need nothing else.
set -euo pipefail
cd "$(dirname "$0")/.."
python scripts/01_npdb_payments.py "$@"
python scripts/02_verify_npdb.py "$@"
python scripts/03_worked_examples.py
python scripts/04_figure2.py
python scripts/05_check_paper_numbers.py
