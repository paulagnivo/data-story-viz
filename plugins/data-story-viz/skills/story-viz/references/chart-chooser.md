# Chart chooser

Start from **what the reader should notice**, not from the shape of the data.

## Decision path

1. **Is it one or two numbers?** Use `big_number`. Say it big, then add one sentence of context and one of comparison.
2. **Is it change over time?**
   - Continuous periods (days, months, quarters) and 1-5 series: `line`, with the important series in `highlight`.
   - More than 5 series: `line` with one or two highlighted and the rest grey. If every series matters, use `small_multiples`.
   - Only two points in time (before and after, 2025 vs 2026): `slope` for 10 or fewer items, `dumbbell` for more.
   - A few discrete periods where the totals matter: `bar` (vertical).
   - Actual vs forecast: `line` with `"forecast_from"` (the forecast part is dashed).
3. **Is it comparing categories or a ranking?**
   - `hbar`, sorted descending (the default). This is the safest chart there is: long names fit and people read it top to bottom.
   - Few categories with short names, or periods: `bar`.
   - Want to show the gap between two measures per category: `dumbbell`.
4. **Is it part-to-whole?**
   - One whole: `hbar` sorted (exact shares as labels). This is the honest pie replacement.
   - Comparing the make-up of 2-5 wholes (e.g. survey before and after): `stacked100`.
   - Rating scales (Likert): `stacked100` with `segment_order` from most positive to most negative, highlighting the positive end.
   - Totals plus composition over time: `stacked_bar`. Keep it to 2-4 segments with the key one at the bottom or emphasised.
5. **Is it how a number moved from A to B?** Use `waterfall` (start total, plus and minus steps, end total).
6. **Is it a relationship between two measures?** Use `scatter`, and highlight the outliers or quadrant that matter (`"above_avg_y"` and similar rules).
7. **Will people look up their own row?** Use `table`, or `heatmap` if high and low values should stand out.

## Replacements for charts to avoid

| They asked for | Problem | Give them |
|---|---|---|
| Pie or donut | Angles and areas are hard to compare, and adjacent slices don't share a baseline | `hbar` sorted with % labels; `stacked100` for comparing 2+ wholes; `big_number` if one slice is the point |
| 3-D anything | Fake depth distorts values, and the back hides the front | The flat version |
| Dual y-axis | Readers pair lines with the wrong axis, and the crossing points are arbitrary | Two charts stacked with a shared x-axis (`small_multiples`, `cols: 1`), or the second measure as direct value labels |
| Spaghetti line chart | 8+ coloured lines become noise | Highlight 1-2 in colour and grey the rest; or `small_multiples` |
| Stacked area | Only the bottom layer can be read | `line` (one line per series) or `stacked_bar` |
| Radar or spider | The shape depends on axis order, and areas mislead | `dumbbell` or `hbar` |
| Gauge or speedometer | A lot of ink for one number | `big_number` with the target in the context line |
| Bar chart not starting at zero | Lengths lie | Start at zero, or switch to `line` or `dumbbell` if the variation is the story |

When you swap, tell the user in one sentence, for example: *"I used sorted bars instead of a pie, because people compare lengths much more accurately than angles."*

## Orientation and ordering

- Categorical bars: **horizontal** by default, sorted by value unless a natural order exists (time, age bands, rating scale, process steps). Keep the same category order across every chart in a deck.
- Put the category you are talking about where the eye lands: the top of an `hbar`, or highlighted.
- Time always runs left to right.

## How many is too many?

- Highlighted items: 1-2 (up to 3 if they form one group, which then shares one colour).
- Colours other than grey: 1, sometimes 2. Use 3 only for genuinely different categories that all matter.
- Lines in colour: 2 or fewer. Bars: up to about 15 before considering top-N plus "Other".
- Stacked segments: 2-4 (5 for a rating scale).
