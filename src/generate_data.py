"""
Synthetic data generator for the Carrier Churn Segmentation project.

Story
-----
"Ponte Benefícios" is a FICTIONAL Brazilian health benefits administrator.
It sells collective health plans issued by ~110 health plan carriers
(also fictional) and tracks, every month and for every carrier/plan line,
how many members it started the month with and how many were cancelled:

* cancellations_request    -> the member asked to leave   (voluntary churn)
* cancellations_nonpayment -> the member stopped paying   (involuntary churn)

All names and numbers are simulated. Any resemblance to real companies is
coincidental.

What is planted in the data (so the notebook can show it recovers it)
--------------------------------------------------------------------
1. Four hidden carrier behaviour profiles (see PROFILES below).
2. Involuntary churn reacts to the unemployment rate with a 3-month lag.
3. Voluntary churn spikes in July/August, when plans are repriced; the spike
   is larger when 12-month inflation (IPCA) is higher.
4. Data-quality traps found in real operational data:
   - the same carrier written in different ways (accents, case, punctuation,
     long legal names);
   - several plan lines per carrier and month (needs aggregation);
   - small, recently launched carriers with very noisy rates;
   - months with zero starting members after a carrier exits;
   - one portfolio transfer: a carrier's whole book is moved to another
     carrier and recorded as "cancelled on request".

Usage
-----
    python src/generate_data.py            # writes into ./data
"""

from __future__ import annotations

import pathlib
import unicodedata

import numpy as np
import pandas as pd

SEED = 42
START, END = "2018-01", "2024-12"
LAG_UNEMPLOYMENT = 3  # months

OUT_DIR = pathlib.Path(__file__).resolve().parents[1] / "data"

# --------------------------------------------------------------------------
# Hidden behaviour profiles
# --------------------------------------------------------------------------
# vol / inv      : baseline monthly voluntary / involuntary churn rates
# beta_unemp     : sensitivity of involuntary churn to unemployment (per p.p.)
# repricing      : extra voluntary churn in July (August gets half of it),
#                  scaled by 12-month inflation
# trend          : monthly increase of voluntary churn (absolute rate)
# noise          : month-to-month multiplicative noise (log-sd)
PROFILES = {
    "stable": dict(n=40, vol=0.012, inv=0.005, beta_unemp=0.08, repricing=0.25, trend=0.0, noise=0.08),
    "price_sensitive": dict(n=25, vol=0.024, inv=0.006, beta_unemp=0.08, repricing=1.40, trend=0.0, noise=0.10),
    "payment_sensitive": dict(n=25, vol=0.013, inv=0.018, beta_unemp=0.28, repricing=0.25, trend=0.0, noise=0.10),
    "eroding": dict(n=20, vol=0.016, inv=0.010, beta_unemp=0.10, repricing=0.40, trend=0.00030, noise=0.18),
}

NAME_ROOTS = [
    "Aurora", "Ipê", "Jacarandá", "Cerrado", "Maré Alta", "Alvorada", "Bússola", "Farol",
    "Girassol", "Horizonte", "Serra Azul", "Vale Verde", "Águas Claras", "Pau-Brasil",
    "Rio Doce", "Boa Vista", "Lagoa Santa", "Mar Aberto", "Sol Nascente", "Pedra Branca",
    "Campo Belo", "Monte Alto", "Ouro Fino", "Brisa", "Coral", "Estrela Guia", "Araucária",
    "Bem-te-vi", "Jequitibá", "Caravela",
]
NAME_SUFFIXES = ["Saúde", "Med", "Vida", "Assistência", "Care", "Clínicas"]


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


# --------------------------------------------------------------------------
# Macro-economic indicators
# --------------------------------------------------------------------------
def simulate_macro(months: pd.PeriodIndex, rng: np.random.Generator) -> pd.DataFrame:
    n = len(months)
    t = np.arange(n)
    year = months.year.to_numpy() + (months.month.to_numpy() - 1) / 12

    # Unemployment rate (%): slow decline, sharp 2020 shock, recovery.
    knots_x = [2018.0, 2019.9, 2020.6, 2021.2, 2022.5, 2025.0]
    knots_y = [12.4, 11.3, 14.6, 14.0, 9.3, 6.9]
    unemp = np.interp(year, knots_x, knots_y)
    ar = np.zeros(n)
    for i in range(1, n):
        ar[i] = 0.6 * ar[i - 1] + rng.normal(0, 0.12)
    unemp = unemp + ar

    # Monthly consumer inflation IPCA (%): high in 2021-2022.
    ipca_level = np.interp(year, [2018, 2020.0, 2020.8, 2021.5, 2022.4, 2023.2, 2025],
                           [0.30, 0.25, 0.30, 0.85, 0.80, 0.35, 0.38])
    ipca = ipca_level + rng.normal(0, 0.13, n)

    # Consumer confidence index (pts) - partly mirrors unemployment.
    confidence = 92 - 3.2 * (unemp - 11) + np.cumsum(rng.normal(0, 0.6, n)) * 0.4

    # Policy interest rate SELIC (% p.a.)
    selic = np.interp(year, [2018, 2019.5, 2020.7, 2021.2, 2022.6, 2023.6, 2024.4, 2025],
                      [6.5, 6.5, 2.0, 2.0, 13.75, 13.75, 10.5, 11.0])

    return pd.DataFrame({
        "month": months.astype(str),
        "unemployment_rate": unemp.round(2),
        "ipca_monthly": ipca.round(2),
        "consumer_confidence": confidence.round(1),
        "selic_rate": selic.round(2),
    })


