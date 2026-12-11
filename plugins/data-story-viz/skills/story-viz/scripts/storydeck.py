#!/usr/bin/env python3
"""
storydeck: turn a story outline + chart specs into a short deck.

  storydeck.py STORY.json [--out story] [--no-pptx] [--no-html]

Writes story.html (self-contained, print to PDF from the browser) and,
when python-pptx is installed, story.pptx with editable slide titles.

STORY.json
{
  "title": "Pricing review", "subtitle": "Competitive landscape, Q4", "author": "Strategy team",
  "big_idea": "Launch at $199-$229: under the market leaders but above the cheap entrants.",
  "slides": [
    {"spec": "specs/prices.json"},                          # chart; headline = spec title
    {"spec": {...inline spec...}, "bullets": ["..."]},      # chart + 1-3 bullets on the right
    {"headline": "What happens if we do nothing", "bullets": ["...", "..."]}   # text slide
  ],
  "ask": "Approve the $199-$229 range by 15 Jan so launch stays on schedule.",
  "theme": "light"
}

Each chart's title moves into the slide title (editable in PowerPoint), and the
headlines are printed in order so you can check the story reads from titles alone.
"""
import argparse
import base64
import html
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import storyviz as sv  # noqa: E402

RICH = re.compile(r"\[\[(.+?)\]\]")


def runs(text, colors, default):
    """Split '[[word|key]]' markup into (text, colour, bold) runs."""
    out, pos = [], 0
    for m in RICH.finditer(text or ""):
        if m.start() > pos:
            out.append((text[pos:m.start()], default, False))
        inner = m.group(1)
        txt, key = inner.rsplit("|", 1) if "|" in inner else (inner, None)
        c = None
        for k in (key, txt):
            if k and k.startswith("#"):
                c = k
            elif k and k.lower() in colors:
                c = colors[k.lower()]
            if c:
                break
        out.append((txt, c or colors.get("__primary__", "#1F6FB2"), True))
        pos = m.end()
    if pos < len(text or ""):
        out.append((text[pos:], default, False))
    return out


def plain(text):
    return RICH.sub(lambda m: m.group(1).rsplit("|", 1)[0], text or "")


def load_spec(s, base):
    if isinstance(s, str):
        p = (base / s) if not Path(s).is_absolute() else Path(s)
        return json.loads(p.read_text()), p.parent
    return dict(s), base


def build(story, base, out, want_html=True, want_pptx=True):
    theme = sv.THEMES[story.get("theme", "light")]
    tmp = Path(tempfile.mkdtemp(prefix="storydeck_"))
    slides = []
    for i, sl in enumerate(story.get("slides", []), 1):
        if sl.get("spec") is not None:
            spec, sbase = load_spec(sl["spec"], base)
            spec.setdefault("theme", story.get("theme", "light"))
            headline = sl.get("headline") or spec.get("title", "")
            spec["title"] = None  # the slide title carries it
            spec["size"] = sl.get("size", [8.4, 4.9] if sl.get("bullets") else [11.6, 5.2])
            spec.pop("out", None)
            spec.setdefault("font_scale", 1.2)  # charts are viewed smaller on a slide
            png = sv.render(spec, sbase, str(tmp / f"slide{i}"), ["png"], quiet=True)[0]
            colors = dict(sv.LAST_COLORS)
            slides.append(dict(kind="chart", headline=headline, img=png, bullets=sl.get("bullets", []),
                               colors=colors))
        else:
            slides.append(dict(kind="text", headline=sl.get("headline", ""), bullets=sl.get("bullets", []),
                               colors={}))
    print("Storyline (read only the headlines; they should tell the whole story):")
    if story.get("big_idea"):
        print(f"  0. {plain(story['big_idea'])}")
    for i, s in enumerate(slides, 1):
        print(f"  {i}. {plain(s['headline'])}")
        issues = [m for lvl, m in sv.check({"chart": "line", "title": s["headline"], "source": "x"}) if lvl == "WARN"]
        for m in issues:
            print(f"       [WARN] {m}")
    if story.get("ask"):
        print(f"  -> {plain(story['ask'])}")
    written = []
    if want_html:
        written.append(write_html(story, slides, theme, Path(out).with_suffix(".html")))
    if want_pptx:
        try:
            written.append(write_pptx(story, slides, theme, Path(out).with_suffix(".pptx")))
        except ImportError:
            print("python-pptx not installed; skipped .pptx (pip install python-pptx)", file=sys.stderr)
    return written


