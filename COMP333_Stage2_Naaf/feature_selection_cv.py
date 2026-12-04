"""Feature selection check: validation macro-F1 + 4-fold expanding-window CV (by date, 1-day gap) on TRAIN only, for every feature set suggested by ChatGPT and Claude. Never touches the test split.
Usage: python feature_selection_cv.py outputs/stage2_11pm_to_next8am.csv
"""
import warnings; warnings.filterwarnings("ignore")
import sys, numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, log_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
df = pd.read_csv(sys.argv[1], dtype={'facility_id': str}, parse_dates=['input_timestamp'])
df['date']=df.input_timestamp.dt.normalize()
df['wait_ratio']=df.waiting_23/df.present_23.replace(0,np.nan)
tr, va = df[df.split=='train'], df[df.split=='validation']
y='overcrowded_next_08'
print('month values: train',tr.month.value_counts().to_dict(),' val',va.month.value_counts().to_dict())
print('missing in train:',tr[['occupancy_23','waiting_23','present_23','temp_mean_prev_day','precip_prev_day','temp_max_prev_day']].isna().sum().to_dict())
print('train days',tr.date.nunique(),' val days',va.date.nunique(), ' val negatives',(va[y]==0).sum())
print('corr present/occ/wait\n',tr[['occupancy_23','waiting_23','present_23']].corr().round(2))
CORE=['occupancy_23','waiting_23','present_23']; CAL=['day_sin','day_cos','month']; WX=['temp_mean_prev_day','precip_prev_day','temp_max_prev_day']; F=['facility_id']
def pipe(cols,pen='l2',C=1.0):
    nums=[c for c in cols if c!='facility_id']; st=[]
    if nums: st.append(('n',Pipeline([('i',SimpleImputer(strategy='median',add_indicator=True)),('s',StandardScaler())]),nums))
    if 'facility_id' in cols: st.append(('c',Pipeline([('i',SimpleImputer(strategy='most_frequent')),('o',OneHotEncoder(handle_unknown='ignore'))]),['facility_id']))
    return Pipeline([('p',ColumnTransformer(st)),('m',LogisticRegression(penalty=pen,C=C,solver='liblinear' if pen=='l1' else 'lbfgs',max_iter=2000,random_state=42))])
sets={
 'Full (10)':F+CORE+CAL+WX,
 'GPT B: no weather':F+CORE+CAL,
 'GPT C: no calendar':F+CORE+WX,
 'GPT D: core operational (3, no facility)':CORE,
 'GPT E / Claude M3: core + facility (4)':F+CORE,
 'GPT F: core + facility + day sin/cos (6)':F+CORE+['day_sin','day_cos'],
 'Claude M1: occupancy only':['occupancy_23'],
 'Claude M2: occupancy + facility':F+['occupancy_23'],
 'Claude M3a: occ + facility + waiting':F+['occupancy_23','waiting_23'],
 'Claude M3b: occ + facility + wait_ratio':F+['occupancy_23','wait_ratio'],
 'Claude M4: M3 + day sin/cos':F+CORE+['day_sin','day_cos'],
}
# expanding-window CV on train by date, 1-day gap
days=np.array(sorted(tr.date.unique())); folds=[]
for k in range(4):
    end=14+5*k; tdays=days[:end]; vdays=days[end+1:end+5]
    if len(vdays): folds.append((tdays,vdays))
def cv(cols,pen='l2',C=1.0):
    f1s=[];lls=[]
    for td,vd in folds:
        a=tr[tr.date.isin(td)]; b=tr[tr.date.isin(vd)]
        m=pipe(cols,pen,C).fit(a[cols],a[y]); p=m.predict_proba(b[cols])[:,1]
        f1s.append(f1_score(b[y],p>=.5,average='macro')); lls.append(log_loss(b[y],p,labels=[0,1]))
    return np.mean(f1s),np.std(f1s),np.mean(lls)
pers_v=f1_score(va[y],(va.occupancy_23>100).astype(int),average='macro')
pcv=np.mean([f1_score(tr[tr.date.isin(vd)][y],(tr[tr.date.isin(vd)].occupancy_23>100).astype(int),average='macro') for _,vd in folds])
print(f"\n{len(folds)} CV folds\n{'set':44s}{'val mF1':>8s}{'CV mF1':>8s}{'±sd':>6s}{'CV logloss':>11s}")
print(f"{'Claude B0: persistence occ_23>100':44s}{pers_v:8.4f}{pcv:8.4f}{'':6s}{'':>11s}")
for n,c in sets.items():
    m=pipe(c).fit(tr[c],tr[y]); v=f1_score(va[y],m.predict(va[c]),average='macro'); a,s,l=cv(c)
    print(f"{n:44s}{v:8.4f}{a:8.4f}{s:6.3f}{l:11.4f}")
for C in (0.1,1.0):
    c=F+CORE+CAL+WX; m=pipe(c,'l1',C).fit(tr[c],tr[y]); v=f1_score(va[y],m.predict(va[c]),average='macro'); a,s,l=cv(c,'l1',C)
    names=m.named_steps['p'].get_feature_names_out(); coef=m.named_steps['m'].coef_[0]
    zero=[nm.split('__')[1] for nm,w in zip(names,coef) if w==0 and 'facility' not in nm]
    print(f"{'GPT L1 C='+str(C)+' (all 10)':44s}{v:8.4f}{a:8.4f}{s:6.3f}{l:11.4f}  zeroed(non-facility): {zero}")