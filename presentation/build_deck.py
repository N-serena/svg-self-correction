"""Build the talk deck (presentation/deck.pptx), with the script in the speaker notes.

Usage:  python3 presentation/make_figures.py && python3 presentation/build_deck.py
Needs python-pptx (pip install python-pptx==1.0.2). Everything is Arial.
"""
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
FONT = "Arial"
INK = RGBColor(0x22, 0x22, 0x22)
GRAY = RGBColor(0x66, 0x66, 0x66)
BLUE = RGBColor(0x2F, 0x5F, 0x98)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SCRIPT = []  # (slide title, notes) for script.md


def text(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP):
    """paras: list of dicts with t (str or list of (str, bold) runs), size, bold, color, bullet, after, align."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        runs = p["t"] if isinstance(p["t"], list) else [(p["t"], p.get("bold", False))]
        for chunk, bold in runs:
            r = para.add_run()
            r.text = chunk
            r.font.name = FONT
            r.font.size = Pt(p.get("size", 20))
            r.font.bold = bold
            r.font.color.rgb = p.get("color", INK)
        para.alignment = p.get("align", PP_ALIGN.LEFT)
        para.space_after = Pt(p.get("after", 10))
        para.line_spacing = 1.08
        if p.get("bullet"):
            pPr = para._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.3)))
            pPr.set("indent", str(-Inches(0.25)))
            etree.SubElement(pPr, qn("a:buFont"), typeface=FONT)
            etree.SubElement(pPr, qn("a:buChar"), char="•")
    return box


def new_slide(title, notes, title_size=32):
    s = prs.slides.add_slide(BLANK)
    if title:
        text(s, 0.6, 0.4, 12.1, 0.9, [{"t": title, "size": title_size, "bold": True, "after": 0}])
    n = len(prs.slides)
    if n > 1:
        text(s, 12.2, 6.95, 0.8, 0.4, [{"t": str(n), "size": 11, "color": GRAY, "align": PP_ALIGN.RIGHT}])
    s.notes_slide.notes_text_frame.text = notes
    SCRIPT.append((title or "Title", notes))
    return s


def picture(slide, name, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(FIG / name), Inches(x), Inches(y), **kw)


def bullets(items, size=20, after=12):
    return [{"t": t, "size": size, "bullet": True, "after": after} for t in items]


def arrow(slide, x1, y1, x2, y2):
    line = slide.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    line.line.color.rgb = GRAY
    line.line.width = Pt(1.5)
    ln = line.line._get_or_add_ln()
    etree.SubElement(ln, qn("a:tailEnd"), type="triangle")


# 1 ---------- title
s = new_slide(None, """Hi, we're [names]. Our question is pretty simple. If an AI model makes a mistake and nobody tells it what's wrong, can it fix the mistake on its own? We tested that by having Claude draw countries from memory, like this Italy, and then giving it chances to fix its drawing.""")
text(s, 0.6, 1.6, 6.2, 4.5, [
    {"t": "Can a model fix its own map?", "size": 42, "bold": True, "after": 18},
    {"t": "Testing whether AI can improve its own work when nobody tells it what's wrong", "size": 22,
     "color": GRAY, "after": 40},
    {"t": "Matthew Chiccino, [teammate], [teammate]", "size": 18, "after": 4},
    {"t": "CS 598 final project, Fall 2026", "size": 18, "color": GRAY},
])
picture(s, "title_italy.png", 6.9, 1.9, w=5.9)

# 2 ---------- why it matters
s = new_slide("Agents check their own work all the time", """A lot of AI tools work like this now. They make something, look at it, and fix it before giving you the answer. Claude Code does this all the time. It'll make a chart or a web page, take a screenshot, look at it, and fix whatever seems off. So we didn't build a new agent. We tested the loop that general agents like Claude Code already use.

