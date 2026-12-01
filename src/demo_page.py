"""Shapes, scoring and HTML pages for the talk demo (see demo.py).

Needs only shapely, so it runs without the rest of the experiment's packages. The path reader
covers what the models write (M L H V Q C Z); scores use the same alignment as the experiment.
"""
import html
import json
import re
from pathlib import Path

import shapely
from shapely import affinity
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parent.parent
REFERENCES = ROOT / "data" / "demo" / "references.json"
CURVE_SAMPLES = 16


# ---------- shapes ----------

def svg_rings(svg: str) -> list[list[tuple[float, float]]] | None:
    """Point lists for every subpath in the SVG's <path> elements, or None if it can't be read."""
    if not svg or re.search(r"<(polygon|rect|circle|ellipse)\b|\stransform=", svg):
        return None
    rings = []
    for d in re.findall(r"""\sd\s*=\s*["']([^"']*)["']""", svg):
        tokens = re.findall(r"[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d)
        i, cmd, x, y, start, ring = 0, None, 0.0, 0.0, (0.0, 0.0), []
        try:
            while i < len(tokens):
                if tokens[i].isalpha():
                    cmd = tokens[i]
                    i += 1
                    if cmd in "Zz":
                        rings.append(ring)
                        ring, (x, y) = [], start
                        continue
                op, rel = cmd.upper(), cmd.islower()
                count = {"M": 2, "L": 2, "H": 1, "V": 1, "Q": 4, "C": 6}[op]
                v = [float(t) for t in tokens[i:i + count]]
                if len(v) < count:
                    break  # cut off mid-command
                i += count
                if op == "H":
                    x = x + v[0] if rel else v[0]
                    ring.append((x, y))
                    continue
                if op == "V":
                    y = y + v[0] if rel else v[0]
                    ring.append((x, y))
                    continue
                pts = [(v[k] + (x if rel else 0), v[k + 1] + (y if rel else 0)) for k in range(0, count, 2)]
                if op == "M":
                    rings.append(ring)
                    ring, start = [pts[0]], pts[0]
                    cmd = "l" if rel else "L"  # further pairs are lines
                else:
                    if not ring:
                        ring = [(x, y)]
                    if op == "L":
                        ring.append(pts[0])
                    else:  # Bezier: sample with de Casteljau
                        ctrl = [(x, y), *pts]
                        for s in range(1, CURVE_SAMPLES + 1):
                            t, p = s / CURVE_SAMPLES, ctrl
                            while len(p) > 1:
                                p = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(p, p[1:])]
                            ring.append(p[0])
                x, y = pts[-1]
        except (KeyError, ValueError, AttributeError):
            return None
        rings.append(ring)
    return [r for r in rings if len(set(r)) >= 3] or None


def _polygons(geom) -> list[Polygon]:
    if isinstance(geom, Polygon):
        return [Polygon(geom.exterior)] if geom.area > 0 else []
    return [p for g in getattr(geom, "geoms", []) for p in _polygons(g)]


def drawing(svg: str):
    """The model's drawing as one aligned shape (centroid at origin, area 1, y up), or None."""
    rings = svg_rings(svg)
    if not rings:
        return None
    parts = [p for r in rings for p in _polygons(shapely.make_valid(Polygon([(x, -y) for x, y in r])))]
    if not parts:
        return None
    merged = shapely.union_all(_polygons(shapely.union_all(parts)))
    c, k = merged.centroid, merged.area ** -0.5
    return affinity.scale(affinity.translate(merged, -c.x, -c.y), k, k, origin=(0, 0))


def reference(name: str):
    """(scope sentence, aligned real outline) for a country."""
    entry = json.loads(REFERENCES.read_text(encoding="utf-8"))[name]
    return entry["scope"], shapely.union_all([shapely.make_valid(Polygon(r)) for r in entry["rings"]])


def iou(a, b) -> float:
    if a is None:
        return 0.0
    return a.intersection(b).area / a.union(b).area


# ---------- drawing on the page ----------

def _d(geom) -> str:
    return " ".join("M" + " L".join(f"{x:.4f},{-y:.4f}" for x, y in p.exterior.coords) + "Z"
                    for p in _polygons(geom))


def shape_svg(*layers) -> str:
    """layers: (geometry or None, css class) pairs drawn on shared axes."""
    shown = [(g, c) for g, c in layers if g is not None]
    if not shown:
        return '<div class="none">No readable drawing</div>'
    x0, y0, x1, y1 = shapely.union_all([g for g, _ in shown]).bounds
    pad = 0.04 * max(x1 - x0, y1 - y0)
    box = f"{x0 - pad:.4f} {-y1 - pad:.4f} {x1 - x0 + 2 * pad:.4f} {y1 - y0 + 2 * pad:.4f}"
    paths = "".join(f'<path class="{c}" d="{_d(g)}"/>' for g, c in shown)
    return f'<svg class="shape" viewBox="{box}" preserveAspectRatio="xMidYMid meet">{paths}</svg>'


