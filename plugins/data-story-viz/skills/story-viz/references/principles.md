# The six lessons, in practice

These are summaries in our own words of the explanatory-visualisation method in *Storytelling with Data* (Cole Nussbaumer Knaflic), written as instructions you can act on.

## Contents
1. Understand the context
2. Choose an appropriate display
3. Eliminate clutter
4. Focus attention where you want it
5. Think like a designer
6. Tell a story

---

## 1. Understand the context

**Exploratory or explanatory?** Exploring means turning over many rocks to find the one or two gems. Explaining means showing only the gems. Charts made for other people are almost always explanatory, so leave the other 98 rocks out.

**Who, what, how**
- *Who* is the audience? Name one decision-maker if you can. "Everyone" leads to a chart that serves no one well. Think about how they relate to you, what they already believe and what they care about.
- *What* do you need them to know or do? If you can't name an action, ask "so what?" until you can. Even "discuss X" is an action. Give your recommendation: you are the one who knows the data best.
- *How* will they receive it? In a **live presentation** you are there to explain, so slides can be sparse and built up step by step. In an **emailed document or report**, the page has to stand alone, so it needs more annotation and text. Decide which you are making, because a hybrid ("slideument") often serves neither.

**The Big Idea.** This is one sentence that (a) states your point of view and (b) says what is at stake, written as a complete sentence. Example: *"Moving two account managers to Central will protect our fastest-growing revenue before competitors notice it."* If you can't write it, you aren't ready to make the chart.

**The 3-minute story.** If you had only three minutes and no slides, what would you say? Being able to say it means you are clear on the message. Everything else is support.

**Storyboard before building.** Sketch the sequence on paper or sticky notes: situation, finding 1, finding 2, recommendation. It is cheaper to rearrange notes than finished slides, and it stops the tool from deciding your story for you.

## 2. Choose an appropriate display

A dozen chart types cover nearly every business need: simple text, table, heatmap, scatterplot, line, slopegraph, vertical bar, horizontal bar, stacked vertical bar, stacked horizontal bar, waterfall and (rarely) square area. See `chart-chooser.md`.

Key ideas:
- **Simple text**: when you have just one or two numbers, show the number big with a sentence of context. A chart around two numbers adds nothing.
- **Tables** are for reading, not seeing. They suit mixed audiences who each look up their own row. Keep borders faint or absent, and let the data be the focus.
- **Heatmaps** add colour intensity to a table so the eye finds the big and small values first.
- **Lines** are for continuous data over time. They don't need a zero baseline, but don't exaggerate.
- **Bars** are for categories, and **must start at zero**, because the eye compares bar lengths. Horizontal bars are the most readable default (long names fit, and people read top to bottom). Order them deliberately: by value, or in a natural order such as time or rating scale.
- **Stacked bars**: only the bottom segment shares a baseline, so keep segments few and put the one you care about at the bottom.
- **Avoid**: pie and donut (eyes judge angles and areas badly), 3-D (adds fake depth and distorts values) and secondary y-axes (readers pair lines with the wrong scale). Replace dual axes with two charts sharing an x-axis, or by labelling the second series' values directly.

The best chart is the one the audience can read most easily. Test it: show it to someone and ask them to talk through what they see.

## 3. Eliminate clutter

Every element costs the reader brainpower (cognitive load). If an element doesn't help them understand, it takes something away.

**Gestalt principles** explain how people group what they see, and you can use them to remove elements:
- **Proximity**: things close together read as a group, so put labels next to their data.
- **Similarity**: same colour or shape reads as a group, so colour the title words to match their line instead of using a legend.
- **Enclosure**: a light shaded band groups a region, such as a forecast or an event period.
- **Closure**: people complete shapes themselves, so chart borders and background fills are unnecessary.
- **Continuity**: the eye follows smooth paths, so axis lines can often go and aligned bars still read as aligned.
- **Connection**: lines connecting points group them more strongly than colour does (dumbbells and slopegraphs use this).

**Visual order**: align everything to clean lines (top-left is home), leave white space (it isn't wasted), and avoid diagonal text.

**Decluttering checklist** (the engine does all of these): remove the chart border, remove gridlines or make them faint, remove data markers except where they mean something, clean up axis labels (no trailing zeros, abbreviate thousands, no rotated text), label data directly and drop the legend, and use colour consistently and sparingly.

## 4. Focus attention where you want it

**Preattentive attributes** are noticed within a fraction of a second, before conscious thought: colour (hue and intensity), size, position, bold, enclosure, added marks, line width and so on. Use one or two of them, deliberately, to tell the eye where to go first. Used everywhere, they cancel out.

- **Colour** is the most powerful attribute. Use it sparingly (grey everything, then add one accent), consistently (the same thing gets the same colour across a deck), and with colour-blind readers in mind (avoid red with green; blue with orange is safe). Think about tone too: bright colours shout, muted ones calm.
- **Size** signals importance. The most important number or chart should be the biggest.
- **Position**: people scan top-left to bottom-right in a Z pattern, so put the most important thing (the takeaway title) top-left.
- **In text**: bold a few key words and leave the rest plain.

**Test**: look at the chart and notice where your eyes land first, then where they go next. Is that the order you intended?

## 5. Think like a designer

- **Form follows function.** Decide what the audience should do with the chart, then choose the form that makes that easy.
- **Affordances**: give visual cues for how to read the chart. Highlight what matters, de-emphasise or remove what doesn't (it is fine to drop data that isn't needed for the point, or move it to an appendix), and create a visual hierarchy so readers know what to look at first, second and third.
- **Accessibility**: don't over-complicate, and use text generously. Every chart needs a title and axis titles (unless labels make them redundant), and annotations explain the "why". Use plain language, spell out acronyms and use sentence case.
- **Aesthetics**: people tolerate minor issues in designs they find attractive and are more patient with them. Smart colour, alignment and white space make charts look intentional.
- **Acceptance**: when a design looks different from what the audience is used to, explain the benefit, show before and after, and get an influential person on board.

## 6. Tell a story

- **Structure**: a beginning (the setting, the main character, which is usually the audience, and the tension or problem), a middle (what could happen, supporting data, options) and an end (the call to action: what you need them to do). Tension makes people listen; resolving it gives them a reason to act.
- **Repetition** helps memory: say what you'll tell them, tell them, then tell them what you told them. In practice that is an executive summary, the detail, then the summary again.
- **Horizontal logic**: read only the slide titles in sequence and they tell the whole story.
- **Vertical logic**: everything on a slide supports its title, and the title summarises everything on the slide.
- **Reverse storyboarding**: write down the titles of a finished deck in order. If the story doesn't come through, fix the titles or the order.
- **Fresh eyes**: ask someone unfamiliar with the work to talk through the deck. Wherever they stumble, the story needs work.
- **Narrative flow**: chronological order (what happened, then what we found, then what we recommend) suits audiences who need to trust the process. Leading with the ending (recommendation first, then support) suits busy executives. When in doubt, lead with the ending.
