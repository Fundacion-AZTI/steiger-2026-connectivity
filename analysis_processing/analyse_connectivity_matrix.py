#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Nov 25 11:21:38 2025

Connectivity matrix between defined areas for OpenDrift simulations 
- after 9 days
- after 30 days
- after 90 days

1. Load important modules and simulation configurations
2. Loop through simulations and calculate connectivity matrix for all months and years -> save as csv and pickle
3. Calculate and save climatologies (monthly means) -> save as *monthly_mean* csv and pickle
4. Calculate and save all-time mean -> save as *all_mean* csv and pickle
5. Only save areas interested in (i.e. for matrixes only at shelf)
6. Calculate and save trend and pvalue of connectivity matrix -> save as *trend*, *pval* as vsc and pickle

Connectivity matrixes can later be vizualized with plot_connectivity_matrix.py, vizualise_connectivity_matrix.py and plot_connectivity_trend.py

@author: nsteiger
"""

# In[1]
# General preparation of the data 
import pandas as pd
import numpy as np
import netCDF4 as nc
from scipy.stats import linregress, t
from statsmodels.tsa.stattools import acf

results_folder = '/data2/BIOCEAN5D/Connectivity/2026_01_08_seeding5days_1993-2024/results/connectivity/'
out_folder = '/data2/BIOCEAN5D/Connectivity/2026_01_08_seeding5days_1993-2024/results/origin/'
sim_folder = '/data2/BIOCEAN5D/Connectivity/2026_01_08_seeding5days_1993-2024/output/reduced/'




# Load the config for the selected simulation
config_fname= 'coast_previous_seeding5days'

legend_labels = ['south', 'west', 'north', 'fr_shelf', 'sp_shelf', 'fr_slope', 'sp_slope', 'deep']



def compute_trend_autocorr(y):

    y = np.asarray(y)
    x = np.arange(len(y))
    
    if len(y) < 3 or np.all(y == y[0]):
        return np.nan, np.nan, np.nan, np.nan
    
    slope, intercept, r_value, p_ols, stderr = linregress(x, y)
    r1 = acf(y, nlags=1)[1]

    N = len(y)
    Neff = N * (1-r1)/(1+r1)

    stderr_adj = stderr * np.sqrt(N/Neff)
    t_stat = slope/stderr_adj

    p_corr = 2 * (1 - t.cdf(abs(t_stat),df=max(Neff-2,1)))

    return slope, p_corr, r1, Neff



# Function to compute slope, intercept, R² for each numeric column
def compute_trend_group(group):

    results = {}

    for col in numeric_cols:

        y = group[col].values

        slope, p_corr, r1, Neff = compute_trend_autocorr(y)

        results[f'{col}_trend'] = slope
        results[f'{col}_pval'] = p_corr
        results[f'{col}_acf1'] = r1
        results[f'{col}_Neff'] = Neff

    return pd.Series(results)

    

# calculate connectivity matrix using age
def calc_connectivity_matrix_new(origin_00,origin_age,area_labels):
    # select lon at lat of all trajectories of given age
        
    nb_areas = len(area_labels)
    
    M=np.full((nb_areas,nb_areas),np.nan)

    for i in range(nb_areas):
        for j in range(nb_areas):
                denominator = np.nansum(origin_00 == i+1)
                if denominator != 0:
                    M[i,j] = np.nansum((origin_00 == i+1) & (origin_age == j+1)) / denominator * 100
                else:
                    M[i,j] = np.nan  
     
  #  M = np.round(M)
    if nb_areas>3: 
        M = M[3:nb_areas, :]  # your slicing
        row_headers = area_labels[3:]
    else:
        row_headers = area_labels
    column_headers = area_labels  # origin of particles
    df = pd.DataFrame(M, columns=column_headers, index=row_headers)
    return df

# In[2]
# Calculate connectivity matrix for all simulations


mos = range(1,13)
yrs = range(1994,2025)
area_labels = legend_labels

ages = [7,30,90]


for age in ages:
    M_all = []
    for i, yr in enumerate(yrs):
        for j, mo in enumerate(mos):
            out_file = f'{out_folder}/Lon_Lat_Origin_{yr}_year.nc'
            print(f"Processing: {out_file} for month {mo:02d}")
            drift_data = nc.Dataset(out_file, model='r')
            origin_00 = drift_data.variables['origin_00'][j,:] # read seeding position for month j
            origin_age = drift_data.variables[f'origin_{age:02d}'][j,:] # read origion position at age=age for monthj
            df = calc_connectivity_matrix_new(origin_00,origin_age,area_labels)
            print(df)
            df['year'] = yr
            df['month'] = mo
            df = df.reset_index().rename(columns={'index': 'seeding_area'})
            #df.to_csv(f'results/Connectivity_matrix_{age}days_{yrs}_{mos:02d}_{config.sim_name}.csv', float_format='%.0f')
            M_all.append(df)
            
    
    # Combine into one big DataFrame
    M_final = pd.concat(M_all)
    M_final = M_final.set_index(['year', 'month','seeding_area'])
    
    # Save to disk
    M_final.to_pickle(f'{results_folder}/Connectivity_matrix_{age}days_{config_fname}.pkl')  # preserves arrays if needed
    M_final.to_csv(f'{results_folder}/Connectivity_matrix_{age}days_{config_fname}.csv', index=True, float_format='%.0f')  # for easy sharing

    print(f"Connectivity matrix saved as Connectivity_matrix_{age}days_{config_fname}.csv")

            
            
# In[3]
# Calculate climatologies

ages = [7,30,90]

for age in ages:
    M_file = f'{results_folder}/Connectivity_matrix_{age}days_{config_fname}.pkl'
    M = pd.read_pickle(M_file)
    # Group by month and seeding area and calculate mean across all years
    M_monthly_mean = M.groupby(['month', 'seeding_area']).mean(numeric_only=True)
    M_monthly_mean.to_pickle(f'{results_folder}/Connectivity_matrix_{age}days_monthly_mean_{config_fname}.pkl')  # preserves arrays if needed
    M_monthly_mean.to_csv(f'{results_folder}/Connectivity_matrix_{age}days_monthly_mean_{config_fname}.csv', index=True, float_format='%.0f')  # for easy sharing


# In[4]
# Calculate mean over months and years

ages = [7,30,90]
for age in ages:
    M_file = f'{results_folder}/Connectivity_matrix_{age}days_{config_fname}.pkl'
    M = pd.read_pickle(M_file)
    # Group by seeding area and calculate mean
    M_mean = M.groupby(['seeding_area']).mean(numeric_only=True)
    M_mean.to_pickle(f'{results_folder}/Connectivity_matrix_{age}days_all_mean_{config_fname}.pkl')  # preserves arrays if needed
    M_mean.to_csv(f'{results_folder}/Connectivity_matrix_{age}days_all_mean_{config_fname}.csv', index=True, float_format='%.0f')  # for easy sharing



# In[5]
# Only save areas I am interested in

areas=['fr_shelf','es_shelf']
ages = [7,30,90]
for age in ages:
    M_file = f'{results_folder}/Connectivity_matrix_{age}days_{config_fname}.pkl'
    M = pd.read_pickle(M_file)
    # Group by seeding area and calculate mean
    M_mean = M.groupby(['month','seeding_area']).mean(numeric_only=True)
    
    # extract only areas that I want to save in csv file
    M_subset = M_mean.loc[M_mean.index.get_level_values('seeding_area').isin(areas), areas]

    M_subset.to_csv(f'{results_folder}/Connectivity_matrix_fr_es_shelf_{age}days_monthly_mean_{config_fname}.csv', index=True, float_format='%.0f')  # for easy sharing



# In[6]
# Calculate trend of connectivity over all time steps

ages = [7,30,90]
for age in ages:
    M_file = f'{results_folder}/Connectivity_matrix_{age}days_{config_fname}.pkl'
    M = pd.read_pickle(M_file)
    # Group by seeding area and calculate trend
    

    # Step 1: Reset index and create a numeric time axis
    M_reset = M.reset_index()
    M_reset['time_num'] = (M_reset['year'] - M_reset['year'].min()) * 12 + (M_reset['month'] - 1)
    
    # Step 2: Identify numeric columns
    numeric_cols = M_reset.select_dtypes(include=[np.number]).columns.drop(['year', 'month', 'time_num'])
    

    # Step 3: Apply functions for comuting trend per seeding_area
    M_trend = M_reset.groupby('seeding_area').apply(compute_trend_group)
    
    # Step 4: Separate matrix to have slope and r2 in separate matrixes
    slope_cols = [c for c in M_trend.columns if c.endswith('_trend')]
    pval_cols = [c for c in M_trend.columns if c.endswith('_pval')]
    
    M_slope = M_trend[slope_cols].rename(columns=lambda c: c.replace('_trend',''))
    M_pval = M_trend[pval_cols].rename(columns=lambda c: c.replace('_pval',''))

    
    print(M_slope)
    print(M_pval)

    M_slope.to_pickle(f'{results_folder}/trend/Connectivity_matrix_{age}days_trend_autocorr_{config_fname}.pkl')  # preserves arrays if needed
    M_pval.to_pickle(f'{results_folder}/trend/Connectivity_matrix_{age}days_pval_autocorr_{config_fname}.pkl')  # preserves arrays if needed
    M_slope.to_csv(f'{results_folder}/trend/Connectivity_matrix_{age}days_trend_autocorr_{config_fname}.csv', index=True, float_format='%.4f')  # for easy sharing
    M_pval.to_csv(f'{results_folder}/trend/Connectivity_matrix_{age}days_pval_autocorr_{config_fname}.csv', index=True, float_format='%.4f')  # for easy sharing
    
    
    
    
# In[6]
# Calculate trend of DESEASONED connectivity over all time steps

ages = [7,30,90]
for age in ages:

    M_file = f'{results_folder}/Connectivity_matrix_{age}days_{config_fname}.pkl'
    M = pd.read_pickle(M_file)
    
    # Step 1: Reset index and create a numeric time axis
    M_reset = M.reset_index()
    M_reset['time_num'] = (M_reset['year'] - M_reset['year'].min()) * 12 + (M_reset['month'] - 1)
    
    # Step 2: Identify numeric connectivity columns
    numeric_cols = M_reset.select_dtypes(include=[np.number]).columns.drop(['year', 'month', 'time_num'])
    
    # Step 3: Compute monthly climatology
    M_monthly_mean = M_reset.groupby(['month', 'seeding_area']).mean(numeric_only=True)
    
    # Step 4: Align climatology to full dataset
    M_idx = M_reset.set_index(['month','seeding_area'])
    monthly_mean_aligned = M_monthly_mean.reindex(M_idx.index)
    
    # Step 5: Subtract monthly mean only from connectivity columns
    M_anom_numeric = M_idx[numeric_cols] - monthly_mean_aligned[numeric_cols]
    
    # Step 6: Reinsert anomaly into dataframe, keep other columns unchanged
    M_anom = M_idx.copy()
    M_anom[numeric_cols] = M_anom_numeric
    
    # Step 7: Restore index to columns
    M_anom = M_anom.reset_index()


    # Step 8: Apply per seeding_area
    M_trend = M_anom.groupby('seeding_area').apply(compute_trend_group)
    
    # Step 9: Separate matrix to have slope and r2 in separate matrixes
    slope_cols = [c for c in M_trend.columns if c.endswith('_trend')]
    pval_cols = [c for c in M_trend.columns if c.endswith('_pval')]
    
    M_slope = M_trend[slope_cols].rename(columns=lambda c: c.replace('_trend',''))
    M_pval = M_trend[pval_cols].rename(columns=lambda c: c.replace('_pval',''))

    
    print(M_slope)
    print(M_pval)

    M_slope.to_pickle(f'{results_folder}/trend/Connectivity_matrix_{age}days_trend_autocorr_deseasoned_{config_fname}.pkl')  # preserves arrays if needed
    M_pval.to_pickle(f'{results_folder}/trend/Connectivity_matrix_{age}days_pval_autocorr_deseasoned_{config_fname}.pkl')  # preserves arrays if needed
    M_slope.to_csv(f'{results_folder}/trend/Connectivity_matrix_{age}days_trend_autocorr_deseasoned_{config_fname}.csv', index=True, float_format='%.4f')  # for easy sharing
    M_pval.to_csv(f'{results_folder}/trend/Connectivity_matrix_{age}days_pval_autocorr_deseasoned_{config_fname}.csv', index=True, float_format='%.4f')  # for easy sharing
    
    
    
    
# In[7]
# Calculate trend of DESEASONED connectivity averaged over seaonsal year (July - June)

ages = [7,30,90]
for age in ages:

    M_file = f'{results_folder}/Connectivity_matrix_{age}days_{config_fname}.pkl'
    M = pd.read_pickle(M_file)
    
    # Step 1: Reset index and create a numeric time axis
    M_reset = M.reset_index()
    M_reset['time_num'] = (M_reset['year'] - M_reset['year'].min()) * 12 + (M_reset['month'] - 1)
    
    # Step 2: Identify numeric connectivity columns
    numeric_cols = M_reset.select_dtypes(include=[np.number]).columns.drop(['year', 'month', 'time_num'])
    
    # Step 3: Compute monthly climatology
    M_monthly_mean = M_reset.groupby(['month', 'seeding_area']).mean(numeric_only=True)
    
    # Step 4: Align climatology to full dataset
    M_idx = M_reset.set_index(['month','seeding_area'])
    monthly_mean_aligned = M_monthly_mean.reindex(M_idx.index)
    
    # Step 5: Subtract monthly mean only from connectivity columns
    M_anom_numeric = M_idx[numeric_cols] - monthly_mean_aligned[numeric_cols]
    
    # Step 6: Reinsert anomaly into dataframe, keep other columns unchanged
    M_anom = M_idx.copy()
    M_anom[numeric_cols] = M_anom_numeric
    
    # Step 7: Restore index to columns
    M_anom = M_anom.reset_index()
    
    # Calculate seasonal year mean  (1994 = Jul 1994 - Jun 1995)
    M_anom['season_year'] = M_anom['year']
    M_anom.loc[M_anom['month'] <= 6, 'season_year'] -= 1
    
    M_anom_yearly = (M_anom.groupby(['season_year', 'seeding_area'])[numeric_cols].mean().reset_index())

    # Step 8: Calulcate trend from seasonal year mean
    M_trend = (M_anom_yearly.groupby('seeding_area').apply(compute_trend_group))

    
    # Step 9: Separate matrix to have slope and r2 in separate matrixes
    slope_cols = [c for c in M_trend.columns if c.endswith('_trend')]
    pval_cols = [c for c in M_trend.columns if c.endswith('_pval')]
    
    M_slope = M_trend[slope_cols].rename(columns=lambda c: c.replace('_trend',''))
    M_pval = M_trend[pval_cols].rename(columns=lambda c: c.replace('_pval',''))

    
    print(M_slope)
    print(M_pval)

    M_slope.to_pickle(f'{results_folder}/trend/Connectivity_matrix_{age}days_trend_yearly_autocorr_deseasoned_{config_fname}.pkl')  # preserves arrays if needed
    M_pval.to_pickle(f'{results_folder}/trend/Connectivity_matrix_{age}days_pval_yearly_autocorr_deseasoned_{config_fname}.pkl')  # preserves arrays if needed
    M_slope.to_csv(f'{results_folder}/trend/Connectivity_matrix_{age}days_trend_yearly_autocorr_deseasoned_{config_fname}.csv', index=True, float_format='%.4f')  # for easy sharing
    M_pval.to_csv(f'{results_folder}/trend/Connectivity_matrix_{age}days_pval_yearly_autocorr_deseasoned_{config_fname}.csv', index=True, float_format='%.4f')  # for easy sharing
    

# In[7]
# Calculate trend of connectivity for each month separately - note that less data is included!

ages = [7, 30, 90]

for age in ages:
    M_file = f'{results_folder}/Connectivity_matrix_{age}days_{config_fname}.pkl'
    M = pd.read_pickle(M_file)

    # Prepare accumulators
    all_slope = []
    all_pval = []

    # List months to process
    months = range(1, 13)

    for month in months:
        M_month = M[M.index.get_level_values('month') == month]
        M_reset = M_month.reset_index()

        # numeric time axis
        M_reset['time_num'] = (M_reset['year'] - M_reset['year'].min()) * 12 + (M_reset['month'] - 1)

        # numeric connectivity columns
        numeric_cols = (
            M_reset.select_dtypes(include=[np.number])
            .columns.drop(['year', 'month', 'time_num'])
        )


        # compute slope/pval tables
        M_trend = M_reset.groupby('seeding_area').apply(compute_trend_group)

        # extract slope / pval matrices
        slope_cols = [c for c in M_trend.columns if c.endswith('_trend')]
        pval_cols  = [c for c in M_trend.columns if c.endswith('_pval')]

        M_slope = M_trend[slope_cols].rename(columns=lambda c: c.replace('_trend',''))
        M_pval  = M_trend[pval_cols].rename(columns=lambda c: c.replace('_pval',''))

        # add month index
        M_slope['month'] = month
        M_pval['month']  = month

        # store
        all_slope.append(M_slope.set_index('month', append=True))
        all_pval.append(M_pval.set_index('month', append=True))

    # concatenate all months
    slope_final = pd.concat(all_slope).reorder_levels(['month', 'seeding_area']).sort_index()
    pval_final  = pd.concat(all_pval).reorder_levels(['month', 'seeding_area']).sort_index()

    print(slope_final)
    print(pval_final)

    # save
    slope_final.to_pickle(f'{results_folder}/Connectivity_matrix_{age}days_trend_autocorr_allMonths_{config_fname}.pkl')
    pval_final.to_pickle(f'{results_folder}/Connectivity_matrix_{age}days_pval_autocorr_allMonths_{config_fname}.pkl')

    slope_final.to_csv(f'{results_folder}/Connectivity_matrix_{age}days_trend_autrocorr_allMonths_{config_fname}.csv',float_format='%.4f')
    pval_final.to_csv(f'{results_folder}/Connectivity_matrix_{age}days_pval_autocorr_allMonths_{config_fname}.csv',float_format='%.4f')



