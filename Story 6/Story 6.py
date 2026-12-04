# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 13:16:42 2026

@author: Maggie
"""

# set up librarie, palettes and graph format
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as patches
import seaborn as sns
from statsmodels.nonparametric.smoothers_lowess import lowess
from scipy.interpolate import make_interp_spline


# statsmodel lowess used else fall back to polynomial smoothing
try:
    from statsmodels.nonparametric.smoothers_lowess import lowess as sm_lowess
    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False
    print("statsmodels not found. Using polynomial smoothing fallback.")

sns.set_style("white")

#github path link where all the csv files are in
BASE = "https://raw.githubusercontent.com/meiqing39/DATA-608/main/Story%206/"

# save png chart into story 6 folder in, if not in current directory
OUTPUT_DIR = r"C:\Users\Maggie\Documents\CUNYSPS\608\Story 6"
if not os.path.isdir(OUTPUT_DIR):
    OUTPUT_DIR = "."

# Political lobbying palette
CRIMSON = "#B22222"   # hunger/risk/cost
BLUE    = "#1F5A78"   # protective policy/men/ ROI
GREY    = "#BDBDBD"   # Raw volatility/baselines
DARK    = "#222222"   # Headlines & primary labels

#format for charts 
def format_spines(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#dddddd')
    ax.spines['bottom'].set_color('#dddddd')
    ax.tick_params(labelsize=11)
    
    
def wavg(df, val_col, wt_col):
    """Weighted percentage helper (skips missing or zero weights)."""
    valid = df[[val_col, wt_col]].dropna()
    valid = valid[valid[wt_col] > 0]
    if valid.empty:
        return np.nan
    return 100.0 * np.average(valid[val_col], weights=valid[wt_col])

def grouped_wavg(df, group_cols, val_col, wt_col, out_col):
    """Version-safe weighted percentage by group (avoids pandas groupby.apply warnings)."""
    sub = df[group_cols + [val_col, wt_col]].dropna().copy()
    sub = sub[sub[wt_col] > 0]
    sub['_wx'] = sub[val_col] * sub[wt_col]
    agg = sub.groupby(group_cols, observed=True, as_index=False).agg(
        _wx=('_wx', 'sum'),
        _w=(wt_col, 'sum')
    )
    agg[out_col] = 100.0 * agg['_wx'] / agg['_w']
    return agg[group_cols + [out_col]]

def load_cdc_wonder(url):
    """Loads CDC WONDER CSV/TSV exports from GitHub and cleans Excel formatting & footer notes."""
    try:
        df = pd.read_csv(url, sep=None, engine='python', dtype=str, encoding='utf-8-sig')
    except UnicodeDecodeError:
        df = pd.read_csv(url, sep=None, engine='python', dtype=str, encoding='latin1')

    df.columns = df.columns.str.strip()
    if 'Gender' in df.columns and 'Sex' not in df.columns:
        df = df.rename(columns={'Gender': 'Sex'})
    if 'Notes' in df.columns:
        df = df[df['Notes'].isna() | (df['Notes'].str.strip() == '')].copy()

    num_cols = ['Year', 'State Code', 'Deaths', 'Population', 'Crude Rate', 'Age Adjusted Rate']
    for col in num_cols:
        if col in df.columns:
            cleaned = df[col].str.replace(',', '', regex=False).str.strip()
            df[col] = pd.to_numeric(cleaned, errors='coerce')
    return df

def smooth_curve(x, y, frac=0.45):
    """Returns smoothed (xs, ys) coordinates using LOWESS (or quadratic fallback)."""
    mask = ~np.isnan(x) & ~np.isnan(y)
    x_clean, y_clean = np.asarray(x)[mask], np.asarray(y)[mask]
    order = np.argsort(x_clean)
    x_s, y_s = x_clean[order], y_clean[order]
    if HAS_STATSMODELS:
        res = sm_lowess(y_s, x_s, frac=frac, return_sorted=True)
        return res[:, 0], res[:, 1]
    coeffs = np.polyfit(x_s, y_s, deg=2)
    x_grid = np.linspace(x_s.min(), x_s.max(), 120)
    return x_grid, np.polyval(coeffs, x_grid)

FIPS_TO_ABBR = {
    1:'AL', 2:'AK', 4:'AZ', 5:'AR', 6:'CA', 8:'CO', 9:'CT', 10:'DE', 11:'DC',
    12:'FL', 13:'GA', 15:'HI', 16:'ID', 17:'IL', 18:'IN', 19:'IA', 20:'KS',
    21:'KY', 22:'LA', 23:'ME', 24:'MD', 25:'MA', 26:'MI', 27:'MN', 28:'MS',
    29:'MO', 30:'MT', 31:'NE', 32:'NV', 33:'NH', 34:'NJ', 35:'NM', 36:'NY',
    37:'NC', 38:'ND', 39:'OH', 40:'OK', 41:'OR', 42:'PA', 44:'RI', 45:'SC',
    46:'SD', 47:'TN', 48:'TX', 49:'UT', 50:'VT', 51:'VA', 53:'WA', 54:'WV',
    55:'WI', 56:'WY'
}

TILE_GRID = {
    'AK':(0,0), 'ME':(0,11),
    'VT':(1,10), 'NH':(1,11),
    'WA':(2,1), 'ID':(2,2), 'MT':(2,3), 'ND':(2,4), 'MN':(2,5), 'IL':(2,6), 'WI':(2,7), 'MI':(2,8), 'NY':(2,9), 'MA':(2,10), 'RI':(2,11),
    'OR':(3,1), 'NV':(3,2), 'WY':(3,3), 'SD':(3,4), 'IA':(3,5), 'IN':(3,6), 'OH':(3,7), 'PA':(3,8), 'NJ':(3,9), 'CT':(3,10),
    'CA':(4,1), 'UT':(4,2), 'CO':(4,3), 'NE':(4,4), 'MO':(4,5), 'KY':(4,6), 'WV':(4,7), 'VA':(4,8), 'MD':(4,9), 'DE':(4,10),
    'AZ':(5,2), 'NM':(5,3), 'KS':(5,4), 'AR':(5,5), 'TN':(5,6), 'NC':(5,7), 'SC':(5,8), 'DC':(5,9),
    'OK':(6,4), 'LA':(6,5), 'MS':(6,6), 'AL':(6,7), 'GA':(6,8),
    'HI':(7,0), 'TX':(7,4), 'FL':(7,9)
}

AGE_MIDPOINTS = {
    '1-4 years': 2.5, '5-14 years': 9.5, '15-24 years': 19.5,
    '25-34 years': 29.5, '35-44 years': 39.5, '45-54 years': 49.5,
    '55-64 years': 59.5, '65-74 years': 69.5, '75-84 years': 79.5,
    '85+ years': 90.0
}


# LOAD and collect data from Github
# Source 1: U.S. Census Dec 2024 CPS Food Security Supplement ---

cps = pd.read_csv(BASE+ "cps_dec24_slim.csv", low_memory=False)
cps.columns = cps.columns.str.upper().str.strip()

# Detect person & household supplument weights
p_wt = next((c for c in ['PWSUPWGT', 'PWSSWGT', 'PWCMPWGT'] if c in cps.columns), None)
h_wt = next((c for c in ['HHSUPWGT', 'HWHHWGT', 'PWSUPWGT', 'PWSSWGT'] if c in cps.columns), p_wt)
if p_wt is None:
    cps['_WT'] = 1.0
    p_wt = h_wt = '_WT'
    
# Keep valid food security responses (1=secure, 2=low, 3=very low)
cps = cps[cps['HRFS12M1'].isin([1, 2, 3])].copy()
cps['is_insecure']   = cps['HRFS12M1'].isin([2, 3]).astype(int)
cps['is_low_income'] = np.where(cps['HRPOOR'] == 1, 1, np.where(cps['HRPOOR'] == 2, 0, np.nan))
cps['on_snap']       = np.where(cps['HESP1'] == 1, 1, np.where(cps['HESP1'] == 2, 0, np.nan)) if 'HESP1' in cps.columns else np.nan
cps['GESTFIPS']      = pd.to_numeric(cps['GESTFIPS'], errors='coerce')
cps['State_Abbr']    = cps['GESTFIPS'].map(FIPS_TO_ABBR)
cps['Sex']           = cps['PESEX'].map({1: 'Men', 2: 'Women'})

# 2a state food insecurity & low-income (<185% poverty) summary
state_fi  = grouped_wavg(cps, ['GESTFIPS', 'State_Abbr'], 'is_insecure',   p_wt, 'Food_Insecure_Pct')
state_pov = grouped_wavg(cps, ['GESTFIPS', 'State_Abbr'], 'is_low_income', p_wt, 'Low_Income_Pct')
state_cps = state_fi.merge(state_pov, on=['GESTFIPS', 'State_Abbr'], how='inner')

# 2b breakdown by children (<18) & adult age groups by sex
age_bins   = [-1, 17, 29, 44, 59, 74, 120]
age_labels = ['Children (<18)', '18–29', '30–44', '45–59', '60–74', '75+']
cps['Age_Group'] = pd.cut(cps['PRTAGE'], bins=age_bins, labels=age_labels)

demo_long = grouped_wavg(cps, ['Age_Group', 'Sex'], 'is_insecure', p_wt, 'Rate')
demo_df   = demo_long.pivot(index='Age_Group', columns='Sex', values='Rate').reindex(age_labels).reset_index()

# 2c adult outcomes by education (adults age 25+)
adults = cps[cps['PRTAGE'] >= 25].copy()
def map_edu(x):
    if 31 <= x <= 38: return 'No High School\nDiploma'
    if x == 39:       return 'High School\nGraduate'
    if 40 <= x <= 42: return 'Some College /\nAssociate'
    if 43 <= x <= 46: return "Bachelor's\nDegree+"
    return np.nan

adults['Edu_Group'] = adults['PEEDUCA'].apply(map_edu)
edu_order = ['No High School\nDiploma', 'High School\nGraduate',
             'Some College /\nAssociate', "Bachelor's\nDegree+"]

edu_fi   = grouped_wavg(adults, ['Edu_Group'], 'is_insecure', p_wt, 'Food_Insecure_Pct')
edu_snap = grouped_wavg(adults, ['Edu_Group'], 'on_snap',     p_wt, 'SNAP_Pct')
edu_df   = edu_fi.merge(edu_snap, on='Edu_Group', how='left').set_index('Edu_Group').reindex(edu_order).reset_index()

# 2d households WITH children food insecurity rate
hh_id_cols = [c for c in ['HRHHID', 'HRHHID2'] if c in cps.columns]
if hh_id_cols:
    hh_has_child = cps.groupby(hh_id_cols)['PRTAGE'].transform(lambda s: (s < 18).any())
    hh_children  = cps[hh_has_child].drop_duplicates(subset=hh_id_cols)
    pct_hh_children_insecure = wavg(hh_children, 'is_insecure', h_wt)
else:
    pct_hh_children_insecure = wavg(cps[cps['PRTAGE'] < 18], 'is_insecure', p_wt)

# Source 2: CDC WONDER Multiple cause of Death (ICD-10 E40-E46)
cdc_old   = load_cdc_wonder(BASE + "cdc_year_1999_2020.csv")
cdc_new   = load_cdc_wonder(BASE + "cdc_year_2018_2024.csv")
cdc_state = load_cdc_wonder(BASE + "cdc_state.csv").dropna(subset=['State Code', 'Age Adjusted Rate'])
cdc_age   = load_cdc_wonder(BASE + "cdc_age_sex.csv")

# merge 1999-2017 DB + 2018-2024 DB without overlapping years
cdc_year = (pd.concat([cdc_old[cdc_old['Year'] < 2018], cdc_new], ignore_index=True)
      .dropna(subset=['Year', 'Age Adjusted Rate'])
      .sort_values('Year')
      .reset_index(drop=True))

# Clean CDC age by sex mortality curve
cdc_age['Age_Midpoint'] = cdc_age['Ten-Year Age Groups'].str.strip().map(AGE_MIDPOINTS)

cdc_age_piv = (
    cdc_age.dropna(subset=['Age_Midpoint', 'Crude Rate'])
           .pivot(index='Age_Midpoint', columns='Sex', values='Crude Rate')
           .reset_index()
           .sort_values('Age_Midpoint')
)

# Merge state CPS + CDC WONDER
state_merged = state_cps.merge(
    cdc_state[['State Code', 'Age Adjusted Rate', 'Population']],
    left_on='GESTFIPS', right_on='State Code', how='inner'
).rename(columns={'Age Adjusted Rate': 'Malnutrition_AAMR'})

state_merged['Pop_Millions'] = state_merged['Population'] / 1e6

print(f" CPS: {cps.shape} | CDC Years: {len(cdc_year)} | Merged States: {len(state_merged)}")


# PLOT 1 ATTENTION EQUAL AREA STATE TILE GRID MAP + LOWESS 25YR trend

fig1 = plt.figure(figsize=(15.5, 6.5))
gs1 = gridspec.GridSpec(1, 2, width_ratios=[1.25, 1.0], wspace=0.22)

# State tile grid map (CPS-FSS 2024)
ax1a = fig1.add_subplot(gs1[0])
rates_map = dict(zip(state_cps['State_Abbr'], state_cps['Food_Insecure_Pct']))
norm1 = plt.Normalize(state_cps['Food_Insecure_Pct'].min(), state_cps['Food_Insecure_Pct'].max())
cmap1 = plt.get_cmap('Reds')

for abbr, (r, c) in TILE_GRID.items():
    val = rates_map.get(abbr, np.nan)
    color = cmap1(norm1(val)) if not np.isnan(val) else '#eeeeee'
    rect = patches.FancyBboxPatch((c, 7 - r), 0.88, 0.88,
                                  boxstyle="round,pad=0.03,rounding_size=0.1",
                                  facecolor=color, edgecolor='white', lw=1.5)
    ax1a.add_patch(rect)
    txt_col = 'white' if (not np.isnan(val) and norm1(val) > 0.55) else DARK
    ax1a.text(c + 0.44, 7 - r + 0.56, abbr, ha='center', va='center',
              fontsize=9.5, fontweight='bold', color=txt_col)
    if not np.isnan(val):
        ax1a.text(c + 0.44, 7 - r + 0.22, f"{val:.1f}%", ha='center', va='center',
                  fontsize=7.5, color=txt_col)

ax1a.set_xlim(-0.2, 12.2)
ax1a.set_ylim(-0.2, 8.2)
ax1a.axis('off')
ax1a.set_title("Food Insecurity Reaches Every Congressional Delegation in 2024",
               fontsize=12.5, fontweight='bold', loc='left', color=DARK, pad=10)

# raw annual series + LOWESS smoothed trajectory (CDC WONDER 1999–2024)
ax1b = fig1.add_subplot(gs1[1])
x_yr = cdc_year['Year'].values
y_rt = cdc_year['Age Adjusted Rate'].values
xs_yr, ys_yr = smooth_curve(x_yr, y_rt, frac=0.35)

ax1b.plot(x_yr, y_rt, color=GREY, lw=2, marker='o', markersize=4.5,
          label='Annual Raw Rate (Preserves Policy/Pandemic Shocks)')
ax1b.plot(xs_yr, ys_yr, color=CRIMSON, lw=3.5,
          label='LOWESS Smoothed Trend (Long-Term Trajectory)')

peak_idx = int(np.argmax(y_rt))
ax1b.annotate(f"Sharp recent surge:\n{y_rt[peak_idx]:.1f} deaths per 100k\n({int(x_yr[peak_idx])})",
              xy=(x_yr[peak_idx], y_rt[peak_idx]),
              xytext=(x_yr.min() + 2, y_rt[peak_idx] * 0.80),
              color=CRIMSON, fontweight='bold', fontsize=10.5,
              arrowprops=dict(color=CRIMSON, arrowstyle='->', lw=2),
              bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=CRIMSON, lw=1.2))

format_spines(ax1b)
ax1b.set_ylabel('Age-Adjusted Malnutrition/Starvation Deaths (per 100k)',
                fontsize=10.5, fontweight='bold', color='dimgrey')
ax1b.set_title("U.S. Malnutrition Deaths Surged Over 25 Years",
               fontsize=12.5, fontweight='bold', loc='left', color=DARK, pad=10)
ax1b.legend(frameon=False, loc='upper left', fontsize=9.5)

fig1.suptitle("ATTENTION: Hunger Is Not an 'Elsewhere' Problem --> persist across ALL 50 STATES",
              fontsize=16, fontweight='bold', x=0.04, y=0.99, ha='left', color=DARK)
plt.savefig(os.path.join(OUTPUT_DIR, 'fig1_attention_states_timeline.png'), dpi=300, bbox_inches='tight')

# PLOT 2 (WHO): Dumbbell Plot (CPS-FSS) + Spline Mortality Curve (CDC)

fig2 = plt.figure(figsize=(15.5, 6.2))
gs2 = gridspec.GridSpec(1, 2, width_ratios=[1.05, 1.0], wspace=0.28)

# Connected Dumbbell Plot (men vs women across age groups + children)
ax2a = fig2.add_subplot(gs2[0])
y_pos = np.arange(len(demo_df))

ax2a.axhspan(-0.4, 0.4, color='#fdecea', alpha=0.65, zorder=0)
ax2a.hlines(y=y_pos,
            xmin=np.minimum(demo_df['Men'], demo_df['Women']),
            xmax=np.maximum(demo_df['Men'], demo_df['Women']),
            color=GREY, lw=3.2, zorder=1)
ax2a.scatter(demo_df['Men'],   y_pos, color=BLUE,    s=120, label='Men / Boys',    zorder=3)
ax2a.scatter(demo_df['Women'], y_pos, color=CRIMSON, s=120, label='Women / Girls', zorder=3)

child_row = demo_df.iloc[0]
ax2a.text(max(child_row['Men'], child_row['Women']) + 0.6, 0,
          "Highest risk group", va='center', fontsize=10, fontweight='bold', color=CRIMSON)

ax2a.set_yticks(y_pos)
ax2a.set_yticklabels(demo_df['Age_Group'], fontweight='bold', fontsize=11)
ax2a.invert_yaxis()
format_spines(ax2a)
ax2a.set_xlim(0, max(demo_df['Men'].max(), demo_df['Women'].max()) * 1.34)
ax2a.set_xlabel('Food Insecurity Rate (%, Weighted CPS-FSS 2024)', fontsize=10.5, fontweight='bold', color='dimgrey')
ax2a.set_title("Children & Women Face Highest Food Insecurity",
               fontsize=12, fontweight='bold', loc='left', color=DARK)
ax2a.legend(frameon=False, loc='lower right', fontsize=10)

# Smoothed malnutrition mortality curve (Age & Sex)
ax2b = fig2.add_subplot(gs2[1])
for col_name, color, lbl in [('Female', CRIMSON, 'Women'), ('Male', BLUE, 'Men')]:
    if col_name in cdc_age_piv.columns:
        sub = cdc_age_piv[['Age_Midpoint', col_name]].dropna()
        xa, ya = sub['Age_Midpoint'].values, sub[col_name].values
        ax2b.scatter(xa, ya, color=color, alpha=0.45, s=45)
        if len(xa) >= 4:
            x_dense = np.linspace(xa.min(), xa.max(), 200)
            y_dense = np.clip(make_interp_spline(xa, ya, k=3)(x_dense), 0, None)
            ax2b.plot(x_dense, y_dense, color=color, lw=3.2, label=lbl)
        else:
            ax2b.plot(xa, ya, color=color, lw=3.2, label=lbl)

format_spines(ax2b)
ax2b.set_xlabel('Age (Years)', fontsize=10.5, fontweight='bold', color='dimgrey')
ax2b.set_ylabel('Malnutrition/Starvation Deaths per 100k', fontsize=10.5, fontweight='bold', color='dimgrey')
ax2b.set_title("Fatal Malnutrition Spikes Exponentially After Age 65",
               fontsize=12, fontweight='bold', loc='left', color=DARK)
ax2b.legend(frameon=False, loc='upper left', fontsize=10)

fig2.suptitle("NEED: Hidden Faces of U.S. Hunger: Children in Food Insecurity, Seniors in Fatal Malnutrition",
              fontsize=15, fontweight='bold', x=0.04, y=0.99, ha='left', color=DARK)
plt.savefig(os.path.join(OUTPUT_DIR, 'fig2_need_demographics_mortality.png'), dpi=300, bbox_inches='tight')


# PLOT 2 WHY, Dual nonlinear LOWESS bubble plot (Poverty Engine)

fig3, (ax3a, ax3b) = plt.subplots(1, 2, figsize=(15.5, 6.5), sharex=True)
plt.subplots_adjust(wspace=0.22)

mean_pov = state_merged['Low_Income_Pct'].mean()

panels3 = [
    (ax3a, 'Food_Insecure_Pct', 'State Food Insecurity Rate (%)',
     'Food Insecurity Accelerates Above 30% Low-Income Share',
     'Strong link', 'AK', 'High hunger despite\n lower poverty (AK)'),
    (ax3b, 'Malnutrition_AAMR', 'Age-Adjusted Malnutrition Deaths per 100k (CDC)',
     'Fatal Malnutrition Breaks From Poverty Peaking in Lower Poverty States',
     'Weak link', 'UT', 'Highest mortality despite\nmoderate poverty (UT)')
]

for ax, y_col, y_lbl, title, r_strength, outlier_abbr, outlier_note in panels3:
    mean_y = state_merged[y_col].mean()

    # National state-average reference crosshairs
    ax.axvline(mean_pov, color='#999999', linestyle=':', lw=1.3, zorder=1)
    ax.axhline(mean_y,   color='#999999', linestyle=':', lw=1.3, zorder=1)
    ax.text(mean_pov + 0.4, state_merged[y_col].min(), 'Avg low-income',
            fontsize=8.5, color='#777777', va='bottom', ha='left')
    ax.text(state_merged['Low_Income_Pct'].min(), mean_y + 0.25, 'U.S. state avg',
            fontsize=8.5, color='#777777', va='bottom', ha='left')

    # All state bubbles (sized by population)
    sizes = state_merged['Pop_Millions'] * 22 + 40
    ax.scatter(state_merged['Low_Income_Pct'], state_merged[y_col],
               s=sizes, color=GREY, alpha=0.55, edgecolors='white', lw=1, zorder=2)

    # Nonlinear LOWESS smooth curve
    xs, ys = smooth_curve(state_merged['Low_Income_Pct'].values,
                          state_merged[y_col].values, frac=0.6)
    ax.plot(xs, ys, color=CRIMSON, lw=3.2, label='LOWESS smoothed trend', zorder=4)

    #  top 4 highest burden states
    top4 = state_merged.nlargest(4, y_col)
    ax.scatter(top4['Low_Income_Pct'], top4[y_col],
               s=top4['Pop_Millions'] * 22 + 40, color=CRIMSON, alpha=0.9,
               edgecolors='white', lw=1.2, zorder=5)

    for _, row in top4.iterrows():
        if row['State_Abbr'] == outlier_abbr:
            # Explanatory callout for the key non-poverty outlier
            ax.annotate(outlier_note,
                        xy=(row['Low_Income_Pct'], row[y_col]),
                        xytext=(row['Low_Income_Pct'] - 8.5, row[y_col] + (1.5 if y_col == 'Food_Insecure_Pct' else -1.8)),
                        fontsize=9, fontweight='bold', color=CRIMSON,
                        arrowprops=dict(arrowstyle='->', color=CRIMSON, lw=1.3),
                        bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#e6b8b8', lw=1),
                        zorder=6)
        else:
            ax.annotate(row['State_Abbr'], (row['Low_Income_Pct'], row[y_col]),
                        xytext=(7, 3), textcoords='offset points',
                        fontsize=9.5, fontweight='bold', color=CRIMSON, zorder=6)

    # English correlation badge + headroom 
    r_val = state_merged['Low_Income_Pct'].corr(state_merged[y_col])
    ax.text(0.04, 0.91, f"{r_strength}: r = {r_val:.2f}", transform=ax.transAxes,
            fontsize=10.5, fontweight='bold', color=CRIMSON,
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=CRIMSON, lw=1.2), zorder=6)

    y_min = max(0, state_merged[y_col].min() * 0.85) if y_col == 'Food_Insecure_Pct' else -0.5
    ax.set_ylim(y_min, state_merged[y_col].max() * 1.14)

    format_spines(ax)
    ax.set_xlabel('State Population Below 185% Poverty (%)',
                  fontsize=10.5, fontweight='bold', color='dimgrey')
    ax.set_ylabel(y_lbl, fontsize=10.5, fontweight='bold', color='dimgrey')
    ax.set_title(title, fontsize=11.5, fontweight='bold', loc='left', color=DARK, pad=10)
    ax.legend(frameon=False, loc='lower right', fontsize=9.5)

# subtitle note explaining bubble size
fig3.text(0.04, 0.93, "Each circle = one U.S. state (bubble size = state population); red curves show non linear LOWESS trends.",
          fontsize=10, color='#555555', style='italic')

fig3.suptitle("Poverty Fuels Food Insecurity (r = 0.69), While Fatal Malnutrition Extends Beyond Income (r = 0.29)",
              fontsize=14.5, fontweight='bold', x=0.04, y=0.98, ha='left', color=DARK)
plt.savefig(os.path.join(OUTPUT_DIR, 'fig3_need_poverty_correlations.png'), dpi=300, bbox_inches='tight')

# PLOT 3 Children growing into adults ("Fork in the Road")

fig4 = plt.figure(figsize=(15.5, 6.2))
gs4 = gridspec.GridSpec(1, 2, width_ratios=[1.15, 1.0], wspace=0.34, top = 0.8)

# Longitudinal Causal Adult Impacts 
outcomes = pd.DataFrame({
    'Outcome': [
        'Human Capital Index\n(High School / College)',
        'Economic Self-Sufficiency\n(Adult Earnings & Work)',
        'Adult Longevity /\nLife Expectancy',
        'Adult Incarceration\nProbability',
        'Adult Metabolic Syndrome\n(Diabetes / Heart Disease)'
    ],
    'Effect_SD': [0.10, 0.09, 0.08, -0.06, -0.29]
})

ax4a = fig4.add_subplot(gs4[0])
y4 = np.arange(len(outcomes))
cols4 = [BLUE if v > 0 else CRIMSON for v in outcomes['Effect_SD']]

ax4a.axvline(0, color=DARK, lw=1.2, linestyle='--')
ax4a.hlines(y=y4, xmin=0, xmax=outcomes['Effect_SD'], color=cols4, lw=3.8)
ax4a.scatter(outcomes['Effect_SD'], y4, color=cols4, s=135, zorder=3)

for i, val in enumerate(outcomes['Effect_SD']):
    offset = 0.015 if val > 0 else -0.015
    ha_align = 'left' if val > 0 else 'right'
    ax4a.text(val + offset, i, f"{val:+.2f} SD", va='center', ha=ha_align,
              fontsize=10, fontweight='bold', color=cols4[i])
    
    
ax4a.text(-0.015, 1.02, "← Cuts to Disease & Public Cost",
          transform=ax4a.get_xaxis_transform(),
          ha='right', va='bottom', fontsize=9.5, fontweight='bold', color=CRIMSON)

ax4a.text(0.015, 1.02, "Workforce & Health Gains →",
          transform=ax4a.get_xaxis_transform(),
          ha='left', va='bottom', fontsize=9.5, fontweight='bold', color=BLUE)

ax4a.set_yticks(y4)
ax4a.set_yticklabels(outcomes['Outcome'], fontsize=10.5, fontweight='bold')
ax4a.invert_yaxis()
ax4a.set_xlim(-0.42, 0.26)
format_spines(ax4a)
ax4a.set_xlabel('Long-Term Causal Effect of Childhood Nutrition Access (Std. Deviations)',
                fontsize=10, fontweight='bold', color='dimgrey')
ax4a.set_title("With Support: Healthier, Tax Paying Adults",
               fontsize=11.8, fontweight='bold', loc='left', color=DARK, pad=26)

# adult food insecurity & SNAP dependency by education
ax4b = fig4.add_subplot(gs4[1])
y_edu = np.arange(len(edu_df))
bar_h = 0.36

b1 = ax4b.barh(y_edu - bar_h / 2, edu_df['Food_Insecure_Pct'], height=bar_h,
               color=CRIMSON, label='Food Insecure (%)')
b2 = ax4b.barh(y_edu + bar_h / 2, edu_df['SNAP_Pct'].fillna(0), height=bar_h,
               color=GREY, label='Requires SNAP Support (%)')

for bars, col in [(b1, CRIMSON), (b2, '#555555')]:
    for bar in bars:
        w = bar.get_width()
        ax4b.text(w + 0.5, bar.get_y() + bar.get_height() / 2, f"{w:.1f}%",
                  va='center', fontsize=9.5, fontweight='bold', color=col)

ax4b.set_yticks(y_edu)
ax4b.set_yticklabels(edu_df['Edu_Group'], fontsize=10.5, fontweight='bold')
ax4b.invert_yaxis()
format_spines(ax4b)
max_x4 = max(edu_df['Food_Insecure_Pct'].max(), edu_df['SNAP_Pct'].fillna(0).max())
ax4b.set_xlim(0, max_x4 * 1.25)
ax4b.set_xlabel('Share of U.S. Adults Age 25+ (%, CPS-FSS 2024)', fontsize=10.5, fontweight='bold', color='dimgrey')
ax4b.set_title("Without Education Gains: Adult Hunger & Continued Support",
               fontsize=11.8, fontweight='bold', loc='left', color=DARK, pad=26)
ax4b.legend(frameon=False, loc='lower right', fontsize=9.5)

fig4.suptitle("VISUALIZATION: Feeding Kids Today Builds Tomorrow's Workforce—Neglect Locks In Lifelong Costs",
              fontsize=15, fontweight='bold', x=0.04, y=0.97, ha='left', color=DARK)
plt.savefig(os.path.join(OUTPUT_DIR, 'fig4_visualization_adult_outcomes.png'), dpi=300, bbox_inches='tight')

# PLOT 5 ACTION: taxpayer ROI benchmark waffle chart

fig5 = plt.figure(figsize=(15.5, 6.0))
gs5 = gridspec.GridSpec(1, 2, width_ratios=[1.2, 0.9], wspace=0.25, top=0.8) # wafflechart two line title drop below main headline

# Taxpayer ROI Benchmark
roi_df = pd.DataFrame({
    'Policy': [
        'Childhood Nutrition\n(SNAP / Food Stamps)',
        'Early Childhood\nEducation (Head Start)',
        'Adult Job\nTraining',
        'General Adult\nCash Transfers'
    ],
    'MVPF': [62.3, 10.5, 1.5, 0.9]
})

ax5a = fig5.add_subplot(gs5[0])
roi_cols = [BLUE, '#6ba3be', GREY, GREY]
bars5 = ax5a.barh(roi_df['Policy'], roi_df['MVPF'], color=roi_cols, height=0.55)
ax5a.invert_yaxis()
format_spines(ax5a)

for bar, val in zip(bars5, roi_df['MVPF']):
    ax5a.text(val + 1.2, bar.get_y() + bar.get_height() / 2, f"MVPF = {val:.1f}",
              va='center', fontweight='bold', fontsize=11, color=BLUE if val > 20 else DARK)

ax5a.set_xlim(0, 78)
ax5a.set_xlabel('Marginal Value of Public Funds (Benefit per $1 Net Federal Cost)',
                fontsize=10.5, fontweight='bold', color='dimgrey')
ax5a.set_title(" Childhood Nutrition Delivers Incredible Taxpayer Return",
               fontsize=12.5, fontweight='bold', loc='left', color=DARK)

# Waffle chart of household with children
ax5b = fig5.add_subplot(gs5[1])
shaded_squares = int(round(pct_hh_children_insecure))

for idx in range(100):
    r_sq, c_sq = divmod(idx, 10)
    fill = CRIMSON if idx < shaded_squares else '#e6e6e6'
    sq = patches.FancyBboxPatch((c_sq, 9 - r_sq), 0.78, 0.78,
                                boxstyle="round,pad=0.02,rounding_size=0.1",
                                facecolor=fill, edgecolor='none')
    ax5b.add_patch(sq)

ax5b.set_xlim(-0.2, 10)
ax5b.set_ylim(-1.2, 10)
ax5b.axis('off')
ax5b.set_title(f"{pct_hh_children_insecure:.1f}% of U.S. Households With Children\nFace Food Insecurity Right Now",
               fontsize=12.5, fontweight='bold', loc='left', color=DARK)
ax5b.text(0, -0.7, "Each square = 1% of U.S. households with children (Red = Food Insecure)",
          fontsize=9.5, fontweight='bold', color=CRIMSON)

fig5.suptitle("ACTION: Funding Childhood & Senior Nutrition Is Both Urgent and Fiscally Self Funding",
              fontsize=15.5, fontweight='bold', x=0.04, y=0.99, ha='left', color=DARK)
plt.savefig(os.path.join(OUTPUT_DIR, 'fig5_action_roi_waffle.png'), dpi=300, bbox_inches='tight')

# Render all 5 plots
plt.show()
print("All 5 figures saved to:", OUTPUT_DIR)