# Carrier Churn Segmentation — Analysis Report

**Author:** Talita Dias · talitadias.tx@gmail.com  
**Company (fictional):** Ponte Benefícios, a health benefits administrator  
**Period analysed:** January 2018 – December 2024 · ~110 health plan carriers · simulated data  
**Execution:** all results reproduced with Python 3.13 and statsmodels 0.14.6

---

## 1. Executive summary

Ponte Benefícios sells collective health plans issued by about a hundred carriers. Members leave for two
very different reasons, and this report treats them separately:

- **Voluntary churn:** the member asks to cancel (price, network, service).
- **Involuntary churn:** the member is cancelled for non-payment (ability to pay).

Main results:

1. **The carriers fall into four segments with distinct churn behaviour.** The segments are not a size
   effect: there is no evidence that carrier size differs between them.
2. **Involuntary churn follows the economy.** It reacts to unemployment with a delay of about **3 months**.
   In the most exposed segment, each extra percentage point of unemployment raises involuntary churn by
   **~32%**.
3. **Voluntary churn follows the repricing calendar.** It peaks every July–August, when plans are repriced.
   The higher the inflation, the bigger the spike.
4. **One segment is eroding.** Its voluntary churn more than doubled between 2018 and 2024. Because the
   problem is structural rather than cyclical, this segment is the main priority.

| Segment | Carriers | Share of members* | Profile | Priority action |
|---|---|---|---|---|
| **Stable core** | 37 | ~38% | Low, steady churn | Protect; use as service benchmark |
| **Price-sensitive** | 22 | ~21% | Voluntary churn roughly doubles in July | Retention and downgrade offers before repricing |
| **Payment-sensitive** | 21 | ~23% | ~52% of all non-payment cancellations | Use unemployment as a 3-month early warning for collections |
| **Eroding** | 20 | ~18% | Voluntary churn rose from ~2.0% to ~4.4% a month | Root-cause investigation (network, service, competitors) |

*\*Share of the average monthly members of the 100 segmented carriers.*

---

## 2. Analytical approach

The analysis is a chain of four steps. Each one answers a question that the previous step raises:

| Step | Question | Why it comes here |
|---|---|---|
| **1. Split churn by reason** | *Why* do members leave? | Voluntary and involuntary churn have different causes and call for different actions. Mixing them blurs every pattern that follows, so every later step is done for each type separately. |
| **2. Group carriers by behaviour** | *Who* loses members, and in what way? | Studying ~100 carriers one by one cannot be acted on, and a portfolio average hides carriers that behave in opposite ways. Segments of similar carriers become the unit of analysis. |
| **3. Study each segment over time** | *When* do members leave? | Each segment gets one reliable series. Trend, seasonality and stability show whether its churn is structural, cyclical or tied to the calendar. |
| **4. Link churn to the economy** | *What external forces* move it? | The time patterns suggest causes (a shock in 2020, a peak every July). The last step tests them against economic indicators, with the delay at which they act. |

Together, the steps answer **who leaves, when and why**, and lead to one action plan per segment.

---

## 3. Data and preparation

The source is a monthly extract with one row per **carrier × plan line × month**. It contains the members
at the start of the month and the cancellations by reason. Four data-quality issues were handled before
any analysis:

| Issue | What was found | Treatment |
|---|---|---|
| Same carrier written in different ways | 126 raw names for 110 carriers (accents, case, hyphens, legal suffixes) | Name standardisation key |
| Several plan lines per carrier | Up to 3 rows per carrier-month | Aggregated to carrier-month |
| Inactive carriers | 14 carrier-months with zero members | Removed |
| Portfolio transfer | One carrier "lost" 99% of its book in a single month; another gained almost exactly the same number the next month | Treated as a transfer, excluded from churn |

Two rules apply to every churn figure in this report:

- **Rates are member-weighted:** total cancellations ÷ total members. A simple average of rates would give a
  carrier with 50 members the same weight as one with 50,000.
- **Rates are not rounded during the analysis.** At 1–3% a month, rounding to two decimals would turn every
  series into steps of 0.01.

