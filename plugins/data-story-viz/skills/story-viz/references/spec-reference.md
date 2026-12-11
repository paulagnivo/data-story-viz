# storyviz spec reference

A spec is a JSON object. Only `chart` is always required. Most charts also need `data`, `x` and `y`.

## Contents
- Commands
- Data
- Text and story
- Highlighting and colour
- Numbers
- Layout and output
- Per-chart options
- Build-up steps

## Commands

```bash
python3 scripts/storyviz.py inspect data.csv          # profile columns + suggested spec
python3 scripts/storyviz.py quick data.csv --title "X grew 40%" [--highlight North] [--chart hbar] [--out chart]
python3 scripts/storyviz.py check spec.json           # lint only
python3 scripts/storyviz.py render spec.json [--out path] [--formats png,svg,pdf]
python3 scripts/storyviz.py types                     # chart list
python3 scripts/storydeck.py story.json               # deck (HTML + PPTX)
```

Relative `data` and `out` paths resolve from the spec file's folder first, then from the current directory.

## Data

| Key | Meaning |
|---|---|
| `data` | Path to .csv / .tsv / .xlsx / .json, **or** inline `{"columns": [...], "rows": [[...]]}`, **or** a list of records `[{"a":1}, ...]`, **or** column dict `{"a":[...], "b":[...]}` |
| `sheet` | Excel sheet name or index |
| `filter` | pandas query string, e.g. `"year >= 2024 and region != 'Other'"` |
| `x` | Category or time column |
| `y` | Value column; or list of columns (wide data: one series per column) |
| `series` | Column that splits long data into series (line, small_multiples, stacked) |
| `x_type` | Force `"category"` (stops date parsing) |

Numbers like `"$1,200"` or `"45%"` are cleaned automatically. Dates in `YYYY-MM(-DD)` form are parsed. Labels like `"Jan"` or `"Q1 25"` are kept as categories in the given order.

## Text and story

| Key | Meaning |
|---|---|
| `title` | **The takeaway as a sentence.** Supports `[[coloured words]]` |
| `subtitle` | Units, scope and time range ("Monthly revenue, $, Jan 2025 - Dec 2026") |
| `note` | Paragraph to the right of the chart (report style). Supports `[[ ]]` and `\n\n` |
| `note_width` | Fraction of width for the note (default 0.3) |
| `source` | Printed as "Source: ..." bottom-left |
| `footnote` | Printed verbatim instead of the source line |
| `y_label`, `x_label` | Axis titles (top-aligned y, left-aligned x). Skip them when labels make them obvious |
| `annotations` | List of `{x, y, text, pos: above/below/left/right, color, dx, dy, arrow, marker, wrap, size, weight}`. On a `line`, leave out `y` to snap to the highlighted series (or name a `series`) |
| `band` / `bands` | `{"from": x0, "to": x1, "label": "Campaign"}` shaded period |
| `ref_line` / `ref_lines` | `{"y": 1500, "label": "Target"}` or `{"x": "2026-03", "label": "Launch"}` dashed reference |

### Show-don't-tell devices (see show-dont-tell.md)

| Key | Charts | Meaning |
|---|---|---|
| `changes` | line | `[{"series", "from": x or "first", "to": x or "last", "show": auto/abs/pct/pts/both, "label", "side": left/right, "color"}]`: dotted start level and an arrow to the end value, with the change |
| `gaps` | line | `[{"between": [A, B], "at": [x, ...] or "first"/"last", "show", "label": "{abs_plain} gap", "side"}]`: dotted bracket between two lines |
| `shade_between` | line | `[A, B]`: light fill between two lines |
| `deltas` | bar, hbar | `[{"from": cat, "to": cat, "show": "pct", "label"}]`: dotted bracket over two bars |
| `show_change` | slope, dumbbell | Default true: prints the change beside highlighted items. `change_mode`: auto/pct/abs/pts |

Label placeholders: `{abs}` `{abs_plain}` `{pct}` `{pts}` `{from}` `{to}`.

### Rich text markup
- `[[Central]]` takes the colour of the series or category named Central. If no name matches, it takes the chart's main highlight colour.
- `[[fell|decrease]]` takes a named role (`increase`, `decrease`, `accent`, `accent2`, `grey`) or another series' colour.
- `[[text|#E0702A]]` uses an explicit hex colour.
- Marked words are bold. The engine wraps long titles automatically.

## Highlighting and colour

