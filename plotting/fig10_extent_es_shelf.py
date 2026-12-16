#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Dec  4 16:24:40 2026

@author: nsteiger
"""



# In[1]
# This section is needed for all sections below - run it first
# following sections can be executed independently

# load necessary functions
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import linregress, t
import xarray as xr
import calendar
import matplotlib.gridspec as gridspec
import pandas as pd
import pwlf

from statsmodels.tsa.stattools import acf


# --- paths ----
plot_folder = '/data2/BIOCEAN5D/Connectivity/2026_01_08_seeding5days_1993-2024/paper/figures/'
results_folder = '/data2/BIOCEAN5D/Connectivity/2026_01_08_seeding5days_1993-2024/results/origin/'


# -- general settings-----
area_labels = ['south', 'west', 'north', 'fr_shelf', 'es_shelf', 'fr_slope', 'es_slope', 'deep']
bathy_levels = [-1000,-200,0]



# -- needed functions--------

def two_modes(col):
    vals, counts = np.unique(col,return_counts=True)
    order = np.argsort(-counts)
    first = vals[order[0]]
    second = vals[order[1]] if len(order) > 1 else np.nan
    return first, second


def compute_trend(lat_max_anom):
    """
    Compute monthly anomalies and autocorrelation-corrected linear trend.

    lat_max_anom : array-like
        Monthly time series anomalie (length = n_years * 12)

    """

    # Linear trend
    tm = np.arange(len(lat_max_anom))

    slope, intercept, r_value, p_ols, stderr = linregress(tm, lat_max_anom)

    # Lag-1 autocorrelation
    r1 = acf(lat_max_anom, nlags=1)[1]

    # Effective sample size
    N = len(lat_max_anom)
    Neff = N * (1 - r1) / (1 + r1)

    # Corrected standard error
    stderr_adj = stderr * np.sqrt(N / Neff)

    # Corrected p-value
    t_stat = slope / stderr_adj
    p_corr = 2 * (1 - t.cdf(np.abs(t_stat), df=max(Neff - 2, 1)))

    return {
        "anomalies": lat_max_anom,
        "slope": slope,
        "intercept": intercept,
        "r_value": r_value,
        "p_ols": p_ols,
        "p_corr": p_corr,
        "stderr": stderr,
        "stderr_adj": stderr_adj,
        "r1": r1,
        "N": N,
        "Neff": Neff,
    }



def piecewise_trend(years, values, label=''):

    # --------------------------
    # Piecewise regression
    # --------------------------

    pw = pwlf.PiecewiseLinFit(years, values)

    breaks = pw.fit(2)

    bp = int(round(breaks[1]))

    print(f'\n--- {label} ---')
    print('Breaks:', breaks)
    print(f'Breakpoint year = {bp}')

    # --------------------------
    # Pre- and post-break periods
    # --------------------------

    pre_mask = years <= bp
    post_mask = years >= bp

    pre_years  = years[pre_mask]
    pre_values = values[pre_mask]

    post_years  = years[post_mask]
    post_values = values[post_mask]

    # --------------------------
    # Linear trends
    # --------------------------

    s1 = linregress(pre_years, pre_values)
    s2 = linregress(post_years, post_values)

    print(
        f'Pre-{bp} trend: '
        f'{s1.slope*10:.3f} deg latitude decade-1'
    )
    print(f'Pre-{bp} p: {s1.pvalue:.4f}')

    print(
        f'Post-{bp} trend: '
        f'{s2.slope*10:.3f} deg latitude decade-1'
    )
    print(f'Post-{bp} p: {s2.pvalue:.4f}')

    # --------------------------
    # Autocorrelation
    # --------------------------

    r1_pre = acf(pre_values, nlags=1)[1]
    r1_post = acf(post_values, nlags=1)[1]

    print(f'Pre-{bp} lag-1 ACF:  {r1_pre:.3f}')
    print(f'Post-{bp} lag-1 ACF: {r1_post:.3f}')

    return {
        'breaks': breaks,
        'breakpoint': bp,
        'pre_trend_decade': s1.slope * 10,
        'pre_p': s1.pvalue,
        'pre_acf': r1_pre,
        'post_trend_decade': s2.slope * 10,
        'post_p': s2.pvalue,
        'post_acf': r1_post,
        'pre_fit': s1,
        'post_fit': s2
    }


# In[2]
# Calculate northward extent metrics (run once)

mos = np.arange(1,13)
yrs = np.arange(1994, 2025)

age = 90
orig = 5
perc = 99.5

M = len(mos)
Y = len(yrs)

H = np.full((M, Y), np.nan)

lat_max_ipc = []
lat_orig_all = []
lat_orig_nov = []
time = []

for iy, yr in enumerate(yrs):

    origin_file = f'{results_folder}/Lon_Lat_Origin_{yr}_year.nc'
    ds = xr.open_dataset(origin_file, decode_times=True)

    for im, mo in enumerate(mos):

        ds_mo = ds.where(ds['month'] == mo, drop=True)

        time.append(pd.Timestamp(year=yr, month=mo, day=1))

        lat_ini = np.asarray(ds_mo['lat_00'].values).ravel()
        origin_age = np.asarray(ds_mo[f'origin_{age:02d}'].values).ravel()

        lat_orig = lat_ini[origin_age == orig]

        lat_orig_all.extend(lat_orig)

        if mo == 11:
            lat_orig_nov.extend(lat_orig)

        if lat_orig.size > 0:

            p = np.percentile(lat_orig, perc)

            H[im, iy] = p
            lat_max_ipc.append(p)

        else:

            H[im, iy] = np.nan
            lat_max_ipc.append(np.nan)

lat_max_ipc = np.asarray(lat_max_ipc)
lat_orig_all = np.asarray(lat_orig_all)
lat_orig_nov = np.asarray(lat_orig_nov)

time = pd.to_datetime(time)

# --------------------------------------------------
# Monthly climatology
# --------------------------------------------------

H_monthly_clim = np.nanmean(H, axis=1)
H_monthly_std  = np.nanstd(H, axis=1)

H_clim_2d = np.tile(H_monthly_clim[:, None], (1, Y))

H_anom = H - H_clim_2d

# --------------------------------------------------
# Calendar-year annual means
# --------------------------------------------------

H_yearly_anom = np.nanmean(H_anom, axis=0)
H_yearly_std  = np.nanstd(H_anom, axis=0)

# --------------------------------------------------
# Monthly anomaly time series
# --------------------------------------------------

month_idx = np.tile(np.arange(12), Y)

lat_max_anom = lat_max_ipc - H_monthly_clim[month_idx]

# --------------------------------------------------
# Jul-Jun annual means
# --------------------------------------------------

years_jj = np.array(yrs[:-1])

H_yearly_anom_jj = np.array([np.nanmean(np.r_[H_anom[6:, i], H_anom[:6, i+1]]) for i in range(Y-1)])
H_yearly_std_jj = np.array([np.nanstd(np.r_[H_anom[6:, i], H_anom[:6, i+1]]) for i in range(Y-1)])

# --------------------------------------------------
# Jul-Jun Hovmöller
# --------------------------------------------------

H_anom_jj = np.full((12, Y-1), np.nan)
for iy in range(Y-1):
    H_anom_jj[:, iy] = np.r_[H_anom[6:, iy], H_anom[:6, iy+1]]

# --------------------------------------------------
# Jul-Jun seasonal cycle
# --------------------------------------------------

H_monthly_clim_jj = np.r_[H_monthly_clim[6:], H_monthly_clim[:6]]
H_monthly_std_jj = np.r_[H_monthly_std[6:], H_monthly_std[:6]]

month_labels_jj = list(calendar.month_abbr[1:13])
month_labels_jj = month_labels_jj[6:] + month_labels_jj[:6]


# In[3]
# Trend analysis

# --------------------------
# Monthly trend
# --------------------------

res_monthly = compute_trend(lat_max_anom)

trend_decade = res_monthly['slope'] * 12 * 10

print(f"Slope: {res_monthly['slope']:.6f}")
print(f"Lag-1 ACF: {res_monthly['r1']:.3f}")
print(f"Neff: {res_monthly['Neff']:.1f}")
print(f"OLS p-value: {res_monthly['p_ols']:.4g}")
print(f"Corrected p-value: {res_monthly['p_corr']:.4g}")
print(f"Trend = {trend_decade:.3f} ° latitude decade⁻¹")

# --------------------------
# Annual series
# --------------------------

annual = (pd.DataFrame({'time': time,
        'anom': lat_max_anom
    })
    .groupby(lambda i: time[i].year)['anom']
    .mean()
)

years_annual = annual.index.values
annual_values = annual.values

# --------------------------
# Piecewise regression
# --------------------------

calendar_trend = piecewise_trend(np.array(yrs), H_yearly_anom, label='Calendar year')
jj_trend = piecewise_trend(years_jj, H_yearly_anom_jj,label='Jul-Jun year')


# In[4]
# --------------------------
# --- Plot the Hovmöller ---
# --------------------------

fig = plt.figure(figsize=(6.8,3.4))

# GridSpec: 2 rows, 2 columns
# Row 0: only one panel across both columns
# Row 1: narrow left (seasonal cycle) + wide right (Hovmöller)
gs = gridspec.GridSpec(2, 2, height_ratios=[1.2, 4], width_ratios=[0.6, 4], hspace=0.1, wspace=0.05)

x = np.arange(Y)
y = np.arange(M)

# -----------------------------------------------
# (A) Top panel — Yearly anomaly time series
# -----------------------------------------------

ax_top = fig.add_subplot(gs[0, 1])

ax_top.plot(x, H_yearly_anom, marker='o', color='black', markersize=2)

ax_top.fill_between(x, H_yearly_anom - H_yearly_std, H_yearly_anom + H_yearly_std, 
    color='gray', edgecolor='none', alpha=0.3, label='±1 std')

ax_top.axhline(0, color='gray', linewidth=0.8)

ax_top.set_ylabel("Latitude\nanom. [°N]")

ax_top.set_xticks(x)
ax_top.set_xticklabels([])

ax_top.text(0.5,0.6,'(a)')

# --------------------
# (B) LEFT panel: Seasonal cycle
# --------------------

ax_left = fig.add_subplot(gs[1,0])

ax_left.plot(H_monthly_clim, y, marker='o', color='black', markersize=2)

ax_left.fill_betweenx(y, H_monthly_clim - H_monthly_std, H_monthly_clim + H_monthly_std,
    color='gray', edgecolor='none', alpha=0.3)

ax_left.set_xticks([46,47,48])
ax_left.set_ylim(M-0.5, -0.5)

ax_left.set_yticks(y)
ax_left.set_yticklabels([calendar.month_abbr[m][0] for m in mos])

ax_left.set_xlabel('Latitude [°N]')

ax_left.text(46.3,1,'(b)')

for spine in ax_left.spines.values():
    spine.set_visible(True)
    spine.set_linewidth(1.1)

# --------------------
# (C) RIGHT panel: Hovmöller anomaly
# --------------------

ax_hov = fig.add_subplot(gs[1,1])

data_anom = np.ma.masked_invalid(H_anom)

cmap = plt.get_cmap('RdBu_r').copy()
cmap.set_bad(color='lightgray')

mesh = ax_hov.pcolormesh(x, y, data_anom, cmap=cmap, shading='nearest')

ax_hov.set_xticks(x)
ax_hov.set_xticklabels([str(yy) for yy in yrs],rotation=90)

ax_hov.set_yticks(y)
ax_hov.set_yticklabels([])

ax_hov.set_xlabel('Year')

ax_hov.invert_yaxis()

ax_hov.text(0.5,1,'(c)')

vmin, vmax = -1.2, 1.2
mesh.set_clim(vmin=vmin, vmax=vmax)

cbar = fig.colorbar(mesh, ax=ax_hov, pad=0.02)
cbar.set_label('Latitude anomaly [°N]')

# --- MATCH ax_top WIDTH TO ax_hov WIDTH ---

hov_pos = ax_hov.get_position()
top_pos = ax_top.get_position()

ax_top.set_position([hov_pos.x0, top_pos.y0, hov_pos.width, top_pos.height])

ax_top.set_xlim(ax_hov.get_xlim())
ax_top.margins(x=0)

plt.rcParams.update({
    "font.size": 9,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8
})

fig.tight_layout()

fig.savefig(f'{plot_folder}/Figure_10_Northward_extent_99.5.png', bbox_inches='tight')

plt.show()



# In[5]

# --------------------------
# --- Plot the Hovmöller ---
# --------------------------

fig = plt.figure(figsize=(6.8,3.4))

gs = gridspec.GridSpec(2, 2, height_ratios=[1.2, 4], width_ratios=[0.6, 4], hspace=0.1, wspace=0.05)

x = np.arange(Y-1)
y = np.arange(12)

# -----------------------------------------------
# (A) Top panel — Yearly anomaly time series
# -----------------------------------------------

ax_top = fig.add_subplot(gs[0, 1])

ax_top.plot(x, H_yearly_anom_jj, marker='o', color='black', markersize=2)

ax_top.fill_between(x, H_yearly_anom_jj - H_yearly_std_jj, H_yearly_anom_jj + H_yearly_std_jj,
    color='gray', edgecolor='none', alpha=0.3, label='±1 std')

ax_top.axhline(0, color='gray', linewidth=0.8)

ax_top.set_ylabel("Latitude\nanom. [°N]")

ax_top.set_xticks(x)
ax_top.set_xticklabels([])

ax_top.text(0.5,-0.6,'(a)')

# --------------------
# (B) LEFT panel: Seasonal cycle
# --------------------

ax_left = fig.add_subplot(gs[1,0])

ax_left.plot(H_monthly_clim_jj, y, marker='o', color='black', markersize=2)

ax_left.fill_betweenx(y, H_monthly_clim_jj - H_monthly_std_jj, H_monthly_clim_jj + H_monthly_std_jj,
    color='gray', edgecolor='none', alpha=0.3)

ax_left.set_xticks([46,47,48])
ax_left.set_ylim(11.5, -0.5)

ax_left.set_yticks(y)
ax_left.set_yticklabels([month_labels_jj[m][0] for m in range(12)])

ax_left.set_xlabel('Latitude [°N]')

ax_left.text(47.5,1,'(b)')

for spine in ax_left.spines.values():
    spine.set_visible(True)
    spine.set_linewidth(1.1)

# --------------------
# (C) RIGHT panel: Hovmöller anomaly
# --------------------

ax_hov = fig.add_subplot(gs[1,1])

data_anom = np.ma.masked_invalid(H_anom_jj)

cmap = plt.get_cmap('RdBu_r').copy()
cmap.set_bad(color='lightgray')

mesh = ax_hov.pcolormesh(x, y, data_anom, cmap=cmap, shading='nearest')

ax_hov.set_xticks(x)

ax_hov.set_xticklabels([f'{yy%100:02d}/{(yy+1)%100:02d}' for yy in years_jj],rotation=90)

ax_hov.set_yticks(y)
ax_hov.set_yticklabels([])

ax_hov.set_xlabel('Seasonal Year (Jul–Jun)')
ax_hov.invert_yaxis()

ax_hov.text(0.5,1,'(c)')

vmin, vmax = -1.2, 1.2
mesh.set_clim(vmin=vmin, vmax=vmax)

cbar = fig.colorbar(mesh, ax=ax_hov, pad=0.02)
cbar.set_label('Latitude anomaly [°N]')

# --- MATCH ax_top WIDTH TO ax_hov WIDTH ---

hov_pos = ax_hov.get_position()
top_pos = ax_top.get_position()

ax_top.set_position([hov_pos.x0, top_pos.y0, hov_pos.width, top_pos.height])

ax_top.set_xlim(ax_hov.get_xlim())
ax_top.margins(x=0)

plt.rcParams.update({
    "font.size": 9,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8
})

fig.tight_layout()

fig.savefig(f'{plot_folder}/Figure_10_Northward_extent_seasonYear_99.5.png',bbox_inches='tight')

plt.show()