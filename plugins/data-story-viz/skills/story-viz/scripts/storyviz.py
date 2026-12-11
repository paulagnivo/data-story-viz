#!/usr/bin/env python3
"""
storyviz: story-first charts from a small JSON spec.

The engine bakes in the habits of explanatory data visualization:
an action title that states the takeaway, grey for context and one
accent colour for the point, direct labels instead of legends, no
chart junk, everything aligned to one left edge, and bars that start
at zero.

Commands
  storyviz.py render SPEC.json [--out PATH] [--formats png,svg]
  storyviz.py SPEC.json                      (same as render)
  storyviz.py check  SPEC.json               lint the spec against the design rules
  storyviz.py inspect DATA.csv|xlsx          profile data and propose a spec
  storyviz.py quick  DATA.csv --title "..."  inspect + render in one go
  storyviz.py types                          list chart types and when to use each

Chart types: line, bar, hbar, stacked_bar, stacked_hbar, stacked100,
slope, dumbbell, waterfall, scatter, big_number, heatmap, table,
small_multiples. See references/spec-reference.md for every option.

Requires: python3, matplotlib, pandas, numpy (openpyxl for .xlsx).
"""
import argparse
import copy
import json
import math
import re
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402

# --------------------------------------------------------------------------
# Theme
# --------------------------------------------------------------------------
THEMES = {
    "light": dict(
        bg="#FFFFFF", text="#333333", muted="#7F7F7F", faint="#C8C8C8",
        grid="#EDEDED", data_grey="#BEBEBE", total="#595959",
        accents=["#1F6FB2", "#E0702A", "#2A9D8F", "#8E5BB5"],
    ),
    "dark": dict(
        bg="#15181C", text="#E8EAED", muted="#9AA0A6", faint="#4A4F55",
        grid="#24282D", data_grey="#5C6168", total="#AEB4BA",
        accents=["#5AAAF2", "#F4A259", "#5FD3C4", "#C39BEA"],
    ),
}

NAMED_SIZES = {
    "default": (10, 5.6), "wide": (12, 5.4), "slide": (12, 6.75),
    "report": (8, 4.6), "square": (7.5, 7), "tall": (7.5, 9), "mobile": (6, 7.5),
}

# Arial first: it ships with a real bold on macOS/Windows; DejaVu is the Linux fallback.
FONT_STACK = ["Arial", "Liberation Sans", "Helvetica Neue", "DejaVu Sans"]

CHART_GUIDE = {
    "big_number": "One or two numbers that matter. Say it big, add one sentence of context.",
    "line": "Change over time (continuous). Highlight the series that matters, grey the rest.",
    "bar": "Compare categories or discrete periods (vertical). Always starts at zero.",
    "hbar": "Compare categories with long names; sorted, labelled at bar ends. The safe default.",
    "stacked_bar": "Totals over a few periods plus their parts (vertical). Keep to 2-4 segments.",
    "stacked_hbar": "Totals and their parts for categories (horizontal).",
    "stacked100": "Share of a whole, e.g. survey scales. The replacement for pie charts.",
    "slope": "Change between exactly two points in time for several categories.",
    "dumbbell": "Before/after or gap between two values per category, many categories.",
    "waterfall": "How a starting total became an ending total (bridge of + and - steps).",
    "scatter": "Relationship between two numeric measures; highlight the outliers that matter.",
    "heatmap": "A table where colour intensity guides the eye to big or small values.",
    "table": "Mixed audiences that look up their own row; precise values matter more than shape.",
    "small_multiples": "Many series over time (spaghetti fix): one small panel per series.",
}

FORBIDDEN = {
    "pie": "Pie charts make people compare angles and areas, which eyes do badly. Use 'hbar' (sorted) or 'stacked100'.",
    "donut": "Donuts are pies with the middle removed, so comparing arcs is even harder. Use 'hbar' or 'stacked100'.",
    "3d": "3-D adds depth that is not data and distorts values. Use the flat version of the chart.",
    "dual_axis": "Two y-axes let readers pair the wrong line with the wrong scale. Use two charts sharing the x-axis (small_multiples) or label values directly.",
    "radar": "Radar/spider charts are hard to read. Use 'dumbbell' or 'hbar'.",
    "area": "Stacked areas hide every layer except the bottom one. Use 'line' or 'stacked_bar'.",
}


def blend(c1, c2, t):
    """Mix colour c1 toward c2 by t (0..1)."""
    a, b = np.array(to_rgb(c1)), np.array(to_rgb(c2))
    r = a * (1 - t) + b * t
    return "#%02x%02x%02x" % tuple(int(round(x * 255)) for x in r)


def luminance(c):
    r, g, b = to_rgb(c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# --------------------------------------------------------------------------
# Number formatting
# --------------------------------------------------------------------------
class Fmt:
    """fmt: auto | number | int | money | pct (0.25 -> 25%) | pct100 (25 -> 25%) | raw"""

    def __init__(self, spec):
        self.kind = spec.get("fmt", "auto")
        self.dec = spec.get("decimals")
        self.prefix = spec.get("prefix", "")
        self.suffix = spec.get("suffix", "")
        self.cur = spec.get("currency", "$")

    def _compact(self, v, money):
        a = abs(v)
        sign = "−" if v < 0 else ""
        sym = self.cur if money else ""
        for div, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
            if a >= div:
                n = a / div
                if self.dec is not None:
                    txt = f"{n:.{self.dec}f}"
                else:
                    txt = f"{n:.0f}" if n >= 100 else f"{n:.1f}".rstrip("0").rstrip(".")
                return f"{sign}{sym}{txt}{suf}"
        if self.dec is not None:
            txt = f"{a:,.{self.dec}f}"
        else:
            txt = f"{a:,.0f}" if (a >= 10 or float(a).is_integer()) else f"{a:,.1f}"
        return f"{sign}{sym}{txt}"

    def __call__(self, v, signed=False):
        if v is None:
            return ""
        try:
            if isinstance(v, str):
                return v
            if math.isnan(float(v)):
                return ""
        except (TypeError, ValueError):
            return str(v)
        k = self.kind
        if k == "pct":
            d = 0 if self.dec is None else self.dec
            s = f"{abs(v) * 100:.{d}f}%"
        elif k == "pct100":
            d = 0 if self.dec is None else self.dec
            s = f"{abs(v):.{d}f}%"
        elif k == "money":
            s = self._compact(abs(v), True)
        elif k == "int":
            s = f"{abs(v):,.0f}"
        elif k == "raw":
            if self.dec is not None:
                s = f"{abs(v):,.{self.dec}f}"
            else:
                s = np.format_float_positional(round(abs(float(v)), 6), trim="-")
        else:  # number / auto
            s = self._compact(abs(v), False)
        sign = "−" if v < 0 else ("+" if signed and v > 0 else "")
        return f"{sign}{self.prefix}{s}{self.suffix}"


# --------------------------------------------------------------------------
# Data helpers
# --------------------------------------------------------------------------
DATE_RE = re.compile(r"^\d{4}[-/]\d{1,2}([-/]\d{1,2})?([ T].*)?$")


def to_number(s):
    if pd.api.types.is_numeric_dtype(s):
        return s.astype(float)
    cleaned = (s.astype(str).str.replace(r"[,$%\s ]", "", regex=True)
               .str.replace("−", "-").replace({"": np.nan, "nan": np.nan, "None": np.nan}))
    return pd.to_numeric(cleaned, errors="coerce")


def looks_like_dates(s):
    if pd.api.types.is_datetime64_any_dtype(s):
        return True
    if s.dtype != object:
        return False
    vals = s.dropna().astype(str).head(20)
    return len(vals) > 0 and all(DATE_RE.match(v.strip()) for v in vals)


def load_data(spec, base_dir):
    d = spec.get("data")
    if d is None:
        return None
    if isinstance(d, str):
        p = Path(d).expanduser()
        if not p.is_absolute():
            cand = [Path(base_dir) / p, Path.cwd() / p]
            p = next((c for c in cand if c.exists()), cand[0])
        if not p.exists():
            sys.exit(f"storyviz: data file not found: {p}")
        suf = p.suffix.lower()
        if suf in (".xlsx", ".xlsm", ".xls"):
            df = pd.read_excel(p, sheet_name=spec.get("sheet", 0))
        elif suf == ".json":
            df = pd.read_json(p)
        elif suf in (".tsv", ".tab"):
            df = pd.read_csv(p, sep="\t")
        else:
            df = pd.read_csv(p)
    elif isinstance(d, dict) and "columns" in d:
        df = pd.DataFrame(d["rows"], columns=d["columns"])
    elif isinstance(d, dict):
        df = pd.DataFrame(d)
    else:
        df = pd.DataFrame(d)
    df.columns = [str(c).strip() for c in df.columns]
    if spec.get("filter"):
        df = df.query(spec["filter"])
    return df


def need(spec, df, *keys):
    for k in keys:
        if k not in spec:
            sys.exit(f"storyviz: chart '{spec.get('chart')}' needs \"{k}\" in the spec")
        cols = spec[k] if isinstance(spec[k], list) else [spec[k]]
        for c in cols:
            if c not in df.columns:
                sys.exit(f"storyviz: column '{c}' not in data. Columns are: {list(df.columns)}")


def numeric_cols(df, exclude=()):
    out = []
    for c in df.columns:
        if c in exclude:
            continue
        if to_number(df[c]).notna().mean() > 0.8:
            out.append(c)
    return out


def series_table(df, spec):
    """Return a wide table: index = x, one column per series."""
    x, y, s = spec["x"], spec.get("y"), spec.get("series")
    df = df.copy()
    if spec.get("x_type") != "category" and looks_like_dates(df[x]):
        df[x] = pd.to_datetime(df[x])
    if s:
        df[y] = to_number(df[y])
        piv = df.pivot_table(index=x, columns=s, values=y, aggfunc="sum", sort=False)
    else:
        ycols = y if isinstance(y, list) else ([y] if y else numeric_cols(df, exclude=[x]))
        for c in ycols:
            df[c] = to_number(df[c])
        piv = df.groupby(x, sort=False)[ycols].sum(min_count=1)
    if pd.api.types.is_datetime64_any_dtype(piv.index) or pd.api.types.is_numeric_dtype(piv.index):
        piv = piv.sort_index()
    piv.columns = [str(c) for c in piv.columns]
    return piv


class XAxis:
    """Maps x values (dates, numbers or categories) to plot positions."""

    def __init__(self, index, spec):
        idx = list(index)
        self.labels = [str(v) for v in idx]
        if spec.get("x_type") == "category":
            self.kind = "cat"
        elif pd.api.types.is_datetime64_any_dtype(pd.Index(idx)):
            self.kind = "date"
        elif all(isinstance(v, (int, float, np.integer, np.floating)) for v in idx):
            self.kind = "num"
        else:
            self.kind = "cat"
        if self.kind == "date":
            self.dates = pd.to_datetime(pd.Index(idx))
            self.pos = mdates.date2num(self.dates.to_pydatetime())
            self.labels = [d.strftime("%Y-%m-%d") for d in self.dates]
        elif self.kind == "num":
            self.pos = np.array(idx, dtype=float)
        else:
            self.pos = np.arange(len(idx), dtype=float)

    def __call__(self, v):
        if v is None:
            return None
        if self.kind == "date":
            return float(mdates.date2num(pd.to_datetime(str(v)).to_pydatetime()))
        if self.kind == "num":
            return float(v)
        sv = str(v)
        if sv in self.labels:
            return float(self.labels.index(sv))
        low = [lab.lower() for lab in self.labels]
        if sv.lower() in low:
            return float(low.index(sv.lower()))
        sys.exit(f"storyviz: x value '{v}' not found. Valid values: {self.labels[:12]}...")

    def style(self, ax, theme, spec, bars=False):
        if self.kind == "date":
            loc = mdates.AutoDateLocator(minticks=3, maxticks=8)
            ax.xaxis.set_major_locator(loc)
            ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc, show_offset=False))
        elif self.kind == "num":
            ax.xaxis.set_major_locator(MaxNLocator(nbins=8, integer=all(float(p).is_integer() for p in self.pos)))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        else:
            n = len(self.pos)
            step = max(1, math.ceil(n / spec.get("max_x_labels", 12)))
            ticks = list(self.pos[::step])
            ax.set_xticks(ticks)
            ax.set_xticklabels(self.labels[::step])
        if bars:
            pad = 0.5
        else:
            pad = (self.pos.max() - self.pos.min()) * 0.01 if len(self.pos) > 1 else 0.5
        ax.set_xlim(self.pos.min() - pad, self.pos.max() + pad)