STYLE = """
* { box-sizing: border-box; margin: 0; }
body { font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; background: #fff; color: #1f2d3d;
       height: 100vh; overflow: hidden; }
.step { display: none; height: 100vh; padding: 3vh 3vw 9vh; flex-direction: column; }
.step.on { display: flex; }
h1 { font-size: 5.5vh; } h2 { font-size: 2.8vh; font-weight: 400; color: #5b6b7c; margin-top: .6vh; }
.row { flex: 1; display: flex; gap: 2vw; min-height: 0; margin-top: 2vh; }
.card { flex: 1; display: flex; flex-direction: column; align-items: center; min-width: 0; min-height: 0; }
.row.grid { display: grid; grid-template-columns: repeat(var(--cols), minmax(0, 1fr)); grid-auto-rows: minmax(0, 1fr); }
.shape { flex: 1; width: 100%; min-height: 0; }
.shape path { vector-effect: non-scaling-stroke; stroke-width: 2.5px; stroke-linejoin: round; }
.model { fill: #f6c177; stroke: #8a4b08; }
.truth { fill: #9ab6d6; stroke: #1f2d3d; }
.over-model { fill: rgba(246,193,119,.65); stroke: #8a4b08; }
.over-truth { fill: rgba(80,130,190,.4); stroke: #1f2d3d; }
.label { font-size: 3vh; font-weight: 600; margin-top: 1vh; text-align: center; }
.sub { font-size: 2.4vh; color: #5b6b7c; text-align: center; min-height: 3vh; }
.score { font-size: 9vh; font-weight: 700; line-height: 1.1; }
.up { color: #137a50; } .down { color: #b3261e; } .label span { white-space: nowrap; }
ul { font-size: 3vh; line-height: 1.45; padding-left: 3vh; align-self: center; }
li { margin-bottom: 2vh; }
.hidden { visibility: hidden; }
.none { flex: 1; display: flex; align-items: center; font-size: 3vh; color: #b3261e; }
footer { position: fixed; bottom: 2vh; left: 3vw; right: 3vw; display: flex; justify-content: space-between;
         align-items: center; font-size: 2vh; color: #5b6b7c; }
button { font: inherit; font-size: 2.4vh; padding: .8vh 2vw; margin-left: .8vw; border: 1px solid #9aa8b6;
         border-radius: 8px; background: #fff; color: #1f2d3d; cursor: pointer; }
"""

SCRIPT = """
const steps = document.querySelectorAll('.step'); let i = 0;
function go(n) { i = Math.max(0, Math.min(steps.length - 1, n));
  steps.forEach((s, k) => s.classList.toggle('on', k === i));
  document.getElementById('count').textContent = (i + 1) + ' / ' + steps.length; }
document.addEventListener('keydown', e => {
  if (['ArrowRight', ' ', 'Enter', 'PageDown'].includes(e.key)) { e.preventDefault(); go(i + 1); }
  if (['ArrowLeft', 'Backspace', 'PageUp'].includes(e.key)) { e.preventDefault(); go(i - 1); } });
document.getElementById('next').onclick = e => { e.target.blur(); go(i + 1); };
document.getElementById('back').onclick = e => { e.target.blur(); go(i - 1); };
go(0);
"""


def card(body: str, label: str = "", sub: str = "", cls: str = "") -> str:
    return (f'<div class="card {cls}">{body}<div class="label">{label}</div>'
            f'<div class="sub">{sub}</div></div>')


def step(title: str, subtitle: str, cards: list[str], two_lines: bool = False) -> str:
    # Wide countries go on two lines when there are many drawings; tall ones stay on one, so both stay large.
    layout = f'row grid" style="--cols: {(len(cards) + 1) // 2}' if two_lines and len(cards) >= 4 else "row"
    return (f'<section class="step"><h1>{html.escape(title)}</h1><h2>{html.escape(subtitle)}</h2>'
            f'<div class="{layout}">{"".join(cards)}</div></section>')


def page(title: str, steps: list[str], footer: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f'<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
        f"<style>{STYLE}</style></head><body>{''.join(steps)}"
        f'<footer><span>{html.escape(footer)}</span><span><span id="count"></span>'
        f'<button id="back">Back</button><button id="next">Next</button></span></footer>'
        f"<script>{SCRIPT}</script></body></html>", encoding="utf-8")
    return path


# ---------- the two pages ----------

def raw_shot_page(name: str, svg: str, subtitle: str, footer: str, path: Path) -> tuple[Path, float]:
    """Two steps: the drawing beside a hidden real map, then the reveal with the overlap score."""
    _, truth = reference(name)
    drawn = drawing(svg)
    score = iou(drawn, truth)
    mine = card(shape_svg((drawn, "model")), "The model's drawing")
    hidden = card('<div class="shape"></div>', "The real border", "Press space to reveal")
    real = card(shape_svg((truth, "truth")), "The real border")
    if drawn is None:
        both = card(shape_svg(), "Overlap")
    else:
        both = card(shape_svg((truth, "over-truth"), (drawn, "over-model")),
                    f'<span class="score">{score:.2f}</span>', "overlap score, 1.00 is perfect")
    steps = [step(name, subtitle, [mine, hidden]), step(name, subtitle, [mine, real, both])]
    return page(f"{name}: raw shot", steps, footer, path), score


