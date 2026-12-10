"""Generate every figure in the paper as a standalone SVG.

Standard library only, deterministic: two runs produce byte-identical files.
Run from the repository root:

    python figures/make_figures.py
"""

from __future__ import annotations

import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fpci import constants as C
from fpci.data import log_growth, read_history
from fpci.model import curve, fit
from fpci import backtest, sensitivity

OUT = os.path.join(ROOT, "figures")

INK = "#1a1a2e"
MUTED = "#6b7280"
GRID = "#e5e7eb"
FAINT = "#f4f5f7"
HISTORY = "#0f766e"
FORWARD = "#b45309"
BAND = "#f59e0b"
MODEL = "#1d4ed8"
BENCH = "#9ca3af"
WARN = "#b91c1c"
GOOD = "#15803d"
FONT = "Segoe UI,Arial,sans-serif"

WIDTH, HEIGHT = 960, 540
MARGIN = {"l": 94, "r": 36, "t": 68, "b": 90}

X_YEAR = "Calendar year"
Y_INDEX = "Cost index (-), base 1957-59 = 100"
Y_GROWTH = "Annual log growth (% per year)"
Y_MAPE = "Mean absolute percentage error (%)"
Y_COVERAGE = "Share inside the band (%)"
X_HORIZON = "Horizon (years ahead)"

SOURCE_HISTORY = ("Source: CEPCI levels 1963-2000 from Vatavuk (2002), Table 2; 2001-2024 "
                  "from the University of Manchester GCED page. The last value is estimated.")
SOURCE_FORWARD = ("Source: CEPCI levels to 2024, cited in sources/sources.md; FPCI forward "
                  "values produced by the code in this repository.")


# --------------------------------------------------------------------------
# Ticks


def nice_step(span, count):
    """A 1, 2, 5, 10 step that yields at most ``count`` intervals over ``span``."""
    if span <= 0:
        return 1.0
    raw = span / max(count, 1)
    exponent = math.floor(math.log10(raw))
    for multiple in (1, 2, 5, 10):
        step = multiple * 10.0 ** exponent
        if span / step <= count + 1.5:
            return step
    return 10.0 ** (exponent + 1)


def value_ticks(lo, hi, count):
    """Tick values on a 1, 2, 5 ladder inside the closed interval."""
    step = nice_step(hi - lo, count)
    value = math.ceil(lo / step - 1e-9) * step
    ticks = []
    while value <= hi + 1e-9:
        ticks.append(round(value, 10))
        value += step
    return ticks


def year_ticks(lo, hi, step=10):
    """Decade-aligned integer years, with both domain endpoints and no crowding."""
    first, last = int(math.ceil(lo - 1e-9)), int(math.floor(hi + 1e-9))
    inside = [year for year in range(first, last + 1) if year % step == 0]
    ticks = sorted({first, last, *inside})
    kept = []
    for year in ticks:
        if kept and year - kept[-1] < step // 2 and year not in (first, last):
            continue
        kept.append(year)
    return kept


# --------------------------------------------------------------------------


