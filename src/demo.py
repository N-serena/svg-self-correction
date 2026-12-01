"""Talk demo: a live one-try drawing of any country, and a recorded full case.

Usage:
  python3 src/demo.py                  # live: type a country (TAB autocompletes), repeat
  python3 src/demo.py Brazil           # live: one country
  python3 src/demo.py --saved Italy    # no internet: that country's recorded first drawing
  python3 src/demo.py --case Italy     # no internet: recorded full case

The live shot is a quick Claude Sonnet 5.5 drawing at low effort, with the experiment's draw prompt.
Low effort is NOT the experiment's setting (high): it is there to answer in seconds without hidden
thinking. The --saved and --case pages replay the main Sonnet run. Needs the anthropic and shapely
packages, plus ANTHROPIC_API_KEY in .env for the live shot. Pages are written to runs/demo/.
Press space or the arrow keys to move through a page.
"""
import argparse
import json
import os
import re
import sys
import time
import webbrowser

import demo_page
from draw_test import LOOKUP, ask_country, explain, load_env, suggest
from llm import LLM, Budget
from prompts import draw_prompt

MODEL = "claude-sonnet-5-5"
LABEL = "Claude Sonnet 5.5"
LIVE_CFG = {"name": MODEL, "thinking": False, "effort": "low", "max_tokens": 6000}
CASE = "Italy"  # the case used in the talk
LOG = demo_page.ROOT / "runs" / f"main_{MODEL}" / "calls.jsonl"
OUT = demo_page.ROOT / "runs" / "demo"


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def logged_rows():
    if not LOG.exists():
        sys.exit(f"No recorded run at {LOG}. Switch to a branch that includes the experiment logs.")
    return [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines() if line]


def require_recorded(name, rows):
    recorded = sorted({r["country"] for r in rows})
    if name not in recorded:
        sys.exit(f"{name} was not in the experiment. Recorded countries: {', '.join(recorded)}")


def thinking_note(tokens):
    return "used hidden thinking" if tokens else "no hidden thinking"


def show(path, open_browser):
    print(f"Page: {path}")
    if open_browser:
        webbrowser.open(path.as_uri())


def saved_shot(name, sample, open_browser):
    rows = logged_rows()
    require_recorded(name, rows)
    row = next(r for r in rows if r["country"] == name and r["sample"] == sample
               and r["condition"] == "C0" and r["call_type"] == "draw")
    path, score = demo_page.raw_shot_page(
        name, row["svg"], f"{LABEL} · one try · {thinking_note(row.get('thinking_tokens'))}",
        "Recorded earlier in our experiment", OUT / f"{slug(name)}__saved.html")
    print(f"Overlap score: {score:.2f}")
    show(path, open_browser)


def make_client():
    load_env()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError("No API key in .env.")
    try:
        import anthropic
    except ImportError:
        raise RuntimeError("The 'anthropic' package is missing.") from None
    # Short limits so a bad connection fails fast on stage.
    return LLM(LIVE_CFG, client=anthropic.Anthropic(timeout=30, max_retries=1))


def live_shot(llm, name, open_browser) -> bool:
    import anthropic

    scope, _ = demo_page.reference(name)
    _, prompt = draw_prompt({"name": name, "scope": scope})
    print(f"Asking {MODEL} to draw {name}...", flush=True)
    started = time.time()
    try:
        reply = llm.call(prompt, budget=Budget(1.0))
    except anthropic.APIError as e:
        print(explain(e, MODEL, "your .env file or terminal")[0])
        return False
    seconds = time.time() - started
    match = re.search(r"<svg\b.*?</svg>", reply.text, re.S | re.I)
    if not match or demo_page.drawing(match.group(0)) is None:
        print("The reply had no drawing that could be read. Try again.")
        return False
    path, score = demo_page.raw_shot_page(
        name, match.group(0),
        f"{LABEL}, quick setting · one try · {thinking_note(reply.thinking_tokens)} · {seconds:.1f} seconds",
        "Drawn live", OUT / f"{slug(name)}__live__{time.strftime('%H%M%S')}.html")
    print(f"Drawn in {seconds:.1f} s. Overlap score: {score:.2f} (thinking tokens: {reply.thinking_tokens})")
    show(path, open_browser)
    return True


def fall_back(name):
    recorded = LOG.exists() and any(r["country"] == name for r in logged_rows())
    command = f"--saved '{name}'" if recorded else f"--case {CASE}"
    print(f"Backup with no internet:  python3 src/demo.py {command}")


def main():
    ap = argparse.ArgumentParser(description="Talk demo (see the top of this file).")
    ap.add_argument("country", nargs="*", help="country name (omit for the interactive prompt)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--case", action="store_true", help="replay one country's full recorded trial")
    mode.add_argument("--saved", action="store_true", help="show a recorded first drawing instead of drawing live")
    ap.add_argument("--sample", type=int, default=0, choices=[0, 1, 2], help="which recorded try (default: first)")
    ap.add_argument("--no-open", action="store_true", help="write the page without opening a browser")
    args = ap.parse_args()
    open_browser = not args.no_open

    name = None
    if args.country:
        text = " ".join(args.country)
        name = LOOKUP.get(text.lower())
        if not name:
            near = suggest(text)
            sys.exit(f"'{text}' is not on the UN list." + (f" Did you mean: {', '.join(near)}" if near else ""))

    if args.case or args.saved:
        name = name or ask_country()
        if not name:
            return
        if args.saved:
            saved_shot(name, args.sample, open_browser)
            return
        rows = logged_rows()
        require_recorded(name, rows)
        footer = f"Recorded from our experiment · {LABEL} · try {args.sample + 1} of 3"
        path, summary = demo_page.case_page(name, rows, args.sample, footer,
                                            OUT / f"{slug(name)}__case_s{args.sample}.html")
        print("Scores: " + ", ".join(f"{k} {v:.2f}" for k, v in summary.items()))
        show(path, open_browser)
        return

    try:
        llm = make_client()
    except RuntimeError as e:
        print(e)
        fall_back(name or CASE)
        sys.exit(1)
    if name:
        if not live_shot(llm, name, open_browser):
            fall_back(name)
            sys.exit(1)
    else:
        while (c := ask_country()) is not None:
            if not live_shot(llm, c, open_browser):
                fall_back(c)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nCancelled.")
