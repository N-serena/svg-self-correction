# Talk brief (8 min + 5 min Q&A, tentative format)

**Title:** Can Language Models Correct Themselves Without Outside Feedback? A Test on Drawing Country Borders

## The framing

- **Question:** Can a model improve its own work when nothing outside it says what is wrong?
- **Why it matters:** Agents are often told to review and revise their work. Each round costs time and money. Without an outside signal, it is unclear that the loop helps, and it could hurt.
- **Who cares:** People building or paying for agents, and anyone who trusts "I checked my work."
- **The gap:** Prior work doubts self-correction, mostly on language and reasoning tasks. For drawing, the earlier test we found judged a few examples by eye, with no score and no baseline.
- **Why country borders:** There is an exact answer key. The model can look at its own output. Looking shows what it drew, not what is correct, so it must rely on what it knows.
- **What we add:** A geometric score, a "start over" baseline with the same number of drawing attempts, separate feedback types (picture, code only, true score), and a check of whether the model can rate its own drawings.

Do **not** claim: that we are the first to have models draw or revise country outlines, or that AI cannot improve itself. Our results cover two models and one task.

## Prior work (put short citations on slide 2)

| Work | What it says | How we differ |
|---|---|---|
| Madaan et al., [Self-Refine](https://arxiv.org/abs/2303.17651), NeurIPS 2023 | Iterating on self-feedback improves outputs | We test it against an exact answer key and a start-over baseline |
| Huang et al., [LLMs Cannot Self-Correct Reasoning Yet](https://arxiv.org/abs/2310.01798), ICLR 2024 | Without outside feedback, self-correction struggles on reasoning and can lower accuracy | Visual drawing task |
| Kamoi et al., [When Can LLMs Actually Correct Their Own Mistakes?](https://arxiv.org/abs/2406.01297), TACL 2024 | Survey: many evaluations are unfair and overstate benefits; reliable outside feedback is what works | Our design uses a matched baseline and withholds the answer |
| Roberts et al., [Charting New Territories](https://arxiv.org/abs/2311.14656), preprint, Appendix A.3 | GPT-4V, shown plots of its own country outlines, did not consistently improve them | They show three examples judged by eye; we measure 24 countries with baselines |

A public project, [BorderBench](https://github.com/Eric-Zhang-Developer/border-bench), also scores model-drawn borders by overlap (seen in search results only; its code was not checked). Mention it if asked about novelty.

## Slides

| # | Time | Title | On the slide | Spoken point |
|---|------|-------|--------------|--------------|
| 1 | 0:30 | Can a model fix its own map? | Title, names, one drawing beside the real border | The question |
| 2 | 1:15 | Review and revise: does it work alone? | Draft, critique, revise loop. Three short citations. One line: "Open: does it hold for drawing, measured against a fair baseline?" | Why it matters, what is missing |
| 3 | 0:45 | 24 countries | `slide3_countries.png`, full slide | Famous and lesser known, simple and complex, all scored against these shapes |
| 4 | 1:15 | How we test it | Overlap score picture (0 to 1). Four methods: see picture, code only, true score, start over | Same first drawing for all; the answer is never shown |
| 5 | 1:30 | Demo | See "Demo script" below | The raw shot raises the question; Gambia answers it |
| 6 | 1:15 | Revising did not help | `analysis/main_claude-sonnet-5-5/fig_gain_rounds.png` and the table | No revision method gave a clear gain in either model |
| 7 | 0:50 | A catch, and fame | Thinking split; one line on famous vs lesser known | What explains the losses; no clear familiarity drop |
| 8 | 0:40 | What this means | Takeaway and limitations | Give an agent a real check, not only another look |

## Demo script
1. "Give me any country." Run `python3 src/demo.py`, type it, press Enter. Say: "A quick Sonnet drawing, one try." (Low effort, so not the experiment's setting.)
2. Press space to reveal the real border and score.
3. "Can it fix a drawing? No time to run that live, so here is a recorded case: Italy." Run `python3 src/demo.py --case Italy`.
4. Arrow through three revisions. Pause on "Did it get better?" and ask the room. The model rated itself higher: 6, 6, 7, 7.
5. Reveal: 0.89, 0.86, 0.83, 0.80. Then all four methods: look again 0.80, reread 0.50, get its score 0.89, start over kept the first (0.89).

Say honestly: the first drawing used hidden thinking and these revisions did not, which likely explains part of the drop (slide 7). Italy is one chosen example.

Backup with no internet: the Italy case needs no internet. `python3 src/demo.py --saved Japan` shows a recorded first drawing.

## Numbers
| Change in overlap score after 3 rounds | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|
| First drawing score | 0.70 | 0.50 |
| Revise, sees picture | -0.088 | -0.004 (unclear) |
| Revise, code only | -0.078 | -0.010 (unclear) |
| Revise, given true score | -0.012 (unclear) | -0.002 (unclear) |
| Start over, model picks | +0.054 | +0.014 (unclear) |

- **Thinking (Sonnet):** when the first drawing used hidden thinking, picture revision changed -0.188 and code-only -0.243. When it did not: -0.023 and +0.041, both unclear.
- **Familiarity (Sonnet, first drawing above a plain-circle score):** popular simple 0.35, popular complex 0.44, lesser known simple 0.44, lesser known complex 0.41. Six countries per group, so descriptive only.

## Takeaway
In this test, another look was not enough: revising without the answer gave no clear gain. Starting over and picking helped only the larger model. The takeaway for agent builders is a suggestion, not a proven rule: add a real outside check where one exists.

Note that a single score number (our "true score" condition) did not help either. We did not test richer feedback such as an overlay.

## Limitations
- One task, 24 countries, 3 tries each, two models from one provider.
- Sonnet's hidden thinking was uneven across methods.
- "Start over" relies on the model to pick its favorite.
- Familiarity is estimated from 60 days of Wikipedia views.
- Memory across countries was not tested.

## Likely questions
- **Is showing the picture outside feedback?** It is only the model's own output; the code-only method covers the stricter case.
- **Why compare with starting over?** Same number of drawing attempts, so it shows whether critique adds anything.
- **Is a model judging?** All scores are geometric. The model only picks among its own drafts.
- **Hasn't this been done?** Parts have: see Roberts et al. and BorderBench. Our contribution is the controlled comparison.
- **Will better models fix this?** Unknown. The larger model drew and picked better, but did not revise better.
