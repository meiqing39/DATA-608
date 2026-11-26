# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 13:16:42 2026

@author: Maggie
"""

# set up librarie, palettes and graph format
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as patches
import seaborn as sns
from statsmodels.nonparametric.smoothers_lowess import lowess
from scipy.interpolate import make_interp_spline

sns.set_style("white")

# Political lobbying palette
CRIMSON = "#B22222"   # hunger/risk/cost
BLUE    = "#1F5A78"   # protective policy/men/ ROI
GREY    = "#BDBDBD"   # Raw volatility/baselines
DARK    = "#222222"   # Headlines & primary labels

def format_spines(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#dddddd')
    ax.spines['bottom'].set_color('#dddddd')
    ax.tick_params(labelsize=11)
    
    
TILE_GRID = {
    'AK':(0,0), 'ME':(0,11),
    'VT':(1,10), 'NH':(1,11),
    'WA':(2,1), 'ID':(2,2), 'MT':(2,3), 'ND':(2,4), 'MN':(2,5), 'IL':(2,6), 'WI':(2,7), 'MI':(2,8), 'NY':(2,9), 'MA':(2,10), 'RI':(2,11),
    'OR':(3,1), 'NV':(3,2), 'WY':(3,3), 'SD':(3,4), 'IA':(3,5), 'IN':(3,6), 'OH':(3,7), 'PA':(3,8), 'NJ':(3,9), 'CT':(3,10),
    'CA':(4,1), 'UT':(4,2), 'CO':(4,3), 'NE':(4,4), 'MO':(4,5), 'KY':(4,6), 'WV':(4,7), 'VA':(4,8), 'MD':(4,9), 'DE':(4,10),
    'AZ':(5,2), 'NM':(5,3), 'KS':(5,4), 'AR':(5,5), 'TN':(5,6), 'NC':(5,7), 'SC':(5,8), 'DC':(5,9),
    'OK':(6,4), 'LA':(6,5), 'MS':(6,6), 'AL':(6,7), 'GA':(6,8),
    'HI':(7,0), 'TX':(7,4), 'FL':(7,9)}
