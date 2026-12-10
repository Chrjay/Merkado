"""Tab 5: Printable 1-Page Weekly Store Owner Report."""
from html import escape
import pandas as pd
import streamlit as st

from dashboard_ui.analytics import compute_abc_and_demand, compute_filtered_forecast, compute_market_basket
from dashboard_ui.components import insight_banner
from dashboard_ui.data import DashboardContext
from dashboard_ui.pdf_report import build_owner_report_pdf


def _item_card(title_html: str, sub_text: str) -> str:
    return f'<div class="report-item"><div>{title_html}</div><div class="report-item-sub">{sub_text}</div></div>'


def render(ctx: DashboardContext) -> None:
    tl, summary_txt = ctx.tl, ctx.summary_txt
    is_filtered = ctx.active_filters > 0 and ctx.open_df is not None

    if is_filtered:
        abc_df, demand_df = compute_abc_and_demand(ctx.open_df, open_dates=ctx.open_dates)
        pairs_df, rules_df = compute_market_basket(ctx.open_df)
        _, _, restock_df, _ = compute_filtered_forecast(
            ctx.open_df, base_restock=ctx.restock_df, open_dates=ctx.open_dates
        )
        min_bask_report = 2 if len(ctx.open_df) < 350 else (3 if len(ctx.open_df) < 700 else 5)
    else:
        restock_df, pairs_df, rules_df = ctx.restock_df, ctx.pairs_df, ctx.rules_df
        abc_df, demand_df = ctx.abc_df, ctx.demand_df
        min_bask_report = 5

    restock_items, bundle_items, slow_items = [], [], []
    restock_md, bundle_md, slow_md = [], [], []
    restock_pdf: list[tuple[str, str, str]] = []
    bundle_pdf: list[tuple[str, str, str]] = []
    slow_pdf: list[tuple[str, str, str]] = []

    if restock_df is not None and not restock_df.empty:
        rs_tab = restock_df[~restock_df['Series'].str.startswith('TOTAL')].copy()
        if 'Stock on hand' in rs_tab.columns and rs_tab['Stock on hand'].notna().any():
            rs_tab['_sort_urgent'] = rs_tab['Restock soon'].fillna(False).astype(int)
            rs_counted = rs_tab[rs_tab['Stock on hand'].notna() & (rs_tab['To order (units)'].fillna(0) > 0)].sort_values(
                ['_sort_urgent', 'To order (units)'], ascending=[False, False]
            )
            rs_unrec = rs_tab[rs_tab['Stock on hand'].isna()].sort_values('Suggested stock (units)', ascending=False)
            n_unrec_take = min(2, len(rs_unrec))
            rs_pick = pd.concat([rs_counted.head(6 - n_unrec_take), rs_unrec.head(n_unrec_take)])
            if len(rs_pick) < 6 and len(rs_unrec) > n_unrec_take:
                rs_pick = pd.concat([rs_pick, rs_unrec.iloc[n_unrec_take:6 - len(rs_pick) + n_unrec_take]])
        else:
            rs_pick = rs_tab.sort_values('Suggested stock (units)', ascending=False).head(6)

        for _, r in rs_pick.iterrows():
            sug, s_name, fc = int(r['Suggested stock (units)']), str(r['Series']), float(r['Forecast next 7 days'])
            if 'Stock on hand' in rs_pick.columns and pd.isna(r.get('Stock on hand')):
                head_plain = f'{"Bilangin muna" if tl else "Check shelf"}: {s_name} · CHECK SHELF'
                head = f'{"Bilangin muna" if tl else "Check shelf"}: <strong>{escape(s_name)}</strong> · CHECK SHELF'
                sub = (
                    f'Target: {sug} · Natira: Di naitala · Forecast: {fc:.1f}'
                    if tl else f'Target: {sug} units · Stock on hand: Unrecorded · Forecast: {fc:.1f}'
                )
                restock_items.append(_item_card(head, sub))
                restock_pdf.append((head_plain, sub, 'check'))
                restock_md.append(
                    f'- Bilangin muna: **{s_name}** (Target: {sug}, stock on hand unrecorded, forecast: {fc:.1f}).'
                    if tl else f'- Check shelf: **{s_name}** · CHECK SHELF (Target: {sug} units needed, stock on hand unrecorded, forecast: {fc:.1f}).'
                )
            elif 'To order (units)' in rs_pick.columns and pd.notna(r.get('To order (units)')):
                ord_u = int(round(float(r['To order (units)'])))
                on_h = int(round(float(r['Stock on hand']))) if pd.notna(r.get('Stock on hand')) else 0
                is_urgent = on_h == 0 or bool(r.get('Restock soon'))
                urgent_txt = (' · UBOS NA (0)' if tl else ' · OUT OF STOCK (0)') if on_h == 0 else (' · URGENT' if bool(r.get('Restock soon')) else '')
                head_plain = f'{"Bumili ng" if tl else "Order"} +{ord_u} {s_name}{urgent_txt}'
                head = f'{"Bumili ng" if tl else "Order"} <strong>+{ord_u} {escape(s_name)}</strong>{escape(urgent_txt)}'
                sub = f'Target: {sug} · {"Natira" if tl else "On hand"}: {on_h} · Forecast: {fc:.1f}'
                restock_items.append(_item_card(head, sub))
                restock_pdf.append((head_plain, sub, 'urgent' if is_urgent else ''))
                restock_md.append(
                    f'- {"Bumili ng" if tl else "Order"} **+{ord_u} {s_name}**{urgent_txt} '
                    f'(Target: {sug}, {"natira sa shelf" if tl else "on hand"}: {on_h}, forecast: {fc:.1f}).'
                )
            else:
                head_plain = f'{"Mag-stock ng" if tl else "Stock up to"} ~{sug} {s_name}'
                head = f'{"Mag-stock ng" if tl else "Stock up to"} <strong>~{sug} {escape(s_name)}</strong>'
                sub = f'Forecast: {fc:.1f} · Range: {r["80% range"]}'
                restock_items.append(_item_card(head, escape(sub)))
                restock_pdf.append((head_plain, sub, ''))
                restock_md.append(
                    f'- {"Mag-stock ng" if tl else "Stock up to"} **~{sug} {s_name}** '
                    f'{"ngayong linggo" if tl else "this week"} (forecast: {fc:.1f}, range: {r["80% range"]}).'
                )

    mb_best = pairs_df if (pairs_df is not None and not pairs_df.empty) else rules_df
    if mb_best is not None and len(mb_best):
        mb_sig = mb_best[(mb_best['significant'] == True) & (mb_best['baskets'] >= min_bask_report)]  # noqa: E712
        if mb_sig.empty and is_filtered:
            mb_sig = mb_best[mb_best['baskets'] >= min_bask_report]
        for _, r in mb_sig.head(4).iterrows():
            a, c = str(r['antecedents']), str(r['consequents'])
            head_plain = f'{"Itabi" if tl else "Bundle"}: {a} + {c}'
            head = f'{"Itabi" if tl else "Bundle"}: <strong>{escape(a)}</strong> + <strong>{escape(c)}</strong>' if tl else f'Bundle <strong>{escape(a)}</strong> + <strong>{escape(c)}</strong>'
            sub = f'{int(r["baskets"])} baskets · {r["lift"]:.2f}× lift · conf {r["confidence"]*100:.0f}%'
            bundle_items.append(_item_card(head, sub))
            bundle_pdf.append((head_plain, sub, ''))
            bundle_md.append(
                f'- Pagsamahin o itabi ang **{a}** at **{c}** ({int(r["baskets"])} baskets, {r["lift"]:.2f}× lift).'
                if tl else f'- Shelve or bundle **{a}** with **{c}** ({int(r["baskets"])} baskets, {r["lift"]:.2f}× lift).'
            )

    if abc_df is not None and demand_df is not None and not abc_df.empty and not demand_df.empty:
        m_slow = abc_df.merge(demand_df[['Product', 'Demand_type', 'Zero_sale_days_%']], on='Product', how='left')
        for _, r in m_slow[(m_slow['ABC'] == 'C') & (m_slow['Demand_type'].isin(['intermittent', 'lumpy']))].head(6).iterrows():
            p_name = str(r['Product'])
            zero_lbl = 'araw walang benta' if tl else 'zero-sale days'
            z_pct = int(round(float(r['Zero_sale_days_%']))) if pd.notna(r.get('Zero_sale_days_%')) else 0
            sub = f'Class C · {r["Demand_type"]} · {z_pct}% {zero_lbl}'
            slow_items.append(_item_card(f'<strong>{escape(p_name)}</strong>', escape(sub)))
            slow_pdf.append((p_name, sub, ''))
            slow_md.append(
                f'- **{p_name}**: {"mabagal ang benta" if tl else "slow-moving"} (Class C, {r["Demand_type"]}, {z_pct}% {zero_lbl}).'
            )

    h1 = 'Lingguhang Ulat sa May-ari' if tl else 'Weekly Store Owner Report'
    s1 = '01 · Mag-restock Agad' if tl else '01 · Restock Soon'
    s2 = '02 · Pagsamahin / Itabi' if tl else '02 · Bundle & Shelve Together'
    s3 = '03 · Mabagal Mabenta' if tl else '03 · Slow-Moving Watchlist'

    period_lbl = ctx.selected_run
    if ctx.d_start is not None and ctx.d_end is not None:
        span = f'{ctx.d_start.strftime("%b %d")} – {ctx.d_end.strftime("%b %d, %Y")}'
        period_lbl = f'{ctx.selected_run} · {span}' + (' (Filtered)' if is_filtered else '')

    pills = ['Tagalog / English ready', 'Exportable .pdf / .md']
    if is_filtered:
        pills.insert(0, 'Live filtered view' if not tl else 'Base sa filter')

    insight_banner(
        'WEEKLY BRIEF',
        f'Ready-to-act checklist: <b>{len(restock_items)} priority restocks</b>, <b>{len(bundle_items)} validated shelf bundles</b>, '
        f'and <b>{len(slow_items)} slow-moving SKUs</b> to avoid overstocking.',
        pills,
    )

    sheet_html = (
        f'<div class="report-sheet">'
        f'<div class="report-header">'
        f'<div><h2 class="report-h2">{escape(h1)}</h2>'
        f'<div class="report-sub">{escape(period_lbl)}</div></div>'
        f'<span class="chip-tag teal">MerkaDo Action Sheet</span>'
        f'</div>'
        f'<div class="report-grid">'
        f'<div class="report-col"><div class="report-col-title">{escape(s1)}</div><div class="report-items">{"".join(restock_items) or "<div class=report-item>None</div>"}</div></div>'
        f'<div class="report-col"><div class="report-col-title">{escape(s2)}</div><div class="report-items">{"".join(bundle_items) or "<div class=report-item>None</div>"}</div></div>'
        f'<div class="report-col"><div class="report-col-title">{escape(s3)}</div><div class="report-items">{"".join(slow_items) or "<div class=report-item>None</div>"}</div></div>'
        f'</div></div>'
    )
    st.markdown(sheet_html, unsafe_allow_html=True)

    stats_line = ''
    if ctx.open_df is not None and not ctx.open_df.empty and 'Sales' in ctx.open_df.columns:
        n_open = int(ctx.open_df['Date'].nunique())
        tot_sales = float(ctx.open_df['Sales'].sum())
        stats_line = f'₱{tot_sales:,.0f} total ({n_open} open days · ₱{tot_sales / max(n_open, 1):,.0f}/day)'

    pdf_bytes = build_owner_report_pdf(
        title=h1,
        dataset_label=period_lbl,
        sections=[(s1, restock_pdf), (s2, bundle_pdf), (s3, slow_pdf)],
        stats_line=stats_line,
        tl=tl,
    )
    report_md = '\n'.join([f'# {h1} · {period_lbl}', '', f'## {s1}', *restock_md, '', f'## {s2}', *bundle_md, '', f'## {s3}', *slow_md])

    st.write('')
    dl_pdf, dl_md, _ = st.columns([1.15, 1.15, 2.0])
    with dl_pdf:
        st.download_button(
            'I-download ang Ulat (.pdf)' if tl else 'Download Owner Report (.pdf)',
            data=pdf_bytes,
            file_name='merkado_owner_report.pdf',
            mime='application/pdf',
            type='primary',
            use_container_width=True,
        )
    with dl_md:
        st.download_button(
            'I-download ang Ulat (.md)' if tl else 'Download Owner Report (.md)',
            data=report_md.encode('utf-8'),
            file_name='merkado_owner_report.md',
            mime='text/markdown',
            use_container_width=True,
        )

    if summary_txt:
        with st.expander('Raw eda_summary.txt'):
            st.code(summary_txt, language='text')