def _bullets(critique: str | None, limit: int = 3) -> str:
    items = [re.sub(r"[*`]", "", line.strip().lstrip("-• ").strip()) for line in (critique or "").splitlines()]
    items = [t for t in items if t][:limit]
    if not items:
        return "<ul><li>(no critique given)</li></ul>"
    short = [t if len(t) <= 150 else t[:150].rsplit(" ", 1)[0] + " …" for t in items]
    return "<ul>" + "".join(f"<li>{html.escape(t)}</li>" for t in short) + "</ul>"


def case_page(name: str, rows: list[dict], sample: int, footer: str, path: Path) -> tuple[Path, dict]:
    """Replay of one logged trial: look again round by round, guess, reveal, then all four methods."""
    mine = [r for r in rows if r["country"] == name and r["sample"] == sample]
    draws = {(r["condition"], r["round"]): r for r in mine if r["call_type"] != "judge"}
    ratings = {(r["condition"], r["round"]): r["judge_rating"] for r in mine if r["call_type"] == "judge"}
    last = max(r for c, r in draws if c == "C1")
    _, truth = reference(name)
    x0, y0, x1, y1 = truth.bounds
    wide = (x1 - x0) > 1.3 * (y1 - y0)
    keys = [("C0", 0)] + [("C1", k) for k in range(1, last + 1)]
    shapes = {k: drawing(r["svg"]) for k, r in draws.items()}
    score = {k: (r["iou"] or 0.0) for k, r in draws.items()}  # the experiment's logged score

    def rated(k):
        text = f"Model rates it {ratings[k]}/10" if ratings.get(k) is not None else "No self-rating"
        # Say on screen which drawings had hidden thinking: it affects the comparison (D-033).
        return text + (" · used hidden thinking" if draws[k].get("thinking_tokens") else "")

    def title(k):
        return "First drawing" if k == ("C0", 0) else f"Revision {k[1]}"

    steps = [step(f"Draw {name} from memory", "One try. No map, no lookups.",
                  [card(shape_svg((shapes[keys[0]], "model")), title(keys[0]), rated(keys[0]))])]
    for prev, k in zip(keys, keys[1:]):
        steps.append(step(f"Look again: revision {k[1]}", "It sees a picture of its drawing and fixes what it finds.", [
            card(shape_svg((shapes[prev], "model")), "Before", rated(prev)),
            card(_bullets(draws[k].get("critique")), "Its critique"),
            card(shape_svg((shapes[k], "model")), "After", rated(k))]))
    steps.append(step("Did it get better?", f"{name}: the first drawing and three revisions",
                      [card(shape_svg((shapes[k], "model")), title(k), rated(k)) for k in keys], wide))

    def verdict(k, base=("C0", 0)):
        diff = score[k] - score[base]
        if k == base or round(score[k], 2) == round(score[base], 2):
            return f'<span class="score">{score[k]:.2f}</span>'
        cls, sign = ("up", "▲") if diff > 0 else ("down", "▼")
        return f'<span class="score {cls}">{score[k]:.2f}</span> <span class="{cls}">{sign} {abs(diff):.2f}</span>'

    steps.append(step("The answer", "Overlap with the real border. 1.00 is perfect.",
                      [card(shape_svg((truth, "truth")), "The real border")] +
                      [card(shape_svg((truth, "over-truth"), (shapes[k], "over-model")), verdict(k), title(k))
                       for k in keys], wide))

    # "Start over": the model's highest-rated drawing among the first and the fresh ones; ties go earliest.
    fresh = [("C0", 0)] + sorted(k for k in draws if k[0] == "C3")
    pick = max(fresh, key=lambda k: (ratings.get(k) or 0, -fresh.index(k)))
    methods = [("Look again", ("C1", last)), ("Reread the code", ("C2", last)),
               ("Get its score", ("C5", last)), ("Start over", pick)]
    methods = [(m, k) for m, k in methods if k in draws]
    notes = {"Start over": "kept the first drawing" if pick == ("C0", 0) else "its favorite of the fresh drawings"}
    steps.append(step("All four ways, same starting drawing", f"{name}: final result of each method",
                      [card(shape_svg((truth, "over-truth"), (shapes[("C0", 0)], "over-model")), verdict(("C0", 0)),
                            "First drawing" + (" (used hidden thinking)" if draws[("C0", 0)].get("thinking_tokens")
                                               else ""))] +
                      [card(shape_svg((truth, "over-truth"), (shapes[k], "over-model")), verdict(k),
                            f"<b>{m}</b> {notes.get(m, '')}") for m, k in methods], wide))
    summary = {"first": score[("C0", 0)], **{m: score[k] for m, k in methods}}
    return page(f"{name}: full case", steps, footer, path), summary
