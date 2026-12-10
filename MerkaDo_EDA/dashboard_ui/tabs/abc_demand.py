"""Tab 2: ABC / Pareto & Syntetos-Boylan Demand Types."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from dashboard_ui.analytics import compute_abc_and_demand
from dashboard_ui.components import (
    AMBER, BLUE, PLOT_CONFIG, SURFACE, TEAL,
    card_header, chart_ink, chart_muted, insight_banner, stat_strip, style_fig,
)
from dashboard_ui.data import DashboardContext

TIER_COLORS = {'A': TEAL, 'B': '#14b8a6', 'C': '#94a3b8'}


def _short_label(s: str) -> str:
    s = str(s)
    return s if len(s) <= 26 else f'{s[:13].rstrip()}…{s[-11:].lstrip()}'


def _render_tier_pareto(abc_sorted: pd.DataFrame, key_col: str, is_peso: bool, total_val: float, total_n: int, code: str) -> None:
    sub = abc_sorted[abc_sorted['ABC'] == code].copy()
    if sub.empty:
        st.info(f'No Class {code} products in this dataset.')
        return

    fmt_val = (lambda v: f'₱{v:,.0f}') if is_peso else (lambda v: f'{v:,.0f}')
    sub_val, sub_n = float(sub[key_col].sum()), len(sub)
    sub_share = sub_val / max(total_val, 1) * 100
    avg_sku = sub_val / max(sub_n, 1)
    cmin, cmax = float(sub['Cum_%'].min()), float(sub['Cum_%'].max())

    st.markdown(
        f'<div class="bundle-meta" style="margin-bottom:8px;">'
        f'<span class="chip-tag teal">{sub_n} SKUs ({sub_n/max(total_n,1)*100:.0f}% of catalog)</span>'
        f'<span class="chip-tag">{fmt_val(sub_val)} ({sub_share:.1f}% of store)</span>'
        f'<span class="chip-tag">Avg {fmt_val(avg_sku)} / SKU</span>'
        f'<span class="chip-tag">Cum. band: {cmin:.0f}% → {min(cmax, 100.0):.0f}%</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    use_ranks = False
    sub = sub.sort_values([key_col, 'Rank'], ascending=[False, True]).reset_index(drop=True)
    plot_df = sub
    if sub_n > 20:
        all_opt = f'All {sub_n} (ranked)'
        opts = ['Top 20', 'Slowest 20', all_opt] if code == 'C' else ['Top 20', all_opt]
        scope = st.segmented_control(
            f'Scope {code}', opts, default='Top 20',
            label_visibility='collapsed', key=f'abc_scope_{code}_{sub_n}',
        ) or 'Top 20'
        if scope == all_opt:
            use_ranks = True
        elif scope == 'Slowest 20':
            plot_df = sub.tail(20).reset_index(drop=True)
        else:
            plot_df = sub.head(20).reset_index(drop=True)

    x_labels = [_short_label(s) for s in plot_df['Product']]
    x_pos = list(range(len(plot_df)))
    x_vals = plot_df['Rank'] if use_ranks else x_pos
    hover_unit = '₱%{y:,.0f}' if is_peso else '%{y:,.0f}'

    fig_t = make_subplots(specs=[[{'secondary_y': True}]])
    fig_t.add_trace(
        go.Bar(
            x=x_vals, y=plot_df[key_col], name=f'Class {code} {key_col}',
            marker=dict(color=TIER_COLORS[code], cornerradius=4 if not use_ranks else 0),
            customdata=plot_df[['Product', 'Rank', 'Share_%', 'Cum_%']].values,
            hovertemplate=(
                '<b>%{customdata[0]}</b> (Rank #%{customdata[1]})<br>'
                + f'{key_col}: {hover_unit} (%{{customdata[2]:.1f}}% of store)<br>'
                + 'Store cumulative: %{customdata[3]:.1f}%<extra></extra>'
            ),
        ),
        secondary_y=False,
    )
    fig_t.add_trace(
        go.Scatter(
            x=x_vals, y=plot_df['Cum_%'], name='Cumulative %',
            line=dict(color=AMBER, width=2.4),
            mode='lines+markers' if not use_ranks else 'lines',
            marker=dict(size=5),
            hovertemplate='Store cumulative: %{y:.1f}%<extra></extra>',
        ),
        secondary_y=True,
    )
    if code == 'A':
        fig_t.add_hline(y=80, line_dash='dash', line_color='#a8a29e', secondary_y=True)
    elif code == 'B':
        fig_t.add_hline(y=80, line_dash='dot', line_color='#a8a29e', secondary_y=True)
        fig_t.add_hline(y=95, line_dash='dash', line_color='#a8a29e', secondary_y=True)
    else:
        fig_t.add_hline(y=95, line_dash='dot', line_color='#a8a29e', secondary_y=True)

    style_fig(fig_t, height=365, top=36, bottom=112 if not use_ranks else 42)
    fig_t.update_layout(legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0))
    if use_ranks:
        fig_t.update_xaxes(title_text='Product rank (hover bar for product name)', tickprefix='#', showgrid=False)
    else:
        fig_t.update_xaxes(
            tickmode='array', tickvals=x_pos, ticktext=x_labels,
            tickangle=-38, tickfont=dict(size=10), automargin=True,
            range=[-0.6, len(plot_df) - 0.4], showgrid=False,
        )
    fig_t.update_yaxes(title_text='Sales (₱)' if is_peso else key_col, secondary_y=False)
    fig_t.update_yaxes(
        title_text='Cum. %', range=[0, 105],
        tickvals=[0, 20, 40, 60, 80, 95, 100],
        ticktext=['0%', '20%', '40%', '60%', '80%', '95%', '100%'],
        secondary_y=True, showgrid=False,
    )
    st.plotly_chart(fig_t, width='stretch', config=PLOT_CONFIG)


def render(ctx: DashboardContext) -> None:
    tl = ctx.tl
    is_filtered = ctx.active_filters > 0 and ctx.open_df is not None
    if is_filtered:
        if ctx.open_df.empty:
            st.info('Walang sales rows para sa napiling filter.' if tl else 'No sales rows match the active filters.')
            return
        abc_df, demand_df = compute_abc_and_demand(ctx.open_df, open_dates=ctx.open_dates)
    else:
        abc_df, demand_df = ctx.abc_df, ctx.demand_df

    if (abc_df is None or abc_df.empty) and (demand_df is None or demand_df.empty):
        st.info(
            'Walang sales rows para sa napiling filter.'
            if (is_filtered and tl)
            else ('No sales rows match the active filters.' if is_filtered else 'ABC and demand outputs not found.')
        )
        return

    if abc_df is not None and demand_df is not None and len(abc_df):
        kcol = 'Sales' if 'Sales' in abc_df.columns else 'Units'
        tot = float(abc_df[kcol].sum())
        ca, cc = abc_df[abc_df['ABC'] == 'A'], abc_df[abc_df['ABC'] == 'C']
        ca_pct = float(ca[kcol].sum()) / max(tot, 1) * 100
        ca_avg = float(ca[kcol].sum()) / max(len(ca), 1)
        cc_avg = float(cc[kcol].sum()) / max(len(cc), 1)
        n_dt = len(demand_df)
        n_nonsteady = int(demand_df['Demand_type'].isin(['intermittent', 'lumpy']).sum())
        nonsteady_pct = n_nonsteady / max(n_dt, 1) * 100
        fmt = (lambda v: f'₱{v:,.0f}') if kcol == 'Sales' else (lambda v: f'{v:,.0f}')
        pills = [f'{len(abc_df)} ranked SKUs', f'{n_nonsteady}/{n_dt} intermittent or lumpy']
        if is_filtered:
            pills.insert(0, 'Base sa filter' if tl else 'Live filtered view')
        insight_banner(
            'KEY TAKEAWAY',
            f'<b>Class A ({len(ca)} SKUs)</b> drives <b>{ca_pct:.1f}%</b> of store value (<b>{fmt(ca_avg)}/SKU</b> vs. '
            f'<b>{fmt(cc_avg)}/SKU</b> in Class C), while <b>{nonsteady_pct:.0f}%</b> of items show intermittent/lumpy demand.',
            pills,
        )

    c_left, c_right = st.columns([1.3, 1.0])

    with c_left:
        with st.container(border=True):
            card_header(
                'ABC / Pareto ng Produkto' if tl else 'ABC / Pareto Analysis',
                'Dark teal = Class A (top 80%) · Light teal = Class B (next 15%) · Gray = Class C (bottom 5%)',
            )
            if abc_df is not None and len(abc_df):
                key_col = 'Sales' if 'Sales' in abc_df.columns else 'Units'
                is_peso = key_col == 'Sales'
                abc_sorted = abc_df.sort_values([key_col, 'Cum_%'], ascending=[False, True]).reset_index(drop=True)
                abc_sorted['Rank'] = abc_sorted.index + 1
                total_val, total_n = float(abc_sorted[key_col].sum()), len(abc_sorted)
                fmt_val = (lambda v: f'₱{v:,.0f}') if is_peso else (lambda v: f'{v:,.0f}')

                sub_all, sub_a, sub_b, sub_c = st.tabs([
                    'Overall (A vs B vs C)',
                    f"Class A ({(abc_sorted['ABC']=='A').sum()})",
                    f"Class B ({(abc_sorted['ABC']=='B').sum()})",
                    f"Class C ({(abc_sorted['ABC']=='C').sum()})",
                ])

                with sub_all:
                    use_rank_all = total_n > 25
                    x_all = abc_sorted['Rank'] if use_rank_all else abc_sorted['Product']
                    hover_unit = '₱%{y:,.0f}' if is_peso else '%{y:,.0f}'
                    fig_all = make_subplots(specs=[[{'secondary_y': True}]])
                    for code in ['A', 'B', 'C']:
                        part = abc_sorted[abc_sorted['ABC'] == code]
                        if part.empty:
                            continue
                        fig_all.add_trace(
                            go.Bar(
                                x=part['Rank'] if use_rank_all else part['Product'],
                                y=part[key_col], name=f'Class {code}',
                                marker=dict(color=TIER_COLORS[code], line=dict(width=0)),
                                customdata=part[['Product', 'Rank', 'Share_%', 'Cum_%']].values,
                                hovertemplate=(
                                    '<b>%{customdata[0]}</b> · Class ' + code + ' (#%{customdata[1]})<br>'
                                    + f'{key_col}: {hover_unit} (%{{customdata[2]:.1f}}% of store)<br>'
                                    + 'Cumulative: %{customdata[3]:.1f}%<extra></extra>'
                                ),
                            ),
                            secondary_y=False,
                        )
                    fig_all.add_trace(
                        go.Scatter(
                            x=x_all, y=abc_sorted['Cum_%'], name='Cumulative %',
                            line=dict(color=AMBER, width=2.5),
                            mode='lines' if use_rank_all else 'lines+markers',
                            marker=dict(size=4),
                            hovertemplate='Cumulative: %{y:.1f}%<extra></extra>',
                        ),
                        secondary_y=True,
                    )
                    fig_all.add_hline(y=80, line_dash='dash', line_color='#a8a29e', secondary_y=True)
                    fig_all.add_hline(y=95, line_dash='dot', line_color='#a8a29e', secondary_y=True)
                    if use_rank_all:
                        for code in ('A', 'B'):
                            if (abc_sorted['ABC'] == code).any():
                                fig_all.add_vline(x=int(abc_sorted.loc[abc_sorted['ABC'] == code, 'Rank'].max()) + 0.5, line_dash='dash', line_color='#cbd5e1')

                    style_fig(fig_all, height=320, top=36, bottom=40 if use_rank_all else 105)
                    fig_all.update_layout(
                        barmode='overlay', bargap=0.12 if use_rank_all else 0.22,
                        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0),
                    )
                    if use_rank_all:
                        fig_all.update_xaxes(title_text=f'All {total_n} products ranked highest → lowest (hover any bar for name)', tickprefix='#', showgrid=False)
                    else:
                        fig_all.update_xaxes(tickangle=-38, tickfont=dict(size=10), showgrid=False)
                    fig_all.update_yaxes(title_text='Sales (₱)' if is_peso else key_col, secondary_y=False)
                    fig_all.update_yaxes(
                        title_text='Cum. %', range=[0, 106],
                        tickvals=[0, 20, 40, 60, 80, 95, 100],
                        ticktext=['0%', '20%', '40%', '60%', '80%', '95%', '100%'],
                        secondary_y=True, showgrid=False,
                    )
                    st.plotly_chart(fig_all, width='stretch', config=PLOT_CONFIG)

                    tier_cells = []
                    for code, dot_col, val_col, short_lbl, tag_lbl in [
                        ('A', TEAL, TEAL, 'Class A', 'Priority'),
                        ('B', '#14b8a6', '#14b8a6', 'Class B', 'Steady'),
                        ('C', '#94a3b8', chart_muted(), 'Class C', 'Slow'),
                    ]:
                        part = abc_sorted[abc_sorted['ABC'] == code]
                        n_i, v_i = len(part), float(part[key_col].sum())
                        pct_sales = v_i / max(total_val, 1) * 100
                        pct_items = n_i / max(total_n, 1) * 100
                        avg_i = v_i / max(n_i, 1)
                        tier_cells.append((
                            short_lbl, f'{pct_sales:.1f}%',
                            f'{tag_lbl} · {fmt_val(v_i)} · {n_i} SKUs ({pct_items:.0f}%)<br>Avg {fmt_val(avg_i)} / SKU',
                            dot_col, val_col, min(100.0, max(3.0, pct_sales)),
                        ))
                    stat_strip(tier_cells)

                with sub_a:
                    _render_tier_pareto(abc_sorted, key_col, is_peso, total_val, total_n, 'A')
                with sub_b:
                    _render_tier_pareto(abc_sorted, key_col, is_peso, total_val, total_n, 'B')
                with sub_c:
                    _render_tier_pareto(abc_sorted, key_col, is_peso, total_val, total_n, 'C')
            else:
                st.info('`abc_analysis.csv` not found.')

    with c_right:
        with st.container(border=True):
            card_header('Demand Pattern Classification', 'Syntetos–Boylan ADI vs. CV²: dictates the best forecasting model')
            if demand_df is not None and not demand_df.empty:
                dt_counts = demand_df['Demand_type'].value_counts().to_dict()
                st.markdown(
                    f'<div class="bundle-meta" style="margin: 2px 0 6px 0;">'
                    f'<span class="chip-tag teal">Smooth: {dt_counts.get("smooth", 0)}</span>'
                    f'<span class="chip-tag">Erratic: {dt_counts.get("erratic", 0)}</span>'
                    f'<span class="chip-tag">Intermittent: {dt_counts.get("intermittent", 0)}</span>'
                    f'<span class="chip-tag">Lumpy: {dt_counts.get("lumpy", 0)}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                pal = {'smooth': '#15803d', 'erratic': BLUE, 'intermittent': AMBER, 'lumpy': '#dc2626'}
                dt_bar = pd.DataFrame([
                    {'Type': 'Intermittent', 'Count': dt_counts.get('intermittent', 0), 'Key': 'intermittent', 'Note': 'Many 0-sale days · Croston / TSB'},
                    {'Type': 'Lumpy', 'Count': dt_counts.get('lumpy', 0), 'Key': 'lumpy', 'Note': 'Rare & spiky · Croston + buffer'},
                    {'Type': 'Smooth', 'Count': dt_counts.get('smooth', 0), 'Key': 'smooth', 'Note': 'Steady daily sales · Holt-Winters'},
                    {'Type': 'Erratic', 'Count': dt_counts.get('erratic', 0), 'Key': 'erratic', 'Note': 'Frequent but bumpy · 7-day MA'},
                ]).sort_values('Count')

                dt_tab_map, dt_tab_cnt = st.tabs(['ADI vs. CV² Map', 'Pattern Counts'])
                with dt_tab_map:
                    sc_df = demand_df.dropna(subset=['ADI', 'CV2'])
                    fig_dt = px.scatter(
                        sc_df, x='ADI', y='CV2', color='Demand_type', color_discrete_map=pal,
                        hover_name='Product',
                        hover_data={'ABC': True, 'Zero_sale_days_%': True, 'Suggested_model': True},
                    )
                    fig_dt.update_traces(marker=dict(size=9, opacity=0.85, line=dict(width=1, color=SURFACE)))
                    fig_dt.add_vline(x=1.32, line_dash='dash', line_color='#a8a29e')
                    fig_dt.add_hline(y=0.49, line_dash='dash', line_color='#a8a29e')
                    if len(sc_df):
                        max_x = max(float(sc_df['ADI'].max()), 2.0)
                        max_y = max(float(sc_df['CV2'].max()), 0.7)
                        fig_dt.add_annotation(x=max_x * 0.96, y=0.05, text='Intermittent', showarrow=False, xanchor='right', font=dict(size=10, color=AMBER))
                        fig_dt.add_annotation(x=max_x * 0.96, y=max_y * 0.95, text='Lumpy', showarrow=False, xanchor='right', font=dict(size=10, color='#dc2626'))
                    style_fig(fig_dt, height=368, top=36)
                    fig_dt.update_layout(legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0, title=''))
                    st.plotly_chart(fig_dt, width='stretch', config=PLOT_CONFIG)

                with dt_tab_cnt:
                    fig_cnt = go.Figure(go.Bar(
                        x=dt_bar['Count'], y=dt_bar['Type'], orientation='h',
                        marker=dict(color=[pal[k] for k in dt_bar['Key']], cornerradius=6),
                        text=[f'{c} SKUs' for c in dt_bar['Count']],
                        textposition='outside', cliponaxis=False,
                        textfont=dict(color=chart_ink(), size=12, family='Inter'),
                        customdata=dt_bar['Note'],
                        hovertemplate='<b>%{y}</b>: %{x} products<br>%{customdata}<extra></extra>',
                    ))
                    style_fig(fig_cnt, height=368, top=18, bottom=14, right=84)
                    fig_cnt.update_layout(
                        xaxis=dict(title='Number of Products (SKUs)', range=[0, max(10, int(dt_bar['Count'].max()) * 1.32)]),
                        yaxis=dict(showgrid=False),
                    )
                    st.plotly_chart(fig_cnt, width='stretch', config=PLOT_CONFIG)
            else:
                st.info('`demand_types.csv` not found.')

    if abc_df is not None and demand_df is not None and not abc_df.empty and not demand_df.empty:
        with st.container(border=True):
            card_header('Inventory Classification Table', 'Filter by ABC tier to spot Class C slow-movers')
            merged = abc_df.merge(demand_df[['Product', 'ADI', 'CV2', 'Demand_type', 'Zero_sale_days_%']], on='Product', how='left')
            tier = st.segmented_control('ABC tier', ['All', 'Class A', 'Class B', 'Class C (Slow-Moving)'], default='All', label_visibility='collapsed') or 'All'
            if tier == 'Class A':
                view = merged[merged['ABC'] == 'A']
            elif tier == 'Class B':
                view = merged[merged['ABC'] == 'B']
            elif tier == 'Class C (Slow-Moving)':
                view = merged[(merged['ABC'] == 'C') & (merged['Demand_type'].isin(['intermittent', 'lumpy']))]
            else:
                view = merged
            max_share = float(merged['Share_%'].max()) if (len(merged) and merged['Share_%'].notna().any()) else 10.0
            inv_cfg = {
                'Units': st.column_config.NumberColumn('Units Sold', format='%d'),
                'Share_%': st.column_config.ProgressColumn('Store Share', format='%.1f%%', min_value=0, max_value=float(max(10.0, max_share))),
                'Cum_%': st.column_config.NumberColumn('Cum. Share', format='%.1f%%'),
                'Zero_sale_days_%': st.column_config.ProgressColumn('Zero-Sale Days', format='%.0f%%', min_value=0, max_value=100),
                'ADI': st.column_config.NumberColumn('ADI', format='%.2f'),
                'CV2': st.column_config.NumberColumn('CV²', format='%.2f'),
            }
            if 'Sales' in view.columns:
                inv_cfg['Sales'] = st.column_config.NumberColumn('Sales (₱)', format='₱%,.0f')
            st.dataframe(view, width='stretch', hide_index=True, height=360, column_config=inv_cfg)