class Panel:
    """A plotting area with an explicit domain, mapped to SVG pixels."""

    def __init__(self, xlo, xhi, ylo, yhi, margin=MARGIN, width=WIDTH, height=HEIGHT):
        self.margin = margin
        self.width, self.height = width, height
        self.xlo, self.xhi = float(xlo), float(xhi)
        self.ylo, self.yhi = float(ylo), float(yhi)
        self.inner_x = width - margin["l"] - margin["r"]
        self.inner_y = height - margin["t"] - margin["b"]

    def px(self, x):
        return self.margin["l"] + (x - self.xlo) / (self.xhi - self.xlo) * self.inner_x

    def py(self, y):
        return self.height - self.margin["b"] - (y - self.ylo) / (self.yhi - self.ylo) * self.inner_y

    def dot(self, x, y, color, r=3.4, filled=True):
        fill, stroke = (color, "none") if filled else ("#ffffff", color)
        return (f'<circle cx="{self.px(x):.2f}" cy="{self.py(y):.2f}" r="{r}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')

    def poly(self, points, color, width=2.4, dash=None, marker=None, markevery=1,
             filled=True, opacity=1.0):
        """A polyline, optionally with a marker at every ``markevery`` points."""
        path = " ".join(f"{self.px(x):.2f},{self.py(y):.2f}" for x, y in points)
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        parts = [f'<polyline points="{path}" fill="none" stroke="{color}" '
                 f'stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round" '
                 f'opacity="{opacity}"{extra}/>']
        if marker:
            for i, (x, y) in enumerate(points):
                if i % markevery == 0 or i == len(points) - 1:
                    parts.append(self.dot(x, y, color, marker, filled))
        return "".join(parts)

    def band(self, low, high, color, opacity=0.18):
        top = [(x, y) for x, y in high]
        bottom = [(x, y) for x, y in reversed(low)]
        path = " ".join(f"{self.px(x):.2f},{self.py(y):.2f}" for x, y in top + bottom)
        return f'<polygon points="{path}" fill="{color}" opacity="{opacity}"/>'

    def callout(self, x, y, text, dx=8, dy=-10, anchor="start", color=INK, size=11.5):
        """A coordinate label anchored to a data point."""
        return (f'<text x="{self.px(x) + dx:.2f}" y="{self.py(y) + dy:.2f}" '
                f'text-anchor="{anchor}" font-size="{size}" fill="{color}" '
                f'font-family="{FONT}">{text}</text>')


def axes(panel, xlabel, ylabel, xticks, yticks, xfmt="{:.0f}", yfmt="{:,.0f}",
         source="", vertical_grid=True):
    """Frame, grids, tick labels and axis titles with their units."""
    m = panel.margin
    parts = [f'<rect x="0" y="0" width="{panel.width}" height="{panel.height}" fill="#ffffff"/>']

    for value in yticks:
        py = panel.py(value)
        if m["t"] - 2 <= py <= panel.height - m["b"] + 2:
            parts.append(f'<line x1="{m["l"]}" y1="{py:.2f}" x2="{panel.width - m["r"]}" '
                         f'y2="{py:.2f}" stroke="{GRID}" stroke-width="1"/>')
            parts.append(f'<text x="{m["l"] - 12}" y="{py + 4:.2f}" text-anchor="end" '
                         f'font-size="12" fill="{MUTED}" font-family="{FONT}">'
                         f'{yfmt.format(value)}</text>')

    for value in xticks:
        px = panel.px(value)
        if m["l"] - 2 <= px <= panel.width - m["r"] + 2:
            if vertical_grid:
                parts.append(f'<line x1="{px:.2f}" y1="{m["t"]}" x2="{px:.2f}" '
                             f'y2="{panel.height - m["b"]}" stroke="{FAINT}" stroke-width="1"/>')
            parts.append(f'<text x="{px:.2f}" y="{panel.height - m["b"] + 20}" text-anchor="middle" '
                         f'font-size="12" fill="{MUTED}" font-family="{FONT}">'
                         f'{xfmt.format(value)}</text>')

    parts.append(f'<line x1="{m["l"]}" y1="{panel.height - m["b"]}" '
                 f'x2="{panel.width - m["r"]}" y2="{panel.height - m["b"]}" '
                 f'stroke="{INK}" stroke-width="1.3"/>')
    parts.append(f'<line x1="{m["l"]}" y1="{m["t"]}" x2="{m["l"]}" '
                 f'y2="{panel.height - m["b"]}" stroke="{INK}" stroke-width="1.3"/>')
    parts.append(f'<text x="{(m["l"] + panel.width - m["r"]) / 2:.2f}" '
                 f'y="{panel.height - m["b"] + 44:.2f}" text-anchor="middle" font-size="13" '
                 f'fill="{INK}" font-family="{FONT}">{xlabel}</text>')
    if ylabel:
        cy = (m["t"] + panel.height - m["b"]) / 2
        parts.append(f'<text x="22" y="{cy:.2f}" text-anchor="middle" font-size="13" fill="{INK}" '
                     f'font-family="{FONT}" transform="rotate(-90 22 {cy:.2f})">{ylabel}</text>')
    if source:
        parts.append(f'<text x="{m["l"]}" y="{panel.height - 8}" font-size="10.5" fill="{MUTED}" '
                     f'font-family="{FONT}">{source}</text>')
    return parts


