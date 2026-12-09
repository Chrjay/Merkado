"""Tab 1: Sales Overview & Time Patterns."""
from html import escape
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard_ui.components import (
    AMBER, BLUE, CLAY, INK, MUTED, PLOT_CONFIG, SURFACE, TEAL, TEAL_900, TEAL_MID, TEAL_SOFT,
    card_header, insight_banner, kpi_row, stat_strip, style_fig,
)
from dashboard_ui.data import PAYDAY_DAYS, DashboardContext


def render(ctx: DashboardContext) -> None:
    tl, open_df, raw_df = ctx.tl, ctx.open_df, ctx.raw_df
    if open_df is None or open_df.empty:
        st.info('Walang sales rows para sa napiling filter.' if tl else 'No sales rows match the active filters.')
        return

    n_open = int(open_df['Date'].nunique())
    total_sales = float(open_df['Sales'].sum()) if 'Sales' in open_df else 0.0
    total_units = int(open_df['Base_Qty'].sum())
    has_tx = 'Trans_ID' in open_df.columns and open_df['Trans_ID'].notna().any()
    n_tx = int(open_df['Trans_ID'].nunique()) if has_tx else len(open_df)
    has_profit = 'Profit' in open_df.columns
    total_profit = float(open_df['Profit'].sum()) if has_profit else 0.0
    margin_pct = (total_profit / total_sales * 100) if (has_profit and total_sales > 0) else 0.0
    n_skus = int(open_df['Product'].nunique())

    daily = (
        open_df.groupby('Date')
        .agg(
            Sales=('Sales', 'sum') if 'Sales' in open_df else ('Base_Qty', 'sum'),
            Units=('Base_Qty', 'sum'),
            Rainy=('Is_Rainy', 'max') if 'Is_Rainy' in open_df else ('Store_Open', lambda _: 0),
        )
        .reset_index()
        .sort_values('Date')
    )
    daily['MA7'] = daily['Sales'].rolling(7, min_periods=1).mean()
    daily['Payday'] = daily['Date'].dt.day.isin(PAYDAY_DAYS)

    daily['_ym'] = daily['Date'].dt.to_period('M')
    m_agg = daily.groupby('_ym').agg(Sum=('Sales', 'sum'), Days=('Date', 'count'), Avg=('Sales', 'mean'))
    if len(m_agg) >= 2:
        m1_idx, m2_idx = m_agg.index[-2], m_agg.index[-1]
        m1_name, m2_name = m1_idx.strftime('%b'), m2_idx.strftime('%b')
        m1_sum, m1_days, m1_avg = float(m_agg.loc[m1_idx, 'Sum']), int(m_agg.loc[m1_idx, 'Days']), float(m_agg.loc[m1_idx, 'Avg'])
        m2_sum, m2_days, m2_avg = float(m_agg.loc[m2_idx, 'Sum']), int(m_agg.loc[m2_idx, 'Days']), float(m_agg.loc[m2_idx, 'Avg'])
        mom_pct = (m2_avg - m1_avg) / max(m1_avg, 1) * 100
        mom_title = f'{m1_name} vs. {m2_name}'
        mom_head = f'{mom_pct:+.1f}% / day'
        mom_meta = f'{m1_name}: ₱{m1_sum:,.0f} ({m1_days}d · ₱{m1_avg:,.0f}/d)<br>{m2_name}: ₱{m2_sum:,.0f} ({m2_days}d · ₱{m2_avg:,.0f}/d)'
        mom_bar = min(100.0, max(12.0, m2_avg / max(m1_avg, m2_avg, 1) * 100))
    else:
        mid = max(1, len(daily) // 2)
        h1, h2 = daily.iloc[:mid], daily.iloc[mid:]
        h1_avg = float(h1['Sales'].mean()) if len(h1) else 0.0
        h2_avg = float(h2['Sales'].mean()) if len(h2) else h1_avg
        mom_pct = (h2_avg - h1_avg) / max(h1_avg, 1) * 100
        mom_title = 'Unang Hati vs. Ikalawang Hati' if tl else 'First Half vs. Second Half'
        mom_head = f'{mom_pct:+.1f}% / day'
        mom_meta = f'First {len(h1)}d: ₱{float(h1["Sales"].sum()):,.0f} (₱{h1_avg:,.0f}/d)<br>Next {len(h2)}d: ₱{float(h2["Sales"].sum()):,.0f} (₱{h2_avg:,.0f}/d)'
        mom_bar = min(100.0, max(12.0, h2_avg / max(h1_avg, h2_avg, 1) * 100))

    has_pay, has_reg = daily['Payday'].any(), (~daily['Payday']).any()
    pay_days_n, reg_days_n = int(daily['Payday'].sum()), int((~daily['Payday']).sum())
    pay_avg = float(daily.loc[daily['Payday'], 'Sales'].mean()) if has_pay else 0.0
    reg_avg = float(daily.loc[~daily['Payday'], 'Sales'].mean()) if has_reg else 0.0
    pay_lift = (pay_avg - reg_avg) / max(reg_avg, 1) * 100 if (has_pay and has_reg) else 0.0
    pay_title = 'Dagdag-Benta tuwing Payday' if tl else 'Payday Lift (15th / 30th)'
    pay_head = f'{pay_lift:+.1f}%' if (has_pay and has_reg) else f'₱{pay_avg:,.0f}/d'
    pay_meta = f'Paydays ({pay_days_n}d): ₱{pay_avg:,.0f} / day<br>Regular days ({reg_days_n}d): ₱{reg_avg:,.0f} / day'
    pay_bar = min(100.0, max(15.0, pay_avg / max(pay_avg, reg_avg, 1) * 100))

    n_rain = int((daily['Rainy'] == 1).sum())
    n_closed = 0
    if raw_df is not None and ctx.d_start is not None and ctx.d_end is not None:
        closed_mask = (raw_df['Store_Open'] == 0) & (raw_df['Date'] >= ctx.d_start) & (raw_df['Date'] <= ctx.d_end)
        n_closed = int(raw_df.loc[closed_mask, 'Date'].nunique())
    rain_title = 'Epekto ng Ulan & Sarado' if tl else 'Weather & Store Calendar'
    if n_rain > 0 and (daily['Rainy'] == 0).any():
        rain_avg = float(daily.loc[daily['Rainy'] == 1, 'Sales'].mean())
        dry_avg = float(daily.loc[daily['Rainy'] == 0, 'Sales'].mean())
        rain_diff = (rain_avg - dry_avg) / max(dry_avg, 1) * 100
        rain_head = f'{rain_diff:+.1f}% on rain'
        rain_meta = f'Rainy ({n_rain}d): ₱{rain_avg:,.0f}/d vs Dry: ₱{dry_avg:,.0f}/d<br>Closed store days logged: {n_closed}'
        rain_bar = min(100.0, max(15.0, rain_avg / max(dry_avg, rain_avg, 1) * 100))
    else:
        rain_head = f'{n_closed} closed d'
        rain_meta = f'Rainy open days: {n_rain}<br>Open operating days: {len(daily)}'
        rain_bar = min(100.0, len(daily) / max(len(daily) + n_closed, 1) * 100)

    top_cat_txt = ''
    if 'Category' in open_df.columns and open_df['Category'].notna().any():
        top_cat = open_df.groupby('Category')['Sales'].sum().idxmax()
        top_cat_txt = f' Top category: {escape(str(top_cat))}.'
    insight_banner(
        'KEY TAKEAWAY',
        f'Daily revenue averaged <b>₱{total_sales / max(n_open, 1):,.0f}/day</b> ({escape(mom_title)}: <b>{escape(mom_head)}</b>), '
        f'with <b>{escape(pay_head)}</b> surges on 15th/30th paydays.{top_cat_txt}',
        [f'{n_open} open days', f'{n_tx:,} trips'],
    )

    kpi_row([
        ('Kabuuang Benta' if tl else 'Total Sales', f'₱{total_sales:,.0f}', f'₱{total_sales / max(n_open, 1):,.0f} / open day', True),
        ('Tubò (Gross Profit)' if tl else 'Gross Profit', f'₱{total_profit:,.0f}' if has_profit else f'{n_skus:,} SKUs',
         f'{margin_pct:.1f}% retail margin' if has_profit else 'Active items sold', False),
        ('Mga Transaksyon' if tl else 'Transactions', f'{n_tx:,}', f'{n_tx / max(n_open, 1):.1f} trips / day', False),
        ('Avg Basket', f'₱{total_sales / max(n_tx, 1):,.2f}', f'{total_units / max(n_tx, 1):.1f} units / trip', False),
        ('Kabuuang Piraso' if tl else 'Total Units', f'{total_units:,}', f'{n_open} open days · {n_skus} SKUs', False),
    ])

    with st.container(border=True):
        card_header(
            'Araw-araw na Benta at 7-Day Average' if tl else 'Daily Sales & 7-Day Trend',
            'Naka-highlight ang mga payday at maulang araw' if tl else 'Payday window (diamonds) and rainy days (blue rings) highlighted',
        )
        fig_ts = go.Figure()
        fig_ts.add_trace(go.Bar(
            x=daily['Date'], y=daily['Sales'],
            name='Daily Sales', marker=dict(color=TEAL_SOFT, cornerradius=4),
            hovertemplate='%{x|%b %d (%a)}<br>Sales: ₱%{y:,.0f}<extra></extra>',
        ))
        fig_ts.add_trace(go.Scatter(
            x=daily['Date'], y=daily['MA7'],
            name='7-Day Avg', line=dict(color=TEAL_900, width=2.8),
            hovertemplate='%{x|%b %d}<br>7-day avg: ₱%{y:,.0f}<extra></extra>',
        ))
        pay_pts = daily[daily['Payday']]
        fig_ts.add_trace(go.Scatter(
            x=pay_pts['Date'], y=pay_pts['Sales'],
            mode='markers', name='Payday',
            marker=dict(color=CLAY, size=8, symbol='diamond', line=dict(color=SURFACE, width=1.2)),
            hovertemplate='%{x|%b %d} · Payday<br>Sales: ₱%{y:,.0f}<extra></extra>',
        ))
        rain_pts = daily[daily['Rainy'] == 1]
        if len(rain_pts):
            fig_ts.add_trace(go.Scatter(
                x=rain_pts['Date'], y=rain_pts['Sales'],
                mode='markers', name='Rainy Day',
                marker=dict(color=SURFACE, size=8, line=dict(color=BLUE, width=2.2)),
                hovertemplate='%{x|%b %d} · Rainy<br>Sales: ₱%{y:,.0f}<extra></extra>',
            ))
        style_fig(fig_ts, height=330, top=38)
        fig_ts.update_layout(
            yaxis_title='PHP (₱)',
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1.0, font=dict(size=11)),
        )
        st.plotly_chart(fig_ts, width='stretch', config=PLOT_CONFIG)

        stat_strip([
            (mom_title, mom_head, mom_meta, TEAL, TEAL, mom_bar),
            (pay_title, pay_head, pay_meta, AMBER, CLAY, pay_bar),
            (rain_title, rain_head, rain_meta, BLUE, MUTED, rain_bar),
        ])

    col_l, col_m, col_r = st.columns([1.15, 0.95, 1.15])

    with col_l:
        with st.container(border=True):
            card_header('Benta bawat Araw' if tl else 'Sales by Weekday', 'Average PHP per open day')
            dow_order = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
            daily['Day'] = daily['Date'].dt.strftime('%a')
            dow = daily.groupby('Day')['Sales'].mean().reindex(dow_order).fillna(0).reset_index()
            fig_dow = go.Figure(go.Bar(
                x=dow['Day'], y=dow['Sales'],
                marker=dict(color=[TEAL if d in ('Sat', 'Sun') else '#7cc4bc' for d in dow['Day']], cornerradius=6),
                text=[f'₱{v:,.0f}' for v in dow['Sales']],
                textposition='outside', cliponaxis=False,
                textfont=dict(color=INK, size=10, family='Inter'),
                hovertemplate='%{x}: ₱%{y:,.0f} avg<extra></extra>',
            ))
            style_fig(fig_dow, height=268, top=20)
            fig_dow.update_layout(yaxis=dict(title='PHP (₱)', range=[0, float(dow['Sales'].max()) * 1.18]))
            st.plotly_chart(fig_dow, width='stretch', config=PLOT_CONFIG)

    with col_m:
        with st.container(border=True):
            card_header('Paraan ng Bayad' if tl else 'Payment Mix', 'Share of total revenue')
            if 'PaymentType' in open_df.columns:
                pay = open_df.groupby('PaymentType')['Sales'].sum().reset_index()
                fig_pay = px.pie(
                    pay, names='PaymentType', values='Sales', hole=0.58,
                    color='PaymentType', color_discrete_map={'Cash': TEAL, 'GCash': '#0284c7', 'Utang': CLAY},
                )
                fig_pay.update_traces(
                    textposition='inside', textinfo='percent',
                    textfont=dict(color=SURFACE, size=12, family='Inter'),
                    hovertemplate='%{label}: ₱%{value:,.0f} (%{percent})<extra></extra>',
                )
                fig_pay.update_layout(
                    height=268, margin=dict(l=4, r=4, t=10, b=36),
                    paper_bgcolor='rgba(0,0,0,0)',
                    font=dict(family='Inter, system-ui, sans-serif', size=11),
                    legend=dict(orientation='h', yanchor='top', y=-0.04, xanchor='center', x=0.5),
                    annotations=[dict(text=f'<b>₱{total_sales/1000:.1f}k</b>', x=0.5, y=0.5, font_size=15, showarrow=False, font_color=INK)],
                )
                st.plotly_chart(fig_pay, width='stretch', config=PLOT_CONFIG)
                day_num = open_df['Date'].dt.day
                pdp_df = open_df[day_num.isin({10, 11, 12, 13, 25, 26, 27, 28})]
                pay_df = open_df[day_num.isin(PAYDAY_DAYS)]
                if len(pdp_df) and len(pay_df):
                    u_pdp = (pdp_df['PaymentType'] == 'Utang').mean() * 100
                    u_pay = (pay_df['PaymentType'] == 'Utang').mean() * 100
                    st.markdown(
                        f'<div class="bundle-meta" style="margin-top:4px;">'
                        f'<span class="chip-tag">Petsa de Peligro Utang: <b>{u_pdp:.0f}%</b></span>'
                        f'<span class="chip-tag teal">Payday Utang: <b>{u_pay:.0f}%</b></span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.caption('No PaymentType column.')

    with col_r:
        with st.container(border=True):
            if 'Time' in open_df.columns and open_df['Time'].notna().any():
                card_header('Benta ayon sa Oras' if tl else 'Sales by Time of Day', 'Morning, midday, afternoon & evening')
                hr = pd.to_datetime(open_df['Time'].astype(str), format='mixed', errors='coerce').dt.hour
                dp = pd.cut(hr, [-1, 10, 14, 17, 24], labels=['Morning', 'Midday', 'Afternoon', 'Evening'])
                td = open_df.groupby(dp, observed=False)['Sales'].sum().reset_index()
                td.columns = ['Daypart', 'Sales']
                fig_dp = go.Figure(go.Bar(
                    x=td['Daypart'], y=td['Sales'],
                    marker=dict(color=[TEAL, '#7cc4bc', TEAL_MID, '#5ea8a0'], cornerradius=6),
                    text=[f'₱{v/1000:.1f}k' if v >= 1000 else f'₱{v:,.0f}' for v in td['Sales']],
                    textposition='outside', cliponaxis=False,
                    textfont=dict(color=INK, size=10, family='Inter'),
                    hovertemplate='%{x}: ₱%{y:,.0f}<extra></extra>',
                ))
                style_fig(fig_dp, height=268, top=20)
                fig_dp.update_layout(yaxis=dict(title='PHP (₱)', range=[0, max(10.0, float(td['Sales'].max())) * 1.18]))
                st.plotly_chart(fig_dp, width='stretch', config=PLOT_CONFIG)
            else:
                card_header('Top Products', 'By total revenue')
                top_p = open_df.groupby('Product')['Sales'].sum().nlargest(6).sort_values().reset_index()
                fig_tp = go.Figure(go.Bar(x=top_p['Sales'], y=top_p['Product'], orientation='h', marker=dict(color=TEAL, cornerradius=5)))
                style_fig(fig_tp, height=260, top=10)
                st.plotly_chart(fig_tp, width='stretch', config=PLOT_CONFIG)

    if 'Category' in open_df.columns:
        with st.container(border=True):
            card_header('Benta ayon sa Kategorya' if tl else 'Revenue by Category', 'Ranked from highest to lowest total sales')
            cat_s = open_df.groupby('Category').agg(Sales=('Sales', 'sum'), Units=('Base_Qty', 'sum')).sort_values('Sales').reset_index()
            fig_cat = go.Figure(go.Bar(
                x=cat_s['Sales'], y=cat_s['Category'], orientation='h',
                marker=dict(color=TEAL, cornerradius=5),
                customdata=cat_s['Units'],
                hovertemplate='%{y}<br>Sales: ₱%{x:,.0f} · %{customdata:,} units<extra></extra>',
            ))
            style_fig(fig_cat, height=max(260, len(cat_s) * 28 + 50), top=8)
            fig_cat.update_layout(xaxis_title='PHP (₱)', yaxis=dict(showgrid=False))
            st.plotly_chart(fig_cat, width='stretch', config=PLOT_CONFIG)