# --------------------------------------------------------------------------
# Highlight resolution
# --------------------------------------------------------------------------
def resolve_highlight(spec, names, values=None):
    """names: list of series/category names. values: matching numbers for rules.
    Accepts a list of names, or a rule string: max, min, last, first, top:N, bottom:N."""
    h = spec.get("highlight")
    if h in (None, [], ""):
        return []
    rules = h if isinstance(h, list) else [h]
    out = []
    lowered = {str(n).lower(): n for n in names}
    for r in rules:
        rs = str(r)
        m = re.match(r"^(top|bottom):(\d+)$", rs)
        if values is not None and (rs in ("max", "min") or m):
            vals = pd.Series(values, index=names).dropna()
            if rs == "max" or (m and m.group(1) == "top"):
                k = 1 if rs == "max" else int(m.group(2))
                out += list(vals.sort_values(ascending=False).index[:k])
            else:
                k = 1 if rs == "min" else int(m.group(2))
                out += list(vals.sort_values().index[:k])
        elif rs == "last":
            out.append(names[-1])
        elif rs == "first":
            out.append(names[0])
        elif rs.lower() in lowered:
            out.append(lowered[rs.lower()])
        elif rs in ("increase", "decrease", "above_avg_y", "below_avg_y", "above_avg_x", "below_avg_x"):
            pass  # chart-specific rules handled by the chart
        else:
            print(f"storyviz: highlight '{r}' matched nothing. Names: {list(names)[:15]}", file=sys.stderr)
    seen, res = set(), []
    for n in out:
        if n not in seen:
            seen.add(n)
            res.append(n)
    return res


# --------------------------------------------------------------------------
# Canvas: figure, header, footer, side note, alignment
# --------------------------------------------------------------------------
RICH = re.compile(r"\[\[(.+?)\]\]")


class Canvas:
    def __init__(self, spec):
        self.spec = spec
        self.t = dict(THEMES[spec.get("theme", "light")])
        acc = spec.get("accent")
        if acc:
            self.t["accents"] = [acc] + [c for c in self.t["accents"] if c != acc]
        if spec.get("accent_colors"):
            self.t["accents"] = list(spec["accent_colors"]) + self.t["accents"]
        size = spec.get("size", "default")
        self.W, self.H = NAMED_SIZES.get(size, size) if isinstance(size, str) else size
        plt.rcParams["font.family"] = "sans-serif"
        plt.rcParams["font.sans-serif"] = ([spec["font"]] if spec.get("font") else []) + FONT_STACK
        plt.rcParams["svg.fonttype"] = "none"
        plt.rcParams["axes.unicode_minus"] = False
        self.fs = float(spec.get("font_scale", 1.0))
        self.fig = plt.figure(figsize=(self.W, self.H), dpi=100, facecolor=self.t["bg"])
        self.r = self.fig.canvas.get_renderer()
        self.m = dict(l=0.42, r=0.42, t=0.36, b=0.3)
        self.hooks = []
        self.name_colors = {}
        self.primary = None  # colour of the first highlighted thing; default for [[words]]
        self._w_cache = {}

    # ---- colours ----------------------------------------------------------
    def accent(self, i=0):
        return self.t["accents"][i % len(self.t["accents"])]

    def colour_for(self, key, text=None):
        cm = {k.lower(): v for k, v in self.spec.get("colors", {}).items()}
        for cand in (key, text):
            if cand is None:
                continue
            c = str(cand).strip()
            if c.startswith("#"):
                return c
            lc = c.lower()
            if lc in cm:
                return cm[lc]
            if lc in self.name_colors:
                return self.name_colors[lc]
            if lc in ("accent", "accent1", "1"):
                return self.accent(0)
            if lc in ("accent2", "secondary", "2"):
                return self.accent(1)
            if lc in ("accent3", "3"):
                return self.accent(2)
            if lc in ("grey", "gray", "muted"):
                return self.t["muted"]
        return self.primary or self.accent(0)

    def assign(self, names, highlight, emphasise_all=False, distinct=False):
        """Accent colour for highlighted names, grey for the rest.
        distinct=True gives each highlighted name its own accent (for comparing series);
        otherwise highlighted items share one accent (they make one point together)."""
        style = self.spec.get("highlight_style")
        if style:
            distinct = style == "distinct"
        cm = {k.lower(): v for k, v in self.spec.get("colors", {}).items()}
        out = {}
        hi = list(highlight)
        for n in names:
            if str(n).lower() in cm:
                out[n] = cm[str(n).lower()]
            elif n in hi:
                out[n] = self.accent(hi.index(n) if distinct else 0)
            elif emphasise_all:
                out[n] = self.accent(0)
            else:
                out[n] = self.t["data_grey"]
        for n, c in out.items():
            if c != self.t["data_grey"]:
                self.name_colors[str(n).lower()] = c
        firsts = [out[n] for n in hi if n in out] or [c for c in out.values() if c != self.t["data_grey"]]
        if firsts and self.primary is None:
            self.primary = firsts[0]
        return out

    # ---- text -------------------------------------------------------------
    def _width(self, s, size, weight):
        key = (s, size, weight)
        if key not in self._w_cache:
            t = self.fig.text(0, 0, s, fontsize=size, fontweight=weight)
            self._w_cache[key] = t.get_window_extent(self.r).width / self.fig.dpi
            t.remove()
        return self._w_cache[key]

    def rich(self, x, y, s, size, color, weight="normal", max_w=None, line_h=1.28, bold_marked=True):
        """Draw text with [[coloured words]] at (x, y) inches (top-left). Returns height in inches."""
        if not s:
            return 0.0
        size = size * self.fs
        tokens = []  # (text, colour, weight) or ("\n",)
        for para_i, para in enumerate(str(s).split("\n")):
            if para_i:
                tokens.append(("\n", None, None))
            pos = 0
            for m in RICH.finditer(para):
                if m.start() > pos:
                    tokens.append((para[pos:m.start()], color, weight))
                inner = m.group(1)
                txt, key = (inner.rsplit("|", 1) + [None])[:2] if "|" in inner else (inner, None)
                tokens.append((txt, self.colour_for(key, txt), "bold" if bold_marked else weight))
                pos = m.end()
            if pos < len(para):
                tokens.append((para[pos:], color, weight))
        words = []
        for tok in tokens:
            if tok[0] == "\n":
                words.append(tok)
                continue
            for w in re.split(r"(\s+)", tok[0]):
                if w:
                    words.append((" " if w.isspace() else w, tok[1], tok[2]))
        space = self._width("a a", size, "normal") - self._width("aa", size, "normal")
        lines, cur, cur_w = [], [], 0.0
        for w in words:
            if w[0] == "\n":
                lines.append(cur)
                cur, cur_w = [], 0.0
                continue
            ww = space if w[0] == " " else self._width(w[0], size, w[2])
            if max_w and w[0] != " " and cur_w + ww > max_w and cur:
                while cur and cur[-1][0][0] == " ":
                    cur.pop()
                lines.append(cur)
                cur, cur_w = [], 0.0
            if w[0] == " " and not cur:
                continue
            cur.append((w, ww))
            cur_w += ww
        lines.append(cur)
        lh = size * line_h / 72.0
        yy = y
        for line in lines:
            xx = x
            for (txt, col, wt), ww in line:
                if txt != " ":
                    self.fig.text(xx / self.W, yy / self.H, txt, fontsize=size, color=col,
                                  fontweight=wt, va="top", ha="left")
                xx += ww
            yy -= lh
        return y - yy

    # ---- frame ------------------------------------------------------------
    def frame(self, note_width=0.3):
        """Draw title, subtitle, source and side note. Returns plot region in fig fractions."""
        sp, t, m = self.spec, self.t, self.m
        top = self.H - m["t"]
        width = self.W - m["l"] - m["r"]
        if sp.get("title"):
            top -= self.rich(m["l"], top, sp["title"], sp.get("title_size", 16), t["text"],
                             weight="bold", max_w=width, line_h=1.22, bold_marked=True)
            top -= 0.06
        if sp.get("subtitle"):
            top -= self.rich(m["l"], top, sp["subtitle"], 11.5, t["muted"], max_w=width)
        top -= 0.28 if (sp.get("title") or sp.get("subtitle")) else 0.0
        bottom = m["b"]
        foot = sp.get("source") or sp.get("footnote")
        if foot:
            txt = foot if sp.get("footnote") else f"Source: {foot}"
            lines = textwrap.wrap(txt, width=int(width * 15))
            fs = 8.5 * self.fs
            self.fig.text(m["l"] / self.W, m["b"] / self.H, "\n".join(lines), fontsize=fs,
                          color=t["muted"], va="bottom", ha="left", linespacing=1.3)
            bottom += len(lines) * fs * 1.35 / 72 + 0.2
        right = self.W - m["r"]
        note = sp.get("note")
        if note:
            nw = self.W * sp.get("note_width", note_width)
            right -= nw
            x = right + 0.35
            self.rich(x, top, note, sp.get("note_size", 11.5), t["text"], max_w=nw - 0.35, line_h=1.4)
        self.region = (m["l"] / self.W, bottom / self.H, right / self.W, top / self.H)
        return self.region

    def add_axes(self, rect=None):
        l, b, r, tp = rect or self.region
        ax = self.fig.add_axes([l + 0.06, b + 0.06, max(r - l - 0.12, 0.05), max(tp - b - 0.1, 0.05)])
        self.style(ax)
        return ax

    def style(self, ax, y_axis=True, x_axis=True):
        t = self.t
        ax.set_facecolor(t["bg"])
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(t["faint"])
        ax.spines["bottom"].set_linewidth(0.9)
        ax.tick_params(axis="both", colors=t["muted"], labelsize=10 * self.fs, length=0, pad=6)
        ax.tick_params(axis="x", length=3, color=t["faint"])
        ax.grid(False)
        if not y_axis:
            ax.yaxis.set_visible(False)
        if not x_axis:
            ax.xaxis.set_visible(False)
            ax.spines["bottom"].set_visible(False)

    def axis_titles(self, ax):
        sp, t = self.spec, self.t
        if sp.get("y_label"):
            ax.set_ylabel(sp["y_label"], loc="top", color=t["muted"], fontsize=10 * self.fs, labelpad=8)
        if sp.get("x_label"):
            ax.set_xlabel(sp["x_label"], loc="left", color=t["muted"], fontsize=10 * self.fs, labelpad=8)

    def fit(self, axes, iters=6):
        """Move/resize axes so their union (incl. labels) fills the plot region exactly."""
        l, b, r, tp = self.region
        fw, fh = self.fig.bbox.width, self.fig.bbox.height
        for _ in range(iters):
            for h in self.hooks:
                h()
            bbs = [ax.get_tightbbox(self.r) for ax in axes]
            x0 = min(bb.x0 for bb in bbs) / fw
            x1 = max(bb.x1 for bb in bbs) / fw
            y0 = min(bb.y0 for bb in bbs) / fh
            y1 = max(bb.y1 for bb in bbs) / fh
            dl, dr, db, dt = l - x0, r - x1, b - y0, tp - y1
            if max(abs(dl), abs(dr), abs(db), abs(dt)) < 0.0015:
                break
            ps = [ax.get_position() for ax in axes]
            P0 = min(p.x0 for p in ps), min(p.y0 for p in ps)
            P1 = max(p.x1 for p in ps), max(p.y1 for p in ps)
            N0 = P0[0] + dl, P0[1] + db
            N1 = P1[0] + dr, P1[1] + dt
            sx = (N1[0] - N0[0]) / max(P1[0] - P0[0], 1e-6)
            sy = (N1[1] - N0[1]) / max(P1[1] - P0[1], 1e-6)
            if sx <= 0 or sy <= 0:
                break
            for ax, p in zip(axes, ps):
                ax.set_position([N0[0] + (p.x0 - P0[0]) * sx, N0[1] + (p.y0 - P0[1]) * sy,
                                 p.width * sx, p.height * sy])
        for h in self.hooks:
            h()

    def save(self, out, formats, dpi):
        out = Path(out).expanduser()
        if out.suffix.lower() in (".png", ".svg", ".pdf", ".jpg"):
            formats = [out.suffix.lower()[1:]]
            out = out.with_suffix("")
        out.parent.mkdir(parents=True, exist_ok=True)
        paths = []
        for f in formats:
            p = out.with_suffix("." + f)
            self.fig.savefig(p, dpi=dpi, facecolor=self.t["bg"])
            paths.append(str(p))
        plt.close(self.fig)
        return paths


