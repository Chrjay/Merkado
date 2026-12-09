"""Shared palette, Plotly styling, and HTML UI components."""
from html import escape
from pathlib import Path
import plotly.graph_objects as go
import streamlit as st

# MerkaDo warm-sand + deep-teal palette (tinted neutrals, no pure black/white)
TEAL_900 = '#115e59'
TEAL = '#0f766e'
TEAL_MID = '#2a9d8f'
TEAL_SOFT = '#99d5cf'
CLAY = '#c2410c'
AMBER = '#d97706'
BLUE = '#2563eb'
INK = '#1c1915'
MUTED = '#686259'
SURFACE = '#fdfcfa'
INSET = '#f4f0e6'
BORDER = '#e6e0d4'
GRID = '#efeae0'

PLOT_CONFIG = {'displayModeBar': False, 'responsive': True}
CSS_PATH = Path(__file__).resolve().parent / 'styles.css'


def inject_styles() -> None:
    st.markdown(f'<style>{CSS_PATH.read_text(encoding="utf-8")}</style>', unsafe_allow_html=True)


def style_fig(fig: go.Figure, height: int = 330, top: int = 24, bottom: int = 16, right: int = 14) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=right, t=top, b=bottom),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter, system-ui, sans-serif', color=INK, size=12),
        hoverlabel=dict(bgcolor=INK, bordercolor=INK, font=dict(color=SURFACE, size=12)),
        xaxis=dict(showgrid=False, linecolor=BORDER, tickfont=dict(color=MUTED, size=11), title_font=dict(color=MUTED, size=11)),
        yaxis=dict(showgrid=True, gridcolor=GRID, zeroline=False, tickfont=dict(color=MUTED, size=11), title_font=dict(color=MUTED, size=11)),
    )
    return fig


def card_header(title: str, subtitle: str = '') -> None:
    st.markdown(f'<p class="card-title">{escape(title)}</p>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<p class="card-sub">{escape(subtitle)}</p>', unsafe_allow_html=True)


def insight_banner(kicker: str, headline: str, pills: list[str] | None = None) -> None:
    pills_html = ''.join(f'<span class="chip-tag mono">{escape(p)}</span>' for p in (pills or []))
    st.markdown(
        f'<div class="insight-bar">'
        f'<div class="insight-left">'
        f'<span class="insight-kicker">{escape(kicker)}</span>'
        f'<span class="insight-text">{headline}</span>'
        f'</div>'
        f'<div class="insight-pills">{pills_html}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def kpi_row(items: list[tuple[str, str, str, bool]]) -> None:
    cells = []
    for label, val, sub, is_primary in items:
        cls = 'kpi-cell primary' if is_primary else 'kpi-cell'
        badge = '<span class="kpi-badge">LIVE KPI</span>' if is_primary else ''
        cells.append(
            f'<div class="{cls}">'
            f'<div class="kpi-top"><span class="kpi-label">{escape(label)}</span>{badge}</div>'
            f'<div class="kpi-value">{escape(val)}</div>'
            f'<div class="kpi-sub">{escape(sub)}</div>'
            f'</div>'
        )
    st.markdown(f'<div class="kpi-ledger">{"".join(cells)}</div>', unsafe_allow_html=True)


def stat_strip(cells: list[tuple[str, str, str, str, str, float]]) -> None:
    """Render a 3-cell hairline-divided stat strip.

    Each tuple is (label, value_text, meta_html, dot_color, value_color, bar_pct).
    """
    html_cells = []
    for label, val, meta_html, dot_col, val_col, bar_pct in cells:
        html_cells.append(
            f'<div class="stat-cell">'
            f'<div class="stat-head">'
            f'<span class="stat-label"><span class="stat-dot" style="background:{dot_col};"></span>{escape(label)}</span>'
            f'<span class="stat-val" style="color:{val_col};">{escape(val)}</span>'
            f'</div>'
            f'<div class="stat-meta">{meta_html}</div>'
            f'<div class="stat-bar"><span style="width:{bar_pct:.1f}%;background:{dot_col};"></span></div>'
            f'</div>'
        )
    st.markdown(f'<div class="stat-strip">{"".join(html_cells)}</div>', unsafe_allow_html=True)
