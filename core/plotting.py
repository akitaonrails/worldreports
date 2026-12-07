"""The drawing vocabulary every plate is written in.

These are the helpers that were copied, with small drifts, into all five of
the original repositories: read a CSV, pull a series out of it, draw a line
whose running year is dashed rather than solid, label the last point, hatch
a partial bar, say "data pending" in a panel whose source has not published
yet. They are the same in every country, so they live here once.

Everything that takes a country takes it explicitly. There is no module-level
"current country": a helper that read one would let a Brazilian plate pick up
France's `last_full_year` the moment both were rendered in one process.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from core import spine


# ------------------------------------------------------------------ input
def read_table(path: Path) -> dict[str, list] | None:
    """Read a CSV into {column: list[float|str]}, year as int, text kept.

    Blanks become NaN rather than 0 or None, because every plate tests for a
    hole with `v == v` and because a year the source has not published is a
    gap in the line, not a collapse to zero.
    """
    path = Path(path)
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        # Leading '#' lines carry provenance a YAML note cannot hold — a
        # series break, a scope warning, "this is an industry survey, not an
        # official statistic" — so the caveat travels with the data. Read
        # naively, the first of them becomes the header and every column
        # goes missing. `comments()` reads them back out.
        rows = list(csv.DictReader(
            ln for ln in f if not ln.lstrip().startswith("#")))
    if not rows:
        return None
    cols: dict[str, list] = {}
    for key in rows[0]:
        vals = []
        for r in rows:
            v = (r.get(key) or "").strip()
            if not v:
                vals.append(np.nan)
            elif key == "year":
                vals.append(int(float(v)))
            else:
                try:
                    vals.append(float(v))
                except ValueError:
                    vals.append(v)
        cols[key] = vals
    return cols


def comments(path: Path) -> list[str]:
    """The '#' provenance lines at the top of a CSV, in order.

    Read by the SOURCES.md generator and asserted on by the tests, so a
    caveat written next to the numbers cannot be dropped silently when the
    file is regenerated.
    """
    path = Path(path)
    if not path.exists():
        return []
    out = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not line.lstrip().startswith("#"):
                break
            out.append(line.lstrip().lstrip("#").strip())
    return out


def series(t: dict, col: str) -> tuple[list[int], list[float]]:
    """(years, values) for one column, with the blanks dropped.

    Blanks are dropped rather than zero-filled: a year the source has not
    published is a hole in the line, not a collapse to zero.
    """
    yrs = t.get("year", [])
    vals = t.get(col, [np.nan] * len(yrs))
    keep = [(y, v) for y, v in zip(yrs, vals) if v == v]
    return [k[0] for k in keep], [k[1] for k in keep]


def nan(vals) -> np.ndarray:
    """A float array where None and missing entries are NaN."""
    return np.array([np.nan if v is None else float(v) for v in vals],
                    dtype=float)


# ------------------------------------------------------------------ lines
def line(ax, years, vals, color, label="", lw=2.4, marker="o", ms=4.2,
         dashed_partial=True, zorder=3, split_year=None, ls="-",
         last_full_year=None):
    """Solid up to the last full year, dashed after it.

    The tail is thinner, lighter and dashed because those years are partial
    or projected. Pass `split_year` to move the break (a series whose own
    last complete year is earlier than the country's).
    """
    split = split_year if split_year is not None else last_full_year
    if split is None:
        raise ValueError(
            "line() needs last_full_year=country.last_full_year or an "
            "explicit split_year; without one the partial tail is drawn as "
            "though it were a complete year")
    full = [(y, v) for y, v in zip(years, vals) if v == v]
    seg_full = [(y, v) for y, v in full if y <= split]
    seg_part = [(y, v) for y, v in full if y >= split]
    kw = dict(color=color, lw=lw, marker=marker, ms=ms, zorder=zorder,
              solid_capstyle="round", label=label, ls=ls)
    if seg_full:
        fy, fv = zip(*seg_full)
        ax.plot(fy, fv, **kw)
    if seg_part:
        py, pv = zip(*seg_part)
        kw2 = dict(kw)
        if seg_full:
            # The full-year segment already carries the legend entry; without
            # this the dashed tail adds a second one for the same series.
            kw2["label"] = "_nolegend_"
        kw2["lw"] = lw * (0.55 if dashed_partial else 1)
        kw2["alpha"] = 0.65
        kw2["ls"] = "--" if dashed_partial else ls
        ax.plot(py, pv, **kw2)


def common_poverty(ax, table: dict, color, palette) -> None:
    """The spine's people.poverty panel, drawn the same way in every country.

    `table` is a country's curated poverty_pip.csv as read_table returns it:
    one row per PIP survey year, with below_15_pct, below_830_pct,
    survey_comparability, welfare_type and reporting_level. The US$15 line
    is solid, the US$8.30 line thin and dashed, in the country's colour.
    A line runs only through survey years of one comparable spell; a new
    spell starts a new segment, so two survey designs are never joined.
    Missing years stay missing: nothing is interpolated or zero-filled.
    The lines carry gids so tests can tell the common panel from any other.
    """
    rows = sorted(
        (int(y), float(a), float(b), str(sp), str(w), str(lvl))
        for y, a, b, sp, w, lvl in zip(
            table["year"], table["below_15_pct"], table["below_830_pct"],
            table["survey_comparability"], table["welfare_type"],
            table["reporting_level"]))
    spells: list[list[tuple]] = []
    for r in rows:
        if spells and spells[-1][-1][3] == r[3]:
            spells[-1].append(r)
        else:
            spells.append([r])
    first = True
    for seg in spells:
        ys = [r[0] for r in seg]
        for col, kw, label, gid in (
                (1, dict(lw=2.4, ms=4.4, marker="o", ls="-"),
                 spine.POVERTY_LABEL, "poverty.common.15"),
                (2, dict(lw=1.5, ms=3.2, marker="s", ls=(0, (3, 2))),
                 spine.POVERTY_LABEL_UMIC, "poverty.common.8_30")):
            vs = [r[col] for r in seg]
            ln, = ax.plot(ys, vs, color=color, zorder=3,
                          solid_capstyle="round",
                          label=label if first else "_nolegend_", **kw)
            ln.set_gid(gid)
        first = False
    welfare = {r[4] for r in rows}
    if {r[5] for r in rows} == {"urban"}:
        key = "urban"
    elif len(welfare) > 1:
        key = "mixed"
    else:
        key = welfare.pop()
    ax.legend(loc="upper right", fontsize=7.4, frameon=False)
    ax.text(0.98, 0.80, spine.POVERTY_NOTE, transform=ax.transAxes,
            ha="right", va="top", fontsize=7.0, color=palette.muted,
            linespacing=1.3)
    ax.text(0.98, 0.70, spine.POVERTY_WELFARE[key], transform=ax.transAxes,
            ha="right", va="top", fontsize=7.0, color=palette.muted,
            style="italic")


_CORNER = {  # legend loc -> (x, y, ha, va) of the note under/over it
    "upper right": (0.98, 0.86, "right", "top"),
    "upper left": (0.02, 0.86, "left", "top"),
    "lower right": (0.98, 0.14, "right", "bottom"),
    "lower left": (0.02, 0.14, "left", "bottom"),
}


def common_line(ax, key: str, values: dict, color, palette, *,
                spells: dict | None = None, loc: str = "upper right",
                extra: str | None = None) -> None:
    """A spine slot's common yardstick (core/spine.py COMMON), drawn alike
    in every country.

    `values` is {year: value} straight from the country's curated file;
    the line is labelled and sourced from spine.COMMON[key], so no country
    words it differently. A year missing from the data breaks the line:
    nothing is interpolated or zero-filled. `spells`, {year: id}, breaks it
    as well wherever the id changes (a change of survey). `loc` is the
    corner the legend takes, the source note sits beside it; `extra` is one
    more muted line under the note (the welfare basis of a survey series).
    The line carries the gid "<key>.common", which tests/test_spine.py
    requires in the slot.
    """
    c = spine.COMMON[key]
    pts = sorted((int(y), float(v)) for y, v in values.items() if v == v)
    if not pts:
        raise ValueError(f"{key}: no common-yardstick values to draw")
    survey = spells is not None

    def continues(prev: int, y: int) -> bool:
        if survey:
            return spells[prev] == spells[y]
        return y - prev == 1

    segs: list[list[tuple[int, float]]] = []
    for y, v in pts:
        if segs and continues(segs[-1][-1][0], y):
            segs[-1].append((y, v))
        else:
            segs.append([(y, v)])
    for i, seg in enumerate(segs):
        ln, = ax.plot([y for y, _ in seg], [v for _, v in seg], color=color,
                      lw=2.4, marker="o", ms=4.4 if survey else 3.0,
                      zorder=3, solid_capstyle="round",
                      label=c.label if i == 0 else "_nolegend_")
        ln.set_gid(f"{key}.common")
    ax.legend(loc=loc, fontsize=7.4, frameon=False)
    x, y, ha, va = _CORNER[loc]
    # The note and the extra line are separate texts, so each is one
    # catalog string; the extra sits beyond the note, away from the legend.
    lines = [c.note] if extra is None else [c.note, extra]
    if va == "bottom":
        lines.reverse()
    dy = -0.10 if va == "top" else 0.06
    for text in lines:
        ax.text(x, y, text, transform=ax.transAxes, ha=ha, va=va,
                fontsize=7.0, color=palette.muted, linespacing=1.3,
                style="italic" if text is extra else "normal")
        y += dy


def common_gini(ax, table: dict, color, palette,
                loc: str = "upper right") -> None:
    """The spine's people.gini panel: the PIP Gini of the same survey rows
    as the poverty panel (a country's curated poverty_pip.csv), x100, broken
    at every change of survey like common_poverty."""
    rows = [(int(y), float(g), str(sp), str(w), str(lvl))
            for y, g, sp, w, lvl in zip(
                table["year"], table["gini"], table["survey_comparability"],
                table["welfare_type"], table["reporting_level"])
            if g == g]
    welfare = {r[3] for r in rows}
    if {r[4] for r in rows} == {"urban"}:
        basis = "urban"
    elif len(welfare) > 1:
        basis = "mixed"
    else:
        basis = next(iter(welfare))
    common_line(ax, "people.gini", {r[0]: r[1] for r in rows}, color,
                palette, spells={r[0]: r[2] for r in rows}, loc=loc,
                extra=spine.POVERTY_WELFARE[basis])


def bars(ax, years, vals, color_fn, width=0.72, hatch_partial=True, edge=None,
         last_full_year=None):
    """Bars, with anything past the last full year hatched and faded."""
    if last_full_year is None:
        raise ValueError("bars() needs last_full_year=country.last_full_year")
    for y, v in zip(years, vals):
        if v != v:
            continue
        partial = y > last_full_year
        ax.bar(y, v, width=width,
               color=color_fn(v) if callable(color_fn) else color_fn,
               alpha=0.62 if partial and hatch_partial else 1.0,
               hatch="//" if partial and hatch_partial else None,
               edgecolor=edge or "white", linewidth=0.6, zorder=3)


def endlabel(ax, years, vals, color, fmt=lambda v: f"{v:,.1f}", dy=8,
             fontsize=9.5, ha="right"):
    """Print the last value of a series at its end point."""
    pts = [(y, v) for y, v in zip(years, vals) if v == v]
    if not pts:
        return
    last = pts[-1]
    ax.annotate(fmt(last[1]), (last[0], last[1]), textcoords="offset points",
                xytext=(-2, dy), fontsize=fontsize, fontweight="bold",
                color=color, ha=ha, zorder=6)


def annotate_value(ax, x, y, text, color, offset=(0, 10), fontsize=9,
                   weight="bold", ha="center"):
    ax.annotate(text, (x, y), textcoords="offset points", xytext=offset,
                fontsize=fontsize, fontweight=weight, color=color, ha=ha,
                va="bottom", zorder=6)


# --------------------------------------------------------- partial years
def full_years(years, vals, last_full_year):
    """Only the years that are complete.

    An annual flow for a year still running is not comparable with the ones
    before it; plotted on the same line it draws a collapse that never
    happened. Levels and point-in-time readings are exempt — this is for
    totals and averages only.
    """
    keep = [(y, v) for y, v in zip(years, vals) if y <= last_full_year]
    return [y for y, _ in keep], [v for _, v in keep]


def partial_row(table: dict, last_full_year: int) -> dict | None:
    """The first incomplete year's row, so a panel can state it in words.

    The year stays in the row: a caption that says which months it covers
    needs to name the year too, and hardcoding it at the call site is how a
    caption outlives the year it was written for.
    """
    for i, y in enumerate(table.get("year", [])):
        if y > last_full_year:
            row = {k: v[i] for k, v in table.items()}
            data = [v for k, v in row.items() if k != "year"]
            return row if any(v == v for v in data) else None
    return None


# ------------------------------------------------------------------ chrome
def source(*parts: str) -> str:
    """The footer line. Translated as a whole by core.i18n."""
    return "Sources: " + " · ".join(p for p in parts if p)


def pending(ax, palette) -> None:
    """Fill a panel that has nothing to draw.

    The reason may be a finding (no statutory minimum wage, a publisher
    that does not cover the country) or a source not yet staged; the
    country's own note on the panel and its ui.json `unavailable` entry
    say which, so the placeholder itself stays neutral. Drawn rather than
    left blank so a missing series is obvious, not an empty axis someone
    forgot to delete.
    """
    ax.text(0.5, 0.5, "data not available",
            transform=ax.transAxes, ha="center", va="center",
            fontsize=11, color=palette.faint, style="italic")
    ax.grid(False)
    # A spine slot with nothing in it keeps its place on the grid. The
    # shared scale is applied later by Infographic.apply_spine, because an
    # empty overlay must still register with a peer that has data.
    ax.spine_pending = True


# ------------------------------------------------------------- formatting
# Money formatting is deliberately NOT here. The five countries round and
# threshold differently -- France never writes trillions, Argentina switches
# at a million pesos, the USA tests abs(v) -- and a shared "compact dollars"
# helper would silently reprint someone's numbers. Each country keeps its own
# in its plates.py or money.py.