# --------------------------------------------------------------------------
# Carriers
# --------------------------------------------------------------------------
def build_carriers(rng: np.random.Generator) -> pd.DataFrame:
    names = [f"{r} {s}" for r in NAME_ROOTS for s in NAME_SUFFIXES]
    rng.shuffle(names)
    total = sum(p["n"] for p in PROFILES.values())
    names = names[:total]

    rows = []
    i = 0
    for profile, p in PROFILES.items():
        for _ in range(p["n"]):
            rows.append(dict(carrier=names[i], profile=profile))
            i += 1
    carriers = pd.DataFrame(rows)

    n = len(carriers)
    # Carrier-specific multipliers so clusters are not perfectly tight.
    carriers["vol_mult"] = rng.lognormal(0, 0.15, n)
    carriers["inv_mult"] = rng.lognormal(0, 0.15, n)
    # Portfolio size is independent of the behaviour profile on purpose.
    carriers["initial_members"] = np.clip(rng.lognormal(np.log(6000), 1.2, n), 400, 300_000).round()
    carriers["n_plan_lines"] = rng.choice([1, 2, 3], size=n, p=[0.45, 0.35, 0.20])

    # ~15% launched later with a small book; ~6% exit early.
    carriers["start_idx"] = 0
    carriers["end_idx"] = -1
    late = rng.choice(n, size=int(0.15 * n), replace=False)
    carriers.loc[late, "start_idx"] = rng.integers(12, 72, size=len(late))
    carriers.loc[late, "initial_members"] = rng.integers(40, 400, size=len(late))
    remaining = np.setdiff1d(np.arange(n), late)
    early_exit = rng.choice(remaining, size=int(0.06 * n), replace=False)
    carriers.loc[early_exit, "end_idx"] = rng.integers(30, 78, size=len(early_exit))
    return carriers


def name_variants(rng: np.random.Generator, carriers: pd.DataFrame) -> dict[str, list[str]]:
    """Alternative spellings that appear in the raw extract for some carriers."""
    variants: dict[str, list[str]] = {}
    pick = rng.choice(len(carriers), size=16, replace=False)
    for k, idx in enumerate(pick):
        name = carriers.loc[idx, "carrier"]
        if k < 6:
            alt = _strip_accents(name).upper()                     # SERRA AZUL SAUDE
        elif k < 10:
            alt = name.replace(" ", "-").upper()                  # SERRA-AZUL-SAÚDE
        elif k < 13:
            alt = f"{name} "                                      # trailing space
        else:
            alt = f"{name} Planos de Saúde Ltda"                  # long legal name
        variants[name] = [alt]
    return variants


