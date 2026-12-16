# Re-justify Stage 3 plan choice WITHOUT test: compare the two LLM plans' selected configs
# using expanding-window time CV (all hospitals of a night in the same fold). Test rows never touched.
import pandas as pd, numpy as np
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import TimeSeriesSplit
R=''  # run from the repo root
df=pd.read_csv(R+'COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv',dtype={'facility_id':str},parse_dates=['input_timestamp'])
L='overcrowded_next_08'
NUM=["occupancy_23","waiting_23","present_23","day_sin","day_cos","temp_mean_prev_day","precip_prev_day","temp_max_prev_day"]
def mk(cat,ind,C):
    tf=[("num",Pipeline([("i",SimpleImputer(strategy="median",add_indicator=ind)),("s",StandardScaler())]),NUM),
        ("cat",Pipeline([("i",SimpleImputer(strategy="most_frequent")),("o",OneHotEncoder(handle_unknown="ignore"))]),cat)]
    return Pipeline([("p",ColumnTransformer(tf)),("c",LogisticRegression(max_iter=2000,random_state=42,C=C))])
PLANS={ # as selected in modeling/outputs/*_results.json
 "ChatGPT plan (facility+month, C=1, threshold 0.35)":dict(cat=["facility_id","month"],ind=False,C=1.0,thr=0.35),
 "Claude plan  (facility, C=10, threshold 0.5)":      dict(cat=["facility_id"],ind=True,C=10.0,thr=0.5),
 "ChatGPT features, threshold 0.5 (ablation)":        dict(cat=["facility_id","month"],ind=False,C=1.0,thr=0.5),
 "Claude features, threshold 0.35 (ablation)":        dict(cat=["facility_id"],ind=True,C=10.0,thr=0.35),
}
mf=lambda y,p: f1_score(y,p,average='macro',zero_division=0)
for label,pool in [("TRAIN only (560 rows, 5 folds)",["train"]),("TRAIN+VALIDATION (730 rows, 6 folds)",["train","validation"])]:
    d=df[df.split.isin(pool)].sort_values('input_timestamp').reset_index(drop=True)
    days=np.sort(d.input_timestamp.dt.normalize().unique()); rd=d.input_timestamp.dt.normalize()
    k=5 if len(pool)==1 else 6
    print(f"\n== {label}: test rows used = 0 ==")
    for name,p in PLANS.items():
        cols=NUM+p['cat']; sc=[]
        for tri,vai in TimeSeriesSplit(n_splits=k).split(days):
            a,b=rd.isin(days[tri]),rd.isin(days[vai])
            m=mk(p['cat'],p['ind'],p['C']).fit(d.loc[a,cols],d.loc[a,L])
            sc.append(mf(d.loc[b,L],(m.predict_proba(d.loc[b,cols])[:,1]>=p['thr']).astype(int)))
        print(f"{name:52s} mean {np.mean(sc):.4f} ± {np.std(sc,ddof=1):.4f}  folds {[round(x,3) for x in sc]}")
print("\nFor reference, single validation split (from modeling/outputs/*_results.json): ChatGPT plan 0.9595, Claude plan 0.9451")
