# Same principles, other tools

Use these when the output must be native to another tool. The rules don't change: an action title, grey plus one accent, direct labels instead of a legend, no clutter, bars from zero and a left-aligned layout.

## Shared palette

```
grey data   #BEBEBE    text   #333333    muted text  #7F7F7F    faint lines  #C8C8C8
accent      #1F6FB2    contrast #E0702A  extra       #2A9D8F, #8E5BB5
dark theme: bg #15181C, grey #5C6168, text #E8EAED, accent #5AAAF2, contrast #F4A259
font: Arial / Helvetica / system sans-serif. Title 16-18 bold, body 10-11, muted axis labels.
```

## HTML / SVG / React (artifacts, Recharts, D3, Chart.js)

- Put the title in HTML (`<h2>` with `<span style="color:#1F6FB2;font-weight:700">` around key words) above the chart, left-aligned with the plot.
- **Recharts**: no `<Legend/>`, no `<CartesianGrid/>` (or `stroke="#EDEDED" vertical={false}`), `axisLine={false} tickLine={false}`, `tick={{fill:'#7F7F7F', fontSize:12}}`. Grey `stroke` for context lines and the accent for the key one with `strokeWidth={3}`. Add end labels with `<LabelList position="right">` on the last point, or a custom `label` render.
- **Chart.js**: `plugins.legend.display=false`, `scales.x.grid.display=false`, `scales.y.grid.color='#EDEDED'` or off, `borderColor` per dataset (grey vs accent), and end labels via the datalabels plugin.
- **D3**: draw only what's needed. Use `.call(axis).call(g => g.select('.domain').remove())`, grey tick text and text labels at the last point of each line.
- Hover tooltips are a bonus, not a substitute: the static view must already make the point.

## Plotly (Python)

```python
fig.update_layout(template="simple_white", showlegend=False,
    title=dict(text="<b><span style='color:#1F6FB2'>Central</span> is now our biggest region</b>", x=0, xanchor="left"),
    font=dict(family="Arial", color="#333333"), margin=dict(l=60, r=120, t=80, b=50))
fig.update_xaxes(showgrid=False, ticks="", linecolor="#C8C8C8", tickfont_color="#7F7F7F")
fig.update_yaxes(showgrid=False, showline=False, ticks="", tickfont_color="#7F7F7F")
# grey every trace, accent the key one, end labels:
for tr in fig.data: tr.line.color = "#BEBEBE"; tr.line.width = 1.7
fig.data[k].line.color = "#1F6FB2"; fig.data[k].line.width = 3
fig.add_annotation(x=last_x, y=last_y, text="Central $3M", showarrow=False, xanchor="left", font_color="#1F6FB2")
```

## matplotlib or seaborn (custom code)

Prefer storyviz itself (`import storyviz as sv; sv.render(spec_dict, base_dir, out)`). When you need a custom plot, borrow its helpers: `sv.Canvas` (title, alignment, footer), `sv.EdgeLabels` (non-overlapping end labels) and `sv.Fmt` (number formats).

## Excel

- Delete the legend, gridlines and chart border. Set axis lines to no line or light grey, and axis text to grey.
- Format all series grey, then format the key series (or a single point: click once for the series, then again for the point) in the accent colour.
- Add data labels to the last point only (or to bars), matching the series colour.
- Replace the chart title with an action title, left-aligned. Insert a text box for annotations.
- Set the bar or column gap width to about 50-80% so bars look solid.
- Save a template (.crtx) once and reuse it.

## PowerPoint

- Use storyviz PNG or SVG (SVG keeps text editable after "Convert to shape"), or `storydeck.py` for a full deck.
- Native charts: apply the Excel rules above. Put the action title in the slide title placeholder, left-aligned, with the key words coloured.
- For build-up, duplicate the slide for each step and change only the highlight, or use the storyviz `steps` images.

## Tableau / Power BI

- Turn off gridlines, zero lines, borders and row or column dividers. Hide the legend and use labels on the marks (last mark for lines).
- Colour: a calculated field `IF [Region] = "Central" THEN "Focus" ELSE "Other" END` mapped to accent or grey.
- Title: a dynamic sentence built from parameters or measures (e.g. `"Central up " + STR(ROUND([growth]*100)) + "%"`).
- Dashboards: one headline number or chart at top-left, supporting views smaller and below. Avoid 12 equal tiles.

## ggplot2 (R)

```r
theme_minimal(base_family = "Arial") +
theme(panel.grid = element_blank(), axis.title = element_text(colour = "#7F7F7F", hjust = 1),
      axis.text = element_text(colour = "#7F7F7F"), legend.position = "none",
      plot.title.position = "plot", plot.title = element_text(face = "bold", colour = "#333333")) +
scale_colour_manual(values = c(Central = "#1F6FB2", .default = "#BEBEBE"))
# end labels: geom_text(data = last_points, aes(label = region), hjust = -0.1)
# coloured title words: ggtext::element_markdown()
```
