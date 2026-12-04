"""Validation macro-F1 for any feature set. Same pipeline as Naaf's model_handoff.py (variant E).
Usage: python score_features.py path/to/stage2_11pm_to_next8am.csv
Edit FEATURE_SETS below to add the sets ChatGPT/Claude suggest. Never scores the test split.
"""
import sys
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

df = pd.read_csv(sys.argv[1], dtype={'facility_id': str, 'weekday': str})
train, val = df[df.split == 'train'], df[df.split == 'validation']
y = 'overcrowded_next_08'

CORE = ['occupancy_23', 'waiting_23', 'present_23']
CAL = ['day_sin', 'day_cos', 'month']
WX = ['temp_mean_prev_day', 'precip_prev_day', 'temp_max_prev_day']
FAC = ['facility_id']

FEATURE_SETS = {
    'Full (Naaf E, 10 feats)':        FAC + CORE + CAL + WX,
    'Full + weekday (11 feats)':      FAC + CORE + ['weekday'] + CAL + WX,
    'No weather':                     FAC + CORE + CAL,
    'No calendar':                    FAC + CORE + WX,
    'No calendar, no weather':        FAC + CORE,
    'No waiting/present':             FAC + ['occupancy_23'] + CAL + WX,
    'facility + occupancy only':      FAC + ['occupancy_23'],
    'No facility_id':                 CORE + CAL + WX,
}


def pipeline(cols):
    cats = [c for c in cols if c in ('facility_id', 'weekday')]
    nums = [c for c in cols if c not in cats]
    steps = [('numeric', Pipeline([('imp', SimpleImputer(strategy='median', add_indicator=True)),
                                   ('sc', StandardScaler())]), nums)]
    if cats:
        steps.append(('cat', Pipeline([('imp', SimpleImputer(strategy='most_frequent')),
                                       ('oh', OneHotEncoder(handle_unknown='ignore'))]), cats))
    return Pipeline([('prep', ColumnTransformer(steps)),
                     ('clf', LogisticRegression(max_iter=2000, random_state=42))])


base = None
print(f"{'feature set':32s} {'n':>3s} {'val macro-F1':>12s} {'delta vs full':>14s}")
for name, cols in FEATURE_SETS.items():
    m = pipeline(cols).fit(train[cols], train[y])
    f1 = f1_score(val[y], m.predict(val[cols]), average='macro')
    base = f1 if base is None else base
    print(f"{name:32s} {len(cols):3d} {f1:12.4f} {f1 - base:+14.4f}")