Every round costs time and money, though. And if nothing outside the model says what's wrong, it's kind of grading its own homework. That matters to anyone building agents that make visual or spatial things, like maps, charts, diagrams, or room layouts, and to anyone paying for the extra rounds.""")
text(s, 0.6, 1.6, 7.0, 4.8, bullets([
    "Agents like Claude Code do this a lot. They make a chart or a web page, look at a screenshot, and fix it.",
    "Every extra round costs time and money.",
    "If nothing outside the model says what's wrong, does another round actually make the work better?",
], size=22, after=18) + [
    {"t": "This matters for anyone building agents that make visual or spatial things, like maps, charts, diagrams, or floor plans.",
     "size": 20, "color": GRAY},
])
for i, (label, y) in enumerate([("Make it", 2.0), ("Look at it", 3.35), ("Fix it", 4.7)]):
    text(s, 8.9, y, 3.2, 0.7, [{"t": label, "size": 22, "align": PP_ALIGN.CENTER, "after": 0}],
         anchor=MSO_ANCHOR.MIDDLE)
    if i < 2:
        arrow(s, 10.5, y + 0.72, 10.5, y + 1.3)
text(s, 8.9, 5.65, 3.2, 0.6, [{"t": "(repeat)", "size": 16, "color": GRAY, "align": PP_ALIGN.CENTER}])

# 3 ---------- prior work
s = new_slide("Research doesn't agree on this", """Research on this goes both ways. Self-Refine and Reflexion reported big gains when models critique and redo their own work.

But a team at Google DeepMind, Huang and others, found that on reasoning problems with no outside feedback, models didn't get better and sometimes got worse. Some earlier wins had used the correct answer to decide when to stop, which you can't do in real life. And Kamoi and others reviewed this whole area and said a lot of the tests were set up in ways that make self-correction look better than it is.

For drawing, one paper had GPT-4V redraw country outlines and said it couldn't really improve them, but they just showed three examples. So people have noticed this before. What's new in our project is that we actually measured it: real answers, a math score, a fair "start over" comparison, and three different kinds of feedback, across 24 countries and two models.""")
text(s, 0.6, 1.5, 5.9, 0.6, [{"t": "Some papers say it helps", "size": 22, "bold": True, "color": BLUE}])
text(s, 0.6, 2.1, 5.9, 3.6, [
    {"t": "Self-Refine (Madaan et al., 2023)", "size": 18, "bold": True, "after": 2},
    {"t": "The same model writes, critiques, and rewrites. They reported about 20% better results on average across 7 tasks.",
     "size": 18, "after": 16},
    {"t": "Reflexion (Shinn et al., 2023)", "size": 18, "bold": True, "after": 2},
    {"t": "Agents reflect on feedback from the task, like failed tests. 91% on a coding benchmark.", "size": 18},
])
text(s, 6.9, 1.5, 5.9, 0.6, [{"t": "Others say be careful", "size": 22, "bold": True, "color": BLUE}])
text(s, 6.9, 2.1, 5.9, 3.6, [
    {"t": "Huang et al. (ICLR 2024)", "size": 18, "bold": True, "after": 2},
    {"t": "On reasoning problems with no outside feedback, models didn't improve and sometimes got worse. Some earlier gains used the right answer to decide when to stop.",
     "size": 18, "after": 16},
    {"t": "Kamoi et al. (TACL 2024)", "size": 18, "bold": True, "after": 2},
    {"t": "Reviewed this research. Many tests were set up in ways that overstate self-correction. It works best with reliable outside feedback.",
     "size": 18},
])
text(s, 0.6, 5.6, 12.1, 1.3, [
    {"t": [("For drawing, ", True), ("Roberts et al. (2023) had GPT-4V redraw country outlines, and it couldn't reliably improve them. "
            "They showed three examples judged by eye, with no score.", False)], "size": 17, "after": 6},
    {"t": [("What we add: ", True), ("a math score, a fair \"start over\" comparison, and three kinds of feedback, on 24 countries.", False)],
     "size": 17},
])

# 4 ---------- why countries
s = new_slide("Why we used country borders", """We think country borders are a really good fit for this. Drawing a country from memory is a spatial reasoning test. The model has to get the shape, the proportions, and where things like coastlines and islands go. There's a real answer, from real map data, so every drawing gets a math score instead of our opinion. The model can look at a picture of its own drawing, but that picture only shows what it drew, not what the country really looks like. So it still has to rely on memory, which is exactly what we want to test. And anyone can tell if a drawing is good just by looking.

