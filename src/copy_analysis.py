"""Step 10d: the copy extension (C7, D-037) against drawing from memory (C0 of the main run).

Usage:
  python src/copy_analysis.py
  python src/copy_analysis.py --copy-run ext_copy_claude-sonnet-5-5 --memory-run main_claude-sonnet-5-5
Writes analysis/<copy run>/: copy_trials.csv, copy_by_country.csv, copy_summary.csv,
fig_copy_vs_memory.png and fig_copy_worst.png. Each copy is paired with the memory drawing of the same
country and sample; intervals resample countries, as in analysis.py (D-029).
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

from analysis import CELLS, _save, bootstrap
from groundtruth import ROOT, load_countries
from llm import RunLog
from plots import COPY_GALLERY_TITLE, SELECTED, SURFACE, TEXT, TEXT_MUTED, _style, plot_round0_gallery

COPY_COLOR = SELECTED
MEMORY_COLOR = TEXT_MUTED
WORST = 6   # countries in the gallery of the weakest copies


def paired(copy_rows: list[dict], memory_rows: list[dict], specs: dict) -> pd.DataFrame:
    """One row per trial with both a copy (C7) and a memory drawing (C0 round 0).

    memory_thought is None when the memory call's log has no thinking_tokens.
    """
    def frame(rows, condition, call_type, prefix):
        picked = [r for r in rows if r["condition"] == condition and r["call_type"] == call_type]
        return pd.DataFrame([{"country": r["country"], "sample": r["sample"], prefix: r["iou"],
                              f"{prefix}_thinking_tokens": r.get("thinking_tokens")} for r in picked],
                            columns=["country", "sample", prefix, f"{prefix}_thinking_tokens"])

    p = frame(copy_rows, "C7", "copy", "copy").merge(frame(memory_rows, "C0", "draw", "memory"),
                                                    on=["country", "sample"])
    p["diff"] = p["copy"] - p["memory"]
    p["memory_thought"] = p["memory_thinking_tokens"].map(lambda t: None if pd.isna(t) else bool(t > 0))
    p["cell"] = p["country"].map(lambda c: f"{specs[c]['familiarity']} / {specs[c]['shape']}")
    p["disc_iou"] = p["country"].map(lambda c: specs[c]["disc_iou"])
    return p


def by_country(p: pd.DataFrame) -> pd.DataFrame:
    """Per country: mean copy and memory IoU, their difference, the weakest copy, and memory samples that thought."""
    g = p.groupby("country")
    out = pd.DataFrame({"cell": g["cell"].first(), "disc_iou": g["disc_iou"].first(), "copy": g["copy"].mean(),
                        "memory": g["memory"].mean(), "diff": g["diff"].mean(), "worst_copy": g["copy"].min(),
                        "samples": g.size(),
                        "memory_thought": g["memory_thought"].agg(lambda s: sum(v is True for v in s))})
    return out.sort_values("copy").reset_index()


def summary(p: pd.DataFrame) -> pd.DataFrame:
    """Copy, memory and copy minus memory for all trials, split by memory thinking, and per cell."""
    thought = p["memory_thought"]
    groups = [("all", p),
              ("memory didn't think", p[thought.map(lambda v: v is False)]),
              ("memory thought", p[thought.map(lambda v: v is True)])]
    groups += [(cell, p[p["cell"] == cell]) for cell in CELLS]
    recs = []
    for name, sub in groups:
        if sub.empty:
            continue
        copy, _, _, n = bootstrap(sub, "copy")
        memory, _, _, _ = bootstrap(sub, "memory")
        m, lo, hi, _ = bootstrap(sub, "diff")
        recs.append({"group": name, "trials": len(sub), "countries": n, "copy": copy, "memory": memory,
                     "diff": m, "lo": lo, "hi": hi})
    return pd.DataFrame(recs, columns=["group", "trials", "countries", "copy", "memory", "diff", "lo", "hi"])


def fig_copy_vs_memory(countries: pd.DataFrame, model: str, path: Path) -> Path:
    """One line per country from its memory score to its copy score; countries come in the order given, bottom up."""
    t = countries.reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(8, 0.3 * len(t) + 1.6), dpi=150)
    _style(ax)
    ax.grid(axis="y", visible=False)
    for i, r in t.iterrows():
        ax.plot([r["memory"], r["copy"]], [i, i], color=TEXT_MUTED, linewidth=1, alpha=0.6, zorder=1)
        thought = r["memory_thought"] * 2 > r["samples"]
        ax.plot(r["memory"], i, "D" if thought else "o", color=MEMORY_COLOR, markersize=6,
                markeredgecolor=SURFACE, markeredgewidth=1.2, zorder=2)
        ax.plot(r["copy"], i, "o", color=COPY_COLOR, markersize=7, markeredgecolor=SURFACE,
                markeredgewidth=1.2, zorder=3)
        ax.annotate(f"{r['diff']:+.2f}", (1.0, i), xytext=(8, 0), textcoords="offset points", va="center",
                    fontsize=7.5, color=TEXT_MUTED, annotation_clip=False)
    ax.set_yticks(range(len(t)))
    ax.set_yticklabels(t["country"], fontsize=8, color=TEXT)
    ax.set_xlim(0, 1.0)
    ax.set_ylim(-0.7, len(t) - 0.3)
    ax.set_xlabel("IoU with the true outline (mean of the samples)", color=TEXT, fontsize=9)
    ax.annotate("copy minus\nmemory", (1.0, len(t) - 0.5), xytext=(8, 4), textcoords="offset points",
                fontsize=7, color=TEXT_MUTED, annotation_clip=False, va="bottom")
    ax.set_title(f"Copying the true outline vs drawing from memory ({model})", color=TEXT, fontsize=11, loc="left")
    handles = [Line2D([], [], marker="o", linestyle="", color=COPY_COLOR, markersize=7, label="copy from the picture (C7)"),
               Line2D([], [], marker="o", linestyle="", color=MEMORY_COLOR, markersize=6,
                      label="from memory (C0), no hidden thinking"),
               Line2D([], [], marker="D", linestyle="", color=MEMORY_COLOR, markersize=6,
                      label="from memory (C0), most samples thought")]
    # Lower left stays empty: the best copies, at the bottom, were also drawn well from memory.
    leg = ax.legend(handles=handles, loc="lower left", frameon=True, facecolor=SURFACE, edgecolor=SURFACE,
                    fontsize=7.5)
    for txt in leg.get_texts():
        txt.set_color(TEXT)
    return _save(fig, path)


def analyse(copy_rows: list[dict], memory_rows: list[dict], specs: dict, out: Path, model: str = "") -> dict:
    out.mkdir(parents=True, exist_ok=True)
    p = paired(copy_rows, memory_rows, specs)
    countries = by_country(p)
    table = summary(p)
    p.to_csv(out / "copy_trials.csv", index=False)
    countries.to_csv(out / "copy_by_country.csv", index=False)
    table.to_csv(out / "copy_summary.csv", index=False)
    fig_copy_vs_memory(countries.iloc[::-1], model, out / "fig_copy_vs_memory.png")
    worst = set(countries["country"].head(WORST))
    copies = [r for r in copy_rows if r["condition"] == "C7" and r["country"] in worst]
    if copies:
        plot_round0_gallery(copies, specs, out / "fig_copy_worst.png", f"{COPY_GALLERY_TITLE}: the {WORST} weakest")
    return {"trials": p, "countries": countries, "summary": table}


def main(argv=None):
    import json

    import yaml
    ap = argparse.ArgumentParser()
    ap.add_argument("--copy-run", default="ext_copy_claude-sonnet-5-5")
    ap.add_argument("--memory-run", default="main_claude-sonnet-5-5")
    ap.add_argument("--out", help="output directory (default: analysis/<copy run>)")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load((ROOT / "configs" / "default.yaml").read_text(encoding="utf-8"))
    runs = ROOT / cfg["runs_dir"]
    for run in (args.copy_run, args.memory_run):
        if not (runs / run / "calls.jsonl").exists():
            raise SystemExit(f"No log at {runs / run / 'calls.jsonl'}")
    models = {json.loads((runs / run / "config.json").read_text(encoding="utf-8"))["model"]["name"]
              for run in (args.copy_run, args.memory_run)}
    if len(models) != 1:
        raise SystemExit(f"The two runs use different models ({', '.join(sorted(models))}); compare like with like")
    out = Path(args.out) if args.out else ROOT / "analysis" / args.copy_run
    res = analyse(RunLog(runs / args.copy_run / "calls.jsonl").rows(),
                  RunLog(runs / args.memory_run / "calls.jsonl").rows(),
                  {c["name"]: c for c in load_countries()}, out, models.pop())
    print("\nCopy (C7) against memory (C0), 95% CI over countries\n"
          + res["summary"].to_string(index=False, float_format="{:.3f}".format))
    print(f"\nWrote figures and tables to {out}")


if __name__ == "__main__":
    main()
