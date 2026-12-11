# data-story-viz

A Claude Code plugin that turns data into charts and short decks that **make one point clearly**, from a single prompt.

> "make a chart of sales.xlsx for my boss"

turns into a finished chart with a takeaway title, one highlight colour, labels on the data, no clutter and a source line. The plugin checks the chart itself before handing it over.

It follows the explanatory method popularised by Cole Nussbaumer Knaflic's *Storytelling with Data*: understand the context, choose the right display, cut clutter, focus attention, think like a designer and tell a story. All text and example data here are original. The book is credited as the inspiration only.

## Before and after

Same data. Left: default chart settings. Right: one prompt with this plugin.

| Before | After |
|---|---|
| <img src="plugins/data-story-viz/skills/story-viz/examples/gallery/before_regional.png" width="420"><br>Eight tangled lines and a legend | <img src="plugins/data-story-viz/skills/story-viz/examples/gallery/03_line_highlight.png" width="420"><br>One region highlighted, a +172% arrow, labels on the lines |
| <img src="plugins/data-story-viz/skills/story-viz/examples/gallery/before_cancel.png" width="420"><br>A seven-slice pie | <img src="plugins/data-story-viz/skills/story-viz/examples/gallery/05_hbar_highlight.png" width="420"><br>Sorted bars, the top two highlighted, a note with the takeaway |
| <img src="plugins/data-story-viz/skills/story-viz/examples/gallery/before_signups.png" width="420"><br>Rainbow bars and a red target line | <img src="plugins/data-story-viz/skills/story-viz/examples/gallery/06_bar_target.png" width="420"><br>Grey context, December highlighted, a +39% bracket |
| <img src="plugins/data-story-viz/skills/story-viz/examples/gallery/before_member_gap.png" width="420"><br>Two lines: work out the gap yourself | <img src="plugins/data-story-viz/skills/story-viz/examples/gallery/17_gap_narrowing.png" width="420"><br>The gap drawn and labelled: $31, then $5 |

## Install

```bash
claude plugin marketplace add paulagnivo/data-story-viz
```

```bash
claude plugin install data-story-viz@data-story-viz
```

Requirements: Python 3 with `matplotlib`, `pandas` and `numpy`. Optional: `openpyxl` (Excel input) and `python-pptx` (PowerPoint decks).

## Use

Just ask in plain words, and the skill triggers by itself:

- "Chart this CSV so it's obvious which region is growing"
- "Make my boss understand churn is mostly about price" (with a file)
- "Fix this chart" (with a screenshot)
- "Turn Q4_results.xlsx into a 4-slide story for the board"

Or use the slash commands:

| Command | What it does |
|---|---|
| `/viz <what + data>` | One clear chart from a file, pasted numbers or an idea |
| `/viz-fix <chart>` | Critiques a chart (image or code) and rebuilds it |
| `/viz-story <data + goal>` | Builds a short story deck (HTML + editable PPTX) |

## What's inside

```
plugins/data-story-viz/
├── commands/                 /viz, /viz-fix, /viz-story
└── skills/story-viz/
    ├── SKILL.md              the workflow Claude follows
    ├── references/           principles, chart chooser, spec reference, storytelling,
    │                         hard cases, critique checklist, other tools (Plotly, Excel, Tableau...)
    ├── scripts/
    │   ├── storyviz.py       chart engine: JSON spec -> PNG/SVG/PDF, plus lint/inspect/quick
    │   └── storydeck.py      deck builder: story outline -> HTML + PPTX
    └── examples/
        ├── data/             12 original example datasets
        ├── specs/            16 example specs, one per chart pattern
        ├── story_regional.json   example deck outline
        ├── gallery/          rendered PNGs, deck, gallery.html
        └── build_gallery.py  rebuilds every example
```

### The engine without Claude

```bash
S=plugins/data-story-viz/skills/story-viz
python3 $S/scripts/storyviz.py types
python3 $S/scripts/storyviz.py inspect mydata.csv
python3 $S/scripts/storyviz.py quick mydata.csv --title "North grew 40% since launch" --highlight North
python3 $S/scripts/storyviz.py render $S/examples/specs/03_line_highlight.json --out my_chart
python3 $S/scripts/storydeck.py $S/examples/story_regional.json
python3 $S/examples/build_gallery.py
```

Chart types: `big_number`, `line`, `bar`, `hbar`, `stacked_bar`, `stacked_hbar`, `stacked100`, `slope`, `dumbbell`, `waterfall`, `scatter`, `heatmap`, `table`, `small_multiples`. Pie, donut, 3-D, dual-axis, radar and stacked area are refused on purpose, and the engine suggests the better alternative.

### A spec in 10 lines

```json
{
  "chart": "line",
  "data": "regional_revenue.csv", "x": "month", "y": "revenue", "series": "region",
  "highlight": ["Central"],
  "title": "[[Central]] is now our biggest region: revenue up 172% in two years",
  "subtitle": "Monthly revenue by region",
  "fmt": "money",
  "source": "Finance ledger",
  "out": "central"
}
```

`[[words]]` in the title take the colour of the data they name, so the title works as the legend.

### Show, don't tell

When the title makes a claim, the chart draws it where it happens, and the engine works out the labels from the data:

- `"changes"` draws a dotted start level and an arrow to the end value, labelled with the change (e.g. +172%, or −13 pts when the values are percentages).
- `"gaps"` draws a dotted bracket between two lines, labelled with the gap (e.g. $31 gap at the start and $5 gap at the end).
- `"shade_between"` lightly fills the space between two lines, so a gap reads as a shape.
- `"deltas"` draws a dotted bracket over two bars with the change on top (e.g. +39%).
- Slope and dumbbell charts print each highlighted item's change automatically.

`check` gives a tip when the title states a number that the chart doesn't draw.