To score it, we line the two shapes up at the same size and measure how much they overlap. 1.00 is perfect. This Italy got 0.89.""")
text(s, 0.6, 1.55, 7.4, 5.2, bullets([
    "There's a real answer. We use real border data (Natural Earth) and score every drawing with math.",
    "The model can look at a picture of its own drawing. But that picture only shows what it drew, not what's right, so it still has to go off memory.",
    "Anyone can tell if a drawing is good by looking at it.",
    "Some countries it has probably seen a lot (Italy) and some much less (Burundi).",
], size=21, after=16))
picture(s, "overlap_italy.png", 8.65, 1.5, h=3.9)
text(s, 8.3, 5.45, 4.5, 1.4, [
    {"t": "How we score: line the shapes up at the same size and measure the overlap. 1.00 is perfect. This one scored 0.89.",
     "size": 16, "color": GRAY},
])

# 5 ---------- 24 countries
s = new_slide("The 24 countries", """These are our 24 countries, in four groups of six. Well known versus lesser known comes from Wikipedia page views, and simple versus complex is how jagged the border is. We left out tiny countries, disputed borders, and countries that are mostly islands.""", title_size=28)
picture(s, "countries_24.png", 1.45, 1.05, h=5.85)
text(s, 0.6, 6.95, 11, 0.4, [
    {"t": "Well known vs. lesser known comes from Wikipedia page views. Simple vs. complex comes from how jagged the border is.",
     "size": 13, "color": GRAY}])

# 6 ---------- methods
s = new_slide("Same first drawing, then four ways to try again", """The model draws the country from memory, as SVG code. Then it gets three more tries in one of four ways.

Look again means it sees a picture of its drawing, critiques it, and redraws. That's the main test. Reread the code is the same thing with no picture. Get its score adds its real overlap score, which is a little bit of real feedback. And start over means it just draws three new ones and picks its favorite. That one's important, because if starting over does just as well, the critiquing isn't adding anything.

Every choice here is there to keep it fair. They all start from the same first drawing, they all get the same number of tries, the model never sees the real map, and we score with math instead of our opinion. We ran it on Sonnet and the smaller Haiku, every country three times.""", title_size=30)
text(s, 0.6, 1.4, 12.1, 0.6, [
    {"t": "First, Claude draws the country from memory as SVG code. Then it gets 3 more tries:", "size": 20}])
rows = [("Method", "What the model gets each round", "Why we included it"),
        ("Look again", "A picture of its drawing, plus its code", "The main test: does looking help?"),
        ("Reread the code", "Only its code, no picture", "Does the picture matter at all?"),
        ("Get its score", "The picture, its code, and its real score", "A little real feedback, to compare"),
        ("Start over", "Nothing. It draws 3 new ones and picks its favorite", "Is fixing better than just trying again?")]
tbl = s.shapes.add_table(len(rows), 3, Inches(0.6), Inches(2.2), Inches(12.1), Inches(3.4)).table
for c, w in enumerate([2.6, 5.2, 4.3]):
    tbl.columns[c].width = Inches(w)
for r, row in enumerate(rows):
    for c, val in enumerate(row):
        cell = tbl.cell(r, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(0xEE, 0xEE, 0xEE) if r == 0 else RGBColor(0xFF, 0xFF, 0xFF)
        cell.margin_left = Inches(0.12)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.text = ""
        run = tf.paragraphs[0].add_run()
        run.text = val
        run.font.name = FONT
        run.font.size = Pt(18)
        run.font.bold = r == 0 or c == 0
        run.font.color.rgb = INK
text(s, 0.6, 5.85, 12.1, 1.1, [
    {"t": "Every method starts from the same first drawing and gets the same number of tries. The model never sees the real map. "
          "We ran Claude Sonnet 5.5 and the smaller Haiku 5.5, each country 3 times (about 1,870 API calls per model).",
     "size": 17, "color": GRAY}])

# 7 ---------- demo
s = new_slide("Demo", """[Live] Can someone give me a country? [Type it in: python3 src/demo.py] Here's a quick Sonnet drawing, one try. [Space] And here's the real border and the score.