| Key | Meaning |
|---|---|
| `highlight` | List of names, or a rule: `"max"`, `"min"`, `"top:N"`, `"bottom:N"`, `"first"`, `"last"`. Slope: `"increase"` / `"decrease"`. Scatter: `"above_avg_y"`, `"below_avg_y"`, `"above_avg_x"`, `"below_avg_x"` |
| `highlight_style` | `"same"` (highlighted items share the accent, the default for bars) or `"distinct"` (one accent each, the default for lines) |
| `accent` | Replace the main accent hex (e.g. a brand colour) |
| `accent_colors` | List of accents in priority order |
| `colors` | `{"Name": "#hex"}` fixed colour per series or category |
| `all_grey` | Line chart with nothing emphasised (useful as step 1 of a build) |
| `theme` | `"light"` (default) or `"dark"` |

Default palette (light): grey data `#BEBEBE`, accent blue `#1F6FB2`, contrast orange `#E0702A`, then teal `#2A9D8F` and purple `#8E5BB5`. Text is `#333333` and muted text `#7F7F7F`.

## Numbers

| Key | Meaning |
|---|---|
| `fmt` | `auto` / `number` (1.2K, 3.4M), `money` (`$1.2M`), `pct` (0.25 → 25%), `pct100` (25 → 25%), `int` (1,234), `raw` |
| `decimals` | Fixed decimals |
| `prefix`, `suffix` | e.g. `"suffix": " d"`, `"prefix": "KWD "` |
| `currency` | Symbol for `money` (default `$`) |
| `x_fmt` | Scatter x-axis format |
| `y_min`, `y_max`, `x_min`, `x_max` | Axis limits (bars always include 0) |
| `zero_baseline` | Lines start at 0 when all data ≥ 0 (default true). Set false to zoom into the variation |
| `y_axis` | `false` hides the value axis (when values are labelled) |
| `labels` | `"end"` (lines, default), `"all"`, or `"none"` |
| `label_points` | Line: label every point of the highlighted series |
| `end_values` | Line: show the value next to highlighted end labels (default true) |

## Layout and output

| Key | Meaning |
|---|---|
| `size` | `"default"` 10×5.6in, `"wide"` 12×5.4, `"slide"` 12×6.75, `"report"` 8×4.6, `"square"`, `"tall"`, `"mobile"`, or `[w, h]` inches |
| `font_scale` | Multiply all font sizes (e.g. 1.2 for slides seen from far away) |
| `font` | Preferred font family (falls back to Arial or DejaVu Sans) |
| `title_size` | Default 16 |
| `out` | Output path without extension (default `chart`) |
| `formats` | `["png"]` default; add `"svg"` (editable text) or `"pdf"` |
| `dpi` | Default 200 |
| `grid` | `true` adds faint value gridlines (only when readers need to read values off the axis) |

## Per-chart options

- **line**: `forecast_from` (x value where the line turns dashed), `markers: "all"`, `line_width`, `label_series_name`.
- **bar / hbar**: `sort` (`desc` default for hbar, `none` for bar, `asc`), `bar_width`, `max_x_labels`.
- **stacked_bar / stacked_hbar / stacked100 / stacked100_bar**: `series` (long data) or `y` list (wide), `segment_order`, `segment_labels` (names above the top bar or beside the last bar, default true).
- **slope**: `y: [start_col, end_col]`, `period_labels`, `right_names`, `slope_width`.
- **dumbbell**: `y: [before_col, after_col]`, `sort` (`desc`, `asc`, `change`, `none`), `period_labels`.
- **waterfall**: rows are steps with signed values; `first_is_total` (default true), `totals` (names of subtotal rows), `end_label` (default "End", or `null` to skip), `mono` (grey steps), `connectors`.
- **scatter**: `label` (name column), `avg_lines` (default true), highlight rules above.
- **big_number**: `value` (text such as "3 in 4", or computed from `data` + `y` + `row`), `text` (supporting sentence with `[[ ]]`), `context` (smaller grey line), `color`, `number_size`.
- **heatmap / table**: `x` = row label column, `y` = list of value columns, `heat_by` (`all`, `row`, `col`), `col_labels`.
- **small_multiples**: `series`, `cols` (panels per row), `date_format` (e.g. `"%b %y"`).

## Build-up steps

Add `"steps": [{...}, {...}]` and every step is merged over the base spec and rendered to `out_step1.png`, `out_step2.png` and so on. Typical use:

```json
"steps": [
  {"title": "Eight regions, two years of revenue", "all_grey": true, "highlight": []},
  {"title": "Most regions grew slowly, and [[West]] shrank", "highlight": ["West"]},
  {"title": "[[Central]] broke away: up 172%", "highlight": ["Central"]}
]
```

In a live presentation, click through the steps so the audience sees the context first and the point last.
