#!/usr/bin/env python3
"""Render 'before' charts: the same example data drawn with default matplotlib
settings, for before/after comparisons in the README (gallery/before_*.png)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

D = Path(__file__).resolve().parent / "data"
OUT = Path(__file__).resolve().parent / "gallery"


def save(fig, name):
    fig.savefig(OUT / f"before_{name}.png", dpi=110)
    plt.close(fig)


# Spaghetti lines with a legend
df = pd.read_csv(D / "regional_revenue.csv").pivot(index="month", columns="region", values="revenue")
fig, ax = plt.subplots(figsize=(10, 5.6))
df.plot(ax=ax, marker="o")
ax.set_title("Revenue by Region"); ax.grid(True); ax.legend(ncol=2)
save(fig, "regional")

# Pie for cancellation reasons
c = pd.read_csv(D / "cancel_reasons.csv")
fig, ax = plt.subplots(figsize=(10, 5.6))
ax.pie(c["share"], labels=c["reason"], autopct="%1.0f%%", startangle=90)
ax.set_title("Cancellation Reasons")
save(fig, "cancel")

# Default bars, no story
s = pd.read_csv(D / "signups.csv")
fig, ax = plt.subplots(figsize=(10, 5.6))
ax.bar(s["month"], s["signups"], color=plt.cm.tab20.colors[:12])
ax.axhline(1500, color="red"); ax.set_title("Monthly Signups"); ax.grid(True)
save(fig, "signups")

# Two lines and a legend: the gap is left for the reader to work out
m = pd.read_csv(D / "member_spend.csv").set_index("quarter")
fig, ax = plt.subplots(figsize=(10, 5.6))
m.plot(ax=ax, marker="s"); ax.set_title("Average Spend: Members vs Non-members"); ax.grid(True)
save(fig, "member_gap")
print("done")