![Portfolio monthly churn](figures/portfolio_churn.png)

*Across the whole portfolio, voluntary churn has a clear yearly peak, and involuntary churn rose with the
2020–2021 unemployment shock.*

Small books produce extreme churn rates purely by chance. For this reason, a carrier-month only enters the
profiling when the carrier had at least 500 members. Carriers also need at least 24 such months to be
segmented. The 10 carriers that do not qualify go to a watch list.

![Small books are noisy](figures/small_books_noise.png)

---

## 4. Carrier segmentation

### Method

*Step 2.* The portfolio series mixes ~100 carriers. Before looking at time patterns, carriers that lose
members in the same way are grouped, so that each later analysis covers one coherent behaviour.

Each of the 100 eligible carriers is described by six behaviour features:

- voluntary and involuntary churn level;
- the month-to-month volatility of each;
- the yearly trend of voluntary churn;
- the July–August repricing uplift.

Features are standardised, and carriers are grouped with **hierarchical clustering (Ward linkage)**. The
number of segments was chosen with the silhouette and Calinski–Harabasz scores. Both point clearly to
**four segments** (silhouette ≈ 0.73).

![Choosing the number of segments](figures/choosing_k.png)

### Segment profiles

![Segment centroids](figures/segment_centroids.png)

*Standardised centroids: red cells are above the portfolio average, blue cells below.*

- **Stable core:** below average on every feature.
- **Price-sensitive:** high voluntary churn, concentrated in the repricing months.
- **Payment-sensitive:** high and volatile involuntary churn.
- **Eroding:** high voluntary churn with a strong upward trend.

### Check: behaviour, not size

A common trap is a clustering that separates small carriers from large ones. Carrier size was compared
across segments with a Kruskal–Wallis test. It found no evidence of a difference (p ≈ 0.96). This does not
prove the sizes are identical, but it shows the segmentation is not driven by size: the segments reflect
**behaviour**.

![Size by segment](figures/size_by_segment.png)

---

## 5. Churn over time

*Step 3.* Each segment now has one member-weighted series per churn type, no longer diluted by carriers
that behave differently.

![Churn by segment](figures/churn_by_segment.png)

- **Voluntary churn** has a yearly cycle in every segment. It is strongest in the Price-sensitive segment,
  and the Eroding segment trends steadily upwards.
- **Involuntary churn** of the Payment-sensitive segment almost doubled during the 2020–2021 unemployment
  shock, then fell back as the labour market recovered.
- Stationarity was checked with the **ADF** and **KPSS** tests combined:

| Segment | Voluntary churn | Involuntary churn |
|---|---|---|
| Stable core | inconclusive | non-stationary |
| Price-sensitive | inconclusive | non-stationary |
| Eroding | non-stationary | non-stationary |
| Payment-sensitive | stationary | non-stationary |

  Involuntary churn is non-stationary in every segment because it follows the economic cycle. For
  voluntary churn, only the Eroding segment is clearly non-stationary (its upward trend); where the tests
  disagree, the large yearly repricing peaks weaken the ADF test. After first differencing, the involuntary
  series become stationary, so the economic analysis works on month-over-month changes.

A seasonal decomposition (multiplicative, 12-month period) gives each month's seasonal index:

![Seasonal index](figures/seasonal_index.png)

*July is the main event: about +120% above the normal level in the Price-sensitive segment, against +20% to
+45% elsewhere. August carries part of the effect.*

---

## 6. Churn and the economy

*Step 4.* Section 5 showed two patterns that point outside the company: involuntary churn followed the
2020–2021 crisis, and voluntary churn peaks every July, when plans are repriced. They become the two
hypotheses tested here.

Unemployment and consumer confidence move almost in lockstep (correlation ≈ −0.9 in monthly changes).
Using both would double-count the same signal. Instead of correlating every indicator with everything, two
hypotheses were tested.

### H1 — Unemployment drives involuntary churn, with a delay

Both series were **differenced** to avoid spurious correlation between trending levels. Their correlation
was then measured with unemployment shifted 0 to 6 months back.

![Cross-correlation](figures/unemployment_crosscorr.png)

