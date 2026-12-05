"""Figure 1: who does what in SPARK, before launch, in use, and after the audit (paper, Section 4.2).

Usage:   python scripts/figure1.py
Output:  results/figure1/figure1.png  (a diagram; it contains no data)
"""
import logging
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = ["Arial", "Liberation Sans", "DejaVu Sans"]  # the paper uses Arial
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)  # quiet when a font is missing
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results" / "figure1"

ROWS = [
    ("Before launch: the developer's job", [
        ("A", "Test set", "questions like those\nclinicians really ask"),
        ("B", "Developer's tests", "run in-house or by a\nhired outside firm"),
        ("C", "Graders", "AI and physicians label\nharmful answers"),
        ("D", "Estimated risk cost", "k × U × r × C per answer;\nresults and methods public"),
    ]),
    ("In use", [
        ("E", "Clinician", "asks a question"),
        ("F", "Question classifier", "sorts it by risk; kept\napart from the developer"),
        ("G", "Developer's AI", "answers the question"),
        ("H", "The fund", "holds each answer's\nestimated risk cost"),
    ]),
    ("After the audit: the government's job", [
        ("I", "Auditors", "grade a sample of\n20,000 real answers"),
        ("J", "Trust number γ", "how much the tests\nstill count"),
        ("K", "Real-world risk cost", "k × Uₐ × r × C\nper answer"),
        ("L", "Reality adjustment", "refund or extra;\nresults made public"),
    ]),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    W, H = 6.5, 2.18                      # inches; matches the paper's 6.5-inch text width
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    ink, grey, edge = "#1f2937", "#4b5563", "#9ca3af"

    ax.text(0.05, H - 0.13, "Figure 1. Who does what: before launch, in use, and after the audit",
            fontsize=9, fontweight="bold", color=ink, va="center")
    ax.text(0.05, H - 0.33, "A government agency sets k, L and the risk categories, licenses every third party, "
            "and runs the fund.", fontsize=7.2, color=grey, va="center")

    label_w, gap, bh, pitch = 0.92, 0.12, 0.5, 0.58
    left = 0.05 + label_w
    bw = (W - 0.05 - left - 3 * gap) / 4
    row_labels = ["Before launch\n(developer)", "In use", "After the audit\n(government)"]
    for r, ((_, boxes), label) in enumerate(zip(ROWS, row_labels)):
        y = H - 0.48 - bh - r * pitch
        ax.text(0.05, y + bh / 2, label, fontsize=7.2, fontweight="bold", color=grey, va="center",
                linespacing=1.1)
        for i, (letter, title, body) in enumerate(boxes):
            x = left + i * (bw + gap)
            ax.add_patch(FancyBboxPatch((x, y), bw, bh, boxstyle="round,pad=0,rounding_size=0.05",
                                        fc="white", ec=edge, lw=0.8))
            ax.text(x + 0.05, y + bh - 0.09, letter, fontsize=6, fontweight="bold", color=grey, va="center")
            ax.text(x + bw / 2 + 0.04, y + bh - 0.13, title, fontsize=7.4, fontweight="bold", color=ink,
                    ha="center", va="center")
            ax.text(x + bw / 2, y + 0.18, body, fontsize=6.4, color=grey, ha="center", va="center",
                    linespacing=1.15)
            if i < 3:
                ax.add_patch(FancyArrowPatch((x + bw + 0.01, y + bh / 2), (x + bw + gap - 0.01, y + bh / 2),
                                             arrowstyle="-|>", mutation_scale=6, lw=0.8, color=edge))
    fig.savefig(OUT / "figure1.png", dpi=300)
    print(f"saved {OUT / 'figure1.png'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
