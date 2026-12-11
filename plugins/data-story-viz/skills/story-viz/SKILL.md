---
name: story-viz
description: Turn data into a chart or short deck that makes one point clearly, using storytelling-with-data principles (context first, the right chart, no clutter, colour only where the point is, an action title, a story arc). Use it whenever someone wants to chart, graph, plot or visualise data for other people, such as a slide, report, email, board pack, client deck or "make this look good for my boss". Also use it for "fix / critique / improve this chart", "what chart should I use", "turn this spreadsheet into a story", pie, donut or dual-axis requests, messy spaghetti line charts, and any CSV, Excel or pasted numbers someone wants to show or explain. It works from a one-line prompt and makes sensible choices itself rather than interviewing the user.
---

# Story-first data visualisation

The goal is not a chart. The goal is that someone looks at the chart for five seconds and knows **what happened, why it matters and what to do**. Every rule below serves that one goal. When a rule seems to conflict with clarity for this audience, clarity wins.

These methods follow the explanatory approach taught in *Storytelling with Data* by Cole Nussbaumer Knaflic. The six lessons are: understand the context, choose the right display, cut the clutter, focus attention, think like a designer and tell a story. They are built into the engine in `scripts/`, so a good result is the default, not something to fight for.

## The one-prompt promise

People using this skill might be analysts, executives or complete beginners. A request can be as thin as "make a chart of sales.xlsx". Don't send back a questionnaire. Work it out:

| If the user gave you... | Do this |
|---|---|
| A data file or pasted numbers | Run `inspect`, find the real insight in the numbers yourself, then build. |
| A topic but no data ("chart of coffee prices") | Ask once whether they have data. If they want a demo, make clearly labelled **illustrative** data and say so in the source line. |
| Data and a message ("show that churn fell") | Check the data supports it. If it doesn't, say so politely and show what it does say. |
| An existing chart (image or code) to fix | Critique it with `references/critique-checklist.md`, then rebuild it. Show before and after. |
| A request for a pie, donut, 3-D or dual-axis chart | Build the better alternative (see the chart chooser) and explain the swap in one friendly sentence. Don't lecture. |

Ask a question only when the answer would change the chart and you can't infer it, for example two equally plausible messages pointing in opposite directions. Otherwise, state your assumption in one line and go.

## Workflow

### 1. Context: who, what, how (30 seconds, in your head)

- **Who** is this for? Infer it ("for my boss" means a decision-maker, "for the board" means very little time). Default: a busy manager.
- **What** should they know or do afterwards? There should be an action or a decision.
- **How** will they see it: live slide, emailed report or dashboard? Default: a slide or report image.
- Write the **Big Idea**: one complete sentence that states your point of view and what is at stake. Example: *"Central now drives our growth, so we should move two account managers there before Q2 planning locks."* This sentence becomes the title and the closing line of your reply.

Exploratory analysis (hunting for insight among 100 views) is your job. Explanatory output (showing the one or two things that matter) is what the user gets. Never hand over everything you looked at.

### 2. Find the insight in the data

```bash
python3 scripts/storyviz.py inspect path/to/data.csv      # columns, types, ranges + a starter spec
```

Then calculate the actual numbers behind the claim with pandas (growth, share, gap, rank, change since X). A title with a real number in it ("up 172% in two years") beats an adjective ("strong growth"). Double-check every number you put in a title or note: a wrong number in a headline destroys trust in the whole chart.

### 3. Choose the chart

Read `references/chart-chooser.md` if you are unsure. Short version:

| The point is about... | Use | Engine `chart` |
|---|---|---|
| One or two numbers | The number itself, big | `big_number` |
| A trend over time | Line; highlight the line that matters | `line` |
| Ranking or comparing categories | Horizontal bars, sorted | `hbar` |
| Periods or a few categories | Vertical bars | `bar` |
| Parts of a whole | 100% stacked bar, or sorted bars | `stacked100`, `hbar` |
| A total and its parts over time | Stacked bars, 2-4 segments | `stacked_bar` |
| Change between two points in time | Slopegraph (≤ 10 items) or dumbbell (more) | `slope`, `dumbbell` |
| How a start value became an end value | Waterfall | `waterfall` |
| Relationship between two measures | Scatter, outliers highlighted | `scatter` |
| Many series over time (spaghetti) | Highlight one, or one small panel each | `line` + `highlight`, `small_multiples` |
| People looking up their own row | Table or heatmap | `table`, `heatmap` |

The engine refuses pie, donut, 3-D, dual-axis, radar and stacked area. Each one has a clearer alternative in the table.

### 4. Write the spec

The engine takes a small JSON spec. Start from the closest file in `examples/specs/` (there is one per chart type), and use `references/spec-reference.md` for every option. The parts that do the storytelling:

```json
{
  "chart": "line",
  "data": "sales.csv", "x": "month", "y": "revenue", "series": "region",
  "highlight": ["Central"],
  "title": "[[Central]] is now our biggest region: revenue up 172% in two years",
  "subtitle": "Monthly revenue by region, Jan 2025 - Dec 2026",
  "annotations": [{"x": "2026-11", "text": "Passed Metro in November"}],
  "fmt": "money",
  "source": "Finance ledger",
  "out": "central_growth"
}
```