def title(text, subtitle=""):
    parts = [f'<text x="{MARGIN["l"]}" y="32" font-size="19" font-weight="600" fill="{INK}" '
             f'font-family="{FONT}">{text}</text>']
    if subtitle:
        parts.append(f'<text x="{MARGIN["l"]}" y="52" font-size="12.5" fill="{MUTED}" '
                     f'font-family="{FONT}">{subtitle}</text>')
    return parts


def legend(items, y=None):
    """items: (label, colour, dash, filled). Drawn in the bottom band, right of the source."""
    y = y or HEIGHT - 26
    parts = []
    x = MARGIN["l"]
    for label, color, dash, filled in items:
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<line x1="{x}" y1="{y - 4}" x2="{x + 24}" y2="{y - 4}" stroke="{color}" '
                     f'stroke-width="2.6"{dash_attr}/>')
        parts.append(f'<circle cx="{x + 12}" cy="{y - 4}" r="2.8" '
                     f'fill="{color if filled else "#ffffff"}" '
                     f'stroke="{color}" stroke-width="1.4"/>')
        parts.append(f'<text x="{x + 31}" y="{y}" font-size="11.5" fill="{INK}" '
                     f'font-family="{FONT}">{label}</text>')
        x += 31 + len(label) * 6.4 + 18
    return parts


def svg(name, heading, parts):
    body = "\n".join(parts)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="{heading}">\n'
        f'<title>{heading}</title>\n'
        f'<g font-family="{FONT}">\n'
        + body
        + "\n</g>\n</svg>\n"
    )


def write(name, heading, parts):
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(svg(name, heading, parts))
    return path


# --------------------------------------------------------------------------


def figure_history(observations):
    years = [o.year for o in observations]
    levels = [o.level for o in observations]
    estimated = [o.year for o in observations if o.estimated]
    panel = Panel(min(years), max(years), min(levels) * 0.94, max(levels) * 1.04)
    plural = "values are" if len(estimated) > 1 else "value is"
    parts = title(f"The published index, {years[0]} to {years[-1]}",
                  f"CEPCI annual levels, {len(observations)} observations. "
                  f"The last {plural} estimated.")
    parts += axes(panel, X_YEAR, Y_INDEX, year_ticks(min(years), max(years), 10),
                  value_ticks(panel.ylo, panel.yhi, 8), source=SOURCE_HISTORY)

    if estimated:
        x1, x2 = panel.px(min(estimated) - 0.5), panel.px(max(estimated) + 0.5)
        parts.append(f'<rect x="{x1:.2f}" y="{panel.margin["t"]}" width="{x2 - x1:.2f}" '
                     f'height="{panel.height - panel.margin["t"] - panel.margin["b"]}" '
                     f'fill="{WARN}" opacity="0.07"/>')
    parts.append(panel.poly(list(zip(years, levels)), HISTORY, 2.6))
    for year in estimated:
        parts.append(panel.dot(year, levels[years.index(year)], WARN, 4.6))
    shock = years.index(2021)
    parts.append(panel.dot(2021, levels[shock], WARN, 3.6, filled=False))
    parts.append(panel.callout(2021, levels[shock], f"(2021, {levels[shock]:,.1f})", dx=-10, dy=-12,
                               anchor="end", color=WARN))
    last_label = f"({years[-1]}, {levels[-1]:,.1f}"
    last_label += ", estimated)" if years[-1] in estimated else ")"
    parts.append(panel.callout(years[-1], levels[-1], last_label, dx=-10, dy=24, anchor="end",
                               color=WARN))
    parts += legend([("published level", HISTORY, None, True)])
    write("history.svg", f"The published CEPCI index, {years[0]} to {years[-1]}", parts)


