#!/usr/bin/env python3
"""
Rebuild every example: render all specs in examples/specs/, a before/after
demo (default chart vs story chart), the example deck, and gallery.html.

  python3 examples/build_gallery.py
"""
import html
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import storyviz as sv  # noqa: E402


def before_after():
    """A default-settings chart next to the story version of the same data."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    df = pd.read_csv(HERE / "data" / "regional_revenue.csv")
    piv = df.pivot(index="month", columns="region", values="revenue")
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=100)
    piv.plot(ax=ax, marker="o")
    ax.set_title("Revenue by Region")
    ax.grid(True)
    ax.legend(loc="upper left", ncol=2)
    out = HERE / "gallery" / "00_before_default"
    fig.savefig(str(out) + ".png", dpi=120)
    plt.close(fig)
    return [str(out) + ".png"]


def main():
    made = []
    subprocess.run([sys.executable, str(HERE / "make_before_images.py")], check=True)
    for spec_path in sorted((HERE / "specs").glob("*.json")):
        spec = json.loads(spec_path.read_text())
        made += sv.render(spec, spec_path.parent, quiet=True)
        print("rendered", spec_path.name)
    subprocess.run([sys.executable, str(SCRIPTS / "storydeck.py"), str(HERE / "story_regional.json")], check=True)
    cards = []
    for p in sorted((HERE / "gallery").glob("*.png")):
        name = p.stem
        spec = HERE / "specs" / (name.split("_step")[0] + ".json")
        cap = "Default matplotlib output: legend, rainbow, grid, topic title" if name.startswith("00") else name
        link = f'<a href="../specs/{spec.name}">spec</a>' if spec.exists() else ""
        cards.append(f'<figure><img src="{p.name}" loading="lazy"><figcaption>{html.escape(cap)} {link}</figcaption></figure>')
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>story-viz gallery</title>
<style>body{{font-family:Arial,sans-serif;background:#F3F4F6;margin:0;padding:32px;color:#333}}
h1{{margin:0 0 6px}} p{{color:#7F7F7F;margin:0 0 24px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:20px}}
figure{{margin:0;background:#fff;padding:10px;border-radius:6px;box-shadow:0 1px 4px rgba(0,0,0,.08)}}
img{{width:100%;display:block}} figcaption{{font-size:13px;color:#7F7F7F;padding:8px 4px 0}}</style></head>
<body><h1>story-viz gallery</h1><p>Every chart is one small JSON spec in examples/specs. Example deck: story_regional.html / .pptx</p>
<div class="grid">{''.join(cards)}</div></body></html>"""
    (HERE / "gallery" / "gallery.html").write_text(page)
    print("wrote", HERE / "gallery" / "gallery.html")


if __name__ == "__main__":
    main()