- **title is the takeaway, written as a sentence.** "Revenue by region" names a topic. "Central is now our biggest region" tells the reader something. The `check` command flags topic titles.
- **`[[double brackets]]` colour words** to match the data they describe. This turns the title into the legend. `[[Central]]` takes Central's line colour. `[[fell|decrease]]` or `[[text|#E0702A]]` choose the colour explicitly.
- **highlight 1-2 things.** Everything else turns grey. If everything is highlighted, nothing is. Highlighted items that make one point share one colour. Lines being compared get distinct colours. Rule shortcuts: `"max"`, `"min"`, `"top:2"`, `"bottom:1"`, `"last"`, and for slopes `"increase"` or `"decrease"`.
- **Show, don't tell: draw every number the title claims.** If the title says "up 172%", add `"changes"` to draw a dotted baseline and an arrow with +172% where the rise happens. If it says "the gap shrank to $5", add `"gaps"` to draw dotted brackets between the two lines labelled $31 and $5, and `"shade_between"` to show the gap as a shape. If it says "December jumped 39%", add `"deltas"` to draw a bracket over the two bars. Slope and dumbbell charts print the change automatically. The engine calculates these labels from the data, so they always match. Use one or two devices per chart. See `references/show-dont-tell.md`.
- **annotations explain the why** right next to the data ("Redesign launched", "Price cut"). For a `line`, leave out `y` and the note snaps onto the line.
- **note** puts a short takeaway paragraph to the right of the chart. Use it for report-style output that is read rather than presented.
- **source** keeps you honest. Use "(illustrative)" for made-up data.

### 5. Render, check, look, fix

```bash
python3 scripts/storyviz.py check  spec.json    # lint: action title, highlight count, zero baseline, colours...
python3 scripts/storyviz.py render spec.json    # writes spec["out"].png (add "formats": ["png","svg"] for slides)
```

Then **open the PNG and look at it** with your image-reading tool. This step is not optional: you can't judge a chart you haven't seen. Run three quick tests:

1. **Where are my eyes drawn?** The first thing you notice should be the highlighted data and the coloured title words. If it is a label, a gridline or a legend, fix that.
2. **Squint test.** Blur your eyes. You should still see one clear shape and one colour story.
3. **Five-second test.** Read only the title and look at the chart once. Does a stranger get the point?

Also check for overlapping labels, clipped text and numbers in the title that don't match the data. For each claim in the title, point to where the chart **shows** it. If you can't, add a device. Fix the spec and re-render. One round of fixes is normal. Use `references/critique-checklist.md` for a deeper review.

### 6. Deliver

Give the user:
- the image (send it as a file if you can, otherwise give the path),
- one or two sentences: the Big Idea, plus anything you assumed,
- the spec path, so they can change a word and re-run (mention `"theme": "dark"` and `"formats": ["svg"]` for slides).

Keep the reply short. The chart should do the talking.

## When they want more than one chart: a story

For a presentation, review or "tell the story of this data", build a short deck with `scripts/storydeck.py` (HTML and editable PPTX). Read `references/storytelling.md` first. The structure:

1. **Beginning:** the situation and why it matters now (often the Big Idea slide).
2. **Middle:** 2-4 charts, each title stating one finding, building toward the conclusion.
3. **End:** the ask: the decision or action you need, with a date.

The test: **read only the slide titles in order.** They should tell the whole story by themselves. `storydeck.py` prints them so you can check. For live presentations, `"steps"` in a spec builds a chart up across several images (context first, then the highlight) instead of showing everything at once. See `examples/specs/14_build_steps.json`.

```bash
python3 scripts/storydeck.py story.json          # -> story.html + story.pptx
```

An example outline is in `examples/story_regional.json`.

## When the output can't be a PNG

If the user needs a React or HTML artifact, Plotly, Excel, PowerPoint-native charts, Tableau, Power BI or ggplot, the same principles apply and only the syntax changes. `references/other-tools.md` gives the settings for each (palette hex codes, which defaults to switch off, and how to label directly). Keep the same palette and rules so the output looks like one family.

## Design defaults baked into the engine (and why)

- **Grey first, colour on purpose.** All data starts grey (`#BEBEBE`). One accent blue (`#1F6FB2`) marks the point, and orange (`#E0702A`) marks a contrast or a negative. Blue and orange stay distinct for colour-blind readers, while red and green do not.
- **No legends.** Labels sit at the end of each line or bar, so the eye never travels back and forth.
- **No chart junk.** No borders, gridlines, 3-D, shadows or tick clutter. Axis text is grey, so it supports the data without competing with it.
- **Bars start at zero.** A bar's length is its value, so a cut axis lies. Lines may start elsewhere when the variation is the story (`"zero_baseline": false`).
- **One left edge.** Title, subtitle, axis labels and source all align top-left, where readers start.
- **Show, don't tell.** Differences are drawn as dotted brackets, arrows and fills labelled with the computed change, so the reader sees the claim instead of only reading it.
- **Text is part of the design.** An action title, a subtitle that explains the units, annotations where the eye already is, and a source line.

## Reference files (read when needed)

| File | Read it when |
|---|---|
| `references/principles.md` | You want the full reasoning behind the six lessons (context, display, clutter, attention, design, story) |
| `references/show-dont-tell.md` | The title states a change, a gap or a comparison: which device draws it (`changes`, `gaps`, `deltas`, `shade_between`) |
| `references/chart-chooser.md` | You are choosing between chart types, or replacing a pie or dual axis |
| `references/spec-reference.md` | You are writing a spec and need an option (formats, sizes, steps, colours, sorting) |
| `references/storytelling.md` | You are building a deck or narrative, or writing titles and the Big Idea |
| `references/case-studies.md` | Common hard cases: spaghetti lines, pie replacements, dark backgrounds, build-up animation, ordering |
| `references/critique-checklist.md` | You are reviewing or fixing someone's existing chart |
| `references/other-tools.md` | Output must be Plotly, React or HTML, Excel, PowerPoint, Tableau, Power BI or ggplot |

## Gallery

`examples/gallery/` holds a rendered PNG for every spec in `examples/specs/`. Look at the closest one before writing a new spec, because copying a working spec is the fastest route to a good chart. Rebuild everything with `python3 examples/build_gallery.py`.