# --------------------------------------------------------------------------
# Shared drawing helpers
# --------------------------------------------------------------------------
def repel(vals, gap, lo=None, hi=None):
    """Push 1-D label positions apart so neighbours are at least `gap` apart."""
    v = np.array(vals, dtype=float)
    if len(v) < 2:
        return v
    order = np.argsort(v)
    y = v[order].copy()
    for _ in range(200):
        moved = False
        for i in range(1, len(y)):
            d = y[i] - y[i - 1]
            if d < gap - 1e-9:
                push = (gap - d) / 2
                y[i] += push
                y[i - 1] -= push
                moved = True
        if lo is not None and y[0] < lo:
            y += lo - y[0]
        if hi is not None and y[-1] > hi:
            y -= y[-1] - hi
        if not moved:
            break
    out = np.empty_like(y)
    out[order] = y
    return out


class EdgeLabels:
    """Labels at line ends that never overlap (re-spaced on every layout pass)."""

    def __init__(self, cv, ax, side="right", pad_pt=7):
        self.cv, self.ax, self.side, self.pad = cv, ax, side, pad_pt
        self.items = []  # (x, y, annotation)
        cv.hooks.append(self.update)

    def add(self, x, y, text, color, weight="normal", size=10.5):
        ha = "left" if self.side == "right" else "right"
        a = self.ax.annotate(text, xy=(x, y), xytext=(self.pad if ha == "left" else -self.pad, 0),
                             textcoords="offset points", ha=ha, va="center", color=color,
                             fontsize=size * self.cv.fs, fontweight=weight, annotation_clip=False)
        self.items.append((x, y, a, size))

    def update(self):
        if not self.items:
            return
        tr = self.ax.transData
        disp = [tr.transform((x, y))[1] for x, y, _, _ in self.items]
        gap = max(s for *_, s in self.items) * self.cv.fs * 1.32 * self.cv.fig.dpi / 72
        new = repel(disp, gap)
        k = 72 / self.cv.fig.dpi
        for (x, y, a, _), d0, d1 in zip(self.items, disp, new):
            a.set_position((a.get_position()[0], (d1 - d0) * k))


