# Hard cases and how to solve them

Recipes for situations that come up again and again. Each one points to a gallery example.

## 1. Spaghetti: too many lines
**Symptom:** 6+ coloured lines tangled together and a legend nobody can match up.
**Fixes, in order of preference:**
1. **Emphasise one, grey the rest.** Pick the series the story is about: `"highlight": ["Central"]`. The others stay as context. Gallery: `03_line_highlight`.
2. **Tell several points by highlighting one at a time** in a build-up (`steps`). Gallery: `14_build_steps_step1-3`.
3. **Separate them in space**: `small_multiples`, one small panel per series with the others ghosted in grey, a shared y-scale and two highlighted panels. Gallery: `04_small_multiples`.
4. Combine them: one highlighted overview plus small multiples in an appendix.

## 2. "Can we have a pie?"
**Why not:** eyes compare angles and areas poorly, and slices sit at different angles with no shared baseline. A pie with 6 slices forces the reader to squint at the legend.
**Alternatives:**
- **Show the number** if one share is the story: `big_number` ("3 in 4"). Gallery: `01_big_number`.
- **Sorted horizontal bars** with % labels when ranking parts of one whole. Gallery: `05_hbar_highlight`.
- **100% stacked bar** to compare the make-up of two or more wholes (before and after, segment A vs B). Gallery: `07_stacked100`.
- **Slopegraph** if the whole has two points in time and the change per part matters. Gallery: `08_slope`.

## 3. Dark backgrounds
Useful for dimmed rooms or a brand that is dark by default. Things change on dark:
- Grey de-emphasis becomes **dark grey** (it sinks into the background), and the accents become **lighter and brighter** to stand out.
- Thin, light-coloured text is fine; dark text disappears.
- Use `"theme": "dark"` and the engine swaps the whole palette consistently. Gallery: `15_dark_theme`.
- Don't mix light and dark slides in one deck. The jump in brightness is jarring.

## 4. Animation and build-up for live presentations
**Problem:** a full, annotated chart shown at once makes the audience read ahead instead of listening to you.
**Fix:** build it up. Step 1 shows the axes and context (all grey) to explain how to read it. Each later step highlights one point. The last step can be the fully annotated version, which also works as the leave-behind document.
- Use `"steps"` in the spec. Gallery: `14_build_steps`.
- In a sent document, use only the final, fully annotated version.

## 5. Logical ordering
**Problem:** categories in random or alphabetical order make readers hunt for the pattern.
**Rules:**
- Order by value (largest first) unless there is a natural order: time, process stage, age band, rating scale.
- For rating scales, keep the scale order and highlight the end that matters (e.g. "Very confident" + "Confident" on the left, in shades of one colour).
- Keep the same order and the same colour for a category across every chart in a deck. Readers learn the system once.
- Put the item you are talking about first or highlighted.

## 6. "Everything is important"
If the user wants to highlight 5 things, ask what the one decision is, and highlight what drives it. Move the rest to an appendix chart or table. When forced, use a single colour for the group (they are one point), not five colours.

## 7. Very different scales (the dual-axis temptation)
Revenue in millions and margin in percent on one chart? Use two charts stacked with a shared x-axis (`small_multiples` with `"cols": 1`, or two specs on one slide), or put the second measure as labels on the first. Never use two y-axes.

## 8. Before-and-after for one category
Use a `dumbbell` (many categories) or `slope` (few). Both connect the two values, so the change is the thing you see. Gallery: `09_dumbbell`, `08_slope`.

## 9. Explaining a change in a total
A `waterfall` from starting value, through each driver, to the ending value. Colour increases and decreases consistently, and keep totals neutral. Gallery: `10_waterfall`.

## 10. A table someone insists on
Make it a `heatmap` (if high and low values matter) or a clean `table`: no heavy borders, faint row separators, values right-aligned and formatted, the key row highlighted. Gallery: `12_heatmap`.
