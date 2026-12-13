# Copyright 2026 ple-sitecheck authors
# Licensed under the Apache License, Version 2.0; see LICENSE.
"""Figure 2 (v6, real data): score against cost per task.
    python fig2_score_cost.py [--data results_real.csv]  -> fig2_score_cost.png
Left: the 29 R1 tasks (GLM-5.2, harness h7e, one attempt each). Right: the 10 tasks re-run on later harness
versions, R1 (hollow) -> last re-run (filled). Cost = agent tokens at the proxy price (tok_cost_usd)."""
import argparse, csv, pathlib, statistics as st
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = pathlib.Path(__file__).parent
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
COL = {"rubric": "#257de0", "checks": "#f47230", "checks-judge": "#00b894"}
NAME = {"rubric": "rubric (LLM judge)", "checks": "checks (script)", "checks-judge": "checks + judge"}
MARK = {"rubric": "o", "checks": "s", "checks-judge": "^"}
R1 = ("r1-E", "r1b-E"); SKIP = R1 + ("ab2-E", "r2t-E")

def style(ax):
  for s in ("top", "right"): ax.spines[s].set_visible(False)
  for s in ("left", "bottom"): ax.spines[s].set_color(AXIS)
  ax.tick_params(colors=MUTED, labelsize=9, length=3); ax.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)

def main():
  ap = argparse.ArgumentParser(); ap.add_argument("--data", default=str(HERE / "results_real.csv")); a = ap.parse_args()
  rows = list(csv.DictReader(open(a.data)))
  r1 = [r for r in rows if r["run"] in R1]
  fig, (ax, bx) = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=160, gridspec_kw={"width_ratios": [1.2, 1]})
  style(ax)
  for g in COL:
    pts = [r for r in r1 if r["grading"] == g]
    ax.scatter([float(r["tok_cost_usd"]) for r in pts], [float(r["score"]) for r in pts], s=70, marker=MARK[g],
               facecolors=COL[g], edgecolors="white", linewidths=1.5, zorder=3,
               label=f"{NAME[g]}: {len(pts)} tasks, mean {st.mean(float(r['score']) for r in pts):.2f}")
  for r in r1:
    s, c = float(r["score"]), float(r["tok_cost_usd"])
    if s >= 0.6:
      ax.annotate(r["task"][:24], (c, s), xytext=(6, 4), textcoords="offset points", fontsize=7.5, color=INK)
  m = st.mean(float(r["score"]) for r in r1); cpt = st.mean(float(r["tok_cost_usd"]) for r in r1)
  ax.axhline(m, color=MUTED, lw=1, ls="--"); ax.text(2.2, m + 0.015, f"R1 mean {m:.3f} at ${cpt:.2f}/task", color=MUTED, fontsize=8.5)
  ax.text(4.2, 0.03, "4 zeros: estimate (no file), site model (file rejected), 2 MEP routings (clashes)", fontsize=7.5, color=MUTED)
  ax.set_xlim(0, 8.5); ax.set_ylim(-0.03, 1.05)
  ax.set_xlabel("agent cost per task, USD (GLM-5.2 tokens at proxy price)", color=MUTED, fontsize=9.5)
  ax.set_ylabel("task score (0-1)", color=MUTED, fontsize=9.5)
  ax.set_title("R1: 29 dev tasks, one attempt each", loc="left", fontsize=11, color=INK, fontweight="bold")
  ax.legend(loc="upper right", fontsize=8.3, frameon=False, labelcolor=INK)
  style(bx)
  base = {r["task"]: r for r in r1}; last = {}
  for r in rows:
    if r["run"] not in SKIP and r["score"] != "": last[r["task"]] = r
  for t, r in sorted(last.items()):
    b = base[t]; g = b["grading"]
    x0, y0, x1, y1 = float(b["tok_cost_usd"]), float(b["score"]), float(r["tok_cost_usd"]), float(r["score"])
    bx.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", color=COL[g], lw=1.3, shrinkA=5, shrinkB=5))
    bx.scatter(x0, y0, s=60, marker=MARK[g], facecolors="white", edgecolors=COL[g], linewidths=1.8, zorder=3)
    bx.scatter(x1, y1, s=60, marker=MARK[g], facecolors=COL[g], edgecolors="white", linewidths=1.5, zorder=3)
    if abs(y1 - y0) >= 0.08:
      bx.annotate(f"{t[:22]} {y0:.2f}->{y1:.2f}", (x1, y1), xytext=(6, -3), textcoords="offset points", fontsize=7.5, color=INK)
  bx.set_xlim(0, 10.5); bx.set_ylim(-0.03, 1.05)
  bx.set_xlabel("agent cost per task, USD", color=MUTED, fontsize=9.5)
  bx.set_title("10 tasks re-run on later harness versions\n(hollow = R1, filled = last re-run)", loc="left", fontsize=11, color=INK, fontweight="bold")
  fig.tight_layout(); out = HERE / "fig2_score_cost.png"; fig.savefig(out, facecolor="white"); print("wrote", out)

if __name__ == "__main__":
  main()
