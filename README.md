# Carrier Churn Segmentation
### Voluntary vs. involuntary churn at a health benefits administrator

**Author:** Talita Dias · [talitadias.tx@gmail.com](mailto:talitadias.tx@gmail.com)

A data science case study that segments ~100 health plan carriers by **how** their members leave, studies
how churn evolves over time in each segment, and tests whether churn responds to the economy, and with
what delay.

> All data is **simulated** (`src/generate_data.py`). *Ponte Benefícios* and every carrier name are
> fictional. The methodology reproduces an analysis I originally designed on real operational data,
> rebuilt here with simulated data and several methodological improvements.

📄 **Analysis report:** [`reports/report.md`](reports/report.md)

---

## Business problem

A health benefits administrator sells collective health plans issued by many carriers. Members leave
for two very different reasons:

| | Voluntary churn | Involuntary churn |
|---|---|---|
| Recorded as | cancellation on request | cancellation for non-payment |
| Typical drivers | price, network, service | the member's ability to pay |
| Typical actions | retention offers, plan downgrades | collections, payment flexibility |

Treating them as one number hides both problems. The project answers three questions:

1. Are there groups of carriers with similar churn behaviour, independent of their size?
2. How does churn evolve over time in each group: trend, seasonality, stability?
3. Does churn respond to the economy, and with what delay?

## Analytical approach

The analysis is a chain of four steps. Each one answers a question raised by the previous step:

```
1. Split churn by reason  →  2. Group carriers  →  3. Study each segment  →  4. Link churn to
   WHY members leave           WHO loses them          WHEN they leave          the economy: WHAT drives it
```

1. **Split churn by reason.** Voluntary and involuntary churn have different causes and call for different
   actions, so every later step treats them separately.
2. **Group carriers by behaviour.** Studying ~100 carriers one by one cannot be acted on, and a portfolio
   average hides carriers that behave in opposite ways. Segments become the unit of analysis.
3. **Study each segment over time.** Each segment gets one reliable series, which shows whether its churn
   is structural, cyclical or tied to the calendar.
4. **Link churn to the economy.** The time patterns suggest causes (a 2020 shock, a peak every July), which
   are then tested against economic indicators, with the delay at which they act.

Step 1 is what makes step 4 work: the link with unemployment is clear in involuntary churn (correlation 0.60
at a 3-month lag) but almost invisible in total churn (0.12).

## Key findings

| Segment | Carriers | Share of members* | Profile |
|---|---|---|---|
| **Stable core** | 37 | ~38% | Low, steady churn |
| **Price-sensitive** | 22 | ~21% | Voluntary churn roughly doubles in July, when plans are repriced |
| **Payment-sensitive** | 21 | ~23% | ~52% of all non-payment cancellations |
| **Eroding** | 20 | ~18% | Voluntary churn rose from ~2.0% to ~4.4% a month between 2018 and 2024 |

*\*Share of the average monthly members of the 100 segmented carriers.*

- **Unemployment is a ~3-month leading indicator of involuntary churn.** In the Payment-sensitive segment, each additional percentage point of unemployment is associated with an estimated 32% relative increase in involuntary churn three months later, about four times the estimated effect in the other segments (descriptive estimate; Granger p < 0.0001).
- **Higher inflation is associated with larger repricing-related churn spikes**, mainly in the Price-sensitive segment (exploratory analysis based on six repricing years).
- **Segments reflect behaviour, not carrier size**: no evidence that size differs across segments
  (Kruskal–Wallis, p ≈ 0.96).

Recommendations for each segment are in section 8 of the notebook.


## Visual Highlights

### Carrier Behavioral Segments

![Segment Profiles](reports/figures/segment_centroids.png)

### Churn Evolution by Segment

![Churn by Segment](reports/figures/churn_by_segment.png)

[View the complete analysis report (PDF)](reports/report.pdf)


## Techniques used

| Step | Method |
|---|---|
| Data quality | Carrier-name standardisation (accents, case, punctuation, legal suffixes), plan-line aggregation, detection of a portfolio transfer disguised as churn |
| Churn metrics | Voluntary / involuntary split; member-weighted rates, never rounded during analysis |
| Segmentation | Behaviour features (level, volatility, trend, repricing uplift); standardisation; Ward hierarchical clustering; number of segments chosen by silhouette and Calinski–Harabasz; size-bias check (Kruskal–Wallis) |
| Time series | ADF + KPSS stationarity tests; ACF/PACF; multiplicative seasonal decomposition |
| Economy | Two explicit hypotheses; differenced series to avoid spurious correlation; cross-correlation with 0–6 month lags; Granger causality; log-linear effect size |
| Validation | Segments and delay compared against the simulation's ground truth (Adjusted Rand Index) |

### Improvements over the first version of this analysis

- Churn rates are member-weighted and no longer rounded before modelling.
- Very small carriers are excluded from profiling instead of distorting the clusters.
- The number of clusters is chosen with quality metrics instead of a fixed distance threshold.
- Carrier names are standardised so that one carrier is not split into several histories.
- Portfolio transfers are separated from real churn.
- The economic analysis uses differenced series, lags and a small set of hypotheses instead of a
  same-month correlation matrix of many collinear indicators.
- The notebook ends with written conclusions and recommendations.

## Repository structure

```
carrier-churn-segmentation/
├── data/
│   ├── carrier_churn_monthly.csv      # carrier × plan line × month (raw, with quality issues)
│   ├── macro_indicators.csv           # unemployment, IPCA inflation, consumer confidence, SELIC
│   └── simulation_ground_truth.csv    # true profiles, used only in the validation appendix
├── notebooks/
│   └── carrier_churn_segmentation.ipynb
├── reports/
│   ├── report.md / report.pdf         # analysis report
│   └── figures/                       # charts used in the report
├── src/
│   └── generate_data.py               # regenerates all data (fixed seed)
├── requirements.txt
└── README.md
```

## How to run

```bash
pip install -r requirements.txt
python src/generate_data.py          # optional: data is already in data/
cd notebooks
jupyter notebook carrier_churn_segmentation.ipynb
```

Python 3.10+. The notebook in this repository was executed with Python 3.13 and statsmodels 0.14.6.
