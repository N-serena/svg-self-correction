# Can a model fix its own map?

**Self-correction without outside feedback, tested on SVG country outlines.**

Agents are often told to review and revise their own work: make something, look at it, fix it. This project measures whether that loop helps when nothing outside the model says what is wrong. Claude draws a country's outline from memory as SVG, then gets three more tries under different kinds of feedback. Every drawing is scored against the real border.

![Italy: the real border, Claude's first drawing and three revisions. The score falls from 0.89 to 0.80 while the model rates itself higher, from 6/10 to 7/10.](presentation/figures/italy_rounds.png)

*Italy, from the recorded Sonnet run: each revision scored lower, while the model rated its own drawing higher.*

> [!NOTE]
> **Short answer: revising did not help.** For Claude Sonnet 5.5, revising made drawings worse; for Claude Haiku 5.5, nothing changed. Only drawing again from scratch and picking the best helped, and only for Sonnet. The larger model was better at *recognising* a good drawing, not at *fixing* a bad one.

## Results

Change in score after three more tries, against the shared first drawing. Averages over 24 countries × 3 samples; brackets are 95% intervals from resampling countries.

![Bar chart of the change in score after three more tries, for Sonnet and Haiku, under four ways of trying again.](presentation/figures/results.png)

| Way of trying again | What the model gets each round | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|---|
| Look again (C1) | a picture of its drawing, plus its SVG code | **−0.088** [−0.137, −0.044] | −0.004 [−0.049, +0.041] |
| Reread the code (C2) | its SVG code only | **−0.078** [−0.155, −0.011] | −0.010 [−0.035, +0.017] |
| Get its score (C5) | picture, code and its real overlap score | −0.012 [−0.035, +0.010] | −0.002 [−0.042, +0.035] |
| Start over, model picks (C3) | nothing: 3 fresh drawings, then it picks its favourite of 4 | **+0.054** [+0.018, +0.095] | +0.014 [−0.003, +0.033] |
| Start over, best by score | the same 4 drawings, best picked by the true score (upper bound) | +0.078 | +0.076 |

| | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|
| Average first-drawing score | 0.70 | 0.50 |
| Countries where the first drawing beats a plain circle | 24 of 24 | 12 of 24 |
| Self-rating vs. true score (rank correlation within a country) | 0.43 | −0.03 |
| Share of the best possible start-over gain its own picks capture | about 70% | about 18% |

### A confound we found: hidden thinking

Sonnet ran with thinking turned off, yet the token counts showed it sometimes thought before drawing anyway. First drawings that thought scored **0.87** on average, against **0.58** without. Revisions that saw a picture of their drawing never thought (0 of 432 Sonnet calls). Splitting the trials by whether the shared first drawing thought:

![Change in score after three more tries, split by whether Sonnet's first drawing used hidden thinking.](presentation/figures/thinking.png)

Most of Sonnet's revision losses come from trials whose first drawing thought: revising threw away a well-thought-out drawing. Without thinking, revising is about flat, so it still did not help. The split is observed, not assigned, so it shows a pattern, not a cause.

> [!TIP]
> If you compare "with and without reflection" on a model that has hidden reasoning, log its thinking tokens per call. Here the comparison would have looked very different without them.

### Extension: what if the model is shown the answer?

In condition C7, Sonnet is shown a picture of the true outline and asked to copy it as SVG, in one try.

![Per country: score when drawing from memory against score when copying the true outline.](analysis/ext_copy_claude-sonnet-5-5/fig_copy_vs_memory.png)

- Copies average **0.83**, against **0.70** from memory: +0.13 [+0.05, +0.20], better on 19 of 24 countries.
- Where the memory drawing did not think, the picture adds +0.26. Where it thought, the copy is no better (−0.05, unclear).
- Even with the answer in view, copying is not exact: compact shapes copy at about 0.96, shapes with islands or thin parts at 0.62–0.77 (New Zealand 0.49, Japan 0.53). Part of the gap to 1.00 is turning a picture into coordinates, not memory.

## How it works

1. **Countries.** 24 countries in four groups of six: well known vs. lesser known (English Wikipedia page views) × simple vs. complex borders (how jagged and indented the outline is). Tiny countries, disputed borders and mostly-island countries are left out.
2. **First drawing (C0).** The model draws the country from memory as one SVG `<path>`, north-up as on a web map. It never sees the real map.
3. **Three more tries.** Each condition above starts from the same first drawing and gets the same number of tries.
4. **Judge.** In a fresh context, the model rates each drawing from 1 to 10 and says whether it got better, worse or stayed the same. These ratings pick the start-over winner and test whether it can tell good drawings from bad.
5. **Score.** Both shapes are centred and scaled to the same area, then compared by overlap (IoU): shared area over combined area, 1.00 is perfect. Position and size don't count, only shape. Hausdorff and HD95 boundary distances are also logged for every drawing; all reported results use overlap.

> [!NOTE]
> A plain circle already scores 0.50 on average, from 0.10 for Vietnam to 0.82 for Poland, because round countries give it a head start. Results are therefore reported as changes within each trial, and the circle serves as a floor for drawing quality.

Real borders come from [Natural Earth](https://www.naturalearthdata.com/) (1:50m, Web Mercator). Each model ran about 1,870 API calls: 24 countries × 3 samples × every condition and judge call.

## Run it

Python 3.13.

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

Every call log is included, so the analysis runs without an API key:

```bash
python src/analysis.py --run main_claude-sonnet-5-5      # writes analysis/main_claude-sonnet-5-5/
python src/analysis.py --run main_claude-haiku-5-5
python src/copy_analysis.py                              # the copy extension (C7)
```

To make new calls, put an Anthropic API key in `.env` (see `.env.example`):

```bash
python src/run.py --dry-run                              # calls still to make and a rough cost
python src/run.py --model claude-haiku-5-5               # a full run; resumable, skips logged calls
python src/run.py --run ext_copy_claude-sonnet-5-5 --conditions C7
python src/demo.py Brazil                                # one live drawing, scored against the real border
python src/demo.py --case Italy                          # replay the recorded Italy case, no API key needed
```

> [!TIP]
> `run.py` logs one JSON line per API call (prompt, reply, SVG, scores, tokens, cost), and stops at the budget in `configs/default.yaml`. Rerunning the same command continues where it stopped.

## Repository layout

| Path | What is there |
|---|---|
| `src/` | experiment code: prompts, conditions, runner, scoring, analysis, demo |
| `tests/` | tests with fake API clients; no API key needed |
| `configs/` | model and run settings, the 24 countries and their scope |
| `data/` | Natural Earth borders, page-view counts, demo references |
| `runs/<run>/` | call logs (`calls.jsonl`), run settings, every drawing as SVG, a gallery of first drawings |
| `analysis/<run>/` | result tables (CSV) and figures |
| `presentation/` | the talk slides (PDF and PPTX) and the script behind their figures |
| `docs/DECISIONS.md` | every design decision and its reason, with the full result tables |

## Limitations

- One task, 24 countries and 3 samples each, two models from one provider. A third provider was tried and stopped at its free tier's 20 calls a day.
- Sonnet's hidden thinking could not be switched off, so it is uneven across conditions. The thinking split is observational.
- Start-over relies on the model's own picks. The best-by-score line shows what a perfect picker would get.
- Familiarity is estimated from 60 days of Wikipedia page views, with six countries per group: too few to settle whether familiarity matters.

## Related work

- Madaan et al., [Self-Refine](https://arxiv.org/abs/2303.17651), NeurIPS 2023: iterating on self-feedback improves outputs.
- Shinn et al., [Reflexion](https://arxiv.org/abs/2303.11366), NeurIPS 2023: gains on coding, driven by outside feedback from failing tests.
- Huang et al., [Large Language Models Cannot Self-Correct Reasoning Yet](https://arxiv.org/abs/2310.01798), ICLR 2024.
- Kamoi et al., [When Can LLMs Actually Correct Their Own Mistakes?](https://arxiv.org/abs/2406.01297), TACL 2024.
- Roberts et al., [Charting New Territories](https://arxiv.org/abs/2311.14656), 2024: GPT-4V redrawing country outlines, three examples judged by eye.

## Authors

Serena Noboudem, Matthew Chiccino and Aditya Saini.
