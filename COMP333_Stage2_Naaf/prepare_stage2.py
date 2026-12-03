"""COMP 333 — Stage 2 data preparation (Naaf and Naj).

Run from the folder containing data/integrated_er.csv:
    python prepare_stage2.py
No fitting on validation or test data is done here. Model-specific imputation,
scaling, and encoding must be fit on training data only (see model_handoff.py).
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data' / 'integrated_er.csv'
OUT = ROOT / 'outputs'
OUT.mkdir(exist_ok=True)

original = pd.read_csv(DATA, low_memory=False)
original['timestamp'] = pd.to_datetime(original['ts_local'], errors='coerce')
if original['timestamp'].isna().any():
    raise ValueError('Some timestamps cannot be parsed; investigate before continuing.')
original['facility_id'] = original['facility_id'].astype(str)
original = original.sort_values(['facility_id', 'timestamp']).copy()
assert not original.duplicated(['facility_id', 'timestamp']).any(), 'Unexpected duplicate hospital timestamps'

# This is an auditable, NON-DESTRUCTIVE quality check. A high occupancy is
# substantive evidence of ER crowding, not an invalid reading.
measured = ['stretcher_occupancy_pct', 'waiting', 'present']
for column in measured:
    original[column] = pd.to_numeric(original[column], errors='coerce')
invalid_negative_counts = {col: int(original[col].lt(0).sum()) for col in measured}
negative_mask = original[measured].lt(0).any(axis=1)
clean = original.loc[~negative_mask].copy()

# Quartile fences *flag* unusual values, not remove them automatically.
series = clean['stretcher_occupancy_pct'].dropna()
q1, q3 = [float(v) for v in series.quantile([.25, .75])]
iqr = q3 - q1
lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
outlier_mask = clean['stretcher_occupancy_pct'].notna() & (
    (clean['stretcher_occupancy_pct'] < lower) |
    (clean['stretcher_occupancy_pct'] > upper)
)
flags = clean.loc[outlier_mask, ['ts_local','facility_id','facility_name','stretcher_occupancy_pct']].copy()
flags['iqr_lower_bound'] = lower
flags['iqr_upper_bound'] = upper
flags.to_csv(OUT / 'occupancy_iqr_review.csv', index=False)

missing_cols = clean.isna().sum().sort_values(ascending=False)
pd.DataFrame({'column': missing_cols.index, 'missing_count': missing_cols.values,
              'missing_pct': (100 * missing_cols.values / len(clean)).round(2)}).to_csv(
                  OUT/'source_missingness.csv', index=False)
fac_missing = clean.groupby(['facility_id', 'facility_name'], as_index=False).agg(
    total_observations=('timestamp', 'size'),
    observed_occupancy=('stretcher_occupancy_pct', 'count'))
fac_missing['missing_occupancy'] = fac_missing['total_observations'] - fac_missing['observed_occupancy']
fac_missing.to_csv(OUT / 'facility_label_coverage.csv', index=False)

# One record per facility at exactly 23:00 of day D, paired with occupancy
# measured exactly at 08:00 of D+1. No next-day values become predictors.
clean['snapshot_date'] = clean['timestamp'].dt.normalize()
clean['hour'] = clean['timestamp'].dt.hour
features = clean[clean['hour'] == 23].copy()
features = features.rename(columns={'timestamp': 'input_timestamp',
  'stretcher_occupancy_pct': 'occupancy_23', 'waiting':'waiting_23', 'present':'present_23'})
features['target_timestamp'] = features['input_timestamp'] + pd.Timedelta(hours=9)
labels = clean.loc[clean['hour'] == 8, ['facility_id', 'timestamp', 'stretcher_occupancy_pct']].copy()
labels = labels.rename(columns={'timestamp':'target_timestamp',
 'stretcher_occupancy_pct':'occupancy_next_08'})
paired = features.merge(labels, how='left', on=['facility_id','target_timestamp'], validate='one_to_one', indicator=True)
# Drop only rows where the REAL outcome cannot be observed. Do NOT impute labels.
paired['label_observed'] = paired['occupancy_next_08'].notna()
labelled = paired.loc[paired['label_observed']].copy()
labelled['overcrowded_next_08'] = (labelled['occupancy_next_08'] > 100).astype('int8')
labelled['input_date'] = labelled['input_timestamp'].dt.normalize()
labelled['weekday'] = labelled['input_timestamp'].dt.day_name()
labelled['month'] = labelled['input_timestamp'].dt.month.astype(int)
labelled['day_of_week'] = labelled['input_timestamp'].dt.dayofweek.astype(int)
labelled['day_sin'] = np.sin(2*np.pi*labelled['day_of_week']/7)
labelled['day_cos'] = np.cos(2*np.pi*labelled['day_of_week']/7)

# Weather in integrated_er.csv is a DAILY summary, attached to *all* hours.
# At 23:00 on day D, D's full-day summary may not be published, so use
# weather from day D-1 as a conservative, demonstrably prior-day feature.
weather_columns = {'Mean Temp (°C)':'temp_mean_prev_day',
                   'Total Precip (mm)':'precip_prev_day',
                   'Max Temp (°C)':'temp_max_prev_day'}
weather = clean[['snapshot_date', *weather_columns]].drop_duplicates('snapshot_date')
if weather['snapshot_date'].duplicated().any():
    # Weather values must be consistent for each date, no arbitrary selection.
    raise AssertionError('Weather differs within a calendar date; investigate integration.')
weather = weather.rename(columns=weather_columns)
labelled['previous_date'] = labelled['input_date'] - pd.Timedelta(days=1)
labelled = labelled.merge(weather, how='left', left_on='previous_date', right_on='snapshot_date',validate='many_to_one')

# Cumulative fiscal-period variables are not included: as-of availability
# is unknown. Facility_id is categorical (never treat as a magnitude).
feature_cols = ['facility_id','occupancy_23','waiting_23','present_23',
                'weekday','day_sin','day_cos','month',
                'temp_mean_prev_day','precip_prev_day','temp_max_prev_day']
meta_cols = ['input_timestamp','target_timestamp','facility_name','occupancy_next_08','overcrowded_next_08']
prepared = labelled[meta_cols + feature_cols].copy().sort_values(['input_timestamp','facility_id'])
assert prepared['target_timestamp'].eq(prepared['input_timestamp'] + pd.Timedelta(hours=9)).all()
assert prepared['occupancy_next_08'].notna().all()
assert prepared['overcrowded_next_08'].isin([0,1]).all()
assert prepared['facility_id'].notna().all()
assert not prepared.duplicated(['input_timestamp','facility_id']).any()

# Shared chrono split, completely separate dates; no shuffling.
dates = np.array(sorted(prepared['input_timestamp'].dt.normalize().unique()))
if len(dates) < 12:
    raise ValueError('Not enough dates for a meaningful chronological evaluation')
train_end = int(len(dates)*.6)
val_end = int(len(dates)*.8)
# Hold out one input date at each boundary for safety, even though each label
# is only 9 hours later (and prior-day inputs are never used from future).
train_dates = set(dates[:train_end]); val_dates = set(dates[train_end+1:val_end]); test_dates = set(dates[val_end+1:])
dates_by_row = prepared['input_timestamp'].dt.normalize()
prepared['split'] = np.select([dates_by_row.isin(train_dates),dates_by_row.isin(val_dates),dates_by_row.isin(test_dates)],
                             ['train','validation','test'], default='embargo')
for split in ('train','validation','test'):
    assert (prepared['split'] == split).any(), f'Empty split: {split}'
prepared.to_csv(OUT/'stage2_11pm_to_next8am.csv',index=False)

# Side-by-side columns for reproducible ablations (Naj trains the models).
# Same rows, labels and splits across experiments. Keep missing predictors
# as NaN: downstream pipelines learn medians from TRAINING ONLY.
ablations = {
    'A_minimal': ['occupancy_23', 'waiting_23', 'present_23'],
    'B_time_features': ['occupancy_23', 'waiting_23', 'present_23', 'day_sin', 'day_cos', 'month'],
    'C_weather_lagged': ['occupancy_23', 'waiting_23','present_23','day_sin','day_cos','month',
                         'temp_mean_prev_day','precip_prev_day','temp_max_prev_day'],
    'D_hospital_encoding': feature_cols,
}

def dt_range(mask):
    s=prepared.loc[mask,'input_timestamp']
    return [str(s.min()),str(s.max())]
summary = {
 'source_file':'data/integrated_er.csv',
 'source_records':int(len(original)),
 'facilities':int(original.facility_id.nunique()),
 'source_period':[str(original.timestamp.min()),str(original.timestamp.max())],
 'missing_occupancy':int(original.stretcher_occupancy_pct.isna().sum()),
 'missing_occupancy_pct':round(float(original.stretcher_occupancy_pct.isna().mean()*100),2),
 'fully_missing_facilities':fac_missing.loc[fac_missing.observed_occupancy.eq(0),'facility_name'].tolist(),
 'negative_value_counts':invalid_negative_counts,
 'negative_records_removed':int(negative_mask.sum()),
 'occupancy_above_100':int(original.stretcher_occupancy_pct.gt(100).sum()),
 'iqr':{'q1':q1,'q3':q3,'lower_bound':lower,'upper_bound':upper,'flagged_count':int(outlier_mask.sum()), 'flags_removed':0},
 'at_23_snapshots':int(len(features)),
 'at_23_with_next_08_record':int((paired['_merge']=='both').sum()),
 'at_23_with_observed_next_08_label':int(len(prepared)),
 'label_distribution':{str(k):int(v) for k,v in prepared.overcrowded_next_08.value_counts().to_dict().items()},
 'split_counts':{k:int((prepared.split==k).sum()) for k in ('train','validation','test','embargo')},
 'split_date_ranges':{k:dt_range(prepared.split==k) for k in ('train','validation','test')},
 'input_features':feature_cols,
 'ablations':ablations,
 'label':'overcrowded_next_08',
 'metric':'F1 for overcrowded (positive) class; optional macro F1 and accuracy',
 'no_future_features':'All 11 PM and earlier; prior-day weather only; no target or cumulative-period values',
 'imputation_scaling_encoding':'To be learned inside train-only modeling pipelines, not on complete table',
}
(OUT/'data_quality_summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False,default=str),encoding='utf-8')
print(json.dumps({k:summary[k] for k in ('source_records','facilities','missing_occupancy','iqr','at_23_with_observed_next_08_label','label_distribution','split_counts')},indent=2))
