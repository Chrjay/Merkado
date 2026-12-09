"""Tab 3: Market Basket Analysis (Apriori + Fisher's Exact Test)."""
from html import escape
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard_ui.components import CLAY, PLOT_CONFIG, TEAL, card_header, insight_banner, style_fig
from dashboard_ui.data import DashboardContext


def render(ctx: DashboardContext) -> None:
    tl, pairs_df, rules_df, open_df = ctx.tl, ctx.pairs_df, ctx.rules_df, ctx.open_df
    mb_src = pairs_df if pairs_df is not None else rules_df
    if mb_src is None or mb_src.empty:
        st.info('No Apriori rules found in this output folder.')
        return

    sig_src = mb_src[mb_src['significant'] == True]  # noqa: E712
    if len(sig_src):
        best_mb = sig_src.iloc[0]
        mb_headline = (
            f'<b>{len(sig_src)} statistically validated bundles</b> (Fisher p &lt; 0.05); '
            f'strongest pull: <b>{escape(str(best_mb["antecedents"]))} + {escape(str(best_mb["consequents"]))}</b> '
            f'at <b>{best_mb["lift"]:.2f}× lift</b> ({int(best_mb["baskets"])} trips).'
        )
    else:
        mb_headline = f'Found <b>{len(mb_src)} candidate co-occurring pairs</b> across multi-item trips.'

    mb_pills = [f'{len(mb_src)} total rules']
    if open_df is not None and 'Trans_ID' in open_df.columns and open_df['Trans_ID'].notna().any():
        avg_items = len(open_df) / max(int(open_df['Trans_ID'].nunique()), 1)
        mb_pills.append(f'{avg_items:.1f} lines / trip')
    insight_banner('KEY TAKEAWAY', mb_headline, mb_pills)

    with st.container(border=True):
        card_header('Market Basket Controls', 'Filter Apriori rules by Fisher significance, lift, and basket count')
        f1, f2, f3, f4 = st.columns([1.2, 0.9, 1.1, 1.1])
        both = pairs_df is not None and rules_df is not None
        view_mode = f1.segmented_control('View', ['Unique Pairs', 'All Directions'] if both else ['Rules'], default='Unique Pairs' if both else 'Rules')
        base_rules = (pairs_df if view_mode == 'Unique Pairs' else rules_df).copy()
        sig_only = f2.toggle('Fisher p < 0.05 only', value=True)
        min_lift = f3.slider('Min Lift', 1.0, float(max(2.0, round(base_rules['lift'].max(), 1))), 1.0, 0.2)
        min_bask = f4.slider('Min Baskets', 1, int(max(5, base_rules['baskets'].max())), 5, 1)

    filt = base_rules[(base_rules['lift'] >= min_lift) & (base_rules['baskets'] >= min_bask)]
    if sig_only:
        filt = filt[filt['significant'] == True]  # noqa: E712

    if filt.empty:
        st.warning('No rules match these thresholds. Try lowering Min Lift or Min Baskets.')
        return

    filt = filt.copy()
    filt['Pair'] = filt['antecedents'] + '  ↔  ' + filt['consequents']

    with st.container(border=True):
        card_header(
            'Mungkahing Bundle / Magkatabi' if tl else 'Top Bundle & Shelf Pairings',
            f'Showing top recommendations from {len(filt)} matching pairs',
        )
        cards_html = []
        for rank_idx, (_, r) in enumerate(filt.head(4).iterrows(), start=1):
            cards_html.append(
                f'<div class="bundle-card">'
                f'<div class="bundle-top">'
                f'<span class="bundle-rank">{rank_idx:02d}</span>'
                f'<div class="bundle-pair">{escape(str(r["antecedents"]))}<span class="bundle-plus">+</span>{escape(str(r["consequents"]))}</div>'
                f'</div>'
                f'<div class="bundle-meta">'
                f'<span class="chip-tag teal">{r["lift"]:.2f}× lift</span>'
                f'<span class="chip-tag">{int(r["baskets"])} baskets</span>'
                f'<span class="chip-tag">conf {r["confidence"]*100:.0f}%</span>'
                f'<span class="chip-tag mono">p = {r["fisher_p"]:.3f}</span>'
                f'</div></div>'
            )
        st.markdown(f'<div class="bundle-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)

    with st.container(border=True):
        card_header('Baskets vs. Lift', 'Bubble size reflects rule confidence; dashed line = chance (lift 1.0)')
        fig_mb = px.scatter(
            filt, x='baskets', y='lift', size='confidence',
            color='significant', color_discrete_map={True: TEAL, False: '#94a3b8'},
            hover_name='Pair',
            hover_data={'support': ':.3f', 'confidence': ':.2f', 'lift': ':.2f', 'fisher_p': ':.4f', 'baskets': True},
        )
        fig_mb.add_hline(y=1.0, line_dash='dash', line_color='#a8a29e')
        style_fig(fig_mb, height=340, top=28)
        fig_mb.update_layout(
            xaxis_title='Co-occurring Baskets', yaxis_title='Lift (× chance)',
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0, title='Significant'),
        )
        st.plotly_chart(fig_mb, width='stretch', config=PLOT_CONFIG)

    with st.container(border=True):
        card_header('All Matching Rules', 'Sorted by statistical significance and lift')
        mb_cfg = {
            'baskets': st.column_config.NumberColumn('Baskets', format='%d'),
            'support': st.column_config.NumberColumn('Support', format='%.3f'),
            'confidence': st.column_config.ProgressColumn('Confidence', format='%.2f', min_value=0, max_value=1.0),
            'lift': st.column_config.NumberColumn('Lift', format='%.2f×'),
            'fisher_p': st.column_config.NumberColumn('Fisher p', format='%.4f'),
        }
        st.dataframe(
            filt[['antecedents', 'consequents', 'baskets', 'support', 'confidence', 'lift', 'fisher_p', 'significant']],
            width='stretch', hide_index=True, column_config=mb_cfg,
        )

    with st.container(border=True):
        card_header(
            'Threshold Sensitivity Analysis',
            'How surviving rule count varies across Min Baskets (Fisher p < 0.05 filter vs. unfiltered lift)',
        )
        max_b_sweep = max(12, min(40, int(base_rules['baskets'].max()) + 2))
        b_grid = list(range(3, max_b_sweep + 1))
        sens_mb = pd.DataFrame({
            'Min_Baskets': b_grid,
            'All_Lift': [int(((base_rules['baskets'] >= b) & (base_rules['lift'] >= min_lift)).sum()) for b in b_grid],
            'Fisher_Sig': [int(((base_rules['baskets'] >= b) & (base_rules['lift'] >= min_lift) & (base_rules['significant'] == True)).sum()) for b in b_grid],  # noqa: E712
        })
        fig_sens_mb = go.Figure()
        fig_sens_mb.add_trace(go.Scatter(
            x=sens_mb['Min_Baskets'], y=sens_mb['All_Lift'],
            mode='lines+markers', name=f'All pairs (Lift ≥ {min_lift:.1f})',
            line=dict(color='#94a3b8', width=2, dash='dash'), marker=dict(size=5),
            hovertemplate='Min Baskets ≥ %{x}: %{y} rules<extra></extra>',
        ))
        fig_sens_mb.add_trace(go.Scatter(
            x=sens_mb['Min_Baskets'], y=sens_mb['Fisher_Sig'],
            mode='lines+markers', name='Fisher validated (p < 0.05)',
            line=dict(color=TEAL, width=2.8), marker=dict(size=6),
            hovertemplate='Min Baskets ≥ %{x}: %{y} validated rules<extra></extra>',
        ))
        fig_sens_mb.add_vline(x=min_bask, line_dash='dot', line_color=CLAY, annotation_text=f'Active ({min_bask})', annotation_position='top right')
        style_fig(fig_sens_mb, height=250, top=32, bottom=16)
        fig_sens_mb.update_layout(
            xaxis_title='Min Co-occurring Baskets Threshold', yaxis_title='Surviving Rules',
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0),
        )
        st.plotly_chart(fig_sens_mb, width='stretch', config=PLOT_CONFIG)
