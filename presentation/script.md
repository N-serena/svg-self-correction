# Talk script

Same text as the speaker notes in deck.pptx. About 8 minutes.

## Slide 1: Title

Hi, we're [names]. Our question is pretty simple. If an AI model makes a mistake and nobody tells it what's wrong, can it fix the mistake on its own? We tested that by having Claude draw countries from memory, like this Italy, and then giving it chances to fix its drawing.

## Slide 2: Agents check their own work all the time

A lot of AI tools work like this now. They make something, look at it, and fix it before giving you the answer. Claude Code does this all the time. It'll make a chart or a web page, take a screenshot, look at it, and fix whatever seems off. So we didn't build a new agent. We tested the loop that general agents like Claude Code already use.

Every round costs time and money, though. And if nothing outside the model says what's wrong, it's kind of grading its own homework. That matters to anyone building agents that make visual or spatial things, like maps, charts, diagrams, or room layouts, and to anyone paying for the extra rounds.

## Slide 3: Research doesn't agree on this

Research on this goes both ways. Self-Refine and Reflexion reported big gains when models critique and redo their own work.

But a team at Google DeepMind, Huang and others, found that on reasoning problems with no outside feedback, models didn't get better and sometimes got worse. Some earlier wins had used the correct answer to decide when to stop, which you can't do in real life. And Kamoi and others reviewed this whole area and said a lot of the tests were set up in ways that make self-correction look better than it is.

For drawing, one paper had GPT-4V redraw country outlines and said it couldn't really improve them, but they just showed three examples. So people have noticed this before. What's new in our project is that we actually measured it: real answers, a math score, a fair "start over" comparison, and three different kinds of feedback, across 24 countries and two models.

## Slide 4: Why we used country borders

We think country borders are a really good fit for this. Drawing a country from memory is a spatial reasoning test. The model has to get the shape, the proportions, and where things like coastlines and islands go. There's a real answer, from real map data, so every drawing gets a math score instead of our opinion. The model can look at a picture of its own drawing, but that picture only shows what it drew, not what the country really looks like. So it still has to rely on memory, which is exactly what we want to test. And anyone can tell if a drawing is good just by looking.

To score it, we line the two shapes up at the same size and measure how much they overlap. 1.00 is perfect. This Italy got 0.89.

## Slide 5: The 24 countries

These are our 24 countries, in four groups of six. Well known versus lesser known comes from Wikipedia page views, and simple versus complex is how jagged the border is. We left out tiny countries, disputed borders, and countries that are mostly islands.

## Slide 6: Same first drawing, then four ways to try again

The model draws the country from memory, as SVG code. Then it gets three more tries in one of four ways.

Look again means it sees a picture of its drawing, critiques it, and redraws. That's the main test. Reread the code is the same thing with no picture. Get its score adds its real overlap score, which is a little bit of real feedback. And start over means it just draws three new ones and picks its favorite. That one's important, because if starting over does just as well, the critiquing isn't adding anything.

Every choice here is there to keep it fair. They all start from the same first drawing, they all get the same number of tries, the model never sees the real map, and we score with math instead of our opinion. We ran it on Sonnet and the smaller Haiku, every country three times.

## Slide 7: Demo

[Live] Can someone give me a country? [Type it in: python3 src/demo.py] Here's a quick Sonnet drawing, one try. [Space] And here's the real border and the score.

So can it fix a drawing? We can't run that live in time, so here's Italy from our experiment. [python3 src/demo.py --case Italy, arrow keys]

Here's the first drawing. Now it looks at a picture and critiques it. The critique sounds smart. Here are the next rounds. Did it get better? [Let people guess.]

It rated itself higher each time, 6 out of 10 up to 7. The real score went down every round, from 0.89 to 0.80. This is the same look-and-fix loop a general agent would run, and here it made things worse while feeling better about it. To be fair, that first drawing used hidden thinking and the revisions didn't. I'll come back to that.

## Slide 8: Revising didn't help

Here's every country together. The bars show how much the score changed after three more tries. The black lines are 95% confidence ranges.

For Sonnet, looking again made drawings worse, and rereading the code did too. Getting the real score didn't really change anything. The only thing that helped was starting over and picking, and only for Sonnet. For Haiku, the light bars, nothing really moved.

## Slide 9: Something we didn't plan for: hidden thinking

This surprised us. We set Sonnet to its lowest thinking setting, but the token counts showed it still sometimes thought before answering. It never happened when it was looking at a picture, and it mattered a lot. Drawings with thinking scored 0.87 on average, and 0.58 without.

So we split the results. When the first drawing had thinking, revising lost a lot. When it didn't, revising was about flat. So without thinking, revising still didn't help. But a lot of the drop comes from this, and since we didn't control it, we can't say thinking causes it for sure.

## Slide 10: The bigger model was better at picking, not fixing

When it starts over, the model has to pick its favorite drawing. Sonnet was pretty good at that and got about 70% of the best possible gain. Haiku couldn't tell its drawings apart at all. But neither one got better by revising. So the bigger model was better at recognizing a good drawing, not at fixing a bad one.

We also checked well known versus lesser known countries. Sonnet didn't do clearly worse on the lesser-known ones, but with six per group we can't say much.

## Slide 11: Where this points

So where does this point? In our test, another look wasn't enough. When the model didn't have the answer, revising didn't make its drawings better. That fits with the papers saying self-correction needs real outside feedback. So if you're building an agent and you can give it a real check, like tests or a reference, use it. Don't count on the review step alone.

We want to be clear that this isn't the final word. It's one task, two models from one company, and 24 countries, so it points in a direction but doesn't prove it for everything. We're really happy with how it turned out, and it's easy to extend. With more time and budget, we'd run more models, including other companies' and ones with thinking on, and try other visual tasks like charts. And we don't know yet if better models will fix this. The bigger one drew better and picked better, but it didn't fix better.

## Slide 12: Thanks! Questions?

Thanks for listening. We're happy to take questions.

## Slide 13: Backup: the Italy case

Only use this if the demo doesn't work.

This is Italy from our recorded Sonnet run. The first drawing scored 0.89. After each round of looking and fixing it went down, to 0.86, 0.83, and 0.80. Meanwhile it rated its own drawing higher, from 6 out of 10 up to 7.

Reading only the code ended at 0.50. Getting the score stayed at 0.89, and starting over kept the first drawing.

The first drawing used hidden thinking and these revisions didn't.

## Questions we should be ready for

**Why can't Claude Code just do this with a few lines of prompting?**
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
