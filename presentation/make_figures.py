"""Pictures for the slides, all in Arial, made from the saved runs and data/demo/references.json.

Usage:  python3 presentation/make_figures.py
Writes PNGs to presentation/figures/.
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import demo_page as dp  # noqa: E402

OUT = ROOT / "presentation" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "Arial", "font.size": 14, "text.color": "#222222",
                     "axes.labelcolor": "#222222", "xtick.color": "#444444", "ytick.color": "#444444"})

REAL, MODEL, INK = "#9ab6d6", "#f6c177", "#1f2d3d"
DARK, LIGHT = "#2f5f98", "#a9bfd9"
SONNET = ROOT / "runs" / "main_claude-sonnet-5-5" / "calls.jsonl"


def draw(ax, geom, fill, edge=INK, alpha=1.0, lw=1.2):
    for p in dp._polygons(geom):
        x, y = p.exterior.xy
        ax.fill(x, y, fc=fill, ec=edge, lw=lw, alpha=alpha)


def frame(ax, *geoms, pad=0.04):
    import shapely
    x0, y0, x1, y1 = shapely.union_all([g for g in geoms if g is not None]).bounds
    s = max(x1 - x0, y1 - y0) * (1 + 2 * pad)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ax.set_xlim(cx - s / 2, cx + s / 2)
    ax.set_ylim(cy - s / 2, cy + s / 2)
    ax.set_aspect("equal")
    ax.axis("off")


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, facecolor="white", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def italy_trial():
    rows = [json.loads(line) for line in SONNET.read_text().splitlines()]
    mine = [r for r in rows if r["country"] == "Italy" and r["sample"] == 0]
    draws = {(r["condition"], r["round"]): r for r in mine if r["call_type"] != "judge"}
    ratings = {(r["condition"], r["round"]): r["judge_rating"] for r in mine if r["call_type"] == "judge"}
    keys = [("C0", 0), ("C1", 1), ("C1", 2), ("C1", 3)]
    return [(dp.drawing(draws[k]["svg"]), draws[k]["iou"], ratings[k]) for k in keys]


def title_and_overlap():
    _, truth = dp.reference("Italy")
    first = italy_trial()[0][0]
    fig, axes = plt.subplots(1, 2, figsize=(8, 4.2))
    for ax, g, fill, label in [(axes[0], truth, REAL, "The real border"),
                               (axes[1], first, MODEL, "Claude's drawing, from memory")]:
        draw(ax, g, fill)
        frame(ax, truth, first)
        ax.set_title(label, fontsize=16, pad=6)
    save(fig, "title_italy.png")

    fig, ax = plt.subplots(figsize=(4.6, 4.6))
    draw(ax, truth, REAL, alpha=0.85)
    draw(ax, first, MODEL, edge="#8a4b08", alpha=0.6)
    frame(ax, truth, first)
    save(fig, "overlap_italy.png")


def italy_strip():
    _, truth = dp.reference("Italy")
    trial = italy_trial()
    fig, axes = plt.subplots(1, 5, figsize=(15, 4))
    draw(axes[0], truth, REAL)
    frame(axes[0], truth)
    axes[0].set_title("Real border", fontsize=16)
    names = ["First drawing", "Revision 1", "Revision 2", "Revision 3"]
    for ax, name, (g, score, rating) in zip(axes[1:], names, trial):
        draw(ax, truth, REAL, alpha=0.8)
        draw(ax, g, MODEL, edge="#8a4b08", alpha=0.6)
        frame(ax, truth, g)
        ax.set_title(name, fontsize=16)
        ax.text(0.5, -0.06, f"Score {score:.2f}\nIts own rating: {rating}/10", transform=ax.transAxes,
                ha="center", va="top", fontsize=15)
    save(fig, "italy_rounds.png")
    return trial


def countries_grid():
    specs = json.loads(subprocess.check_output(
        ["ruby", "-ryaml", "-rjson", "-e", "puts YAML.load_file(ARGV[0]).to_json",
         str(ROOT / "configs" / "countries.yaml")]))["countries"]
    rows = [("popular", "simple", "Well known,\nsimple shape"), ("popular", "complex", "Well known,\ncomplex shape"),
            ("niche", "simple", "Lesser known,\nsimple shape"), ("niche", "complex", "Lesser known,\ncomplex shape")]
    fig = plt.figure(figsize=(16, 9))
    left, top, w, h = 0.13, 0.99, (0.995 - 0.13) / 6, 0.97 / 4
    for i, (fam, shape, label) in enumerate(rows):
        group = sorted((c for c in specs if c["familiarity"] == fam and c["shape"] == shape), key=lambda c: c["name"])
        y = top - i * h
        fig.text(0.005, y - h / 2, label, fontsize=17, va="center")
        for j, c in enumerate(group):
            _, g = dp.reference(c["name"])
            ax = fig.add_axes((left + j * w + 0.008, y - h + 0.045, w - 0.016, h - 0.06))
            draw(ax, g, REAL, lw=1.0)
            frame(ax, g, pad=0.02)
            name = "Rep. of the Congo" if c["name"] == "Republic of the Congo" else c["name"]
            fig.text(left + (j + 0.5) * w, y - h + 0.022, name, fontsize=15, ha="center", va="center")
    fig.savefig(OUT / "countries_24.png", dpi=200, facecolor="white")
    plt.close(fig)


def read_csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


METHODS = [("C1", "Look again"), ("C2", "Reread the code"), ("C5", "Get its score"),
           ("C3_judge", "Start over\n(model picks)")]


def fmt(m):
    return "0.00" if abs(m) < 0.005 else f"{m:+.2f}"


def results_chart():
    def gains(model):
        t = {r["comparison"]: r for r in read_csv(ROOT / "analysis" / f"main_claude-{model}-5-5" / "contrasts.csv")}
        names = {"C1": "C1 image+code", "C2": "C2 code only", "C5": "C5 +IoU score", "C3_judge": "C3 resample (judge pick)"}
        return {c: t[f"gain {names[c]}"] for c, _ in METHODS}

    data = {"Sonnet 5.5": gains("sonnet"), "Haiku 5.5": gains("haiku")}
    fig, ax = plt.subplots(figsize=(8, 5.4))
    n = len(METHODS)
    for k, (model, color) in enumerate([("Sonnet 5.5", DARK), ("Haiku 5.5", LIGHT)]):
        for i, (c, _) in enumerate(METHODS):
            r = data[model][c]
            m, lo, hi = float(r["mean"]), float(r["lo"]), float(r["hi"])
            y = (n - 1 - i) + (0.2 if k == 0 else -0.2)
            ax.barh(y, m, height=0.36, color=color, label=model if i == 0 else None)
            ax.plot([lo, hi], [y, y], color="#222222", lw=1.3)
            ax.text(hi + 0.006 if m >= 0 else lo - 0.006, y, fmt(m), va="center",
                    ha="left" if m >= 0 else "right", fontsize=13)
    ax.axvline(0, color="#222222", lw=1)
    ax.set_yticks(range(n))
    ax.set_yticklabels([label for _, label in METHODS][::-1], fontsize=15)
    ax.set_xlim(-0.2, 0.14)
    ax.set_xlabel("Change in score after 3 more tries (0 = no change)", fontsize=14)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="upper right", frameon=False, fontsize=14)
    save(fig, "results.png")
    return data


def thinking_chart():
    t = read_csv(ROOT / "analysis" / "main_claude-sonnet-5-5" / "thinking_split.csv")
    get = {(r["round0"], r["condition"]): r for r in t}
    fig, ax = plt.subplots(figsize=(7.6, 5))
    groups = [("thought", "First drawing used thinking", DARK), ("no thinking", "First drawing didn't", LIGHT)]
    for k, (key, label, color) in enumerate(groups):
        trials = get[(key, "C1")]["trials"]
        for i, (c, _) in enumerate(METHODS):
            r = get[(key, c)]
            m, lo, hi = float(r["mean"]), float(r["lo"]), float(r["hi"])
            x = i + (-0.2 if k == 0 else 0.2)
            ax.bar(x, m, width=0.36, color=color, label=f"{label} ({trials} tries)" if i == 0 else None)
            ax.plot([x, x], [lo, hi], color="#222222", lw=1.3)
            ax.text(x, (hi + 0.012) if m >= 0 else (lo - 0.012), fmt(m), ha="center",
                    va="bottom" if m >= 0 else "top", fontsize=12)
    ax.axhline(0, color="#222222", lw=1)
    ax.set_xticks(range(len(METHODS)))
    ax.set_xticklabels([label for _, label in METHODS], fontsize=13)
    ax.set_ylim(-0.42, 0.3)
    ax.set_ylabel("Change in score after 3 more tries", fontsize=13)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="x", length=0)
    ax.legend(loc="upper left", frameon=False, fontsize=12)
    save(fig, "thinking.png")


if __name__ == "__main__":
    title_and_overlap()
    trial = italy_strip()
    countries_grid()
    data = results_chart()
    thinking_chart()
    print("Italy:", [(round(s, 3), r) for _, s, r in trial])
    for model, d in data.items():
        print(model, {c: round(float(r["mean"]), 3) for c, r in d.items()})
    print("Wrote", sorted(p.name for p in OUT.iterdir()))