def simulate(seed: int = SEED) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    months = pd.period_range(START, END, freq="M")
    n_m = len(months)

    macro = simulate_macro(months, rng)
    unemp = macro["unemployment_rate"].to_numpy()
    unemp_lag = np.concatenate([np.full(LAG_UNEMPLOYMENT, unemp[0]), unemp[:-LAG_UNEMPLOYMENT]])
    unemp_c = unemp_lag - unemp.mean()
    ipca = macro["ipca_monthly"].to_numpy()
    ipca12 = pd.Series((1 + ipca / 100)).rolling(12, min_periods=1).apply(np.prod, raw=True).to_numpy() - 1
    ipca12 = ipca12 * 100
    month_num = months.month.to_numpy()

    # Annual repricing = part inflation + a medical-cost component that varies by year
    # (so inflation explains the spike only partially, as in real life).
    years = np.unique(months.year)
    medical_component = dict(zip(years, rng.normal(2.5, 1.5, len(years))))
    repricing_driver = np.array([0.6 * ipca12[max(t - 1, 0)] + medical_component[months.year[t]]
                                 for t in range(n_m)]) / 5.0

    # Market-wide monthly shocks shared by every carrier of a profile
    # (campaigns, competitor moves, collection operations...).
    shocks = {name: (rng.lognormal(0, 0.10, n_m), rng.lognormal(0, 0.06, n_m)) for name in PROFILES}

    carriers = build_carriers(rng)
    variants = name_variants(rng, carriers)

    # Portfolio transfer: one large "stable" carrier is absorbed by another.
    stable_idx = carriers.index[(carriers.profile == "stable") & (carriers.start_idx == 0) & (carriers.end_idx == -1)]
    big = carriers.loc[stable_idx].sort_values("initial_members", ascending=False)
    transfer_from = big.index[1]
    transfer_to = big.index[4]
    transfer_month = int(np.where(months == pd.Period("2022-09", "M"))[0][0])
    carriers.loc[transfer_from, "end_idx"] = transfer_month + 1  # zero rows afterwards
    transfer_members = 0

    records = []
    # the transferring carrier is simulated first so the receiving one knows the book size
    order = [transfer_from] + [i for i in carriers.index if i != transfer_from]
    for idx in order:
        c = carriers.loc[idx]
        p = PROFILES[c.profile]
        members = float(c.initial_members)
        growth = rng.normal(0.0015, 0.002)
        end = c.end_idx if c.end_idx >= 0 else n_m
        shares = rng.dirichlet(np.ones(c.n_plan_lines) * 3)

        for t in range(c.start_idx, n_m):
            if t >= end:
                # carrier left: a couple of empty rows remain in the extract
                if t < end + 2:
                    records.append((months[t], c.carrier, "Line A", 0, 0, 0, 0, idx))
                continue

            # ---- rates --------------------------------------------------
            vol = (p["vol"] + p["trend"] * t) * c.vol_mult
            seas = 0.0
            if month_num[t] == 7:
                seas = p["repricing"] * repricing_driver[t]
            elif month_num[t] == 8:
                seas = 0.5 * p["repricing"] * repricing_driver[t - 1]
            elif month_num[t] == 1:
                seas = 0.10
            vol *= (1 + seas)
            inv = p["inv"] * c.inv_mult * np.exp(p["beta_unemp"] * unemp_c[t])
            vol *= rng.lognormal(0, p["noise"]) * shocks[c.profile][0][t]
            inv *= rng.lognormal(0, p["noise"]) * shocks[c.profile][1][t]
            vol, inv = min(vol, 0.5), min(inv, 0.5)

            m = int(round(members))
            if m <= 0:
                break
            canc_inv = rng.binomial(m, inv)
            canc_vol = rng.binomial(m - canc_inv, vol)

            if idx == transfer_from and t == transfer_month:
                canc_vol = m - canc_inv - rng.integers(0, 5)   # whole book moved
                transfer_members = canc_vol

            # ---- split into plan lines ----------------------------------
            line_m = rng.multinomial(m, shares)
            line_inv = rng.multinomial(canc_inv, shares)
            line_vol = rng.multinomial(canc_vol, shares)
            for li in range(c.n_plan_lines):
                lm = max(line_m[li], line_inv[li] + line_vol[li])
                records.append((months[t], c.carrier, f"Line {'ABC'[li]}", lm,
                                line_inv[li] + line_vol[li], line_inv[li], line_vol[li], idx))

            # ---- next month's book ---------------------------------------
            new_sales = rng.poisson(max(members * (vol + inv + growth), 0))
            if c.start_idx > 0 and t - c.start_idx < 24:
                new_sales += rng.poisson(max(members * 0.06, 5))  # ramp-up of new carriers
            members = members - canc_inv - canc_vol + new_sales
            if idx == transfer_to and t == transfer_month:
                members += transfer_members

    raw = pd.DataFrame(records, columns=[
        "month", "carrier", "plan_line", "starting_members",
        "cancellations_total", "cancellations_nonpayment", "cancellations_request", "_idx"])
    raw["month"] = raw["month"].astype(str)

    # ---- inject spelling variants (only in part of the history) -----------
    for canonical, alts in variants.items():
        mask = raw["carrier"] == canonical
        switch = rng.integers(20, 70)
        month_idx = raw.loc[mask, "month"].map(lambda s: months.get_loc(pd.Period(s, "M")))
        swap = mask & (month_idx >= switch).reindex(raw.index, fill_value=False)
        # some lines keep the old spelling -> same carrier twice in one month
        swap &= ~((raw["plan_line"] == "Line B") & (rng.random(len(raw)) < 0.5))
        raw.loc[swap, "carrier"] = alts[0]

    raw = raw.drop(columns="_idx").sample(frac=1, random_state=seed).reset_index(drop=True)

    truth = carriers[["carrier", "profile"]].copy()
    truth["transfer_note"] = ""
    truth.loc[transfer_from, "transfer_note"] = f"book transferred to {carriers.loc[transfer_to, 'carrier']} in 2022-09"
    return raw, macro, truth


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw, macro, truth = simulate()
    raw.to_csv(OUT_DIR / "carrier_churn_monthly.csv", index=False)
    macro.to_csv(OUT_DIR / "macro_indicators.csv", index=False)
    truth.to_csv(OUT_DIR / "simulation_ground_truth.csv", index=False)
    print(f"carrier_churn_monthly.csv : {raw.shape}")
    print(f"macro_indicators.csv      : {macro.shape}")
    print(f"simulation_ground_truth   : {truth.shape}")


if __name__ == "__main__":
    main()
