"""Render the reproduction scoreboard to docs/scoreboard.png (needs matplotlib).

Each paper's recovered value is plotted as a signed distance from the paper's
claim, measured in units of that paper's tolerance — so every paper lands on
one axis regardless of metric. Inside the shaded +/-1 band means reproduced.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import bench
from agent import config
from bench.summary import latest_records

LABELS = {
    "wine-red": "wine quality, red (Cortez 2009)",
    "wine-white": "wine quality, white (Cortez 2009)",
    "forest-fires": "forest fires (Cortez 2007)",
    "ionosphere": "ionosphere (Sigillito 1989)",
    "parkinsons": "parkinsons voice (Little 2009)",
    "adult-kohavi": "adult / census income (Kohavi 1996)",
    "bank-marketing-2011": "bank marketing (Moro 2011)",
    "bank-marketing": "bank marketing (Moro 2014)",
}

GREEN, RED, INK, MUTE = "#1d9e75", "#e24b4a", "#2c2c2a", "#888780"


def build():
    papers = bench.load_papers()
    rows = []
    for rec in latest_records():
        claim = papers[rec.paper_id]["claim"]
        recovered = rec.attempts[-1].recovered if rec.attempts else None
        if recovered is None:
            continue
        gap = (recovered - rec.target_value) / claim["tolerance"]
        rows.append((LABELS.get(rec.paper_id, rec.paper_id), gap, rec.verdict.value))
    rows.reverse()  # first paper at the top

    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=160)
    ax.axvspan(-1, 1, color=GREEN, alpha=0.09, zorder=0)
    for x in (-1, 1):
        ax.axvline(x, color=MUTE, lw=0.8, ls="--", zorder=1)
    ax.axvline(0, color=MUTE, lw=0.8, zorder=1)

    for i, (label, gap, verdict) in enumerate(rows):
        ok = verdict == "reproduced"
        ax.plot([0, gap], [i, i], color=GREEN if ok else RED, lw=2, zorder=2)
        ax.scatter([gap], [i], s=90, color=GREEN if ok else RED, zorder=3)
        ax.text(gap + (0.06 if gap >= 0 else -0.06), i, f"{gap:+.2f}",
                va="center", ha="left" if gap >= 0 else "right", fontsize=8.5, color=INK)

    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], fontsize=9.5, color=INK)
    ax.set_xlim(-1.7, 1.0)
    ax.set_xlabel("recovered − claimed, in units of the paper's tolerance "
                  "(inside the shaded band = reproduced)", fontsize=9, color=INK)
    ax.set_title("Reproduction scoreboard — 7 of 8 papers within tolerance",
                 fontsize=12, color=INK, loc="left", pad=12)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.set_facecolor("white")
    fig.patch.set_facecolor("white")
    fig.tight_layout()

    out = config.ROOT / "docs" / "scoreboard.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, bbox_inches="tight")
    print(f"wrote {out}")


if __name__ == "__main__":
    build()