def figure_growth(observations):
    years = [o.year for o in observations]
    growth = log_growth([o.level for o in observations])
    gyears = years[1:]
    mean = sum(growth) / len(growth)
    panel = Panel(min(gyears), max(gyears), min(growth) * 1.12, max(growth) * 1.15)
    parts = title(f"Annual log growth of the index, {gyears[0]} to {gyears[-1]}",
                  f"Sample mean {mean * 100:.2f}% per year. The 2021 movement is the "
                  "largest single year in the record.")
    parts += axes(panel, X_YEAR, Y_GROWTH, year_ticks(min(gyears), max(gyears), 10),
                  value_ticks(panel.ylo, panel.yhi, 7), yfmt="{:,.0%}",
                  source="Source: computed from the CEPCI levels in data/cepci_history.csv.")
    parts.append(f'<line x1="{panel.px(min(gyears)):.2f}" y1="{panel.py(mean):.2f}" '
                 f'x2="{panel.px(max(gyears)):.2f}" y2="{panel.py(mean):.2f}" '
                 f'stroke="{INK}" stroke-width="1.3" stroke-dasharray="6 4"/>')
    parts.append(panel.poly(list(zip(gyears, growth)), MODEL, 1.8, marker=2.2))
    peak = max(range(len(growth)), key=growth.__getitem__)
    parts.append(panel.callout(gyears[peak], growth[peak],
                               f"({gyears[peak]}, {growth[peak] * 100:.1f}%)", dx=-10, dy=-12,
                               anchor="end", color=WARN))
    parts += legend([("annual log growth", MODEL, None, True), ("sample mean", INK, "6 4", False)])
    write("growth.svg", f"Annual log growth of the index, {gyears[0]} to {gyears[-1]}", parts)


def figure_fit(observations):
    years = [o.year for o in observations]
    levels = [o.level for o in observations]
    model = fit(years, levels)
    panel = Panel(min(years), max(years), min(levels) * 0.94, max(levels) * 1.04)
    parts = title("The fitted process against the published level",
                  "The level implied by the fitted growth process, accumulated in sample.")
    parts += axes(panel, X_YEAR, Y_INDEX, year_ticks(min(years), max(years), 10),
                  value_ticks(panel.ylo, panel.yhi, 8), source=SOURCE_HISTORY)
    parts.append(panel.poly(list(zip(years, levels)), HISTORY, 2.6))
    cumulative, level = 0.0, levels[0]
    path = [(years[0], level)]
    for i in range(2, len(levels)):
        growth = math.log(levels[i] / levels[i - 1])
        model_growth = model.theta + model.phi * (math.log(levels[i - 1] / levels[i - 2]) - model.theta)
        cumulative += model_growth
        path.append((years[i], levels[0] * math.exp(cumulative)))
    parts.append(panel.poly(path, MODEL, 2.0, dash="6 4", marker=2.2, markevery=5))
    parts += legend([("published level", HISTORY, None, True),
                     ("fitted process, cumulative", MODEL, "6 4", False)])
    write("fit.svg", "The fitted process against the published level", parts)


def figure_fan(observations):
    years = [o.year for o in observations]
    levels = [o.level for o in observations]
    model = fit(years, levels)
    forward = curve(model, C.DEFAULT_HORIZON)
    fy = [r.year for r in forward]
    yall = levels + [r.p90 for r in forward]
    panel = Panel(min(years), max(fy), min(levels) * 0.92, max(yall) * 1.06)
    parts = title(f"The forward curve, {C.FORECAST_START_YEAR} to {max(fy)}",
                  f"Anchor ({C.LAST_YEAR}, {C.ANCHOR_LEVEL:,.1f}, estimated). The band is "
                  "the 80 per cent conditional percentile of the fitted process.")
    parts += axes(panel, X_YEAR, Y_INDEX, year_ticks(min(years), max(fy), 10),
                  value_ticks(panel.ylo, panel.yhi, 8), source=SOURCE_FORWARD)
    low = [(C.LAST_YEAR, levels[-1])] + [(r.year, r.p10) for r in forward]
    high = [(C.LAST_YEAR, levels[-1])] + [(r.year, r.p90) for r in forward]
    parts.append(panel.band(low, high, BAND, 0.20))
    parts.append(f'<line x1="{panel.px(C.LAST_YEAR):.2f}" y1="{panel.margin["t"]}" '
                 f'x2="{panel.px(C.LAST_YEAR):.2f}" y2="{panel.height - panel.margin["b"]}" '
                 f'stroke="{MUTED}" stroke-width="1" stroke-dasharray="4 4"/>')
    parts.append(panel.poly(list(zip(years, levels)), HISTORY, 2.6))
    parts.append(panel.poly([(r.year, r.expected) for r in forward], FORWARD, 2.6, marker=2.4,
                            markevery=5))
    last = forward[-1]
    parts.append(panel.callout(last.year, last.expected, f"({last.year}, {last.expected:,.0f})",
                               dx=-10, dy=-12, anchor="end", color=FORWARD))
    parts.append(panel.callout(last.year, last.p90, f"({last.year}, {last.p90:,.0f})",
                               dx=-10, dy=-8, anchor="end", color=MUTED, size=10.5))
    parts.append(panel.callout(last.year, last.p10, f"({last.year}, {last.p10:,.0f})",
                               dx=-10, dy=16, anchor="end", color=MUTED, size=10.5))
    parts += legend([("published CEPCI", HISTORY, None, True),
                     ("FPCI central", FORWARD, None, True),
                     ("P10-P90 band", BAND, None, True)])
    write("fan.svg", f"The forward curve, {C.FORECAST_START_YEAR} to {max(fy)}", parts)


