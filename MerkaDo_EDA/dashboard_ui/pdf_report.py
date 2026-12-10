"""Generate a clean 1-page printable A4 PDF for the Weekly Store Owner Report.

Uses Matplotlib's headless PDF backend (no external PDF packages required).
"""
from __future__ import annotations

import datetime as dt
import io
import textwrap
from matplotlib.backends.backend_pdf import FigureCanvasPdf
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
import streamlit as st

TEAL = '#0f766e'
TEAL_900 = '#115e59'
TEAL_BG = '#eefaf7'
TEAL_BORDER = '#99e2d2'
CLAY = '#c2410c'
CLAY_BG = '#fff4ed'
CLAY_BORDER = '#fdba74'
AMBER = '#b45309'
AMBER_BG = '#fffbeb'
AMBER_BORDER = '#fcd34d'
INK = '#1c1915'
MUTED = '#686259'
CARD_BG = '#f9f7f2'
BORDER = '#e6e0d4'
WHITE = '#ffffff'


def _draw_box(ax, x: float, y: float, w: float, h: float, fc: str, ec: str, lw: float = 0.8, pad: float = 0.008) -> None:
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle=f'round,pad=0,rounding_size={pad}',
            facecolor=fc,
            edgecolor=ec,
            linewidth=lw,
        )
    )


def _trunc(text: str, width: int, max_lines: int = 2) -> str:
    lines = textwrap.wrap(text, width=width)
    if len(lines) <= max_lines:
        return '\n'.join(lines)
    kept = lines[:max_lines]
    kept[-1] = kept[-1][: max(1, width - 1)].rstrip() + '…'
    return '\n'.join(kept)


