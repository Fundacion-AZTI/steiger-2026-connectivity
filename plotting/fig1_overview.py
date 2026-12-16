#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Nov 26 14:37:11 2026

Plot larger area of northeast Atlantic with selected depth contours and highlight study area with red box.

@author: nsteiger
"""

import matplotlib.pyplot as plt
import netCDF4 as nc
import numpy as np

bathy_file = '/data2/BIOCEAN5D/Data/GEBCO_26_11_2026/gebco_2026_n65.0_s25.0_w-20.0_e10.0.nc'
plot_folder = '/data2/BIOCEAN5D/Connectivity/2026_01_08_seeding5days_1993-2024/paper/figures/'





# ---- function to read bathymetry data ------
def read_bathymetry(bathy_file):
    bathy_data = nc.Dataset(bathy_file, model='r')
    return {
        'lon': bathy_data.variables['lon'][:],
        'lat': bathy_data.variables['lat'][:],
        'depth': bathy_data.variables['elevation'][:]
    }

# -------------------------------------
# Load bathymetry
# -------------------------------------
bathy_data = read_bathymetry(bathy_file)

# Domain
lon_min, lon_max = -18, 6
lat_min, lat_max = 30, 60

# Bathymetric contour levels (GEBCO elevations are negative)
bathy_levels = [-4000, -3000, -2000, -1000, -500, -200]


bob_lon_min = -13
bob_lon_max = -1
bob_lat_min = 38.9
bob_lat_max = 50.6

# -------------------------------------
# Create figure
# -------------------------------------
aspect = (lon_max - lon_min) * np.cos(np.deg2rad(45)) / (lat_max - lat_min)
height = 4.5
width = height * aspect

fig = plt.figure(figsize=(width, height))

# Bathymetric contours
cs = plt.contour(
    bathy_data['lon'],
    bathy_data['lat'],
    bathy_data['depth'],
    levels=bathy_levels,
    colors='black',
    linewidths=0.5
)

# Optional contour labels
# plt.clabel(cs, fmt='%d', fontsize=6)

# Land mask
levels = [-1e9, 0, 1e9]
colors = ['none', 'lightgray']

plt.contourf(
    bathy_data['lon'],
    bathy_data['lat'],
    bathy_data['depth'],
    levels=levels,
    colors=colors
)

# Coastline
plt.contour(
    bathy_data['lon'],
    bathy_data['lat'],
    bathy_data['depth'],
    levels=[0],
    colors='black',
    linewidths=0.8
)

# -------------------------------------
# Bay of Biscay study area box
# (replace with your actual limits)
# -------------------------------------


plt.plot(
    [bob_lon_min, bob_lon_max, bob_lon_max, bob_lon_min, bob_lon_min],
    [bob_lat_min, bob_lat_min, bob_lat_max, bob_lat_max, bob_lat_min],
    color='red',
    linewidth=1.5
)

# -------------------------------------
# Formatting
# -------------------------------------
plt.xlim(lon_min, lon_max)
plt.ylim(lat_min, lat_max)

# remove tick labels and ticks
plt.xticks([])
plt.yticks([])

# remove axis labels
plt.xlabel('')
plt.ylabel('')

plt.text(-17,58,'(a)',fontsize=10)

# keep frame visible
plt.box(True)

plt.tight_layout()

plt.savefig(
    f'{plot_folder}/Figure_Overview_IBI_domain.png',
    dpi=300,
    bbox_inches='tight'
)