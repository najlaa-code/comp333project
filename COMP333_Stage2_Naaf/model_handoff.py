"""Reference evaluation for teammate Naj; does not replace model selection review.

Run: python prepare_stage2.py && python model_handoff.py
The final test partition is evaluated once for the best validation configuration.
"""
from pathlib import Path
import json
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

root=Path(__file__).resolve().parent
out=root/'outputs'
df=pd.read_csv(out/'stage2_11pm_to_next8am.csv', dtype={'facility_id':str}, parse_dates=['input_timestamp','target_timestamp'])
train=df[df.split=='train']; val=df[df.split=='validation']; test=df[df.split=='test']
y='overcrowded_next_08'
assert max(train.input_timestamp)<min(val.input_timestamp)<max(val.input_timestamp)<min(test.input_timestamp)
variants = [
 ('A. Minimal features / median', ['occupancy_23','waiting_23','present_23'], False, False),
 ('B. Missing indicators', ['occupancy_23','waiting_23','present_23'], False, True),
 ('C. Standard scaling', ['occupancy_23','waiting_23','present_23'], True, True),
 ('D. Calendar + prior-day weather', ['occupancy_23','waiting_23','present_23','day_sin','day_cos','month','temp_mean_prev_day','precip_prev_day','temp_max_prev_day'],True,True),
 ('E. Facility as category', ['facility_id','occupancy_23','waiting_23','present_23','day_sin','day_cos','month','temp_mean_prev_day','precip_prev_day','temp_max_prev_day'],True,True),
]

def pipeline(cols, scaling, missing_indicators):
    cats=[c for c in cols if c=='facility_id']
    nums=[c for c in cols if c!='facility_id']
    numerical_steps=[('imputer',SimpleImputer(strategy='median',add_indicator=missing_indicators))]
    if scaling:
        numerical_steps.append(('standard_scaler',StandardScaler()))
    transforms=[('numeric', Pipeline(numerical_steps),nums)]
    if cats:
        transforms.append(('categorical', Pipeline([('imputer',SimpleImputer(strategy='most_frequent')),
                                                  ('onehot',OneHotEncoder(handle_unknown='ignore'))]), cats))
    pre=ColumnTransformer(transforms,remainder='drop')
    return Pipeline([('prep',pre),('classifier',LogisticRegression(max_iter=2000,random_state=42))])

def metrics(y_true,y_pred):
    return {'positive_f1':round(f1_score(y_true,y_pred,zero_division=0),4),
            'macro_f1':round(f1_score(y_true,y_pred,average='macro',zero_division=0),4),
            'accuracy':round(accuracy_score(y_true,y_pred),4),
            'precision':round(precision_score(y_true,y_pred,zero_division=0),4),
            'recall':round(recall_score(y_true,y_pred,zero_division=0),4)}

rows=[];fits={}
for name,cols,scaling,missing in variants:
    model=pipeline(cols,scaling,missing)
    model.fit(train[cols],train[y])
    scores=metrics(val[y],model.predict(val[cols]))
    rows.append({'variant':name,'selection_split':'validation',**scores})
    fits[name]=(model,cols)
results=pd.DataFrame(rows)
results['delta_f1_vs_A']= (results.positive_f1-results.iloc[0].positive_f1).round(4)
results.to_csv(out/'validation_comparison.csv',index=False)
# The only selection criterion: validation positive-class F1; tie -> earlier/simpler variant.
best_idx=results['positive_f1'].to_numpy().argmax()
selected=results.iloc[best_idx]['variant']
selected_model,selected_cols=fits[selected]
# Test once. Do not iteratively tune after seeing this test score.
test_results={'selected_on_validation':selected,'test_rows':len(test),
              'test_metrics':metrics(test[y],selected_model.predict(test[selected_cols]))}
(out/'test_once.json').write_text(json.dumps(test_results,indent=2),encoding='utf-8')
print(results.to_string(index=False));print('\nHELD-OUT TEST:',json.dumps(test_results,indent=2))