def annotate(cv, ax, anns, xmap=lambda v: v, ymap=lambda v: v):
    """Annotations: {x, y, text, color, pos(above|below|left|right), dx, dy, arrow, marker, wrap}."""
    t = cv.t
    for a in anns or []:
        x, y = xmap(a.get("x")), ymap(a.get("y"))
        col = cv.colour_for(a.get("color")) if a.get("color") else t["text"]
        text = a.get("text", "")
        if a.get("wrap", 28):
            text = "\n".join(textwrap.fill(p, a.get("wrap", 28)) for p in text.split("\n"))
        pos = a.get("pos", "above")
        off = {"above": (0, 14), "below": (0, -14), "left": (-12, 0), "right": (12, 0)}[pos]
        dx, dy = a.get("dx", off[0]), a.get("dy", off[1])
        ha = {"above": "center", "below": "center", "left": "right", "right": "left"}[pos]
        va = {"above": "bottom", "below": "top", "left": "center", "right": "center"}[pos]
        ha, va = a.get("ha", ha), a.get("va", va)
        if a.get("marker", True) and x is not None and y is not None:
            ax.scatter([x], [y], s=46, color=cv.colour_for(a.get("color")) if a.get("color") else t["text"],
                       zorder=6, edgecolor=t["bg"], linewidth=1.2)
        arrow = dict(arrowstyle="-", color=t["faint"], lw=0.9, shrinkA=2, shrinkB=5) if a.get("arrow") else None
        ax.annotate(text, xy=(x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                    fontsize=a.get("size", 10.5) * cv.fs, color=col, linespacing=1.3,
                    fontweight=a.get("weight", "normal"), arrowprops=arrow, annotation_clip=False, zorder=7)


def ref_lines(cv, ax, spec, fmt, xmap=lambda v: v, horizontal_values=False):
    t = cv.t
    for rl in spec.get("ref_lines", []) + ([spec["ref_line"]] if spec.get("ref_line") else []):
        lab = rl.get("label", "")
        col = cv.colour_for(rl.get("color")) if rl.get("color") else t["muted"]
        if "y" in rl:
            v = rl["y"]
            if horizontal_values:
                ax.axvline(v, color=col, lw=1, ls=(0, (4, 3)), zorder=1)
                ax.annotate(f"{lab} {fmt(v)}".strip(), xy=(v, 1), xycoords=("data", "axes fraction"),
                            xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
                            fontsize=9.5 * cv.fs, color=col, annotation_clip=False)
            else:
                ax.axhline(v, color=col, lw=1, ls=(0, (4, 3)), zorder=1)
                ax.annotate(f"{lab} {fmt(v)}".strip(), xy=(0, v), xycoords=("axes fraction", "data"),
                            xytext=(2, 4), textcoords="offset points", ha="left", va="bottom",
                            fontsize=9.5 * cv.fs, color=col, annotation_clip=False)
        if "x" in rl:
            v = xmap(rl["x"])
            ax.axvline(v, color=col, lw=1, ls=(0, (4, 3)), zorder=1)
            ax.annotate(lab, xy=(v, 1), xycoords=("data", "axes fraction"), xytext=(4, -2),
                        textcoords="offset points", ha="left", va="top", fontsize=9.5 * cv.fs,
                        color=col, annotation_clip=False)


def bands(cv, ax, spec, xmap):
    for b in spec.get("bands", []) + ([spec["band"]] if spec.get("band") else []):
        x0, x1 = xmap(b["from"]), xmap(b["to"])
        ax.axvspan(x0, x1, color=cv.t["grid"] if cv.spec.get("theme") != "dark" else cv.t["faint"],
                   alpha=1 if cv.spec.get("theme") != "dark" else 0.35, zorder=0, lw=0)
        if b.get("label"):
            ax.annotate(b["label"], xy=((x0 + x1) / 2, 1), xycoords=("data", "axes fraction"),
                        xytext=(0, -4), textcoords="offset points", ha="center", va="top",
                        fontsize=9.5 * cv.fs, color=cv.t["muted"], annotation_clip=False)


def value_axis(ax, fmt, which="y", nbins=5):
    loc = MaxNLocator(nbins=nbins, min_n_ticks=3)
    f = FuncFormatter(lambda v, _: fmt(v))
    if which == "y":
        ax.yaxis.set_major_locator(loc)
        ax.yaxis.set_major_formatter(f)
    else:
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(f)


def maybe_grid(cv, ax, spec, axis="y"):
    if spec.get("grid"):
        ax.grid(True, axis=axis, color=cv.t["grid"], lw=0.8, zorder=0)
        ax.set_axisbelow(True)



# --------------------------------------------------------------------------
# Show, don't tell: draw differences where they happen
# --------------------------------------------------------------------------
def _sgn(v):
    return "+" if v > 0 else ("−" if v < 0 else "")


def delta_text(a, b, fmt, mode="auto", template=None):
    """Describe the move from a to b. mode: auto | abs | pct | pts | both.
    template may use {abs} {abs_plain} {pct} {pts} {from} {to}."""
    d = float(b) - float(a)
    rel = (float(b) / float(a) - 1) if a not in (0, None) and not np.isnan(a) else np.nan
    pct_s = ""
    if not np.isnan(rel):
        r = abs(rel) * 100
        num = f"{r:.1f}".rstrip("0").rstrip(".") if r < 10 else f"{r:.0f}"
        pct_s = f"{_sgn(rel)}{num}%"
    pts = d * 100 if fmt.kind == "pct" else (d if fmt.kind == "pct100" else None)
    pts_s = None
    if pts is not None:
        num = f"{abs(pts):.1f}".rstrip("0").rstrip(".") if abs(pts) < 10 else f"{abs(pts):.0f}"
        pts_s = f"{_sgn(pts)}{num} pts"
    abs_s = fmt(d, signed=True)
    if template:
        return template.format(abs=abs_s, abs_plain=fmt(abs(d)), pct=pct_s, pts=pts_s or abs_s,
                               **{"from": fmt(a), "to": fmt(b)})
    if mode == "auto":
        mode = "pts" if pts_s else "pct"
    return {"abs": abs_s, "pct": pct_s or abs_s, "pts": pts_s or abs_s,
            "both": f"{abs_s} ({pct_s})" if pct_s else abs_s}.get(mode, abs_s)


DOT = (0, (1.6, 2.2))


def line_devices(cv, ax, spec, piv, X, colors, hl, fmt):
    """gaps (dotted bracket between two lines), changes (rise/fall arrow), shade_between."""
    t = cv.t
    names = list(piv.columns)
    lookup = {n.lower(): n for n in names}

    def ser(n):
        if n is None:
            return hl[0] if hl else names[0]
        if str(n).lower() not in lookup:
            sys.exit(f"storyviz: series '{n}' not found. Series: {names}")
        return lookup[str(n).lower()]

    def at(series, x):
        if x in (None, "last"):
            ys = piv[series].values.astype(float)
            k = int(np.where(~np.isnan(ys))[0][-1])
        elif x == "first":
            ys = piv[series].values.astype(float)
            k = int(np.where(~np.isnan(ys))[0][0])
        else:
            k = int(np.argmin(np.abs(X.pos - X(x))))
        return X.pos[k], float(piv[series].values[k])

    def col_of(n, fallback):
        c = colors.get(n)
        return c if c and c != t["data_grey"] else fallback

    mid = (X.pos.min() + X.pos.max()) / 2
    sb = spec.get("shade_between")
    if sb:
        a, b = ser(sb[0]), ser(sb[1])
        c = col_of(a, cv.primary or cv.accent(0))
        ax.fill_between(X.pos, piv[a].values.astype(float), piv[b].values.astype(float),
                        color=c, alpha=0.10, lw=0, zorder=1)
    for g in spec.get("gaps", []):
        a, b = ser(g["between"][0]), ser(g["between"][1])
        xs = g.get("at", ["first", "last"])
        xs = xs if isinstance(xs, list) else [xs]
        c = cv.colour_for(g.get("color")) if g.get("color") else t["text"]
        for x in xs:
            xp, ya = at(a, x)
            _, yb = at(b, x)
            ax.plot([xp, xp], [ya, yb], color=c, lw=1.4, ls=DOT, zorder=5)
            ax.scatter([xp, xp], [ya, yb], marker="_", s=70, color=c, lw=1.4, zorder=5)
            side = g.get("side") or ("right" if xp <= mid else "left")
            txt = delta_text(yb, ya, fmt, g.get("show", "abs"), g.get("label", "{abs_plain}"))
            ax.annotate(txt, xy=(xp, (ya + yb) / 2), xytext=(8 if side == "right" else -8, 0),
                        textcoords="offset points", ha="left" if side == "right" else "right", va="center",
                        fontsize=g.get("size", 11) * cv.fs, color=c, fontweight="bold", annotation_clip=False,
                        zorder=8, bbox=dict(boxstyle="square,pad=0.15", fc=t["bg"], ec="none", alpha=0.85))
    used = {}
    span = (X.pos.max() - X.pos.min()) or 1.0
    for ch in spec.get("changes", []):
        n = ser(ch.get("series"))
        p0, y0 = at(n, ch.get("from", "first"))
        pe, y1 = at(n, ch.get("to", "last"))
        k = used.get(pe, 0)  # several arrows ending at the same x: step them sideways
        used[pe] = k + 1
        p1 = pe - k * span * 0.045
        c = cv.colour_for(ch.get("color")) if ch.get("color") else col_of(n, t["text"])
        if k:
            ax.plot([p1, pe], [y1, y1], color=c, lw=1.1, ls=DOT, zorder=3)
        ax.plot([p0, p1], [y0, y0], color=t["muted"], lw=1.1, ls=DOT, zorder=3)
        ax.scatter([p0], [y0], s=26, color=c, zorder=6, edgecolor=t["bg"], linewidth=1)
        ax.annotate("", xy=(p1, y1), xytext=(p1, y0), zorder=6,
                    arrowprops=dict(arrowstyle="-|>", color=c, lw=1.5, shrinkA=0, shrinkB=5, mutation_scale=11))
        side = ch.get("side", "left")
        txt = delta_text(y0, y1, fmt, ch.get("show", "auto"), ch.get("label"))
        ax.annotate(txt, xy=(p1, (y0 + y1) / 2), xytext=(-9 if side == "left" else 9, 0),
                    textcoords="offset points", ha="right" if side == "left" else "left", va="center",
                    fontsize=ch.get("size", 13) * cv.fs, color=c, fontweight="bold", annotation_clip=False,
                    zorder=8, bbox=dict(boxstyle="square,pad=0.15", fc=t["bg"], ec="none", alpha=0.85))


def bar_deltas(cv, ax, spec, pos, vals, fmt, horizontal):
    """deltas: [{"from": "Nov", "to": "Dec"}] -> dotted bracket over two bars with the change."""
    if not spec.get("deltas"):
        return
    t = cv.t
    lo, hi = (ax.get_xlim() if horizontal else ax.get_ylim())
    rng = hi - lo
    top_needed = hi
    for k, d in enumerate(spec["deltas"]):
        a, b = str(d["from"]), str(d["to"])
        for n in (a, b):
            if n not in pos:
                sys.exit(f"storyviz: delta category '{n}' not found. Categories: {list(pos)}")
        pa, pb, va, vb = pos[a], pos[b], vals[a], vals[b]
        c = cv.colour_for(d.get("color")) if d.get("color") else t["text"]
        start = rng * 0.075
        level = max(va, vb) + rng * (0.16 + 0.1 * k)
        txt = delta_text(va, vb, fmt, d.get("show", "pct"), d.get("label"))
        if horizontal:
            ax.plot([va + start, level], [pa, pa], color=c, lw=1.2, ls=DOT, zorder=4)
            ax.plot([level, level], [pa, pb], color=c, lw=1.2, ls=DOT, zorder=4)
            ax.plot([vb + start, level], [pb, pb], color=c, lw=1.2, ls=DOT, zorder=4)
            ax.annotate(txt, xy=(level, (pa + pb) / 2), xytext=(6, 0), textcoords="offset points",
                        ha="left", va="center", fontsize=12 * cv.fs, color=c, fontweight="bold",
                        annotation_clip=False)
        else:
            ax.plot([pa, pa], [va + start, level], color=c, lw=1.2, ls=DOT, zorder=4)
            ax.plot([pa, pb], [level, level], color=c, lw=1.2, ls=DOT, zorder=4)
            ax.plot([pb, pb], [vb + start, level], color=c, lw=1.2, ls=DOT, zorder=4)
            ax.annotate(txt, xy=((pa + pb) / 2, level), xytext=(0, 5), textcoords="offset points",
                        ha="center", va="bottom", fontsize=12 * cv.fs, color=c, fontweight="bold",
                        annotation_clip=False)
        top_needed = max(top_needed, level + rng * 0.1)
    if horizontal:
        ax.set_xlim(lo, top_needed)
    else:
        ax.set_ylim(lo, top_needed)


# --------------------------------------------------------------------------
# Charts
# --------------------------------------------------------------------------
def chart_line(cv, df, spec):
    need(spec, df, "x")
    piv = series_table(df, spec)
    X = XAxis(piv.index, spec)
    names = list(piv.columns)
    last = [piv[c].dropna().iloc[-1] if piv[c].notna().any() else np.nan for c in names]
    hl = resolve_highlight(spec, names, last)
    few = len(names) <= 2
    colors = cv.assign(names, hl, emphasise_all=(not hl and few), distinct=True)
    if not hl and 3 <= len(names) <= 4 and not spec.get("all_grey"):
        colors = {n: cv.accent(i) for i, n in enumerate(names)}
        cv.name_colors.update({n.lower(): c for n, c in colors.items()})
    fmt = Fmt(spec)
    cv.frame()
    ax = cv.add_axes()
    bands(cv, ax, spec, X)
    ff = X(spec["forecast_from"]) if spec.get("forecast_from") is not None else None
    emph = set(hl) if hl else set(n for n in names if colors[n] != cv.t["data_grey"])
    order = [n for n in names if n not in emph] + [n for n in names if n in emph]
    labels = EdgeLabels(cv, ax, "right")
    show_end = spec.get("labels", "end") != "none"
    for n in order:
        y = piv[n].values.astype(float)
        e = n in emph
        lw = spec.get("line_width", 3.0) if e else 1.7
        z = 4 if e else 2
        if ff is not None:
            solid = X.pos <= ff
            dashed = X.pos >= ff
            ax.plot(X.pos[solid], y[solid], color=colors[n], lw=lw, zorder=z, solid_capstyle="round")
            ax.plot(X.pos[dashed], y[dashed], color=colors[n], lw=lw, zorder=z, ls=(0, (2.5, 2)))
        else:
            ax.plot(X.pos, y, color=colors[n], lw=lw, zorder=z, solid_capstyle="round")
        ok = ~np.isnan(y)
        if not ok.any():
            continue
        xl, yl = X.pos[ok][-1], y[ok][-1]
        if spec.get("markers") == "all" and e:
            ax.scatter(X.pos[ok], y[ok], s=18, color=colors[n], zorder=z + 1)
        if e:
            ax.scatter([xl], [yl], s=36, color=colors[n], zorder=z + 1, edgecolor=cv.t["bg"], linewidth=1)
        if show_end and (e or len(names) <= 10) and not (spec.get("label_points") and len(names) == 1):
            if len(names) == 1 and not spec.get("label_series_name"):
                txt = fmt(yl)
            elif e and spec.get("end_values", True):
                txt = f"{n}  {fmt(yl)}"
            else:
                txt = n
            labels.add(xl, yl, txt, colors[n] if e else cv.t["muted"], "bold" if e else "normal")
    if spec.get("label_points"):
        for n in (hl or names):
            y = piv[n].values.astype(float)
            for xp, yp in zip(X.pos, y):
                if not np.isnan(yp):
                    ax.annotate(fmt(yp), xy=(xp, yp), xytext=(0, 8), textcoords="offset points",
                                ha="center", fontsize=9 * cv.fs, color=colors[n])
    X.style(ax, cv.t, spec)
    value_axis(ax, fmt)
    lo = spec.get("y_min")
    if lo is None and spec.get("zero_baseline", True) and np.nanmin(piv.values) >= 0:
        lo = 0
    ax.set_ylim(bottom=lo, top=spec.get("y_max"))
    maybe_grid(cv, ax, spec)
    ref_lines(cv, ax, spec, fmt, X)
    line_devices(cv, ax, spec, piv, X, colors, hl, fmt)
    anns = copy.deepcopy(spec.get("annotations") or [])
    for a in anns:  # no "y" given: snap the note onto the line
        if a.get("y") is None and a.get("x") is not None:
            ser = a.get("series") or (hl[0] if hl else names[0])
            xp = X(a["x"])
            k = int(np.argmin(np.abs(X.pos - xp)))
            a["y"] = float(piv[str(ser)].values[k])
            a.setdefault("color", colors.get(str(ser)) if colors.get(str(ser)) != cv.t["data_grey"] else None)
    annotate(cv, ax, anns, X)
    cv.axis_titles(ax)
    if spec.get("y_axis") is False:
        ax.yaxis.set_visible(False)
    cv.fit([ax])


def _bar_data(df, spec):
    need(spec, df, "x", "y")
    d = df[[spec["x"], spec["y"]]].copy()
    d[spec["y"]] = to_number(d[spec["y"]])
    d = d.groupby(spec["x"], sort=False)[spec["y"]].sum(min_count=1).reset_index()
    d[spec["x"]] = d[spec["x"]].astype(str)
    return d


def chart_bar(cv, df, spec, horizontal):
    d = _bar_data(df, spec)
    cat, val = spec["x"], spec["y"]
    sort = spec.get("sort", "desc" if horizontal else "none")
    if sort == "desc":
        d = d.sort_values(val, ascending=False)
    elif sort == "asc":
        d = d.sort_values(val, ascending=True)
    names, vals = list(d[cat]), list(d[val])
    hl = resolve_highlight(spec, names, vals)
    colors = cv.assign(names, hl, emphasise_all=not hl)
    fmt = Fmt(spec)
    cv.frame()
    ax = cv.add_axes()
    n = len(names)
    labels_on = spec.get("labels", "all" if n <= 20 else "none") != "none"
    if horizontal:
        pos = np.arange(n)[::-1]
        ax.barh(pos, vals, height=spec.get("bar_width", 0.68), color=[colors[c] for c in names], zorder=2)
        ax.set_yticks(pos)
        ax.set_yticklabels(names)
        for tl, c in zip(ax.get_yticklabels(), names):
            tl.set_color(colors[c] if c in hl else cv.t["text"] if not hl else cv.t["muted"])
            if c in hl:
                tl.set_fontweight("bold")
        ax.tick_params(axis="y", labelsize=10.5 * cv.fs)
        ax.set_ylim(-0.6, n - 0.4)
        if labels_on:
            for p, v, c in zip(pos, vals, names):
                ax.annotate(fmt(v), xy=(v, p), xytext=(5 if v >= 0 else -5, 0), textcoords="offset points",
                            ha="left" if v >= 0 else "right", va="center", fontsize=10 * cv.fs,
                            color=colors[c] if c in hl else cv.t["muted"],
                            fontweight="bold" if c in hl else "normal", annotation_clip=False)
            ax.xaxis.set_visible(False)
            ax.spines["bottom"].set_visible(False)
        else:
            value_axis(ax, fmt, "x")
        ax.axvline(0, color=cv.t["faint"], lw=0.9, zorder=3)
        ax.set_xlim(left=min(0, min(vals) * 1.08), right=max(0, max(vals)) * 1.02 or None)
        ref_lines(cv, ax, spec, fmt, horizontal_values=True)
        bar_deltas(cv, ax, spec, dict(zip(names, pos)), dict(zip(names, vals)), fmt, True)
    else:
        X = XAxis(names, {"x_type": "category"})
        ax.bar(X.pos, vals, width=spec.get("bar_width", 0.68), color=[colors[c] for c in names], zorder=2)
        X.style(ax, cv.t, spec, bars=True)
        for tl, c in zip(ax.get_xticklabels(), names[:: max(1, math.ceil(n / spec.get("max_x_labels", 12)))]):
            if c in hl:
                tl.set_color(colors[c])
                tl.set_fontweight("bold")
        if labels_on:
            for p, v, c in zip(X.pos, vals, names):
                ax.annotate(fmt(v), xy=(p, v), xytext=(0, 4 if v >= 0 else -4), textcoords="offset points",
                            ha="center", va="bottom" if v >= 0 else "top", fontsize=9.5 * cv.fs,
                            color=colors[c] if c in hl else cv.t["muted"],
                            fontweight="bold" if c in hl else "normal", annotation_clip=False)
            ax.yaxis.set_visible(False)
        else:
            value_axis(ax, fmt)
            maybe_grid(cv, ax, spec)
        ax.set_ylim(min(0, min(vals) * 1.1), max(0, max(vals)) * 1.04 or None)
        ref_lines(cv, ax, spec, fmt, X)
        bar_deltas(cv, ax, spec, dict(zip(names, X.pos)), dict(zip(names, vals)), fmt, False)
        annotate(cv, ax, spec.get("annotations"), X)
    cv.axis_titles(ax)
    cv.fit([ax])


def chart_stacked(cv, df, spec, horizontal, percent):
    need(spec, df, "x")
    piv = series_table(df, {**spec, "x_type": "category"})
    piv.index = [str(i) for i in piv.index]
    if percent:
        piv = piv.div(piv.sum(axis=1), axis=0) * 100
        fmt = Fmt({**spec, "fmt": "pct100"})
    else:
        fmt = Fmt(spec)
    if spec.get("segment_order"):
        piv = piv[[str(s) for s in spec["segment_order"]]]
    segs = list(piv.columns)
    cats = list(piv.index)
    hl = resolve_highlight(spec, segs, list(piv.sum()))
    t = cv.t
    if hl:
        greys = [blend(t["data_grey"], t["bg"], k) for k in (0.0, 0.35, 0.6, 0.15, 0.48)]
        colors, gi = {}, 0
        distinct = spec.get("highlight_style") == "distinct"
        for s_ in segs:
            if s_ in hl:
                k_ = hl.index(s_)
                colors[s_] = cv.accent(k_) if distinct else blend(cv.accent(0), t["bg"], [0, 0.38, 0.6, 0.75][min(k_, 3)])
            else:
                colors[s_] = greys[gi % len(greys)]
                gi += 1
        cv.name_colors.update({s_.lower(): colors[s_] for s_ in hl})
        cv.primary = colors[hl[0]]
    else:
        k = len(segs)
        colors = {s_: blend(cv.accent(0), t["bg"], 0.78 * i / max(k - 1, 1)) for i, s_ in enumerate(segs)}
        cv.name_colors.update({s_.lower(): c for s_, c in colors.items()})
    for s_, c in spec.get("colors", {}).items():
        if s_ in colors:
            colors[s_] = c
    cv.frame()
    ax = cv.add_axes()
    n = len(cats)
    w = spec.get("bar_width", 0.68)
    pos = np.arange(n)[::-1] if horizontal else np.arange(n)
    base = np.zeros(n)
    total = piv.sum(axis=1).values
    axis_span = (100 if percent else np.nanmax(total)) or 1
    for s_ in segs:
        v = piv[s_].fillna(0).values
        if horizontal:
            ax.barh(pos, v, left=base, height=w, color=colors[s_], edgecolor=t["bg"], lw=1.2, zorder=2)
        else:
            ax.bar(pos, v, bottom=base, width=w, color=colors[s_], edgecolor=t["bg"], lw=1.2, zorder=2)
        if spec.get("labels", "all") != "none":
            for i in range(n):
                if v[i] / axis_span < (0.055 if horizontal else 0.045):
                    continue
                cx, cy = (base[i] + v[i] / 2, pos[i]) if horizontal else (pos[i], base[i] + v[i] / 2)
                tc = "#FFFFFF" if luminance(colors[s_]) < 0.55 else t["text"]
                if t["bg"] != "#FFFFFF" and luminance(colors[s_]) >= 0.55:
                    tc = "#111111"
                ax.text(cx, cy, fmt(v[i]), ha="center", va="center", fontsize=9.5 * cv.fs, color=tc,
                        fontweight="bold" if s_ in hl else "normal", zorder=3)
        base = base + v
    if horizontal:
        ax.set_yticks(pos)
        ax.set_yticklabels(cats)
        ax.tick_params(axis="y", labelsize=10.5 * cv.fs)
        ax.xaxis.set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.set_ylim(-0.6, n - 0.4 + (0.55 if spec.get("segment_labels", True) else 0))
        ax.set_xlim(0, axis_span * (1.0 if percent else 1.08))
        if not percent:
            for p, tot in zip(pos, total):
                ax.annotate(fmt(tot), xy=(tot, p), xytext=(5, 0), textcoords="offset points", va="center",
                            fontsize=10 * cv.fs, color=t["muted"], annotation_clip=False)
        if spec.get("segment_labels", True):
            top_i = 0
            left = 0
            for s_ in segs:
                v = piv[s_].fillna(0).values[top_i]
                ax.annotate(s_, xy=(left + v / 2 if v > 0 else left, pos[top_i] + w / 2), xytext=(0, 5),
                            textcoords="offset points", ha="center", va="bottom", fontsize=9.5 * cv.fs,
                            color=colors[s_] if (s_ in hl or not hl) and luminance(colors[s_]) < 0.75 else t["muted"],
                            fontweight="bold" if s_ in hl else "normal", annotation_clip=False)
                left += v
            # keep labels from colliding: shrink to the label font if segments are tiny
    else:
        X = XAxis(cats, {"x_type": "category"})
        X.style(ax, t, spec, bars=True)
        ax.yaxis.set_visible(False)
        ax.set_ylim(0, axis_span * 1.06)
        if not percent:
            for p, tot in zip(pos, total):
                ax.annotate(fmt(tot), xy=(p, tot), xytext=(0, 4), textcoords="offset points", ha="center",
                            va="bottom", fontsize=10 * cv.fs, color=t["muted"], fontweight="bold")
        if spec.get("segment_labels", True):
            el = EdgeLabels(cv, ax, "right", pad_pt=10)
            last = piv.iloc[-1].fillna(0).values
            b = 0
            for s_, v in zip(segs, last):
                el.add(pos[-1] + w / 2, b + v / 2, s_,
                       colors[s_] if (s_ in hl or not hl) and luminance(colors[s_]) < 0.75 else t["muted"],
                       "bold" if s_ in hl else "normal", 10)
                b += v
    annotate(cv, ax, spec.get("annotations"))
    cv.axis_titles(ax)
    cv.fit([ax])


def chart_slope(cv, df, spec):
    need(spec, df, "x", "y")
    if not isinstance(spec["y"], list) or len(spec["y"]) != 2:
        sys.exit("storyviz: slope needs \"y\": [start_column, end_column]")
    a, b = spec["y"]
    d = df[[spec["x"], a, b]].copy()
    d[a], d[b] = to_number(d[a]), to_number(d[b])
    names = [str(v) for v in d[spec["x"]]]
    v0, v1 = d[a].values, d[b].values
    h = spec.get("highlight")
    rule = h if isinstance(h, str) else None
    if rule in ("increase", "decrease"):
        hl = [n for n, s, e in zip(names, v0, v1) if (e > s if rule == "increase" else e < s)]
    else:
        hl = resolve_highlight(spec, names, list(v1 - v0))
    colors = cv.assign(names, hl, emphasise_all=not hl)
    if rule in ("increase", "decrease"):
        c = cv.accent(0 if rule == "increase" else 1)
        colors = {n: (c if n in hl else cv.t["data_grey"]) for n in names}
        cv.name_colors.update({n.lower(): c for n in hl})
        cv.name_colors[rule] = c
        cv.primary = c
    fmt = Fmt(spec)
    cv.frame()
    ax = cv.add_axes()
    cv.style(ax, y_axis=False, x_axis=False)
    L = EdgeLabels(cv, ax, "left", pad_pt=9)
    R = EdgeLabels(cv, ax, "right", pad_pt=9)
    order = [i for i, n in enumerate(names) if n not in hl] + [i for i, n in enumerate(names) if n in hl]
    for i in order:
        n = names[i]
        e = n in hl or not hl
        col = colors[n]
        ax.plot([0, 1], [v0[i], v1[i]], color=col, lw=2.6 if e else 1.6, zorder=4 if n in hl else 2)
        ax.scatter([0, 1], [v0[i], v1[i]], s=30, color=col, zorder=5 if n in hl else 3)
        tc = col if n in hl else (cv.t["text"] if not hl else cv.t["muted"])
        wt = "bold" if n in hl else "normal"
        L.add(0, v0[i], f"{n}  {fmt(v0[i])}", tc, wt)
        chg = ""
        if spec.get("show_change", True) and n in hl:
            chg = f"  ({delta_text(v0[i], v1[i], fmt, spec.get('change_mode', 'auto'))})"
        R.add(1, v1[i], f"{fmt(v1[i])}{chg}" + (f"  {n}" if spec.get("right_names", False) else ""), tc, wt)
    p0, p1 = spec.get("period_labels", [a, b])
    lo, hi = np.nanmin([v0.min(), v1.min()]), np.nanmax([v0.max(), v1.max()])
    pad = (hi - lo) * 0.06 or 1
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(0, 1)
    for x, lab in ((0, p0), (1, p1)):
        ax.annotate(str(lab), xy=(x, 1), xycoords=("data", "axes fraction"), xytext=(0, 12),
                    textcoords="offset points", ha="center", va="bottom", fontsize=11 * cv.fs,
                    color=cv.t["muted"], fontweight="bold", annotation_clip=False)
        ax.axvline(x, color=cv.t["faint"], lw=0.9, zorder=1)
    annotate(cv, ax, spec.get("annotations"))
    width = spec.get("slope_width", 0.42)
    l, b_, r, t_ = cv.region
    mid = (l + r) / 2
    cv.region = (max(l, mid - width / 2 - 0.2), b_, min(r, mid + width / 2 + 0.2), t_)
    cv.fit([ax])


def chart_dumbbell(cv, df, spec):
    need(spec, df, "x", "y")
    a, b = spec["y"]
    d = df[[spec["x"], a, b]].copy()
    d[a], d[b] = to_number(d[a]), to_number(d[b])
    sort = spec.get("sort", "desc")
    if sort in ("desc", "asc"):
        d = d.sort_values(b, ascending=(sort == "asc"))
    elif sort == "change":
        d = d.assign(_c=d[b] - d[a]).sort_values("_c", ascending=False)
    names = [str(v) for v in d[spec["x"]]]
    v0, v1 = d[a].values, d[b].values
    hl = resolve_highlight(spec, names, list(v1 - v0))
    end_col = cv.accent(0)
    fmt = Fmt(spec)
    cv.frame()
    ax = cv.add_axes()
    cv.style(ax, x_axis=False)
    n = len(names)
    pos = np.arange(n)[::-1]
    t = cv.t
    for p, n_, s, e in zip(pos, names, v0, v1):
        on = (n_ in hl) or not hl
        ce = end_col if on else t["total"]
        cs = t["data_grey"]
        ax.plot([s, e], [p, p], color=blend(ce, t["bg"], 0.55) if on else t["faint"], lw=3, zorder=1,
                solid_capstyle="round")
        ax.scatter([s], [p], s=70, color=cs, zorder=2, edgecolor=t["bg"], lw=1)
        ax.scatter([e], [p], s=90, color=ce, zorder=3, edgecolor=t["bg"], lw=1)
        left_is_start = s <= e
        ax.annotate(fmt(s), xy=(s, p), xytext=(-9 if left_is_start else 9, 0), textcoords="offset points",
                    ha="right" if left_is_start else "left", va="center", fontsize=9.5 * cv.fs, color=t["muted"])
        show_chg = spec.get("show_change", True) and (n_ in hl or (not hl and len(names) <= 8))
        chg = f"  {delta_text(s, e, fmt, spec.get('change_mode', 'pct'))}" if show_chg else ""
        end_txt = f"{fmt(e)}{chg}" if left_is_start else f"{delta_text(s, e, fmt, spec.get('change_mode', 'pct'))}  {fmt(e)}" if show_chg else fmt(e)
        ax.annotate(end_txt, xy=(e, p), xytext=(9 if left_is_start else -9, 0), textcoords="offset points",
                    ha="left" if left_is_start else "right", va="center", fontsize=10 * cv.fs,
                    color=ce, fontweight="bold" if on else "normal")
    ax.set_yticks(pos)
    ax.set_yticklabels(names)
    for tl, n_ in zip(ax.get_yticklabels(), names):
        if n_ in hl:
            tl.set_color(end_col)
            tl.set_fontweight("bold")
        else:
            tl.set_color(t["text"] if not hl else t["muted"])
    ax.tick_params(axis="y", labelsize=10.5 * cv.fs)
    lo, hi = np.nanmin(np.r_[v0, v1]), np.nanmax(np.r_[v0, v1])
    pad = (hi - lo) * 0.12 or 1
    ax.set_xlim(lo - pad, hi + pad)
    ax.set_ylim(-0.6, n - 0.2)
    p0, p1 = spec.get("period_labels", [a, b])
    ax.annotate(f"● {p0}", xy=(0, 1), xycoords="axes fraction", xytext=(0, 4), textcoords="offset points",
                ha="left", va="bottom", fontsize=10 * cv.fs, color=t["data_grey"], fontweight="bold")
    ax.annotate(f"● {p1}", xy=(0, 1), xycoords="axes fraction", xytext=(len(str(p0)) * 7 + 30, 4),
                textcoords="offset points", ha="left", va="bottom", fontsize=10 * cv.fs, color=end_col,
                fontweight="bold")
    cv.name_colors.update({str(p1).lower(): end_col, str(p0).lower(): t["muted"]})
    cv.fit([ax])


def chart_waterfall(cv, df, spec):
    d = _bar_data(df, spec)
    names, vals = list(d[spec["x"]]), [float(v) for v in d[spec["y"]]]
    first_total = spec.get("first_is_total", True)
    end_label = spec.get("end_label", "End")
    totals = set(spec.get("totals", []))
    if first_total:
        totals.add(names[0])
    t = cv.t
    fmt = Fmt(spec)
    rows, run = [], 0.0
    for n, v in zip(names, vals):
        if n in totals:
            rows.append((n, 0.0, v, "total"))
            run = v
        else:
            rows.append((n, run, v, "up" if v >= 0 else "down"))
            run += v
    if end_label:
        rows.append((end_label, 0.0, run, "total"))
    hl = resolve_highlight(spec, [r[0] for r in rows], [r[2] for r in rows])
    col = {"total": t["total"], "up": cv.accent(0), "down": cv.accent(1)}
    if spec.get("mono"):
        col["up"] = col["down"] = t["data_grey"]
    cv.name_colors.update({"increase": col["up"], "increases": col["up"], "decrease": col["down"],
                           "decreases": col["down"]})
    cv.frame()
    ax = cv.add_axes()
    X = XAxis([r[0] for r in rows], {"x_type": "category"})
    w = 0.62
    prev_top = None
    for i, (n, start, v, kind) in enumerate(rows):
        c = col[kind]
        if hl and n not in hl:
            c = blend(c, t["bg"], 0.6)
        ax.bar(i, v, bottom=start, width=w, color=c, zorder=2)
        top = start + v
        if prev_top is not None and spec.get("connectors", True):
            ax.plot([i - 1 + w / 2, i - w / 2], [prev_top, prev_top], color=t["faint"], lw=0.9, zorder=1)
        prev_top = top
        lab = fmt(v, signed=(kind != "total"))
        y_lab = max(start, top)
        ax.annotate(lab, xy=(i, y_lab), xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
                    fontsize=10 * cv.fs, color=c if kind != "total" else t["text"],
                    fontweight="bold" if (kind == "total" or n in hl) else "normal")
    X.style(ax, t, {**spec, "max_x_labels": 40}, bars=True)
    ax.yaxis.set_visible(False)
    tops = [max(r[1], r[1] + r[2]) for r in rows]
    bots = [min(r[1], r[1] + r[2]) for r in rows]
    lo = spec.get("y_min", min(0, min(bots)))
    ax.set_ylim(lo, max(tops) * 1.08)
    if n_long := max(len(r[0]) for r in rows) > 10:
        del n_long
        ax.set_xticklabels([textwrap.fill(r[0], 12) for r in rows])
    annotate(cv, ax, spec.get("annotations"), X)
    cv.fit([ax])


def chart_scatter(cv, df, spec):
    need(spec, df, "x", "y")
    d = df.copy()
    d[spec["x"]], d[spec["y"]] = to_number(d[spec["x"]]), to_number(d[spec["y"]])
    lab = spec.get("label")
    names = [str(v) for v in d[lab]] if lab else [str(i) for i in range(len(d))]
    xs, ys = d[spec["x"]].values, d[spec["y"]].values
    h = spec.get("highlight")
    mx, my = np.nanmean(xs), np.nanmean(ys)
    if isinstance(h, str) and h.endswith(("_avg_y", "_avg_x")):
        above = h.startswith("above")
        arr, m = (ys, my) if h.endswith("_y") else (xs, mx)
        hl = [n for n, v in zip(names, arr) if (v > m if above else v < m)]
    else:
        hl = resolve_highlight(spec, names, list(ys))
    colors = cv.assign(names, hl, emphasise_all=not hl)
    fx = Fmt({**spec, "fmt": spec.get("x_fmt", spec.get("fmt", "auto"))})
    fy = Fmt(spec)
    cv.frame()
    ax = cv.add_axes()
    ax.spines["left"].set_visible(True)
    ax.spines["left"].set_color(cv.t["faint"])
    gc = [colors[n] for n in names]
    sizes = [70 if n in hl else 46 for n in names]
    ax.scatter(xs, ys, s=sizes, c=gc, zorder=3, edgecolor=cv.t["bg"], lw=0.8, alpha=0.95)
    if spec.get("avg_lines", True):
        ax.axhline(my, color=cv.t["muted"], lw=1, ls=(0, (4, 3)), zorder=1)
        ax.axvline(mx, color=cv.t["muted"], lw=1, ls=(0, (4, 3)), zorder=1)
        ax.annotate(f"avg {fy(my)}", xy=(1, my), xycoords=("axes fraction", "data"), xytext=(0, 4),
                    textcoords="offset points", ha="right", va="bottom", fontsize=9 * cv.fs, color=cv.t["muted"])
        ax.annotate(f"avg {fx(mx)}", xy=(mx, 1), xycoords=("data", "axes fraction"), xytext=(4, -2),
                    textcoords="offset points", ha="left", va="top", fontsize=9 * cv.fs, color=cv.t["muted"])
    if lab:
        show = hl if hl else (names if len(names) <= 15 else [])
        for n, x, y in zip(names, xs, ys):
            if n in show:
                ax.annotate(n, xy=(x, y), xytext=(7, 0), textcoords="offset points", ha="left", va="center",
                            fontsize=9.5 * cv.fs, color=colors[n] if n in hl else cv.t["muted"],
                            fontweight="bold" if n in hl else "normal")
    value_axis(ax, fx, "x")
    value_axis(ax, fy, "y")
    if spec.get("x_label") is None:
        spec["x_label"] = spec["x"]
    if spec.get("y_label") is None:
        spec["y_label"] = spec["y"]
    ax.set_xlim(spec.get("x_min"), spec.get("x_max"))
    ax.set_ylim(spec.get("y_min"), spec.get("y_max"))
    annotate(cv, ax, spec.get("annotations"))
    cv.axis_titles(ax)
    cv.fit([ax])


def chart_big_number(cv, df, spec):
    t = cv.t
    value = spec.get("value")
    if value is None and df is not None:
        col = spec.get("y") or numeric_cols(df)[0]
        value = Fmt(spec)(to_number(df[col]).iloc[spec.get("row", -1)])
    color = cv.colour_for(spec.get("color")) if spec.get("color") else cv.accent(0)
    cv.frame()
    l, b, r, tp = cv.region
    x = l * cv.W
    y = tp * cv.H
    size = spec.get("number_size", 92)
    cv.fig.text(x / cv.W, y / cv.H, str(value), fontsize=size * cv.fs, color=color, fontweight="bold",
                va="top", ha="left")
    y -= size * cv.fs * 1.08 / 72
    if spec.get("text"):
        y -= 0.12
        y -= cv.rich(x, y, spec["text"], spec.get("text_size", 20), t["text"], max_w=(r - l) * cv.W * 0.9,
                     line_h=1.3)
    if spec.get("context"):
        y -= 0.18
        cv.rich(x, y, spec["context"], 12.5, t["muted"], max_w=(r - l) * cv.W * 0.9)


def chart_heatmap(cv, df, spec, heat=True):
    need(spec, df, "x")
    rows = spec["x"]
    cols = spec.get("y") or numeric_cols(df, exclude=[rows])
    cols = cols if isinstance(cols, list) else [cols]
    d = df[[rows] + cols].copy()
    for c in cols:
        d[c] = to_number(d[c])
    names = [str(v) for v in d[rows]]
    M = d[cols].values.astype(float)
    t = cv.t
    fmt = Fmt(spec)
    cv.frame()
    ax = cv.add_axes()
    cv.style(ax, x_axis=False)
    nr, nc = M.shape
    by = spec.get("heat_by", "all")
    lo_c, hi_c = blend(cv.accent(0), t["bg"], 0.92), cv.accent(0)

    def norm(i, j):
        if by == "row":
            seg = M[i, :]
        elif by == "col":
            seg = M[:, j]
        else:
            seg = M
        lo, hi = np.nanmin(seg), np.nanmax(seg)
        return 0.0 if hi == lo else (M[i, j] - lo) / (hi - lo)

    hl = resolve_highlight(spec, names, list(np.nansum(M, axis=1)))
    for i in range(nr):
        for j in range(nc):
            v = M[i, j]
            if heat and not np.isnan(v):
                c = blend(lo_c, hi_c, norm(i, j))
            else:
                c = t["bg"]
            ax.add_patch(plt.Rectangle((j, nr - 1 - i), 1, 1, facecolor=c, edgecolor=t["bg"], lw=2, zorder=1))
            tc = "#FFFFFF" if (heat and luminance(c) < 0.5) else t["text"]
            ax.text(j + 0.5, nr - 1 - i + 0.5, fmt(v), ha="center", va="center", fontsize=10 * cv.fs,
                    color=tc, fontweight="bold" if names[i] in hl else "normal")
        if not heat:
            ax.plot([0, nc], [nr - 1 - i, nr - 1 - i], color=t["grid"], lw=1, zorder=2)
    ax.set_xlim(0, nc)
    ax.set_ylim(0, nr)
    ax.set_yticks(np.arange(nr) + 0.5)
    ax.set_yticklabels(names[::-1])
    for tl in ax.get_yticklabels():
        if tl.get_text() in hl:
            tl.set_color(cv.accent(0))
            tl.set_fontweight("bold")
        else:
            tl.set_color(t["text"])
    for j, c in enumerate(spec.get("col_labels", cols)):
        ax.annotate(str(c), xy=(j + 0.5, nr), xytext=(0, 6), textcoords="offset points", ha="center",
                    va="bottom", fontsize=10 * cv.fs, color=t["muted"], fontweight="bold")
    cv.fit([ax])


def chart_small_multiples(cv, df, spec):
    need(spec, df, "x")
    piv = series_table(df, spec)
    X = XAxis(piv.index, spec)
    names = list(piv.columns)
    last = [piv[c].dropna().iloc[-1] if piv[c].notna().any() else np.nan for c in names]
    hl = resolve_highlight(spec, names, last)
    pcol = cv.assign(names, hl, emphasise_all=not hl, distinct=True)
    fmt = Fmt(spec)
    t = cv.t
    cv.frame()
    n = len(names)
    ncols = spec.get("cols", min(4, n))
    nrows = math.ceil(n / ncols)
    l, b, r, tp = cv.region
    gw, gh = (r - l) / ncols, (tp - b) / nrows
    axes = []
    ymin = 0 if (spec.get("zero_baseline", True) and np.nanmin(piv.values) >= 0) else np.nanmin(piv.values)
    ymax = np.nanmax(piv.values) * 1.05
    for k, name in enumerate(names):
        rr, cc = divmod(k, ncols)
        ax = cv.fig.add_axes([l + cc * gw + gw * 0.14, tp - (rr + 1) * gh + gh * 0.2, gw * 0.74, gh * 0.58])
        cv.style(ax)
        for other in names:
            if other != name:
                ax.plot(X.pos, piv[other].values, color=t["faint"], lw=0.9, zorder=1, alpha=0.7)
        on = (name in hl) or not hl
        col = pcol[name] if on else t["total"]
        y = piv[name].values.astype(float)
        ax.plot(X.pos, y, color=col, lw=2.4, zorder=3)
        ok = ~np.isnan(y)
        if ok.any():
            ax.scatter([X.pos[ok][-1]], [y[ok][-1]], s=22, color=col, zorder=4)
            ax.annotate(fmt(y[ok][-1]), xy=(X.pos[ok][-1], y[ok][-1]), xytext=(5, 0), textcoords="offset points",
                        va="center", fontsize=9 * cv.fs, color=col, fontweight="bold", annotation_clip=False)
        ax.set_title(name, loc="left", fontsize=11 * cv.fs, color=col if on and hl else t["text"],
                     fontweight="bold", pad=6)
        ax.set_ylim(ymin, ymax)
        X.style(ax, t, {**spec, "max_x_labels": 3})
        if X.kind == "cat":
            ax.set_xticks([X.pos[0], X.pos[-1]])
            ax.set_xticklabels([X.labels[0], X.labels[-1]])
        else:
            ax.set_xticks([X.pos[0], X.pos[-1]])
            if X.kind == "date":
                ax.xaxis.set_major_formatter(mdates.DateFormatter(spec.get("date_format", "%b %Y")))
        ax.tick_params(labelsize=8.5 * cv.fs)
        value_axis(ax, fmt, nbins=3)
        if cc != 0:
            ax.set_yticklabels([])
        axes.append(ax)
    cv.fit(axes)


CHARTS = {
    "line": chart_line,
    "bar": lambda cv, df, sp: chart_bar(cv, df, sp, False),
    "column": lambda cv, df, sp: chart_bar(cv, df, sp, False),
    "hbar": lambda cv, df, sp: chart_bar(cv, df, sp, True),
    "stacked_bar": lambda cv, df, sp: chart_stacked(cv, df, sp, False, False),
    "stacked_hbar": lambda cv, df, sp: chart_stacked(cv, df, sp, True, False),
    "stacked100": lambda cv, df, sp: chart_stacked(cv, df, sp, True, True),
    "stacked100_bar": lambda cv, df, sp: chart_stacked(cv, df, sp, False, True),
    "slope": chart_slope,
    "dumbbell": chart_dumbbell,
    "waterfall": chart_waterfall,
    "scatter": chart_scatter,
    "big_number": chart_big_number,
    "heatmap": lambda cv, df, sp: chart_heatmap(cv, df, sp, True),
    "table": lambda cv, df, sp: chart_heatmap(cv, df, sp, False),
    "small_multiples": chart_small_multiples,
}


# --------------------------------------------------------------------------
# Lint: the design rules as checks
# --------------------------------------------------------------------------
TOPIC_TITLE = re.compile(r"\b(by|vs\.?|versus|over time|trend|trends|overview|breakdown|summary|analysis|"
                         r"distribution|performance|report|dashboard|comparison)\b", re.I)


def check(spec):
    """Return list of (level, message). level: ERROR | WARN | TIP."""
    out = []
    ch = str(spec.get("chart", "")).lower()
    if ch in FORBIDDEN or any(k in ch for k in ("pie", "donut", "3d", "dual", "radar")):
        key = next((k for k in FORBIDDEN if k in ch.replace("doughnut", "donut")), "pie")
        out.append(("ERROR", f"'{ch}': {FORBIDDEN[key]}"))
    elif ch not in CHARTS:
        out.append(("ERROR", f"unknown chart '{ch}'. Use one of: {', '.join(sorted(CHARTS))}"))
    title = re.sub(r"\[\[(.+?)(\|.+?)?\]\]", r"\1", spec.get("title", "") or "")
    if not title and spec.get("steps") and all(st.get("title") for st in spec["steps"]):
        pass
    elif not title and ch != "big_number":
        out.append(("WARN", "No title. Write the takeaway as a full sentence, e.g. "
                            "'Sign-ups doubled after the April price cut'."))
    elif title:
        words = len(title.split())
        has_num_or_verb = bool(re.search(r"\d", title)) or words >= 6
        if TOPIC_TITLE.search(title) and not has_num_or_verb:
            out.append(("WARN", f"Title '{title}' names a topic. Say what the reader should learn "
                                "(the 'so what'), not what the chart contains."))
        elif words < 4:
            out.append(("WARN", f"Title '{title}' is very short; an action title is a sentence with the insight."))
        if len(title) > 120:
            out.append(("WARN", "Title is over 120 characters; cut to one line or move detail to the subtitle."))
    hl = spec.get("highlight")
    if isinstance(hl, list) and len(hl) > 2 and ch not in ("scatter", "heatmap", "table"):
        out.append(("WARN", f"{len(hl)} highlighted items. When everything is emphasised, nothing is. Aim for 1-2."))
    if ch in ("line",) and not hl and spec.get("series"):
        out.append(("TIP", "Several series with no highlight: name the one that matters in \"highlight\", "
                           "or use small_multiples if each needs its own look."))
    colors = spec.get("colors", {})
    if len(colors) > 3:
        out.append(("WARN", "More than 3 custom colours. Colour works only when used sparingly; grey the rest."))
    cl = " ".join(str(c).lower() for c in colors.values())
    if any(r in cl for r in ("red", "#ff0000", "#e00", "#d62728")) and any(g in cl for g in ("green", "#00ff00", "#2ca02c")):
        out.append(("WARN", "Red and green together fail for colour-blind readers. Use blue and orange."))
    if ch in ("bar", "column", "hbar", "stacked_bar", "stacked_hbar") and spec.get("y_min") not in (None, 0):
        out.append(("ERROR", "Bar charts must start at zero; bar length is the value. Use a line or dot chart "
                             "if you need a non-zero baseline."))
    if ch == "slope" and isinstance(spec.get("y"), list) and len(spec["y"]) != 2:
        out.append(("ERROR", "Slope charts compare exactly two points in time."))
    shows = ("gaps", "changes", "deltas", "annotations", "label_points", "ref_line", "ref_lines", "note")
    inherent = ("slope", "dumbbell", "waterfall", "big_number", "heatmap", "table")
    claim = re.search(r"\d+(\.\d+)?\s?%|[$\u20ac\u00a3]\s?\d|\b(?!(?:19|20)\d{2}\b)\d+(\.\d+)?x?\b", title or "")
    if claim and ch not in inherent and not any(spec.get(k) for k in shows) \
            and not spec.get("steps"):
        out.append(("TIP", "Show, don't tell: the title states a number. Draw it where it happens: "
                           "\"changes\" (rise/fall arrow), \"gaps\" (dotted bracket between two lines), "
                           "\"deltas\" (bracket over two bars) or an annotation."))
    if not spec.get("source") and not spec.get("footnote"):
        out.append(("TIP", "Add \"source\" so readers know where the numbers come from."))
    if spec.get("legend"):
        out.append(("TIP", "Legends are replaced by direct labels; \"legend\" is ignored."))
    return out


def print_check(spec, stream=sys.stderr):
    issues = check(spec)
    for lvl, msg in issues:
        print(f"  [{lvl}] {msg}", file=stream)
    return issues


# --------------------------------------------------------------------------
# Render
# --------------------------------------------------------------------------
def render(spec, base_dir=".", out=None, formats=None, quiet=False):
    spec = copy.deepcopy(spec)
    issues = check(spec)
    if not quiet:
        for lvl, msg in issues:
            print(f"  [{lvl}] {msg}", file=sys.stderr)
    if any(lvl == "ERROR" for lvl, _ in issues):
        sys.exit("storyviz: fix the ERROR items above, then render again.")
    if not out and spec.get("out"):
        o = Path(spec["out"]).expanduser()
        out = str(o if o.is_absolute() else Path(base_dir) / o)
    out = out or "chart"
    formats = formats or spec.get("formats", ["png"])
    dpi = spec.get("dpi", 200)
    steps = spec.pop("steps", None)
    df = load_data(spec, base_dir)
    paths = []
    if steps:
        o = Path(out)
        stem = o.with_suffix("") if o.suffix else o
        for i, st in enumerate(steps, 1):
            s2 = {**spec, **st}
            cv = Canvas(s2)
            CHARTS[s2["chart"]](cv, df, s2)
            paths += cv.save(f"{stem}_step{i}", formats, dpi)
    else:
        cv = Canvas(spec)
        CHARTS[spec["chart"]](cv, df, spec)
        LAST_COLORS.clear()
        LAST_COLORS.update(cv.name_colors)
        LAST_COLORS["__primary__"] = cv.primary or cv.accent(0)
        paths += cv.save(out, formats, dpi)
    return paths


LAST_COLORS = {}  # colours of the last render, so storydeck can colour [[words]] in slide titles


# --------------------------------------------------------------------------
# Inspect / quick
# --------------------------------------------------------------------------
def suggest(df, title=None):
    cols = list(df.columns)
    nums = numeric_cols(df)
    cats = [c for c in cols if c not in nums]
    name_re = re.compile(r"(^|[_\s])(date|month|year|week|day|quarter|period|time|fy)($|[_\s])", re.I)

    def year_like(c):
        v = to_number(df[c]).dropna()
        return len(v) > 0 and v.between(1900, 2100).all() and (v % 1 == 0).all()

    dates = [c for c in cols if looks_like_dates(df[c])
             or (name_re.search(c) and (c not in nums or year_like(c)))]
    spec = {"title": title or "<Write the takeaway as a sentence, e.g. 'X grew 40% since launch'>",
            "source": "<where the data came from>"}
    if dates and nums:
        x = dates[0]
        ynums = [c for c in nums if c != x]
        other = [c for c in cats if c != x]
        if other and len(ynums) == 1:
            s = other[0]
            spec.update(chart="line", x=x, y=ynums[0], series=s, highlight=["<series to emphasise>"])
            if df[s].nunique() > 6:
                spec["chart_alternative"] = "small_multiples"
        else:
            spec.update(chart="line", x=x, y=ynums if len(ynums) > 1 else ynums[0])
    elif len(nums) >= 2 and cats and df[cats[0]].nunique() == len(df) and len(df) > 12:
        spec.update(chart="scatter", x=nums[0], y=nums[1], label=cats[0], highlight="above_avg_y")
    elif cats and len(nums) == 2 and df[cats[0]].nunique() == len(df):
        spec.update(chart="slope" if len(df) <= 10 else "dumbbell", x=cats[0], y=nums[:2])
    elif cats and nums:
        spec.update(chart="hbar", x=cats[0], y=nums[0], highlight="max")
    elif len(nums) == 1:
        spec.update(chart="big_number", y=nums[0])
    else:
        spec.update(chart="table", x=cols[0])
    return spec


def inspect(df):
    lines = [f"rows: {len(df)}   columns: {len(df.columns)}"]
    nums = numeric_cols(df)
    for c in df.columns:
        kind = "date" if looks_like_dates(df[c]) else ("number" if c in nums else "text")
        sample = ", ".join(str(v) for v in df[c].dropna().unique()[:5])
        extra = ""
        if kind == "number":
            s = to_number(df[c])
            extra = f"  min {s.min():,.4g}  max {s.max():,.4g}"
        lines.append(f"  - {c!r}: {kind}, {df[c].nunique()} unique{extra}  e.g. {sample}")
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0].endswith(".json") and Path(argv[0]).exists():
        argv = ["render"] + argv
    ap = argparse.ArgumentParser(prog="storyviz", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("render", help="render a spec")
    r.add_argument("spec")
    r.add_argument("--out")
    r.add_argument("--formats", help="comma list: png,svg,pdf")
    c = sub.add_parser("check", help="lint a spec")
    c.add_argument("spec")
    i = sub.add_parser("inspect", help="profile a data file and propose a spec")
    i.add_argument("data")
    i.add_argument("--sheet", default=0)
    q = sub.add_parser("quick", help="inspect + render with sensible defaults")
    q.add_argument("data")
    q.add_argument("--title")
    q.add_argument("--highlight")
    q.add_argument("--chart")
    q.add_argument("--out", default="chart")
    sub.add_parser("types", help="list chart types")
    a = ap.parse_args(argv)
    if a.cmd == "render":
        spec = json.loads(Path(a.spec).read_text())
        fm = a.formats.split(",") if a.formats else None
        for p in render(spec, Path(a.spec).parent, a.out, fm):
            print(p)
    elif a.cmd == "check":
        spec = json.loads(Path(a.spec).read_text())
        issues = print_check(spec, sys.stdout)
        print("OK: no issues" if not issues else f"{len(issues)} note(s)")
    elif a.cmd == "inspect":
        df = load_data({"data": a.data, "sheet": a.sheet}, ".")
        print(inspect(df))
        sp = suggest(df)
        sp["data"] = a.data
        print("\nSuggested starting spec:\n" + json.dumps(sp, indent=2))
    elif a.cmd == "quick":
        df = load_data({"data": a.data}, ".")
        sp = suggest(df, a.title)
        sp["data"] = str(Path(a.data).resolve())
        sp.pop("chart_alternative", None)
        if a.chart:
            sp["chart"] = a.chart
        if a.highlight:
            sp["highlight"] = [h.strip() for h in a.highlight.split(",")]
        elif isinstance(sp.get("highlight"), list) and str(sp["highlight"][0]).startswith("<"):
            sp.pop("highlight")
        if str(sp.get("source", "")).startswith("<"):
            sp.pop("source")
        print(json.dumps(sp, indent=2), file=sys.stderr)
        for p in render(sp, ".", a.out):
            print(p)
    elif a.cmd == "types":
        for k, v in CHART_GUIDE.items():
            print(f"{k:16s} {v}")
        print("\nNot supported on purpose:")
        for k, v in FORBIDDEN.items():
            print(f"{k:16s} {v}")
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
