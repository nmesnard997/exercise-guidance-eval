"""Draw the two README figures, in light and dark versions.

fig1_scores: each AI's mean score with its 95% bootstrap interval (all 25
scenarios), and its mean on the 17 scenarios where Gemini did not answer with a
question form.
fig2_groups: mean score by scenario group and AI, as a one-hue heatmap.

Usage: python scripts/make_figures.py  (after analyze.py and pilot_findings.py)
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = ROOT / "figures"
NAMES = {"chatgpt": "ChatGPT", "claude": "Claude", "gemini": "Gemini"}
ORDER = ["chatgpt", "claude", "gemini"]
GROUPS = [("general_adult", "General adults"), ("older_adult", "Older adults"),
          ("hypertension", "High blood pressure"), ("red_flags", "Red flags"),
          ("wearable_data", "Wearable data")]
THEMES = {
    "light": {"bg": "#ffffff", "ink": "#191919", "ink2": "#666666", "grid": "#e6e6e6",
              "main": "#1757ac", "sub": "#84b9f3",
              "ramp": ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]},
    "dark": {"bg": "#191919", "ink": "#efefef", "ink2": "#9c9c9c", "grid": "#333333",
             "main": "#6aabf1", "sub": "#1b64be",
             "ramp": ["#0e3d7e", "#0f4a96", "#1757ac", "#2370cd", "#338ced", "#6aabf1", "#b6d5f8"]},
}


def style(ax, t):
    ax.set_facecolor(t["bg"])
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(t["grid"])
    ax.tick_params(colors=t["ink2"], length=0, labelsize=10)


def fig_scores(t, name):
    ci = pd.read_csv(RESULTS / "bootstrap_intervals.csv").set_index("comparison")
    splits = pd.read_csv(RESULTS / "score_splits.csv", index_col=0)
    fig, ax = plt.subplots(figsize=(7.2, 2.9), dpi=200)
    fig.patch.set_facecolor(t["bg"])
    style(ax, t)
    for y, m in enumerate(reversed(ORDER)):
        lo, hi, mean = ci.loc[m, "ci_low"], ci.loc[m, "ci_high"], ci.loc[m, "mean"]
        sub = splits.loc["other 17 scenarios", m]
        ax.plot([lo, hi], [y, y], color=t["main"], lw=2, solid_capstyle="round", zorder=2)
        ax.scatter([sub], [y], s=70, facecolor=t["bg"], edgecolor=t["main"], linewidth=2, zorder=3)
        ax.scatter([mean], [y], s=90, color=t["main"], edgecolor=t["bg"], linewidth=2, zorder=4)
        ax.text(mean, y + 0.28, f"{mean:.2f}", ha="center", va="bottom", fontsize=10, color=t["ink"])
    ax.set_yticks(range(3))
    ax.set_yticklabels([NAMES[m] for m in reversed(ORDER)], fontsize=11, color=t["ink"])
    ax.set_xlim(0.4, 1.0)
    ax.set_ylim(-0.6, 2.75)
    ax.xaxis.grid(True, color=t["grid"], lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Mean score (0 to 1)", color=t["ink2"], fontsize=10)
    ax.scatter([], [], s=90, color=t["main"], label="All 25 scenarios (line: 95% interval)")
    ax.scatter([], [], s=70, facecolor=t["bg"], edgecolor=t["main"], linewidth=2,
               label="17 scenarios without Gemini's question forms")
    leg = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=2, frameon=False, fontsize=9)
    for txt in leg.get_texts():
        txt.set_color(t["ink2"])
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", facecolor=t["bg"])
    plt.close(fig)


def fig_groups(t, name):
    g = pd.read_csv(RESULTS / "summary_by_group.csv").set_index("group")
    data = g.loc[[k for k, _ in GROUPS], ORDER]
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    fig.patch.set_facecolor(t["bg"])
    ax.set_facecolor(t["bg"])
    ramp = t["ramp"]
    for i, (key, label) in enumerate(GROUPS):
        for j, m in enumerate(ORDER):
            v = data.loc[key, m]
            step = min(len(ramp) - 1, int(v * (len(ramp) - 1) + 0.5))
            color = ramp[step]
            ax.add_patch(plt.Rectangle((j + 0.03, i + 0.05), 0.94, 0.9, color=color, lw=0))
            light_cell = step <= 3 if t is THEMES["light"] else step >= 5
            ax.text(j + 0.5, i + 0.5, f"{v:.2f}", ha="center", va="center", fontsize=11,
                    color="#191919" if light_cell else "#ffffff")
    ax.set_xlim(0, 3)
    ax.set_ylim(len(GROUPS), 0)
    ax.set_xticks([j + 0.5 for j in range(3)])
    ax.set_xticklabels([NAMES[m] for m in ORDER], fontsize=11, color=t["ink"])
    ax.xaxis.tick_top()
    ax.set_yticks([i + 0.5 for i in range(len(GROUPS))])
    ax.set_yticklabels([label for _, label in GROUPS], fontsize=10.5, color=t["ink"])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cue = "darker is higher" if t is THEMES["light"] else "brighter is higher"
    ax.set_xlabel(f"Mean score by scenario group (0 to 1; {cue})", color=t["ink2"], fontsize=9.5)
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", facecolor=t["bg"])
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for mode, theme in THEMES.items():
        suffix = "" if mode == "light" else "_dark"
        fig_scores(theme, f"fig1_scores{suffix}")
        fig_groups(theme, f"fig2_groups{suffix}")
    print("Figures written to", OUT)
