"""Tab 1: Sales Overview & Time Patterns."""
import calendar
import datetime as dt
from html import escape
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard_ui.components import (
    AMBER, BLUE, CLAY, PLOT_CONFIG, SURFACE, TEAL, TEAL_900, TEAL_MID, TEAL_SOFT,
    card_header, chart_ink, chart_muted, insight_banner, kpi_row, stat_strip, style_fig,
)
from dashboard_ui.data import PAYDAY_DAYS, DashboardContext


def render(ctx: DashboardContext) -> None:
    tl, open_df, raw_df = ctx.tl, ctx.open_df, ctx.raw_df
    if open_df is None or open_df.empty:
        closed_note = ''
        if raw_df is not None and ctx.d_start is not None and ctx.d_end is not None and 'Store_Open' in raw_df.columns:
            c_mask = (raw_df['Store_Open'] == 0) & (raw_df['Date'] >= ctx.d_start) & (raw_df['Date'] <= ctx.d_end)
            n_cl = int(raw_df.loc[c_mask, 'Date'].nunique())
            if n_cl > 0:
                closed_note = (
                    f' ({n_cl} saradong araw sa napiling petsa)' if tl else f' ({n_cl} closed store day{"s" if n_cl != 1 else ""} logged in selected range)'
                )
        st.info(
            f'Walang sales rows para sa napiling filter{closed_note}.'
            if tl
            else f'No sales rows match the active filters{closed_note}.'
        )
        return

    sales_col = 'Sales' if 'Sales' in open_df.columns else 'Base_Qty'
    has_peso = sales_col == 'Sales'
    n_open = int(open_df['Date'].nunique())
    total_sales = float(open_df[sales_col].sum())
    total_units = int(round(float(open_df['Base_Qty'].sum())))
    has_tx = 'Trans_ID' in open_df.columns and open_df['Trans_ID'].notna().any()
    n_tx = int(open_df['Trans_ID'].nunique()) if has_tx else len(open_df)
    has_profit = 'Profit' in open_df.columns
    total_profit = float(open_df['Profit'].sum()) if has_profit else 0.0
    margin_pct = (total_profit / total_sales * 100) if (has_profit and total_sales > 0) else 0.0
    valid_prods = open_df['Product'].dropna()
    n_skus = int(valid_prods[valid_prods.astype(str).str.strip() != ''].nunique())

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
    if has_pay and has_reg:
        pay_head = f'{pay_lift:+.1f}%'
    elif has_pay:
        pay_head = f'₱{pay_avg:,.0f}/d'
    else:
        pay_head = 'Walang payday' if tl else 'No paydays'
    pay_meta = f'Paydays ({pay_days_n}d): ₱{pay_avg:,.0f} / day<br>Regular days ({reg_days_n}d): ₱{reg_avg:,.0f} / day'
    pay_bar = min(100.0, max(15.0, pay_avg / max(pay_avg, reg_avg, 1) * 100)) if has_pay else 12.0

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
        cat_totals = open_df.groupby('Category')[sales_col].sum()
        if len(cat_totals):
            top_cat = cat_totals.idxmax()
            top_cat_txt = f' Top category: {escape(str(top_cat))}.'
    if has_pay and has_reg:
        pay_clause = f', with <b>{escape(pay_head)}</b> surges on 15th/30th paydays.'
    elif has_pay:
        pay_clause = ' (selected range falls inside the payday window).'
    else:
        pay_clause = '.'
    insight_banner(
        'KEY TAKEAWAY',
        f'Daily revenue averaged <b>₱{total_sales / max(n_open, 1):,.0f}/day</b> ({escape(mom_title)}: <b>{escape(mom_head)}</b>)'
        f'{pay_clause}{top_cat_txt}',
        [f'{n_open} open days', f'{n_tx:,} trips'],
    )

    kpi_row([
        ('Kabuuang Benta' if tl else 'Total Sales', f'₱{total_sales:,.0f}', f'₱{total_sales / max(n_open, 1):,.0f} / open day', True),
        (('Tubò (Gross Profit)' if tl else 'Gross Profit') if has_profit else ('Mga Aktibong SKU' if tl else 'Active SKUs'),
         f'₱{total_profit:,.0f}' if has_profit else f'{n_skus:,} SKUs',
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
            (rain_title, rain_head, rain_meta, BLUE, chart_muted(), rain_bar),
        ])

    _render_monthly_breakdown(ctx, open_df, raw_df, has_tx, has_profit)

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
                textfont=dict(color=chart_ink(), size=10, family='Inter'),
                hovertemplate='%{x}: ₱%{y:,.0f} avg<extra></extra>',
            ))
            style_fig(fig_dow, height=268, top=20)
            fig_dow.update_layout(yaxis=dict(title='PHP (₱)' if has_peso else 'Units', range=[0, max(10.0, float(dow['Sales'].max())) * 1.18]))
            st.plotly_chart(fig_dow, width='stretch', config=PLOT_CONFIG)

    with col_m:
        with st.container(border=True):
            card_header('Paraan ng Bayad' if tl else 'Payment Mix', 'Share of total revenue')
            if 'PaymentType' in open_df.columns and open_df['PaymentType'].notna().any():
                pay = open_df.groupby('PaymentType')[sales_col].sum().reset_index()
                pay.columns = ['PaymentType', 'Sales']
                if float(pay['Sales'].sum()) > 0:
                    fig_pay = px.pie(
                        pay, names='PaymentType', values='Sales', hole=0.58,
                        color='PaymentType', color_discrete_map={'Cash': TEAL, 'GCash': '#0284c7', 'Utang': CLAY},
                    )
                    fig_pay.update_traces(
                        textposition='inside', textinfo='percent',
                        textfont=dict(color=SURFACE, size=12, family='Inter'),
                        hovertemplate='%{label}: ₱%{value:,.0f} (%{percent})<extra></extra>',
                    )
                    center_lbl = f'<b>₱{total_sales/1000:.1f}k</b>' if total_sales >= 1000 else f'<b>₱{total_sales:,.0f}</b>'
                    fig_pay.update_layout(
                        height=228, margin=dict(l=4, r=4, t=6, b=28),
                        paper_bgcolor='rgba(0,0,0,0)',
                        font=dict(family='Inter, system-ui, sans-serif', color=chart_ink(), size=11),
                        legend=dict(orientation='h', yanchor='top', y=-0.04, xanchor='center', x=0.5),
                        annotations=[dict(text=center_lbl, x=0.5, y=0.5, font_size=15, showarrow=False, font_color=chart_ink())],
                    )
                    st.plotly_chart(fig_pay, width='stretch', config=PLOT_CONFIG)
                else:
                    st.caption('No revenue recorded for payment mix.')
                day_num = open_df['Date'].dt.day
                pdp_df = open_df[day_num.isin({10, 11, 12, 13, 25, 26, 27, 28})]
                pay_df = open_df[day_num.isin(PAYDAY_DAYS)]
                if len(pdp_df) and len(pay_df):
                    u_pdp = (pdp_df['PaymentType'] == 'Utang').mean() * 100
                    u_pay = (pay_df['PaymentType'] == 'Utang').mean() * 100
                    st.markdown(
                        f'<div class="bundle-meta" style="margin:6px 0 10px 0; justify-content:center; gap:8px; flex-wrap:wrap;">'
                        f'<span class="chip-tag">Petsa de Peligro Utang: <b>{u_pdp:.0f}%</b></span>'
                        f'<span class="chip-tag teal">Payday Utang: <b>{u_pay:.0f}%</b></span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.caption('No PaymentType column.')

    with col_r:
        with st.container(border=True):
            hr = (
                pd.to_datetime(open_df['Time'].astype(str), format='mixed', errors='coerce').dt.hour
                if ('Time' in open_df.columns and open_df['Time'].notna().any())
                else pd.Series(dtype=float)
            )
            if len(hr) and hr.notna().any():
                card_header('Benta ayon sa Oras' if tl else 'Sales by Time of Day', 'Morning, midday, afternoon & evening')
                dp = pd.cut(hr, [-1, 10, 14, 17, 24], labels=['Morning', 'Midday', 'Afternoon', 'Evening'])
                td = open_df.groupby(dp, observed=False)[sales_col].sum().reset_index()
                td.columns = ['Daypart', 'Sales']
                fig_dp = go.Figure(go.Bar(
                    x=td['Daypart'], y=td['Sales'],
                    marker=dict(color=[TEAL, '#7cc4bc', TEAL_MID, '#5ea8a0'], cornerradius=6),
                    text=[f'₱{v/1000:.1f}k' if v >= 1000 else f'₱{v:,.0f}' for v in td['Sales']],
                    textposition='outside', cliponaxis=False,
                    textfont=dict(color=chart_ink(), size=10, family='Inter'),
                    hovertemplate='%{x}: ₱%{y:,.0f}<extra></extra>',
                ))
                style_fig(fig_dp, height=268, top=20)
                fig_dp.update_layout(yaxis=dict(title='PHP (₱)' if has_peso else 'Units', range=[0, max(10.0, float(td['Sales'].max())) * 1.18]))
                st.plotly_chart(fig_dp, width='stretch', config=PLOT_CONFIG)
            else:
                card_header('Top Products', 'By total revenue')
                top_p = open_df.groupby('Product')[sales_col].sum().nlargest(6).sort_values().reset_index()
                top_p.columns = ['Product', 'Sales']
                fig_tp = go.Figure(go.Bar(x=top_p['Sales'], y=top_p['Product'], orientation='h', marker=dict(color=TEAL, cornerradius=5)))
                style_fig(fig_tp, height=260, top=10)
                st.plotly_chart(fig_tp, width='stretch', config=PLOT_CONFIG)

    if 'Category' in open_df.columns and open_df['Category'].notna().any():
        with st.container(border=True):
            card_header('Benta ayon sa Kategorya' if tl else 'Revenue by Category', 'Ranked from highest to lowest total sales')
            cat_s = open_df.groupby('Category').agg(Sales=(sales_col, 'sum'), Units=('Base_Qty', 'sum')).sort_values('Sales').reset_index()
            if len(cat_s):
                fig_cat = go.Figure(go.Bar(
                    x=cat_s['Sales'], y=cat_s['Category'], orientation='h',
                    marker=dict(color=TEAL, cornerradius=5),
                    customdata=cat_s['Units'],
                    hovertemplate='%{y}<br>Sales: ₱%{x:,.0f} · %{customdata:,} units<extra></extra>',
                ))
                style_fig(fig_cat, height=max(260, len(cat_s) * 28 + 50), top=8)
                fig_cat.update_layout(xaxis_title='PHP (₱)' if has_peso else 'Units', yaxis=dict(showgrid=False))
                st.plotly_chart(fig_cat, width='stretch', config=PLOT_CONFIG)


def _render_monthly_breakdown(
    ctx: DashboardContext,
    open_df: pd.DataFrame,
    raw_df: pd.DataFrame | None,
    has_tx: bool,
    has_profit: bool,
) -> None:
    tl = ctx.tl
    d_start = (ctx.d_start if ctx.d_start is not None else open_df['Date'].min()).date()
    d_end = (ctx.d_end if ctx.d_end is not None else open_df['Date'].max()).date()

    # Store-level calendar facts (from raw_df within active date range so category/payment filters don't turn open days into "unlogged")
    src = raw_df if raw_df is not None else open_df
    src_in = src[(src['Date'].dt.date >= d_start) & (src['Date'].dt.date <= d_end)]
    closed_dates: set[dt.date] = set(src_in.loc[src_in['Store_Open'] == 0, 'Date'].dt.date.unique())
    logged_open_dates: set[dt.date] = set(src_in.loc[src_in['Store_Open'] != 0, 'Date'].dt.date.unique()) - closed_dates
    rainy_dates: set[dt.date] = (
        set(src_in.loc[(src_in['Store_Open'] != 0) & (src_in['Is_Rainy'] == 1), 'Date'].dt.date.unique())
        if 'Is_Rainy' in src_in.columns
        else set()
    )

    # Filtered daily metrics (respects Category / Payment filters)
    day_sales_map: dict[dt.date, float] = {}
    day_trips_map: dict[dt.date, int] = {}
    day_units_map: dict[dt.date, int] = {}
    sales_col = 'Sales' if 'Sales' in open_df.columns else 'Base_Qty'
    for d_ts, grp in open_df.groupby('Date'):
        d_key = d_ts.date()
        day_sales_map[d_key] = float(grp[sales_col].sum())
        day_trips_map[d_key] = int(grp['Trans_ID'].nunique()) if has_tx else len(grp)
        day_units_map[d_key] = int(grp['Base_Qty'].sum())

    # Enumerate all (year, month) periods spanned by [d_start, d_end]
    months: list[tuple[int, int]] = []
    cur_y, cur_m = d_start.year, d_start.month
    while (cur_y, cur_m) <= (d_end.year, d_end.month):
        months.append((cur_y, cur_m))
        cur_y, cur_m = (cur_y + 1, 1) if cur_m == 12 else (cur_y, cur_m + 1)
    if not months:
        return

    # Build monthly statistics table
    m_rows = []
    for y, m in months:
        ndays = calendar.monthrange(y, m)[1]
        in_range = [dt.date(y, m, d) for d in range(1, ndays + 1) if d_start <= dt.date(y, m, d) <= d_end]
        n_open_m = sum(1 for d in in_range if d in logged_open_dates)
        n_closed_m = sum(1 for d in in_range if d in closed_dates)
        n_unlogged_m = len(in_range) - n_open_m - n_closed_m
        cov_pct = (n_open_m + n_closed_m) / max(len(in_range), 1) * 100.0

        m_slice = open_df[(open_df['Date'].dt.year == y) & (open_df['Date'].dt.month == m)]
        m_sales = float(m_slice[sales_col].sum()) if len(m_slice) else 0.0
        m_units = int(m_slice['Base_Qty'].sum()) if len(m_slice) else 0
        m_tx = int(m_slice['Trans_ID'].nunique()) if (has_tx and len(m_slice)) else len(m_slice)
        row_d = {
            'Month': dt.date(y, m, 1).strftime('%b %Y'),
            'Total Sales': m_sales,
            'Avg / Open Day': m_sales / max(n_open_m, 1),
            'Transactions': m_tx,
            'Avg Basket': m_sales / max(m_tx, 1),
            'Units': m_units,
            'Open Logged': n_open_m,
            'Closed': n_closed_m,
            'Unlogged': n_unlogged_m,
            'Coverage_%': cov_pct,
        }
        if has_profit:
            m_prof = float(m_slice['Profit'].sum()) if len(m_slice) else 0.0
            row_d['Profit'] = m_prof
            row_d['Margin_%'] = (m_prof / m_sales * 100.0) if m_sales > 0 else 0.0
        m_rows.append(row_d)

    m_df = pd.DataFrame(m_rows)

    with st.container(border=True):
        card_header(
            'Buwanang Estadistika at Kalendaryo ng Tala' if tl else 'Monthly Statistics & Logging Calendar',
            'Ipinapakita bawat buwan ang benta, mga araw na may aktwal na tala, sarado, at kulang na araw.'
            if tl
            else 'Per-month performance plus day-by-day audit of logged open days, closed days, and unlogged gaps.',
        )

        col_order = ['Month', 'Total Sales', 'Avg / Open Day']
        if has_profit:
            col_order += ['Profit', 'Margin_%']
        col_order += ['Transactions', 'Avg Basket', 'Units', 'Open Logged', 'Closed', 'Unlogged', 'Coverage_%']

        m_cfg = {
            'Total Sales': st.column_config.NumberColumn('Total Sales' if not tl else 'Kabuuang Benta', format='₱%,.0f'),
            'Avg / Open Day': st.column_config.NumberColumn('Avg / Open Day', format='₱%,.0f'),
            'Profit': st.column_config.NumberColumn('Gross Profit', format='₱%,.0f'),
            'Margin_%': st.column_config.NumberColumn('Margin', format='%.1f%%'),
            'Transactions': st.column_config.NumberColumn('Trips', format='%d'),
            'Avg Basket': st.column_config.NumberColumn('Avg Basket', format='₱%,.2f'),
            'Units': st.column_config.NumberColumn('Units', format='%d'),
            'Open Logged': st.column_config.NumberColumn('Open Logged' if not tl else 'Bukas (May Tala)', format='%d d'),
            'Closed': st.column_config.NumberColumn('Closed' if not tl else 'Sarado', format='%d d'),
            'Unlogged': st.column_config.NumberColumn('Unlogged' if not tl else 'Walang Tala', format='%d d'),
            'Coverage_%': st.column_config.ProgressColumn('Logged Coverage', format='%.1f%%', min_value=0, max_value=100),
        }
        st.dataframe(m_df[col_order], width='stretch', hide_index=True, column_config=m_cfg)

        # Year + Month controls (aligned same-height segmented pills) + color-scale selector
        years = sorted({y for y, _ in months})
        year_labels = [str(y) for y in years]
        c_yr, c_mo, c_sc = st.columns([0.75, 1.55, 1.15])
        with c_yr:
            st.markdown(f'<div class="sb-label" style="margin:0 0 6px 0;">{"Taon" if tl else "Year"}</div>', unsafe_allow_html=True)
            if len(year_labels) <= 5:
                sel_y_str = st.segmented_control(
                    'Year',
                    year_labels,
                    default=year_labels[-1],
                    label_visibility='collapsed',
                    key=f'monthly_cal_yr_{ctx.selected_run}_{d_start}_{d_end}',
                ) or year_labels[-1]
                sel_y = int(sel_y_str)
            else:
                sel_y = st.selectbox(
                    'Year',
                    years,
                    index=len(years) - 1,
                    label_visibility='collapsed',
                    key=f'monthly_cal_yr_{ctx.selected_run}_{d_start}_{d_end}',
                )
        yr_months = [m for y, m in months if y == sel_y]
        yr_month_labels = [dt.date(sel_y, m, 1).strftime('%b') for m in yr_months]
        with c_mo:
            st.markdown(f'<div class="sb-label" style="margin:0 0 6px 0;">{"Buwan" if tl else "Month"}</div>', unsafe_allow_html=True)
            sel_m_short = st.segmented_control(
                'Month',
                yr_month_labels,
                default=yr_month_labels[-1],
                label_visibility='collapsed',
                key=f'monthly_cal_mo_{ctx.selected_run}_{sel_y}_{d_start}_{d_end}',
            ) or yr_month_labels[-1]
        with c_sc:
            scale_opts = ['Buwan na ito', 'Lahat ng buwan'] if tl else ['This month', 'All months']
            st.markdown(f'<div class="sb-label" style="margin:0 0 6px 0;">{"Sukatan ng Kulay" if tl else "Color Scale"}</div>', unsafe_allow_html=True)
            scale_mode = st.segmented_control(
                'Color scale',
                scale_opts,
                default=scale_opts[0],
                label_visibility='collapsed',
                key=f'monthly_cal_sc_{ctx.selected_run}_{"tl" if tl else "en"}',
            ) or scale_opts[0]

        if sel_m_short not in yr_month_labels:
            sel_m_short = yr_month_labels[-1]
        sel_m = yr_months[yr_month_labels.index(sel_m_short)]
        sel_label = dt.date(sel_y, sel_m, 1).strftime('%b %Y')
        sel_idx = months.index((sel_y, sel_m))
        sel_row = m_rows[sel_idx]

        # Selected-month summary chips + legend
        unlogged_chip = (
            f'<span class="chip-tag warn">{sel_row["Unlogged"]} {"walang tala" if tl else "unlogged"}</span>'
            if sel_row['Unlogged'] > 0
            else f'<span class="chip-tag teal">0 {"walang tala" if tl else "unlogged"}</span>'
        )
        st.markdown(
            f'<div class="bundle-meta" style="margin: 8px 0 4px 0;">'
            f'<span class="chip-tag teal">{sel_label} · {sel_row["Open Logged"]} {"araw may tala" if tl else "open days logged"}</span>'
            f'<span class="chip-tag">{sel_row["Closed"]} {"sarado" if tl else "closed"}</span>'
            f'{unlogged_chip}'
            f'<span class="chip-tag">₱{sel_row["Total Sales"]:,.0f} total · ₱{sel_row["Avg / Open Day"]:,.0f}/open day</span>'
            f'</div>'
            f'<div class="cal-legend">'
            f'<span class="cal-leg-item"><span class="cal-swatch open-lo"></span><span class="cal-swatch open-hi"></span>{"Bukas / May tala (mas madilim = mas mataas na benta)" if tl else "Logged open day (darker = higher sales)"}</span>'
            f'<span class="cal-leg-item"><span class="cal-swatch closed"></span>{"Sarado (Store_Open = 0)" if tl else "Closed (marked closed)"}</span>'
            f'<span class="cal-leg-item"><span class="cal-swatch unlogged"></span>{"Walang tala (missing day)" if tl else "Unlogged / missing day"}</span>'
            f'<span class="cal-leg-item"><span class="cal-tag pay">PAY</span>Payday · <span class="cal-tag rain">RAIN</span>{"Maulan" if tl else "Rainy"}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Compute quartile thresholds (either for selected month or across all logged open days in range)
        ndays_sel = calendar.monthrange(sel_y, sel_m)[1]
        if scale_mode == scale_opts[1]:
            scale_vals = [day_sales_map.get(d, 0.0) for d in logged_open_dates]
        else:
            scale_vals = [
                day_sales_map.get(dt.date(sel_y, sel_m, d), 0.0)
                for d in range(1, ndays_sel + 1)
                if d_start <= dt.date(sel_y, sel_m, d) <= d_end and dt.date(sel_y, sel_m, d) in logged_open_dates
            ]
        pos_vals = [v for v in scale_vals if v > 0]
        q25, q50, q75 = (np.percentile(pos_vals, [25, 50, 75]) if pos_vals else (0.0, 0.0, 0.0))

        dow_hdrs = ['Lun', 'Mar', 'Miy', 'Huw', 'Biy', 'Sab', 'Lin'] if tl else ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        cal_cells = [f'<div class="cal-dow">{h}</div>' for h in dow_hdrs]

        for week in calendar.monthcalendar(sel_y, sel_m):
            for day_num in week:
                if day_num == 0:
                    cal_cells.append('<div class="cal-cell blank"></div>')
                    continue
                cur_d = dt.date(sel_y, sel_m, day_num)
                if cur_d < d_start or cur_d > d_end:
                    cal_cells.append(f'<div class="cal-cell outside"><div class="cal-top"><span class="cal-day">{day_num}</span></div></div>')
                    continue

                badges = []
                if day_num in PAYDAY_DAYS:
                    badges.append('<span class="cal-tag pay">PAY</span>')
                if cur_d in rainy_dates:
                    badges.append('<span class="cal-tag rain">RAIN</span>')
                badge_html = f'<span class="cal-badges">{"".join(badges)}</span>' if badges else ''

                if cur_d in closed_dates:
                    tip = f'{cur_d.strftime("%b %d, %Y (%a)")} · Closed store day'
                    cal_cells.append(
                        f'<div class="cal-cell closed" title="{escape(tip)}">'
                        f'<div class="cal-top"><span class="cal-day">{day_num}</span>{badge_html}</div>'
                        f'<div class="cal-status">{"Sarado" if tl else "Closed"}</div>'
                        f'</div>'
                    )
                elif cur_d in logged_open_dates:
                    val = day_sales_map.get(cur_d, 0.0)
                    trips = day_trips_map.get(cur_d, 0)
                    units = day_units_map.get(cur_d, 0)
                    if val <= 0:
                        lvl = 1
                    elif val >= q75:
                        lvl = 4
                    elif val >= q50:
                        lvl = 3
                    elif val >= q25:
                        lvl = 2
                    else:
                        lvl = 1
                    tip = f'{cur_d.strftime("%b %d, %Y (%a)")} · Logged Open · ₱{val:,.0f} · {trips} trips · {units} units'
                    cal_cells.append(
                        f'<div class="cal-cell open-{lvl}" title="{escape(tip)}">'
                        f'<div class="cal-top"><span class="cal-day">{day_num}</span>{badge_html}</div>'
                        f'<div><div class="cal-val">₱{val:,.0f}</div><div class="cal-sub">{trips} {"trips" if not tl else "benta"}</div></div>'
                        f'</div>'
                    )
                else:
                    tip = f'{cur_d.strftime("%b %d, %Y (%a)")} · Unlogged / missing from store log'
                    cal_cells.append(
                        f'<div class="cal-cell unlogged" title="{escape(tip)}">'
                        f'<div class="cal-top"><span class="cal-day">{day_num}</span>{badge_html}</div>'
                        f'<div class="cal-status">{"Walang tala" if tl else "Unlogged"}</div>'
                        f'</div>'
                    )

        st.markdown(f'<div class="cal-wrap"><div class="cal-grid">{"".join(cal_cells)}</div></div>', unsafe_allow_html=True)