The response peaks at a **3-month lag**, strongest in the Payment-sensitive segment (r ≈ 0.6). A Granger
test shows that past unemployment improves the prediction of involuntary churn beyond churn's own history:

| Segment | Granger p-value (3-month lag) |
|---|---|
| Stable core | 0.0016 |
| Price-sensitive | 0.0044 |
| Eroding | 0.0113 |
| **Payment-sensitive** | **< 0.0001** |

All four are significant at 5%. Because several lags and segments were examined, a conservative
Bonferroni correction for the 24 combinations (4 segments × 6 lags) was also considered. Payment-sensitive
and Stable core remain significant; Price-sensitive and Eroding do not survive this strict correction.

**This finding depends on step 1.** For the portfolio as a whole, the correlation at the 3-month lag is
**0.60 for involuntary churn but only 0.12 for total churn**: the yearly repricing peaks of voluntary churn
drown the signal. Had churn been analysed as a single number, the link with unemployment would most likely
have been missed.

**Size of the effect.** A log-linear regression of involuntary churn on unemployment three months
earlier translates the relationship into business terms. It uses the series in levels, which are not
stationary, so these figures are **descriptive estimates of magnitude**; the inferential evidence is the
differenced cross-correlation and the Granger test above.

![Unemployment effect](figures/unemployment_effect.png)

| Segment | Change in involuntary churn per +1 p.p. of unemployment (3 months earlier) |
|---|---|
| Stable core | +8.5% |
| Price-sensitive | +8.4% |
| Eroding | +9.6% |
| **Payment-sensitive** | **+32.0%** |

### H2 — Inflation drives the size of the repricing spike

For each segment and year, the July–August voluntary churn was compared with the March–June level of the
same year. That ratio was then compared with the 12-month inflation (IPCA) measured in June.

![Repricing spike vs. inflation](figures/repricing_vs_inflation.png)

| Segment | Extra spike per +1 p.p. of inflation | Spearman ρ |
|---|---|---|
| Stable core | +4.9 p.p. | 1.00 |
| **Price-sensitive** | **+16.9 p.p.** | **0.83** |
| Eroding | +1.9 p.p. | 0.60 |
| Payment-sensitive | +1.8 p.p. | 0.31 |

In the Price-sensitive segment, each extra point of inflation adds roughly **17 percentage points** to the
spike (Spearman p ≈ 0.04). The Stable core shows a perfectly consistent ranking (ρ = 1) but a much smaller effect: strength of
association and size of the effect are different things. With only **six repricing years**, this is
**exploratory evidence**, not a precise estimate.

---

## 7. Recommendations

1. **Eroding carriers (priority):** the rise is structural. Review these carriers one by one (network
   changes, service complaints, competitor offers) and add exit surveys to capture the reason for
   cancelling.
2. **Payment-sensitive carriers:** track unemployment as a **3-month leading indicator**. When it rises,
   reinforce collections and offer payment flexibility (instalments, grace periods) before members default.
3. **Price-sensitive carriers:** prepare each repricing in advance. Plan retention campaigns, and offer
   cheaper plan options (downgrades) instead of losing the member. Increase the effort in high-inflation
   years.
4. **Stable core:** protect these relationships and use their service levels as the benchmark.
5. **Watch list:** re-profile young and small carriers once they reach 24 months of history.

## 8. Limitations and next steps

- Correlation and Granger tests show predictive relationships, not proof of causality, and do not
  guarantee better out-of-sample forecasts.
- The unemployment effect sizes come from regressions on non-stationary levels and are descriptive.
- H2 rests on six repricing years and is exploratory.
- Segments describe 2018–2024 behaviour and should be refreshed every year.
- The data is simulated. The method was checked against the simulation's known answer and recovered all
  four profiles and the 3-month delay. Real data would be noisier.
- **Next steps:**
  - a forecasting model per segment, such as SARIMAX with lagged unemployment as an exogenous variable,
    validated out of sample;
  - an exact permutation test for H2;
  - a member-level survival model to target retention actions individually.

---

*Full code and step-by-step analysis: `notebooks/carrier_churn_segmentation.ipynb`.*