So can it fix a drawing? We can't run that live in time, so here's Italy from our experiment. [python3 src/demo.py --case Italy, arrow keys]

Here's the first drawing. Now it looks at a picture and critiques it. The critique sounds smart. Here are the next rounds. Did it get better? [Let people guess.]

It rated itself higher each time, 6 out of 10 up to 7. The real score went down every round, from 0.89 to 0.80. This is the same look-and-fix loop a general agent would run, and here it made things worse while feeling better about it. To be fair, that first drawing used hidden thinking and the revisions didn't. I'll come back to that.""")
text(s, 0.6, 1.8, 11, 3.5, [
    {"t": "1.  You pick a country. Claude draws it once, live.", "size": 26, "after": 24},
    {"t": "2.  Italy, from our recorded run: three rounds of looking and fixing.", "size": 26, "after": 24},
])
text(s, 0.6, 5.9, 11, 0.8, [
    {"t": "If the demo breaks, the Italy results are on the last slide.", "size": 16, "color": GRAY}])

# 8 ---------- results
s = new_slide("Revising didn't help", """Here's every country together. The bars show how much the score changed after three more tries. The black lines are 95% confidence ranges.

For Sonnet, looking again made drawings worse, and rereading the code did too. Getting the real score didn't really change anything. The only thing that helped was starting over and picking, and only for Sonnet. For Haiku, the light bars, nothing really moved.""")
picture(s, "results.png", 0.45, 1.35, w=7.5)
text(s, 8.25, 1.55, 4.55, 5.3, [
    {"t": "How much the score changed after 3 more tries, compared with the first drawing.", "size": 17,
     "color": GRAY, "after": 18},
    {"t": "Sonnet got worse when it looked again or reread its code.", "size": 19, "after": 14},
    {"t": "Seeing its real score didn't change much either.", "size": 19, "after": 14},
    {"t": "Starting over and picking was the only thing that helped, and only for Sonnet.", "size": 19, "after": 14},
    {"t": "First drawings averaged 0.70 for Sonnet and 0.50 for Haiku. Lines are 95% ranges across countries.",
     "size": 15, "color": GRAY},
])

# 9 ---------- thinking
s = new_slide("Something we didn't plan for: hidden thinking", """This surprised us. We set Sonnet to its lowest thinking setting, but the token counts showed it still sometimes thought before answering. It never happened when it was looking at a picture, and it mattered a lot. Drawings with thinking scored 0.87 on average, and 0.58 without.

So we split the results. When the first drawing had thinking, revising lost a lot. When it didn't, revising was about flat. So without thinking, revising still didn't help. But a lot of the drop comes from this, and since we didn't control it, we can't say thinking causes it for sure.""", title_size=30)
text(s, 0.6, 1.5, 5.4, 5.4, bullets([
    "Sonnet was set to its lowest thinking setting. It still sometimes thought before drawing.",
    "Drawings where it thought scored 0.87 on average. Without thinking, 0.58.",
    "Revisions that saw a picture never thought.",
    "So when the first drawing had thinking, revising lost a lot. When it didn't, revising was about flat.",
], size=19, after=14))
picture(s, "thinking.png", 6.3, 1.45, w=6.6)

# 10 ---------- picking vs fixing
s = new_slide("The bigger model was better at picking, not fixing", """When it starts over, the model has to pick its favorite drawing. Sonnet was pretty good at that and got about 70% of the best possible gain. Haiku couldn't tell its drawings apart at all. But neither one got better by revising. So the bigger model was better at recognizing a good drawing, not at fixing a bad one.

We also checked well known versus lesser known countries. Sonnet didn't do clearly worse on the lesser-known ones, but with six per group we can't say much.""", title_size=30)
rows = [("", "Sonnet 5.5", "Haiku 5.5"),
        ("Average first drawing score", "0.70", "0.50"),
        ("Countries where it beat a plain circle", "24 of 24", "12 of 24"),
        ("Do its own ratings match the real scores?", "Somewhat", "No"),
        ("Start over and pick: share of the best possible gain", "About 70%", "About 18%"),
        ("Got better by revising?", "No", "No")]