def figure_skill(summary):
    horizons = [r["horizon"] for r in summary]
    top = max(max(r["mape_model"] for r in summary), max(r["mape_random_walk"] for r in summary))
    panel = Panel(min(horizons), max(horizons), 0, top * 1.10)
    parts = title("Accuracy against three benchmarks",
                  "Mean absolute percentage error by horizon. Lower is better.")
    parts += axes(panel, X_HORIZON, Y_MAPE, horizons, value_ticks(0, panel.yhi, 6),
                  yfmt="{:,.0%}",
                  source="Source: rolling-origin backtest on the CEPCI history, "
                         "reported in paper/metrics.json.")
    parts.append(panel.poly([(r["horizon"], r["mape_random_walk"]) for r in summary], BENCH,
                            2.0, dash="8 4", marker=2.2, filled=False))
    parts.append(panel.poly([(r["horizon"], r["mape_trailing_growth"]) for r in summary], MUTED,
                            1.8, dash="2 4", marker=2.2, filled=False))
    parts.append(panel.poly([(r["horizon"], r["mape_iid_growth"]) for r in summary], GOOD,
                            1.8, dash="5 3", marker=2.2, filled=False))
    parts.append(panel.poly([(r["horizon"], r["mape_model"]) for r in summary], MODEL, 2.6,
                            marker=2.6))
    parts += legend([("FPCI", MODEL, None, True), ("random walk", BENCH, "8 4", False),
                     ("iid growth", GOOD, "5 3", False),
                     ("trailing 10 years", MUTED, "2 4", False)])
    write("skill.svg", "Accuracy against three benchmarks", parts)


def figure_coverage(coverage):
    horizons = [r["horizon"] for r in coverage]
    panel = Panel(min(horizons), max(horizons), 0.35, 1.0)
    parts = title("Band coverage by horizon",
                  "Share of realised values inside the 80 per cent conditional band. "
                  "A calibrated band lies on the dashed line.")
    parts += axes(panel, X_HORIZON, Y_COVERAGE, horizons,
                  [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0], yfmt="{:,.0%}",
                  source="Source: rolling-origin backtest on the CEPCI history, "
                         "reported in paper/metrics.json.")
    parts.append(f'<line x1="{panel.px(min(horizons)):.2f}" y1="{panel.py(0.8):.2f}" '
                 f'x2="{panel.px(max(horizons)):.2f}" y2="{panel.py(0.8):.2f}" '
                 f'stroke="{INK}" stroke-width="1.3" stroke-dasharray="6 4"/>')
    parts.append(panel.poly([(r["horizon"], r["inside"]) for r in coverage], MODEL, 2.6,
                            marker=3.4))
    parts += legend([("observed coverage", MODEL, None, True), ("target 80 per cent", INK, "6 4", False)])
    write("coverage.svg", "Band coverage by horizon", parts)


