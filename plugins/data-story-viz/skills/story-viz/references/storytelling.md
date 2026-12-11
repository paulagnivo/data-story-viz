# Storytelling: titles, Big Idea, decks

## Writing the Big Idea

One sentence that does two things: it states **your point of view** and conveys **what is at stake**.

Template: *"[What the data shows], so [what we should do] [before / to avoid / to gain what]."*

| Weak | Strong |
|---|---|
| "Q3 sales analysis" | "Q3 sales fell 8% because two big accounts paused orders; a renewal call this month would recover most of it." |
| "Survey results" | "Confidence in using data more than doubled after the training, so we should fund the second cohort." |
| "Fraud refunds overview" | "Refund volume doubled while fraud losses stayed flat, so the refund rule is costing us more than it saves." |

## Action titles

The title is the most-read text on the page. Use it to state the conclusion.

- **Formula**: subject + what happened + by how much (+ so what).
  - "Central passed Metro in November and is now our biggest region"
  - "Price and missing features cause 56% of cancellations"
- Include **a number** where you can. Prefer verbs such as *grew, fell, doubled, overtook, lags, stalled, recovered*.
- **Colour the key words** to match the data (`[[Central]]`). The title then doubles as the legend.
- Keep it to one or two lines. Detail goes in the subtitle.
- The subtitle explains how to read the chart: metric, units, scope and time.

Topic titles to avoid: "Revenue by region", "Sales trend", "Survey breakdown", "Performance overview". `storyviz.py check` flags these.

## Story structure

| Part | Contains | In a deck |
|---|---|---|
| Beginning | Setting: what is going on, who is affected, and the tension (a problem or opportunity) | Title slide + Big Idea slide |
| Middle | The evidence: 2-4 findings, each one chart with an action title, building toward the answer; options considered | Chart slides |
| End | The resolution: what you recommend and what you need from them (decision, budget, date) | The "ask" slide |

**Decision decks** (keep, cut, fund, choose) work best with one more slide before the ask: **the options considered**, two or three of them, each with its cost and consequence, and yours marked as recommended. Add one line on what the data can't tell you (for example, correlation rather than cause, or revenue rather than margin). This shows rigour without burying the ask, which stays last.

Lead with the ending (the recommendation first) for busy executives. Use chronological order (what we did, what we found, what we recommend) when the audience needs to trust the process first.

## Horizontal and vertical logic

- **Horizontal**: reading only the slide titles in order tells the full story. `storydeck.py` prints them so you can check.
- **Vertical**: everything on a slide supports its title, and nothing on the slide contradicts it or wanders off.
- **Reverse storyboard**: list the titles of the finished deck. If a title is a topic rather than a point, or the order jumps around, fix it.

## Repetition

Busy audiences remember what they hear more than once: state the Big Idea at the start, show the evidence, then restate it as the ask. That is not redundancy. It is how messages stick.

## Live versus read

- **Live slides**: sparse. One idea per slide, built up in steps (`"steps"`). The presenter supplies the words.
- **Sent documents**: each page must stand alone. Use `note` panels, annotations and fuller subtitles. Readers can't ask you what you meant.
- If one deck must do both, make the presenting version sparse and put the detail in the slide notes or an appendix.

## Deck recipe (storydeck.py)

```json
{
  "title": "...", "subtitle": "...", "author": "...",
  "big_idea": "One sentence: point of view + stakes.",
  "slides": [
    {"spec": "specs/context.json"},
    {"spec": "specs/finding1.json", "bullets": ["[[Central]] grew 172%", "Others grew ≤24%"]},
    {"spec": {"chart": "hbar", "...": "inline spec"}},
    {"headline": "If we do nothing, ...", "bullets": ["consequence 1", "consequence 2"]}
  ],
  "ask": "Approve X by <date>.",
  "theme": "light",
  "out": "my_story"
}
```

Each chart's title becomes the slide title (editable in PowerPoint, with coloured words kept). Bullets sit to the right of the chart. Keep them to three or fewer, as short sentences.

## Using the gallery for live build-up

For a chart that tells several points, render it as `steps`: context in grey, then each point highlighted in turn, and the final step with everything relevant. Place the step images on consecutive slides with the same position so the transition looks like animation.
