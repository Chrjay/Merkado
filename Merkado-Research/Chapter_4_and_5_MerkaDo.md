<!--
  MerkaDo: Short-Term Demand Forecasting and Market Basket Analysis for a Micro-Retail Store in Sta. Mesa, Manila
  Sections IV and V (Concise ACM Single-Column US Letter Edition — 4 pages)
-->

# IV. Results and Discussion

## 4.1 Exploratory Demand Structure and Calendar Drivers

Store revenue is highly concentrated in a small set of staples whose daily demand is overwhelmingly intermittent and significantly boosted by Philippine bi-monthly paydays and weekends. Across the 68-day span (Oct 1 – Dec 7, 2026; 65 open days, 2 closed days on Oct 18 and Nov 1, and 1 unlogged day on Nov 11), the pipeline recorded 2,695 valid sales lines across 1,606 transactions, 4,283 base units, and ₱57,881.00 in sales (₱890.48/open day; ₱36.04/trip; payment mix: 66.8% Cash, 18.2% GCash, 15.0% *utang*).

Among the 179 active standardized SKUs, ABC/Pareto analysis showed that the top 20% of items generated **52% of revenue**—with 87 Class A items driving 80.1% (₱46,387), 54 Class B items 15.2% (₱8,797), and 38 Class C items just 4.7% (₱2,697; Figure 1a). Syntetos–Boylan classification (`ADI` vs. `CV²`) revealed that **99.4%** of active SKUs are non-smooth (**98.3%** intermittent or lumpy): 169 intermittent (94.4%), 7 lumpy (3.9%), 2 erratic (1.1%), and only 1 smooth (0.6%). OLS calendar regression confirmed significant demand surges during *kinsenas*/*katapusan* paydays (**+39.9 units/day**, *p* < 0.001) and weekends (**+38.1** on Saturdays and **+14.9** on Sundays vs. Mondays; Figures 1b–c, `figures/fig1_demand_drivers.png`).

## 4.2 Forecasting Model Comparison Against Baseline

Regularized linear regression with calendar features achieved the lowest rolling-origin error across both 1-day and 7-day horizons, beating the seasonal naive baseline (`MASE < 1.0`) on **14 of 16** tracked series (Table 1).

**Table 1.** *Forecasting Model Comparison Across All 16 Tracked Series (Store Total + Top 15 SKUs)*

| Model | Mean 7-Day MAE (All 16) | Mean 7-Day MAE (15 SKUs) | Total 7-Day MAE ± SD | Total 1-Day MAE | Series Won |
|---|---:|---:|---:|---:|---:|
| Naive (last week) *(Baseline)* | 13.89 | 7.43 | 110.9 ± 58.2 | 27.79 | 1 / 16 |
| 7-day MA | 13.89 | 7.43 | 110.9 ± 58.2 | 24.35 | 0 / 16 |
| Holt-Winters | 9.03 | 5.25 | 65.8 ± 48.8 | 20.17 | 2 / 16 |
| **Linear regression (Ridge)** | **7.08** | **4.57** | **44.7 ± 41.6** | **13.70** | **10 / 16** |
| Croston (SBA) | 10.16 | 5.43 | 81.0 ± 66.7 | 20.55 | 1 / 16 |
| TSB | 10.05 | 5.54 | 77.7 ± 54.5 | 21.73 | 2 / 16 |
| Average (Ensemble) | 10.47 | 5.87 | 79.5 ± 54.3 | 18.61 | 0 / 16 |

On aggregate store demand (`TOTAL`), Linear regression cut 7-day MAE by **59.7%** (`44.7 ± 41.6` vs. `110.9 ± 58.2`, `MASE = 0.44`) and 1-day MAE by **50.7%** (`13.70` vs. `27.79`). Across individual SKUs, Linear regression won 9 of 15 items—including *Pandesal 1 pc* (`17.9 ± 13.1`, `MASE 0.78`), *Nescafe Creamy White* (`3.1 ± 1.9`, `MASE 0.66`), and *Downy Sachet* (`2.8 ± 1.9`, `MASE 0.51`). Specialized models led sparse or seasonal SKUs: **Holt-Winters** won *Coke Mismo 295ml* (`1.3 ± 0.7`, `MASE 0.48`) and *Payless Xtra Big Canton* (`0.7 ± 0.6`, `MASE 0.29`); **TSB** won *Sunsilk Shampoo* (`3.8 ± 2.7`, `MASE 0.39`) and *Rice Sinandomeng 1kg* (`1.0 ± 0.7`, `MASE 0.71`); **Croston (SBA)** won *Safeguard Soap* (`2.6 ± 1.8`, `MASE 0.94`); and **Naive** remained best for ultra-low-volume *Rice Regular 1kg* (`0.6 ± 0.8`, `MASE 0.49`).

## 4.3 Error Analysis, Hyperparameter Tuning, and Buffer Sensitivity

Calendar-aware linear regression wins by anticipating payday and weekend surges, whereas forecast errors concentrate on erratic staples hit by unscheduled bulk orders and mid-day stockouts. Naive and 7-day MA lag payday peaks and overshoot the following regular week; incorporating weekday and payday indicators removes this lag. However, two high-velocity items still flagged `MASE ≥ 1.0`—**Egg Medium** (`13.9 ± 9.8`, `MASE 1.02`, bias `-10.4`) and **Lucky Me Chilimansi** (`8.5 ± 5.6`, `MASE 1.45`, bias `-6.2`)—reflecting bulk fiesta orders and 106 IQR outlier product-days that pull actual demand above linear trends (store total bias: `-39.2` units/week).

In a strict out-of-sample holdout test, the Oct–Nov trained model (61 days) was evaluated against an unseen 7-day week (**Dec 1–7, 2026**; 146 trips, 390 units, ₱5,432). It predicted `444.3` total units (`80%` range `391–492`) vs. **`390` actual** (`-12.2%`), yielding a **5.2-unit mean SKU MAE** and **2.6-unit median SKU error**. Nine of 15 SKUs (`60.0%`) fell inside their 80% interval, and **14 of 15 SKUs (`93.3%`)** were fully covered by Suggested Stock with zero stockouts (only *Nescafe Creamy White* exceeded suggested stock by 1 unit: `18` vs. `17`).

Rolling grid-search tuning showed that longer smoothing windows sharply cut error for Moving Average (+40.0%) and intermittent models (+11.7% to +12.3%), while Ridge was insensitive to regularization (`+1.1%`; Table 2). Raising the restock service level from 70% to 95% adds only 40 net order units across the top 15 SKUs, offering a clear capital-vs.-stockout knob (Table 3).

**Table 2.** *Hyperparameter Grid-Search Results (Mean 7-Day MAE Across All 16 Series)*

| Model Family | Grid Tested | Default → Tuned | Default MAE | Tuned MAE | Improvement |
|---|---|---|---:|---:|---:|
| Rolling Mean (MA) | `k ∈ {3, 7, 14}` | `k = 7 → 14` | 13.89 | 8.33 | +40.0% |
| TSB | `(α,β) ∈ {0.05..0.20}` | `(0.1,0.1) → (0.05,0.05)` | 10.06 | 8.83 | +12.3% |
| Croston (SBA) | `α ∈ {0.05,0.10,0.20,0.30}` | `α = 0.10 → 0.05` | 10.16 | 8.97 | +11.7% |
| Linear Reg. (Ridge) | `α ∈ {0.5, 1, 5, 10}` | `α = 5.0 → 0.5` | 7.08 | 7.00 | +1.1% |

**Table 3.** *Service-Level Buffer Sensitivity Across Top 15 SKUs*

| Service-Level Tier | Target Shelf Stock (Units) | Net Order `To Order` (Units) | Δ vs. 80% Standard | Operational Role |
|---|---:|---:|---:|---|
| 70% (Lean) | 309 | 173 | -16 (-8.5%) | Tight cash / slow weeks |
| **80% (Standard)** | **326** | **189** | **Baseline** | **Default weekly replenishment** |
| 90% (High) | 344 | 206 | +17 (+9.0%) | Payday weeks / Class A staples |
| 95% (Max Buffer) | 352 | 213 | +24 (+12.7%) | Holiday / fiesta preparation |

## 4.4 Market Basket Association Rules

Transaction-level Apriori mining paired with Fisher's exact test uncovered **32 statistically validated rules** (*p* < 0.05; 16 unique pairs) despite a 57.3% single-item basket share (`figures/fig2_market_basket.png`; Table 4).

**Table 4.** *Top Fisher-Validated Market Basket Pairings (Selected Representative Themes)*

| Product A | Product B | Baskets | Support | Conf. | Lift | Fisher *p* | Theme |
|---|---|---:|---:|---:|---:|---:|---|
| Rice Regular 1kg | Ligo Sardines Green 155g | 7 | 0.010 | 63.6% | 21.80× | <0.001 | Budget meal |
| Frabelle Hotdog King Size | UFC Banana Catsup | 16 | 0.023 | 80.0% | 13.70× | <0.001 | Breakfast |
| Soy Sauce (Silver Swan/Datu Puti) | Vinegar (Silver Swan/Datu Puti) | 20 | 0.029 | 74.1% | 13.35× | <0.001 | Cooking staple |
| Surf Powder Sachet | Downy Fabric Cond Sachet | 26 | 0.038 | 70.3% | 9.44× | <0.001 | Laundry |
| Safeguard Soap 60g | Sunsilk Shampoo Sachet | 20 | 0.029 | 60.6% | 9.44× | <0.001 | Toiletries |
| Lucky Me Chilimansi | Egg Medium | 41 | 0.060 | 58.6% | 4.14× | <0.001 | Quick meal |
| Nescafe Creamy White 3-in-1 | Pandesal 1 pc | 38 | 0.055 | 56.7% | 4.42× | <0.001 | Morning coffee |

Applying Fisher's exact test filtered out popularity-driven noise such as *Coke Mismo ↔ Lucky Me Chilimansi* (9 baskets, lift `1.73`, *p* = `0.064`) and *SkyFlakes ↔ Pandesal* (8 baskets, lift `1.64`, *p* = `0.100`), ensuring shelf recommendations reflect genuine customer bundling.

## 4.5 Literature Comparison, Business Value, and Limitations

These findings align with recent MSME analytics research showing that interpretable calendar-aware and intermittent-demand models outperform uncalibrated baselines on short micro-retail histories while translating cleanly into owner-ready workflows. The strong performance of Ridge regression (`MASE 0.44`) alongside Croston SBA and TSB confirms that lightweight statistical models are better suited to two-month store logs than data-hungry deep learning (Fildes et al., 2022; Sanguri et al., 2024; Svetunkov & Boylan, 2023). Likewise, combining Apriori with Fisher's exact test addresses small-sample rule inflation reported in retail basket mining (Bartuś et al., 2025; Prasetio et al., 2025; Verda & Muselli, 2025), and the offline-first PWA-to-Supabase architecture directly tackles the connectivity barriers noted in emerging-market MSME adoption studies (Cordova et al., 2025; Cueto et al., 2022; Nugraha et al., 2026). Operationally, every metric feeds the bilingual (English/Tagalog) Streamlit dashboard and its 1-page printable PDF **Owner Report** (*Restock Soon*, *Bundle & Shelve Together*, *Slow-Moving Watchlist*), meeting the study's accuracy (`14/16` series `MASE < 1.0`), stockout protection (`93.3%`), and software reliability criteria (`179` DB/RLS, `67` frontend unit, `8` E2E, and `38` Python ETL/analytics tests passed; `292` total).

Four **limitations and threats to validity** must be noted plainly: (1) while the 175-SKU base price list comes from the real partner store (`store_products.csv`), the 68-day transaction stream (expanded to 248 SKUs) is a structured synthetic benchmark built to verify the full pipeline prior to live counter trials (supplemented by the 22-SKU Aling Nena proxy CSV); (2) 68 days (65 open days) cannot capture annual seasonality, and out-of-sample testing used a single 7-day split; (3) patterns reflect a single urban Sta. Mesa store profile; and (4) the live POS schema omits wholesale `unit_cost` to keep checkout fast, while 40 of 179 active standardized SKUs lacked ending stock counts and 1 day (Nov 11) went unlogged—highlighting that real-world accuracy depends on consistent owner logging.

---

# V. Conclusion and Recommendations

## 5.1 Major Findings

Under the CRISP-DM process, MerkaDo delivered a verified offline-first POS and analytics pipeline tailored to Filipino sari-sari store operations, answering each objective as follows:

1. **Data Capture:** An offline-capable React/Vite PWA synced via IndexedDB outbox and row-level-secured Supabase RPC reliably logs daily sales, payments, day events, and shelf counts without uninterrupted internet.
2. **Inventory & Demand Structure:** ABC and Syntetos–Boylan analyses showed that half of revenue concentrates in the top 20% of SKUs while over 98% of items follow intermittent or erratic demand shaped by paydays and weekends.
3. **Forecasting & Restocking:** Calendar-aware regularized linear regression and intermittent-demand models (Croston SBA, TSB) beat the seasonal naive baseline on 14 of 16 series and protected 93.3% of tracked SKUs from stockouts using 80% empirical buffers.
4. **Actionable Delivery:** Fisher-filtered Apriori rules (32 significant) and restock tables are surfaced directly in a bilingual interactive dashboard and 1-page printable PDF owner brief.

## 5.2 Recommendations, Deployment, and Monitoring Plan

To move MerkaDo into sustained store use, we recommend a lightweight two-role deployment and monitoring routine:

- **Store Owner (Acts on Output Weekly):** Log daily sales (*Benta*), rainy/closed days (*Araw*), and weekly Class A shelf counts (*Stock*) on the Vercel-hosted phone PWA; print or save the 1-page Taglish **Owner Report (`.pdf`)** before weekly replenishment—using the 80% buffer normally and 90% before paydays, shelving top validated bundles side-by-side, and limiting reorders on Class C slow-movers.
- **Technical Maintainer (Retraining & Drift Monitoring):** Run 1-click **Quick Sync** (~3 s) for daily sales/calendar inspection and **Full Recompute** (~2 min) every Sunday to retrain all models on the latest Supabase views (`merkado_reader` read-only role) with automatic CSV backups. Weekly monitoring should track four drift indicators: unlogged days on the Monthly Logging Calendar, phone clock-skew alerts (`>10 min`), series drifting above `MASE ≥ 1.0` or sustained bias, and stale/unrecorded shelf stock counts.

## 5.3 Directions for Future Research

1. **Multi-Store Live Field Trial:** Conduct a 6-to-12-month live deployment across multiple sari-sari stores to measure real stockout reduction, owner adherence, and full-year seasonality.
2. **Profit-Aware Replenishment:** Add optional supplier invoice / wholesale `unit_cost` tracking so ABC tiers and safety buffers optimize gross profit rather than revenue alone.
3. **Stockout-Censored Demand & Automated Weather:** Adjust forecasts for censored demand on mid-day stockout days and integrate automated local weather feeds alongside manual owner flags.