# ---------------------------------------------------------------- HTML
def write_html(story, slides, t, path):
    def rich_html(text, colors):
        return "".join(
            f'<b style="color:{c}">{html.escape(s)}</b>' if b else html.escape(s)
            for s, c, b in runs(text, colors, t["text"]))

    parts = []
    parts.append(f'''<section class="slide title"><div><h1>{html.escape(story.get("title", ""))}</h1>
<p class="sub">{html.escape(story.get("subtitle", ""))}</p><p class="by">{html.escape(story.get("author", ""))}</p></div></section>''')
    if story.get("big_idea"):
        parts.append(f'''<section class="slide big"><div><p class="kicker">The short version</p>
<p class="bigidea">{rich_html(story["big_idea"], {})}</p></div></section>''')
    for s in slides:
        body = ""
        if s["kind"] == "chart":
            b64 = base64.b64encode(Path(s["img"]).read_bytes()).decode()
            body += f'<img src="data:image/png;base64,{b64}" alt="{html.escape(plain(s["headline"]))}">'
        if s["bullets"]:
            lis = "".join(f"<li>{rich_html(b, s['colors'])}</li>" for b in s["bullets"])
            body += f'<ul>{lis}</ul>'
        cls = "chart" + (" withnotes" if s["bullets"] and s["kind"] == "chart" else "") if s["kind"] == "chart" else "text"
        parts.append(f'<section class="slide {cls}"><h2>{rich_html(s["headline"], s["colors"])}</h2>'
                     f'<div class="body">{body}</div></section>')
    if story.get("ask"):
        parts.append(f'''<section class="slide big"><div><p class="kicker">What we need from you</p>
<p class="bigidea">{rich_html(story["ask"], {})}</p></div></section>''')
    css = f"""
*{{box-sizing:border-box}} body{{margin:0;background:#E9EAEC;font-family:Arial,Helvetica,sans-serif;color:{t['text']}}}
.slide{{width:1280px;height:720px;margin:28px auto;background:{t['bg']};padding:48px 56px;position:relative;
 box-shadow:0 2px 10px rgba(0,0,0,.08);display:flex;flex-direction:column;overflow:hidden}}
h1{{font-size:46px;margin:0 0 12px}} h2{{font-size:28px;line-height:1.25;margin:0 0 22px;font-weight:700}}
.title,.big{{justify-content:center}} .sub{{font-size:22px;color:{t['muted']};margin:0}} .by{{color:{t['muted']};margin-top:40px}}
.kicker{{text-transform:uppercase;letter-spacing:.08em;color:{t['muted']};font-size:15px;margin:0 0 18px}}
.bigidea{{font-size:36px;line-height:1.3;max-width:1050px;margin:0}}
.body{{flex:1;display:flex;gap:28px;align-items:flex-start;min-height:0}} .body img{{max-width:100%;max-height:100%;object-fit:contain}}
.withnotes img{{width:66%}} ul{{font-size:20px;line-height:1.45;padding-left:22px;margin:8px 0 0;flex:1}} li{{margin-bottom:14px}}
.text ul{{font-size:26px;max-width:1000px}}
@media print{{body{{background:none}} .slide{{margin:0;box-shadow:none;page-break-after:always}} @page{{size:1280px 720px;margin:0}}}}
"""
    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(story.get('title', 'Story'))}</title>
<style>{css}</style></head><body>{''.join(parts)}</body></html>"""
    path.write_text(doc)
    return str(path)


# ---------------------------------------------------------------- PPTX
def write_pptx(story, slides, t, path):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt
    from PIL import Image

    def rgb(h):
        h = h.lstrip("#")
        return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def bg(slide):
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = rgb(t["bg"])

    def textbox(slide, x, y, w, h, text, size, color, bold=False, colors=None):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        for s, c, b in runs(text, colors or {}, color):
            r = p.add_run()
            r.text = s
            r.font.size = Pt(size)
            r.font.name = "Arial"
            r.font.bold = bold or b
            r.font.color.rgb = rgb(c)
        return tf

    s = prs.slides.add_slide(blank)
    bg(s)
    textbox(s, 0.8, 2.6, 11.5, 1.2, story.get("title", ""), 40, t["text"], True)
    textbox(s, 0.8, 3.7, 11.5, 0.8, story.get("subtitle", ""), 20, t["muted"])
    textbox(s, 0.8, 5.6, 11.5, 0.5, story.get("author", ""), 14, t["muted"])
    if story.get("big_idea"):
        s = prs.slides.add_slide(blank)
        bg(s)
        textbox(s, 0.8, 2.2, 11.5, 0.5, "THE SHORT VERSION", 13, t["muted"])
        textbox(s, 0.8, 2.8, 11.5, 3, story["big_idea"], 30, t["text"])
    for sl in slides:
        s = prs.slides.add_slide(blank)
        bg(s)
        textbox(s, 0.6, 0.45, 12.1, 1.1, sl["headline"], 24, t["text"], True, sl["colors"])
        if sl["kind"] == "chart":
            w_avail = 8.6 if sl["bullets"] else 12.1
            with Image.open(sl["img"]) as im:
                ar = im.height / im.width
            w = min(w_avail, 5.6 / ar)
            s.shapes.add_picture(sl["img"], Inches(0.6), Inches(1.6), width=Inches(w))
        if sl["bullets"]:
            x = 9.5 if sl["kind"] == "chart" else 0.6
            w = 3.3 if sl["kind"] == "chart" else 11.5
            tf = textbox(s, x, 1.8, w, 5, "", 16, t["text"])
            first = True
            for b in sl["bullets"]:
                p = tf.paragraphs[0] if first else tf.add_paragraph()
                first = False
                p.space_after = Pt(12)
                for txt, c, bold in runs(b, sl["colors"], t["text"]):
                    r = p.add_run()
                    r.text = txt
                    r.font.size = Pt(16 if sl["kind"] == "chart" else 22)
                    r.font.name = "Arial"
                    r.font.bold = bold
                    r.font.color.rgb = rgb(c)
    if story.get("ask"):
        s = prs.slides.add_slide(blank)
        bg(s)
        textbox(s, 0.8, 2.2, 11.5, 0.5, "WHAT WE NEED FROM YOU", 13, t["muted"])
        textbox(s, 0.8, 2.8, 11.5, 3, story["ask"], 30, t["text"])
    prs.save(path)
    return str(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--out")
    ap.add_argument("--no-pptx", action="store_true")
    ap.add_argument("--no-html", action="store_true")
    a = ap.parse_args()
    sp = Path(a.story)
    story = json.loads(sp.read_text())
    out = a.out or story.get("out") or str(sp.with_suffix(""))
    if not Path(out).is_absolute() and not a.out and story.get("out"):
        out = str(sp.parent / story["out"])
    for p in build(story, sp.parent, out, not a.no_html, not a.no_pptx):
        print(p)


if __name__ == "__main__":
    main()
