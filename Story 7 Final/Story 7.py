# -*- coding: utf-8 -*-
"""
Created on Tue Dec 15 10:48:05 2026

@author: Maggie
"""

from pathlib import Path
from functools import reduce
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as patches
import matplotlib.dates as mdates
import seaborn as sns


sns.set_style("white") # keep style consistent

# Control Panel

try:
    SCRIPT_DIR = Path(__file__).resolve().parent  #built in path variable __file__ in place of Story_7.py, .resolve() turns it into a clean path, .parent strips filename to leave just folder (\608\Story 7)
except NameError:
    SCRIPT_DIR = Path.cwd()   # can be used in google colab or Jupyter notebook
    
LOCAL_CSV      = SCRIPT_DIR / "fed_mandate_25yr.csv"
GITHUB_CSV_URL = "https://github.com/meiqing39/DATA-608/tree/main/Story%207%20Final/fed_mandate_25yr.csv"

# Pin 25 year window - cloning the repo reproduces identical charts (reproducible)
START_DATE = "2001-09-01"
END_DATE   = "2026-09-01"

# Unified Color Palette
CRIMSON    = "#B22222"   # Inflation pressure, overheating, inflation breach
SLATE_BLUE = "#1F5A78"   # Fed policy rate, restrictive stance, dual mandate met
AMBER      = "#D97706"   # Unemployment stress, labor market lag
MAROON     = "#5C1111"   # Stagflation / both targets breached
GREY       = "#BDBDBD"   # Raw volatility, historical context, neutral baselines
DARK       = "#222222"   # Primary headlines & reference lines

# Congressional Mandate Tolerance Bands
CPI_MAX_TARGET   = 3.0   # Price stability band ceiling (Fed 2% target +/- 1%)
UNEMP_MAX_TARGET = 5.0   # Full employment benchmark ceiling

def format_spines(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#dddddd')
    ax.spines['bottom'].set_color('#dddddd')
    ax.tick_params(labelsize=10.5)

def smooth_series(x_num, y_vals, frac=0.18):
    #Returns LOWESS smoothed y-values aligned to x_num "
    x_arr = np.asarray(x_num, dtype=float)
    y_arr = np.asarray(y_vals, dtype=float)
    mask = ~np.isnan(x_arr) & ~np.isnan(y_arr)
    xm, ym = x_arr[mask], y_arr[mask]
    coeffs = np.polyfit(xm, ym, deg=3)
    return xm, np.polyval(coeffs, xm)

def val_at(frame, date_str, col):
    """Safely returns the closest (date, value) pair to date_str."""
    idx = (frame['date'] - pd.Timestamp(date_str)).abs().idxmin()
    return frame.loc[idx, 'date'], frame.loc[idx, col]


### 3 STEP DATA LOADER ###

def fetch_fred_keyless(): #RETRIEVE live FEDFUNDS, CPIAUCSL (YoY %), and UNRATE from FRED CSVs."""
    base = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
    
    def pull(series_id, col_name):
        # Start in 2000 so 12-month YoY % CPI is complete before START_DATE
        url = f"{base}{series_id}&cosd=2000-01-01"
        d = pd.read_csv(url, na_values=["."])
        d = d.iloc[:, :2].copy()
        d.columns = ['date', col_name]
        d['date'] = pd.to_datetime(d['date'])
        d[col_name] = pd.to_numeric(d[col_name], errors='coerce')
        return d.sort_values('date').reset_index(drop=True)
    
    fed = pull('FEDFUNDS', 'fed_funds_rate')
    time.sleep(1)  # Respect FRED's 1-second crawl delay
    cpi = pull('CPIAUCSL', 'cpi_index')
    time.sleep(1)
    unemp = pull('UNRATE', 'unemployment_rate')     
    
    # 12 months  YoY % change (matches FRED API units='pc1')
    cpi['inflation_rate'] = cpi['cpi_index'].pct_change(12) * 100
    cpi = cpi[['date', 'inflation_rate']]

    merged = reduce(lambda l, r: pd.merge(l, r, on='date', how='outer'), [fed, cpi, unemp])
    merged = merged[(merged['date'] >= START_DATE) & (merged['date'] <= END_DATE)]
    return merged.dropna().sort_values('date').reset_index(drop=True)


def get_fed_data(): # Step 1: Live keyless FRED -> Step 2: Local CSV -> Step 3: GitHub raw CSV
    try:
        print("Fetching live 25-year series from FRED (no API key needed)...")
        data = fetch_fred_keyless()
        data.to_csv(LOCAL_CSV, index=False)
        print(f"Loaded {len(data)} monthly rows from FRED & updated {LOCAL_CSV.name}.")
        return data
    except Exception as e:
        print(f"Live FRED fetch unavailable ({e}). Trying cached fallbacks...")

    if LOCAL_CSV.exists():
        print(f"Loading local cached CSV: {LOCAL_CSV.name}")
        return pd.read_csv(LOCAL_CSV, parse_dates=['date']).sort_values('date').reset_index(drop=True)

    print("Loading reproducible backup CSV from GitHub...")
    return pd.read_csv(GITHUB_CSV_URL, parse_dates=['date']).sort_values('date').reset_index(drop=True)


df = get_fed_data()
# Derived analytical metrics
df['real_rate']    = df['fed_funds_rate'] - df['inflation_rate']
df['cpi_breach']   = df['inflation_rate'] > CPI_MAX_TARGET
df['unemp_breach'] = df['unemployment_rate'] > UNEMP_MAX_TARGET

def classify_mandate(row):
    if not row['cpi_breach'] and not row['unemp_breach']:
        return 'Both Met'
    if row['cpi_breach'] and not row['unemp_breach']:
        return 'Inflation Breach'
    if not row['cpi_breach'] and row['unemp_breach']:
        return 'Jobs Breach'
    return 'Both Breached'

df['status'] = df.apply(classify_mandate, axis=1)
STATUS_COLORS = {
    'Both Met':         SLATE_BLUE,
    'Inflation Breach': CRIMSON,
    'Jobs Breach':      AMBER,
    'Both Breached':    MAROON
}

latest = df.iloc[-1]
date_span = f"{df['date'].min().year}–{df['date'].max().year}"
pct_both_met = (df['status'] == 'Both Met').mean() * 100
print(f"Span: {date_span} | Months: {len(df)} | Both Targets Met: {pct_both_met:.1f}% of months")
