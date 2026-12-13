# Copyright 2026 ple-sitecheck authors
# Licensed under the Apache License, Version 2.0; see LICENSE.
"""Figure 3 (v6, real data): where R1 lost its points, by discipline and failure category.
    python fig3_failures.py [--data results_real.csv]  -> fig3_failures.png
One category per task, assigned by rule from the grader output (results_real.csv column `category`):
deliverable never written (harness wrote a placeholder) | file rejected by grader (grader could not read or
validate the model file) | hard gate: clashes | hard constraint missed (checks task, hard_pass_rate 0) |
checks partial | rubric items missed. Points lost = 1 - score."""
import argparse, collections, csv, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = pathlib.Path(__file__).parent
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
DISC = ["structural", "civil", "electrical", "mechanical"]
CATS = [  # engineering content first, loop/tooling last
  ("rubric items missed", "#257de0"), ("hard constraint missed", "#f47230"), ("checks partial", "#00b894"),
  ("hard gate: clashes", "#f2a600"), ("file rejected by grader", "#ee7fac"), ("deliverable never written", "#008a17")]

def style(ax, g):
  for s in ("top", "right"): ax.spines[s].set_visible(False)
  for s in ("left", "bottom"): ax.spines[s].set_color(AXIS)
  ax.tick_params(colors=MUTED, labelsize=9, length=3); ax.grid(True, axis=g, color=GRID, linewidth=0.8); ax.set_axisbelow(True)

def main():
  ap = argparse.ArgumentParser(); ap.add_argument("--data", default=str(HERE / "results_real.csv")); a = ap.parse_args()
  rows = [r for r in csv.DictReader(open(a.data)) if r["run"] in ("r1-E", "r1b-E")]
  lost, cnt, ntask = collections.defaultdict(float), collections.Counter(), collections.Counter(r["domain"] for r in rows)
  for r in rows:
    lost[(r["domain"], r["category"])] += 1 - float(r["score"]); cnt[(r["domain"], r["category"])] += 1
  fig, (ax, bx) = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=160, gridspec_kw={"width_ratios": [1.1, 1]})
  style(ax, "y"); bottom = [0.0] * len(DISC)
  for c, col in CATS:
    h = [lost[(d, c)] for d in DISC]
    ax.bar(range(len(DISC)), h, 0.56, bottom=bottom, color=col, edgecolor="white", linewidth=2, label=c)
    for i, d in enumerate(DISC):
      if h[i] >= 0.5:
        ax.text(i, bottom[i] + h[i] / 2, str(cnt[(d, c)]), ha="center", va="center", fontsize=8.5, color="#0b0b0b", fontweight="bold")
    bottom = [b + v for b, v in zip(bottom, h)]
  for i, d in enumerate(DISC):
    ax.text(i, bottom[i] + 0.08, f"{bottom[i]:.1f} of {ntask[d]} lost", ha="center", va="bottom", fontsize=9, color=INK)
  ax.set_xticks(range(len(DISC))); ax.set_xticklabels([f"{d}\n({ntask[d]} tasks)" for d in DISC], color=INK, fontsize=9.5)
  ax.set_ylim(0, max(bottom) * 1.6); ax.set_ylabel("task points lost (sum of 1 - score)", color=MUTED, fontsize=9.5)
  ax.set_title("R1 points lost by discipline (numbers in bars: tasks)", loc="left", fontsize=11, color=INK, fontweight="bold")
  ax.legend(loc="upper left", fontsize=8, frameon=False, labelcolor=INK, ncol=2)
  style(bx, "x")
  tot = [(sum(lost[(d, c)] for d in DISC), sum(cnt[(d, c)] for d in DISC), c, col) for c, col in CATS]
  allv = sum(t[0] for t in tot)
  bx.barh(range(len(tot)), [t[0] for t in tot], 0.56, color=[t[3] for t in tot], edgecolor="white", linewidth=2)
  for y, t in enumerate(tot):
    bx.text(t[0] + allv * 0.01, y, f"{t[0]:.1f} pts, {t[1]} task{"s" if t[1] != 1 else ""} ({t[0] / allv:.0%})", va="center", fontsize=8.8, color=INK)
  bx.set_yticks(range(len(tot))); bx.set_yticklabels([t[2] for t in tot], color=INK, fontsize=9); bx.invert_yaxis()
  bx.set_xlim(0, max(t[0] for t in tot) * 1.6); bx.set_xlabel(f"task points lost, all disciplines (total {allv:.1f} of 29)", color=MUTED, fontsize=9.5)
  bx.set_title("By failure category (one per task)", loc="left", fontsize=11, color=INK, fontweight="bold")
  fig.tight_layout(); out = HERE / "fig3_failures.png"; fig.savefig(out, facecolor="white"); print("wrote", out)

if __name__ == "__main__":
  main()