@st.cache_data(show_spinner=False)
def _render_pdf_cached(
    title: str,
    dataset_label: str,
    sections_key: tuple[tuple[str, tuple[tuple[str, str, str], ...]], ...],
    stats_line: str,
    tl: bool,
    today_str: str,
) -> bytes:
    fig = Figure(figsize=(8.27, 11.69))  # A4 portrait in inches
    canvas = FigureCanvasPdf(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    fig.patch.set_facecolor(WHITE)

    left, right = 0.055, 0.945
    full_w = right - left
    sections = [(s_title, list(items)) for s_title, items in sections_key]

    # Header logo + title
    _draw_box(ax, left, 0.908, 0.044, 0.032, TEAL, TEAL, lw=0, pad=0.007)
    ax.text(left + 0.022, 0.924, 'M', color=WHITE, fontsize=13, fontweight='bold', ha='center', va='center', family='DejaVu Sans', parse_math=False)

    title_safe = _trunc(str(title), width=38, max_lines=1)
    ax.text(left + 0.058, 0.933, title_safe, color=INK, fontsize=15.5, fontweight='bold', ha='left', va='center', family='DejaVu Sans', parse_math=False)
    sub_parts = [str(dataset_label), f'Generated {today_str}']
    if stats_line:
        sub_parts.append(str(stats_line))
    sub_line = _trunc('  ·  '.join(sub_parts), width=86, max_lines=1)
    ax.text(left + 0.058, 0.910, sub_line, color=MUTED, fontsize=8.0, ha='left', va='center', family='DejaVu Sans', parse_math=False)

    # Top-right Action Sheet pill
    pill_w = 0.19
    _draw_box(ax, right - pill_w, 0.916, pill_w, 0.024, TEAL_BG, TEAL_BORDER, lw=0.8, pad=0.010)
    ax.text(right - pill_w / 2, 0.928, 'MerkaDo Action Sheet', color=TEAL_900, fontsize=8.0, fontweight='bold', ha='center', va='center', family='DejaVu Sans', parse_math=False)

    # Header divider
    ax.plot([left, right], [0.892, 0.892], color=BORDER, linewidth=1.0)

    # 3-cell summary strip
    kpi_labels = (
        ['RESTOCK AGAD', 'MUNGKAHING BUNDLE', 'MABAGAL MABENTA']
        if tl
        else ['PRIORITY RESTOCKS', 'SHELF BUNDLES', 'SLOW-MOVING WATCHLIST']
    )
    kpi_units = ['SKUs', 'pairs', 'SKUs']
    gap = 0.014
    cell_w = (full_w - 2 * gap) / 3
    for i, ((_, items), lbl, unit) in enumerate(zip(sections[:3], kpi_labels, kpi_units)):
        cx = left + i * (cell_w + gap)
        fc = TEAL_BG if i == 0 else CARD_BG
        ec = TEAL_BORDER if i == 0 else BORDER
        _draw_box(ax, cx, 0.824, cell_w, 0.054, fc, ec, lw=0.8, pad=0.009)
        ax.text(cx + 0.014, 0.863, lbl, color=MUTED, fontsize=6.8, fontweight='bold', ha='left', va='center', family='DejaVu Sans', parse_math=False)
        ax.text(
            cx + 0.014,
            0.840,
            f'{len(items)} {unit}',
            color=TEAL if i == 0 else INK,
            fontsize=13,
            fontweight='bold',
            ha='left',
            va='center',
            family='DejaVu Sans',
            parse_math=False,
        )

    # Render the 3 sections vertically, each with a 2-column card grid
    y_cursor = 0.800
    col_gap = 0.016
    card_w = (full_w - col_gap) / 2
    row_gap = 0.010
    card_heights = [0.068, 0.066, 0.056]
    max_items_per_sec = [6, 4, 6]

    for sec_idx, (sec_title, raw_items) in enumerate(sections[:3]):
        cap = max_items_per_sec[sec_idx] if sec_idx < len(max_items_per_sec) else 6
        items = raw_items[:cap]
        # Section heading bar
        _draw_box(ax, left, y_cursor - 0.024, full_w, 0.024, TEAL_BG, TEAL_BORDER, lw=0.6, pad=0.006)
        ax.text(left + 0.012, y_cursor - 0.012, str(sec_title).upper(), color=TEAL_900, fontsize=8.4, fontweight='bold', ha='left', va='center', family='DejaVu Sans', parse_math=False)
        y_cursor -= 0.034

        card_h = card_heights[sec_idx] if sec_idx < len(card_heights) else 0.060
        if not items:
            _draw_box(ax, left, y_cursor - 0.036, full_w, 0.036, CARD_BG, BORDER, lw=0.7, pad=0.008)
            ax.text(left + 0.014, y_cursor - 0.018, 'Walang nakitang item.' if tl else 'No items for this section.', color=MUTED, fontsize=8.5, ha='left', va='center', family='DejaVu Sans', parse_math=False)
            y_cursor -= 0.054
            continue

        for idx, (head, sub, kind) in enumerate(items):
            col = idx % 2
            row = idx // 2
            cx = left + col * (card_w + col_gap)
            cy = y_cursor - (row + 1) * card_h - row * row_gap

            if kind == 'urgent':
                fc, ec, accent = CLAY_BG, CLAY_BORDER, CLAY
            elif kind == 'check':
                fc, ec, accent = AMBER_BG, AMBER_BORDER, AMBER
            else:
                fc, ec, accent = CARD_BG, BORDER, INK

            _draw_box(ax, cx, cy, card_w, card_h, fc, ec, lw=0.8, pad=0.008)
            head_wrapped = _trunc(str(head), width=44, max_lines=2)
            sub_wrapped = _trunc(str(sub), width=54, max_lines=1)
            ax.text(
                cx + 0.012,
                cy + card_h - 0.011,
                head_wrapped,
                color=accent if kind in ('urgent', 'check') else INK,
                fontsize=8.3,
                fontweight='bold',
                ha='left',
                va='top',
                linespacing=1.22,
                family='DejaVu Sans',
                parse_math=False,
            )
            ax.text(
                cx + 0.012,
                cy + 0.011,
                sub_wrapped,
                color=MUTED,
                fontsize=7.1,
                ha='left',
                va='bottom',
                family='DejaVu Sans',
                parse_math=False,
            )

        n_rows = (len(items) + 1) // 2
        y_cursor -= n_rows * card_h + max(0, n_rows - 1) * row_gap + 0.022

    # Footer
    ax.plot([left, right], [0.052, 0.052], color=BORDER, linewidth=0.8)
    ax.text(left, 0.036, 'MerkaDo Store Analytics  ·  1-Page Printable Owner Action Sheet', color=MUTED, fontsize=7.4, ha='left', va='center', family='DejaVu Sans', parse_math=False)
    ax.text(right, 0.036, f'{today_str}  ·  Page 1 of 1', color=MUTED, fontsize=7.4, ha='right', va='center', family='DejaVu Sans', parse_math=False)

    buf = io.BytesIO()
    canvas.print_pdf(buf)
    return buf.getvalue()


def build_owner_report_pdf(
    title: str,
    dataset_label: str,
    sections: list[tuple[str, list[tuple[str, str, str]]]],
    stats_line: str = '',
    tl: bool = False,
) -> bytes:
    """Render (and cache) a 1-page A4 portrait PDF and return raw PDF bytes."""
    sections_key = tuple((sec_title, tuple(items)) for sec_title, items in sections)
    today_str = dt.date.today().strftime('%b %d, %Y')
    return _render_pdf_cached(title, dataset_label, sections_key, stats_line, tl, today_str)