tbl = s.shapes.add_table(len(rows), 3, Inches(0.6), Inches(1.55), Inches(8.2), Inches(3.9)).table
for c, w in enumerate([4.6, 1.8, 1.8]):
    tbl.columns[c].width = Inches(w)
for r, row in enumerate(rows):
    for c, val in enumerate(row):
        cell = tbl.cell(r, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(0xEE, 0xEE, 0xEE) if r == 0 else RGBColor(0xFF, 0xFF, 0xFF)
        cell.margin_left = Inches(0.12)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.text = ""
        run = tf.paragraphs[0].add_run()
        run.text = val
        run.font.name = FONT
        run.font.size = Pt(18)
        run.font.bold = r == 0
        run.font.color.rgb = INK
text(s, 9.2, 1.6, 3.6, 5.0, [
    {"t": "Well known vs. lesser known", "size": 19, "bold": True, "after": 6},
    {"t": "Sonnet didn't do clearly worse on lesser-known countries. With six countries per group, it's hard to tell.",
     "size": 17, "after": 0},
])
text(s, 0.6, 5.75, 8.2, 1.0, [
    {"t": "A plain circle scores pretty well on round countries, so we used it as a floor.", "size": 15,
     "color": GRAY}])

# 11 ---------- takeaways and limits
s = new_slide("Where this points", """So where does this point? In our test, another look wasn't enough. When the model didn't have the answer, revising didn't make its drawings better. That fits with the papers saying self-correction needs real outside feedback. So if you're building an agent and you can give it a real check, like tests or a reference, use it. Don't count on the review step alone.

We want to be clear that this isn't the final word. It's one task, two models from one company, and 24 countries, so it points in a direction but doesn't prove it for everything. We're really happy with how it turned out, and it's easy to extend. With more time and budget, we'd run more models, including other companies' and ones with thinking on, and try other visual tasks like charts. And we don't know yet if better models will fix this. The bigger one drew better and picked better, but it didn't fix better.""")
text(s, 0.6, 1.5, 6.3, 5.4, [
    {"t": "In our test, another look wasn't enough. Without the answer, revising didn't make drawings better.",
     "size": 21, "after": 16},
    {"t": "That fits with the papers saying self-correction needs real outside feedback.", "size": 19, "after": 16},
    {"t": "If you can give an agent a real check, like tests or a reference, use it.", "size": 19, "bold": True,
     "after": 24},
    {"t": "This points in a direction. It's one task and two models, so it doesn't settle the question for everything.",
     "size": 17, "color": GRAY},
])
text(s, 7.4, 1.5, 5.4, 0.6, [{"t": "With more time and budget", "size": 21, "bold": True, "color": BLUE}])
text(s, 7.4, 2.1, 5.4, 3.6, bullets([
    "Run more models, including other companies' models and ones with thinking on.",
    "Try other visual tasks, like charts and diagrams.",
    "Give richer feedback, like showing where the drawing is off.",
    "Test memory, so the model can learn from past mistakes.",
], size=18, after=8))
text(s, 7.4, 5.55, 5.4, 1.3, [
    {"t": "Our limits: two models from one company, 24 countries with 3 tries each, and hidden thinking we couldn't fully control.",
     "size": 16, "color": GRAY}])

# 12 ---------- questions
s = new_slide("Thanks! Questions?", """Thanks for listening. We're happy to take questions.""", title_size=40)
text(s, 0.6, 1.9, 12.1, 3.6, [
    {"t": "Papers we mentioned", "size": 16, "bold": True, "after": 6},
    {"t": "Madaan et al. 2023. Self-Refine: Iterative Refinement with Self-Feedback. NeurIPS.", "size": 14, "after": 3},
    {"t": "Shinn et al. 2023. Reflexion: Language Agents with Verbal Reinforcement Learning.", "size": 14, "after": 3},
    {"t": "Huang et al. 2024. Large Language Models Cannot Self-Correct Reasoning Yet. ICLR.", "size": 14, "after": 3},
    {"t": "Kamoi et al. 2024. When Can LLMs Actually Correct Their Own Mistakes? TACL.", "size": 14, "after": 3},
    {"t": "Roberts et al. 2023. Charting New Territories: Exploring the Geographic and Geospatial Capabilities of Multimodal LLMs. Appendix A.3.",
     "size": 14, "after": 3},
    {"t": "Border data: Natural Earth, 1:50m countries.", "size": 14},
], anchor=MSO_ANCHOR.TOP)

# 13 ---------- backup
s = new_slide("Backup: the Italy case", """Only use this if the demo doesn't work.

This is Italy from our recorded Sonnet run. The first drawing scored 0.89. After each round of looking and fixing it went down, to 0.86, 0.83, and 0.80. Meanwhile it rated its own drawing higher, from 6 out of 10 up to 7.

Reading only the code ended at 0.50. Getting the score stayed at 0.89, and starting over kept the first drawing.

The first drawing used hidden thinking and these revisions didn't.""")
picture(s, "italy_rounds.png", 0.6, 1.7, w=12.1)
text(s, 0.6, 5.7, 12.1, 1.0, [
    {"t": "Other methods after 3 tries: reread the code 0.50, get its score 0.89, start over kept the first drawing (0.89). "
          "The first drawing used hidden thinking. The revisions didn't.", "size": 16, "color": GRAY}])

QA = """**Why can't Claude Code just do this with a few lines of prompting?**
It can do the drawing and the look-and-fix loop. That's actually the point. We're testing that exact loop. A few lines of prompting give you the loop, but they don't tell you whether it worked. What we added is the measuring: real answers, a math score, and a fair start-over comparison. Italy is an example where the general loop failed. It rated itself higher every round while the drawing got worse.

**What's new here?**
People had noticed models struggle to fix country outlines, but only from a few examples judged by eye. We measured it with a score, a start-over baseline, three kinds of feedback, 24 countries, and two models. The hidden thinking finding was new to us too.

**Who would care about this?**
People building agents that make visual or spatial things, like maps, charts, diagrams, and layouts. If the review step doesn't help, they're paying for extra rounds for nothing, and they should add a real check instead.

**Isn't showing it a picture of its drawing outside feedback?**
It's only its own output. It shows what it drew, not what's right. The reread-the-code method covers the stricter version with no picture.

**Is a model grading the drawings?**
No. Every score is math. The model only picks its favorite in the start-over method.

**Why should we trust the score?**
It uses real border data, lines both shapes up at the same size, and measures the overlap. We tested that a perfect drawing scores 1.00 and that moving or resizing it doesn't change the score.

**How did your design choices match what you wanted to find out?**
Each choice is there to answer one part of the question fairly. Same starting drawing so the methods are comparable, same number of tries so nobody gets extra chances, no access to the real map so it's really self-correction, and math scoring so it isn't our opinion. Each method changes one thing: picture or no picture, score or no score, fix or start over.

**Is this a problem that will go away as models get better?**
We don't know. The bigger model drew better and picked better, but it didn't fix better. That's why running more and newer models is the first thing we'd do with more budget.
"""

out = HERE / "deck.pptx"
prs.save(out)
md = ["# Talk script", "", "Same text as the speaker notes in deck.pptx. About 8 minutes.", ""]
for i, (title, notes) in enumerate(SCRIPT, 1):
    md += [f"## Slide {i}: {title}", "", notes, ""]
md += ["## Questions we should be ready for", "", QA]
(HERE / "script.md").write_text("\n".join(md), encoding="utf-8")
words = sum(len(n.split()) for t, n in SCRIPT if not t.startswith("Backup"))
print(f"Saved {out} ({len(prs.slides)} slides) and script.md, {words} spoken words")