def figure_sensitivity(schemes):
    labels = [r.scheme for r in schemes]
    values = [r.y2040 for r in schemes]
    panel = Panel(0, max(values) * 1.10, -0.5, len(labels) - 0.5,
                  margin={"l": 232, "r": 104, "t": 68, "b": 90})
    parts = title("The 2040 value under each weighting scheme",
                  "Uniform is the default. The training window carries the spread.")
    parts += axes(panel, Y_INDEX, "", value_ticks(0, panel.xhi, 6), [],
                  xfmt="{:,.0f}",
                  source="Source: FPCI fit under each weighting scheme, "
                         "reported in paper/metrics.json.")
    bar_h = panel.inner_y / len(labels) * 0.62
    for i, (label, value) in enumerate(zip(labels, values)):
        py = panel.py(i)
        color = FORWARD if label == "uniform" else MODEL
        parts.append(f'<rect x="{panel.px(0):.2f}" y="{py - bar_h / 2:.2f}" '
                     f'width="{panel.px(value) - panel.px(0):.2f}" height="{bar_h:.2f}" '
                     f'fill="{color}" opacity="0.9"/>')
        parts.append(f'<text x="{panel.margin["l"] - 14:.2f}" y="{py + 4:.2f}" '
                     f'text-anchor="end" font-size="11.5" fill="{INK}" '
                     f'font-family="{FONT}">{label}</text>')
        parts.append(f'<text x="{panel.px(value) + 8:.2f}" y="{py + 4:.2f}" '
                     f'text-anchor="start" font-size="11.5" fill="{INK}" '
                     f'font-family="{FONT}">{value:,.0f}</text>')
    write("sensitivity.svg", "The 2040 value under each weighting scheme", parts)


def figure_comparison(observations, metrics):
    years = [o.year for o in observations]
    levels = [o.level for o in observations]
    model = fit(years, levels)
    forward = curve(model, C.DEFAULT_HORIZON)
    superseded = {2026: 897.1, 2027: 957.1, 2028: 995.8, 2029: 1036.1, 2030: 1078.0,
                  2031: 1121.6, 2032: 1167.0, 2033: 1214.2, 2034: 1263.3, 2035: 1314.4}
    panel = Panel(C.LAST_YEAR - 5, 2040, 760, 1440)
    parts = title("The superseded curve against FPCI",
                  f"The superseded path grew at about 6% per year; the published record "
                  f"supports {model.theta * 100:.1f}%.")
    parts += axes(panel, X_YEAR, Y_INDEX, [C.LAST_YEAR - 5, C.LAST_YEAR, 2030, 2035, 2040],
                  value_ticks(800, 1400, 7), source=SOURCE_FORWARD)
    parts.append(panel.poly([(y, l) for y, l in zip(years, levels) if y >= 2020], HISTORY, 2.4))
    parts.append(panel.poly(sorted(superseded.items()), WARN, 2.0, dash="7 4", marker=2.4))
    parts.append(panel.poly([(r.year, r.expected) for r in forward], FORWARD, 2.6, marker=2.4,
                            markevery=5))
    parts.append(f'<line x1="{panel.px(C.LAST_YEAR):.2f}" y1="{panel.margin["t"]}" '
                 f'x2="{panel.px(C.LAST_YEAR):.2f}" y2="{panel.height - panel.margin["b"]}" '
                 f'stroke="{MUTED}" stroke-width="1" stroke-dasharray="4 4"/>')
    last = forward[-1]
    parts.append(panel.callout(last.year, last.expected, f"({last.year}, {last.expected:,.0f})",
                               dx=-10, dy=-12, anchor="end", color=FORWARD))
    parts.append(panel.callout(2035, superseded[2035], f"(2035, {superseded[2035]:,.0f})",
                               dx=10, dy=6, anchor="start", color=WARN))
    parts += legend([("published CEPCI", HISTORY, None, True),
                     ("FPCI, this work", FORWARD, None, True),
                     ("superseded curve", WARN, "7 4", False)])
    write("comparison.svg", "The superseded curve against FPCI", parts)


def main():
    observations = read_history()
    with open(C.METRICS_JSON, encoding="utf-8") as handle:
        metrics = json.load(handle)
    years = [o.year for o in observations]
    levels = [o.level for o in observations]
    runs = backtest.run(years, levels)

    figure_history(observations)
    figure_growth(observations)
    figure_fit(observations)
    figure_fan(observations)
    figure_skill(backtest.summarise(runs))
    figure_coverage(backtest.coverage_by_horizon(runs))
    figure_sensitivity(sensitivity.run(years, levels))
    figure_comparison(observations, metrics)
    for name in sorted(os.listdir(OUT)):
        if name.endswith(".svg"):
            path = os.path.join(OUT, name)
            print("wrote", os.path.relpath(path, ROOT), os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
