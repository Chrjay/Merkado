# MerkaDo — 10-Minute Storytelling Speaker Script & Cue Sheet
**Title:** *MerkaDo: Short-Term Demand Forecasting and Market Basket Analysis for a Micro-Retail Store in Sta. Mesa, Manila*
**Deck:** `MerkaDo_Presentation_Slides.pdf` (16 slides, widescreen 16:9)
**Target Delivery Time:** **9 minutes 15 seconds** (~1,200 spoken words at ~130 wpm, leaving a 45-second safety buffer under 10:00)

> **Presentation Technique Tips:**
> - **Don't read the slides.** Every slide now has bold visual headlines and hero numbers; your voice tells the *story* behind the numbers.
> - **Use the 5-Act beats:** Pause 1–2 seconds before **Slide 6 (Plot Twist #1)**, **Slide 10 (Moment of Truth)**, and **Slide 12 (Plot Twist #2)** to draw the panel back in.
> - **Group Split (if 4 presenters):** Member 1 = Slides 1–4 (~2:15) · Member 2 = Slides 5–8 (~2:30) · Member 3 = Slides 9–12 (~2:30) · Member 4 = Slides 13–16 (~2:00).

---

## ACT I · THE HUMAN PROBLEM & MISSION (0:00 – 2:10)

### Slide 1 — Hook Cover *(0:00 – 0:25 | 25s)*
> *[Open with eye contact — pause after the opening question]*
> "Good day everyone. Ask yourself: **what if a neighborhood sari-sari store had the same demand intelligence as a major supermarket?**
> Today we present **MerkaDo** — a short-term demand forecasting and market basket analysis system designed for a micro-retail store in Sta. Mesa, Manila.
> In the next nine minutes, we'll show how we cut weekly forecast error by **nearly 60%**, achieved **93.3% zero-stockout coverage** on unseen sales, and uncovered **16 statistically proven product combos**."

### Slide 2 — The Everyday Reality *(0:25 – 1:05 | 40s)*
> "Meet the daily reality of a Filipino sari-sari store owner. Every morning, they manage over **179 tingi SKUs** on tight daily working capital — completely by gut feel.
> That creates three costly traps: **understocking** staples like pandesal and eggs on payday rushes so loyal *suki* walk next door; **overstocking** slow items that lock up cash; and **blind bundling** because paper notebooks tell you nothing about what customers buy together.
> Enterprise ERPs are too expensive and break when Wi-Fi drops. Paper notebooks capture zero intelligence. That is the tension MerkaDo solves."

### Slide 3 — The 21-Study Gap & Our 3 Questions *(1:05 – 1:45 | 40s)*
> "When we reviewed **21 peer-reviewed studies from 2022 to 2026**, one gap stood out: the pieces already exist, just never together.
> Philippine MSME studies warn that apps fail without offline-first UX. Retail forecasting research shows simple calendar-aware ML beats complex models on short data. Inventory studies recommend quantile buffers, and basket mining research stresses statistical pruning.
> So we built MerkaDo around **three questions**: What truly drives daily demand? Which of seven models forecasts best? And which shelf combos are genuinely real?"

### Slide 4 — One Seamless Pipeline *(1:45 – 2:15 | 30s)*
> *[Sweep hand left-to-right across the 4 steps]*
> "Following all six phases of **CRISP-DM**, MerkaDo connects four clean layers: an **offline-first React POS** that logs Cash, GCash, and Utang even with zero internet; **Supabase** for automatic cloud sync; our **Python CRISP-DM engine** for forecasting and basket mining; and a **bilingual English–Filipino dashboard** that prints a one-page shopping list."

---

## ACT II · INSIDE THE DATA (2:15 – 3:55)

### Slide 5 — 68 Days in Sta. Mesa *(2:15 – 2:55 | 40s)*
> "Our dataset starts from a real **175-SKU Sta. Mesa partner price catalog**, expanded to a **248-SKU, 68-day structured benchmark** from October 1 to December 7 — totaling **₱57,881** across **1,606 trips** and **179 active SKUs**.
> Notice the real micro-retail mix: **66.8% Cash, 18.2% GCash, and 15% Utang**. We normalized packs into base units — like 30 eggs per tray — and enforced a strict **chronological split**: training and rolling backtesting only on October–November, while holding out **December 1 to 7** completely unseen."

### Slide 6 — Plot Twist #1: Demand Isn't Smooth *(2:55 – 3:55 | 60s)*
> *[PAUSE 1 second — point to Figure 1]*
> "Here is our **first plot twist**. Most textbooks assume smooth daily retail sales. In Sta. Mesa, **99.4% of SKUs are non-smooth** — **98.3%** are intermittent or lumpy, with **94.4%** selling in sporadic bursts.
> Look at panel A: **Class A items drive 80.1% of revenue** — just the top 20% of SKUs generate over half of all sales.
> Now look at panels B and C: Saturdays jump to **95 units**, and Philippine **payday windows** — the 15th and 30th — surge by **+39.9 units per day**, statistically significant at *p* < 0.001. Any forecaster blind to the calendar will miss these spikes."

---

## ACT III · THE MODEL SHOWDOWN & REAL PROOF (3:55 – 6:50)

### Slide 7 — The Arena: 7 Models Enter *(3:55 – 4:25 | 30s)*
> "So we didn't bet on one formula. We ran a fair rolling-origin tournament across **16 series** — Total Store plus the Top 15 Class A staples — pitting **seven models** head-to-head:
> Naive and 7-Day Moving Average baselines, intermittent classics **Croston SBA** and **TSB**, weekly-seasonal **Holt-Winters**, calendar-aware **Ridge Regression**, and an **Average ensemble**.
> Our key yardstick is **MASE** — anything below **1.0** proves the model beats simply ordering what sold last week."

### Slide 8 — The Winner: Calendar Beats Smoothing *(4:25 – 5:10 | 45s)*
> *[Point to the top teal bar, then tap the Glass-Box Explainability card]*
> "And the winner was clear. **Ridge Regression** slashed whole-store weekly error by **59.7%** — dropping from **110.9 units** under Naive down to **44.7 units**, with a **MASE of 0.44**, winning **10/16** series and beating Naive on **14/16**.
> **Holt-Winters** placed second at **65.8** because it captures weekly rhythms, while **TSB** (`77.7`) and **Croston** (`81.0`) led sparse SKUs — yet only Ridge anticipates irregular 15th/30th paydays. **Best of all, Ridge isn't a black box** — it models the exact same interpretable calendar drivers proven by our OLS regression (**+39.9 units on paydays**, **+38.1 on Saturdays**, and **+14.9 on Sundays**) with L2 shrinkage to prevent overfitting."

### Slide 9 — Tuning & Honest Wildcards *(5:10 – 5:45 | 35s)*
> "Next, we ran hyperparameter grid search. Widening Rolling MA from 7 to 14 days cut its error by **40%**, while tuning TSB and Croston trimmed another **12%**. Even after tuning every rival, **tuned Ridge stayed #1**.
> Just as important, our error analysis caught **two volatile wildcards**: *Egg Medium* and *Lucky Me Chilimansi*, where sudden whole-tray or multi-pack buys pushed MASE above 1.0. Instead of hiding them, MerkaDo flags them automatically for owner review."

### Slide 10 — The Moment of Truth: Unseen Dec 1–7 *(5:45 – 6:25 | 40s)*
> *[PAUSE 1 second — point to the daily forecast curve, then to 93.3%]*
> "Backtests are nice — here is how MerkaDo tracked **brand-new unseen daily sales** from December 1 to 7.
> Follow the dashed forecast curve and shaded 80% band: Ridge anticipated both the **Dec 1 payday** and the **Saturday rush**, predicting **444 units** against a softer **390 actual**, with a median SKU error of just **2.6 units**.
> Most importantly, across our Top 15 Class A staples, **14 out of 15 had zero stockouts — 93.3% protection**. And the *only* miss? Nescafe Creamy White sold **18** sachets against our suggested **17** — literally short by **one sachet**."

### Slide 11 — Putting the Owner in Control *(6:25 – 6:50 | 25s)*
> "Math gives the range, but the store owner controls the cash. MerkaDo turns conformal intervals into a simple **safety-buffer dial**: **70% Lean** for tight-cash weeks, **80% Standard** as the everyday sweet spot, up to **95% Payday Max** — which costs only **24 extra units** across all 15 best-sellers to survive payday surges."

---

## ACT IV · HIDDEN COMBOS & LIVE DELIVERY (6:50 – 8:05)

### Slide 12 — Plot Twist #2: Secret Combos & BS Detector *(6:50 – 7:35 | 45s)*
> *[PAUSE 1 second — point to Figure 2]*
> "Now for our **second plot twist**. Panel A shows **57.3% of all visits are single-item trips** — huge untapped upsell potential!
> Running Apriori with **Fisher's Exact Test** uncovered **16 statistically proven pairings**, led by *Rice Regular 1kg and Ligo Sardines* at **21.8× lift**, alongside *Hotdog and Banana Catsup* at **13.7×**.
> Even better, Fisher's test acted as a **false-positive detector**: it *rejected* popular items like *Coke Mismo and Lucky Me* (*p* = 0.064) that only looked linked because both sell frequently. Statistics kept us from recommending fake promos."

### Slide 13 — From Code to Counter *(7:35 – 8:05 | 30s)*
> "Analytics only matters if a busy owner can act on it in thirty seconds. Our **bilingual English–Filipino dashboard** updates live in half a second, tracks missed logging days on a **Monthly Calendar**, and exports a **one-page printable shopping list** for the wholesaler.
> Behind the scenes, the entire stack is backed by **292 automated tests — 100% passing** across the POS app, Supabase database, E2E flows, and Python pipeline."

---

## ACT V · TRANSPARENCY, ROADMAP & CLOSING (8:05 – 9:20)

### Slide 14 — Honest Boundaries & Ethics *(8:05 – 8:35 | 30s)*
> "Good data science is transparent about its boundaries. While our 175-SKU price catalog comes from a real Sta. Mesa store, the 68-day transaction stream is a **structured synthetic benchmark** used to verify the pipeline before live trials. Sixty-eight days cannot capture Christmas seasonality yet, fast POS omits wholesale cost, and one unlogged day shows why logging discipline matters.
> Ethically, we store **zero customer PII**, obtained partner consent, and disclose all synthetic data and AI tools openly."

### Slide 15 — Road to Live Pilot *(8:35 – 8:55 | 20s)*
> "Our roadmap is deliberately low-risk: **Phase 1** deploys the offline PWA on the owner's Android phone to gather real receipts; **Phase 2** adds automated drift alerts and optional wholesale margins; and once we cross **12 months**, **Phase 3** unlocks full-year models like Prophet or LightGBM across multiple neighborhood stores."

### Slide 16 — Closing Punch *(8:55 – 9:20 | 25s)*
> *[Slow down slightly for the final sentence]*
> "To close: **simple calendar-aware machine learning, statistical bundle pruning, and offline-first design can turn everyday sari-sari receipts into real working-capital clarity** — cutting error by **59.7%**, delivering **93.3% zero-stockout protection**, and proving **16 real shelf combos**.
> Thank you — we are now ready for your questions."
