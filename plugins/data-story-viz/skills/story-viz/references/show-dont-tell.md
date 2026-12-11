# Show, don't tell

A title that says "the gap shrank from $31 to $5" makes the reader trust you. A chart that **draws** the $31 gap and the $5 gap lets them see it for themselves, and seeing is more convincing than reading. So every claim in the title should have a visual twin on the chart, placed where it happens.

**The rule:** for each number or comparison in the title, ask "where on the chart is this?" If the answer is "nowhere, the reader has to work it out", draw it.

## Claim → device

| The title says... | Draw | Spec |
|---|---|---|
| "X grew 172%", "fell 22%", "doubled" | A dotted baseline at the start value and an arrow up or down to the end value, with the change beside it | `"changes": [{"series": "X", "from": "first", "to": "last"}]` |
| "The gap between A and B is now $5" | A dotted bracket between the two lines at the point(s) that matter, labelled with the gap | `"gaps": [{"between": ["A","B"], "at": ["first","last"], "label": "{abs_plain} gap"}]` |
| "The gap narrowed / widened" | The same brackets at start and end, plus a light fill between the lines so the gap reads as a shape | `"shade_between": ["A","B"]` |
| "December jumped 39% on November" | A dotted bracket over the two bars with the change on top | `"deltas": [{"from": "Nov", "to": "Dec"}]` |
| "Only Store S missed target" | A target line, with the shortfall bar highlighted | `"ref_line": {"y": 1500, "label": "Target"}` + `highlight` |
| "Two scores fell" (slope) | The change printed beside each highlighted end, e.g. "48% (−13 pts)" | automatic for highlighted lines (`"show_change": false` turns it off) |
| "Payments halved resolution time" (dumbbell) | The % change beside the end dot | automatic for highlighted rows |
| "Since the redesign..." | A shaded band for the period, labelled | `"band": {"from": ..., "to": ..., "label": "Redesign live"}` |
| "After the price cut, ..." | A marker on the line with a short note | `"annotations": [{"x": "2026-04", "text": "Price cut"}]` |
| "Forecast to pass $6B" | The forecast part dashed, with the end value labelled | `"forecast_from": "Q4 26"` |
| "Central passed Metro in November" | A note at the crossing point | `"annotations": [{"x": "2026-11", "series": "Central", "text": "Passes Metro"}]` |
| "3 in 4 customers..." | The number itself, huge | `big_number` |

## Label wording

The devices write their own labels from the data, so the numbers always match:

| `show` | Gives | Use for |
|---|---|---|
| `auto` (default for `changes`) | `+172%`, or `−13 pts` when the values are percentages | growth, decline |
| `pct` (default for `deltas`) | `+39%` | relative change |
| `abs` | `+$420K`, `−1.1` | absolute change |
| `pts` | `−13 pts` | changes in rates or shares (never "−21%" for a fall from 61% to 48%) |
| `both` | `+$420K (+39%)` | when both matter |

To write your own wording, use `"label"` with placeholders: `{abs}` (signed), `{abs_plain}` (unsigned), `{pct}`, `{pts}`, `{from}`, `{to}`. For example: `"label": "{abs_plain} gap"` or `"label": "{pct} in 2 years"`.

## Devices beat floating text

If you are about to write a number in an annotation ("Phones down 22% since July"), draw it instead: add a second entry to `changes` for that series and a down arrow appears. Keep annotations for the *why* (an event, a cause, a launch). The *how much* belongs in a device. Two `changes` on one chart are fine when the title contrasts them (one up, one down).

## Restraint

- Use one or two devices per chart: the one that proves the title, and maybe one that explains it. A chart covered in arrows is clutter again.
- Devices take the colour of the series they describe, or neutral dark text for gaps. They are dotted and thin so they point at the data without competing with it.
- If the title has no number, it probably needs one (see `storytelling.md`). If it has three, keep the most important one in the title and move the others to the subtitle or a note.
- `storyviz.py check` gives a "Show, don't tell" tip when the title states a number and nothing on the chart draws it.
