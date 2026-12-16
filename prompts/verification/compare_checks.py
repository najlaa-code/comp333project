import pandas as pd, numpy as np, hashlib, sys
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, balanced_accuracy_score, confusion_matrix, classification_report
R=''  # run from the repo root
df=pd.read_csv(R+'COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv',dtype={'facility_id':str},parse_dates=['input_timestamp','target_timestamp'])
L='overcrowded_next_08'
CORE=["occupancy_23","waiting_23","present_23"]; CW=["day_sin","day_cos","temp_mean_prev_day","precip_prev_day","temp_max_prev_day"]
cols=CORE+CW+['facility_id']
def mk():
    tf=[("num",Pipeline([("i",SimpleImputer(strategy="median",add_indicator=True)),("s",StandardScaler())]),CORE+CW),
        ("cat",Pipeline([("i",SimpleImputer(strategy="most_frequent")),("o",OneHotEncoder(handle_unknown="ignore"))]),['facility_id'])]
    return Pipeline([("p",ColumnTransformer(tf)),("c",LogisticRegression(max_iter=2000,random_state=42,C=10.0))])
mf=lambda y,p: f1_score(y,p,average='macro',zero_division=0)
tr,va,te=[df[df.split==s].copy() for s in ['train','validation','test']]
m=mk().fit(tr[cols],tr[L]); te['pred']=m.predict(te[cols])
print('test macroF1',round(mf(te[L],te.pred),4)); print(confusion_matrix(te[L],te.pred))
print('balanced acc',round(balanced_accuracy_score(te[L],te.pred),4))
print(classification_report(te[L],te.pred,digits=3))
# per hospital
g=te.groupby('facility_name').apply(lambda x: pd.Series({'n':len(x),'pos':int(x[L].sum()),'neg':int((1-x[L]).sum()),'errors':int((x[L]!=x.pred).sum()),'mF1':round(mf(x[L],x.pred),3)}),include_groups=False).sort_values('mF1')
print(g.to_string()); print('single-class hospitals:',int(((g.pos==0)|(g.neg==0)).sum()),'/17; perfect 1.0:',int((g.mF1==1).sum()))
print('perfect AND single-class:',int(((g.mF1==1)&((g.pos==0)|(g.neg==0))).sum()))
# per date
d=te.groupby(te.input_timestamp.dt.date).apply(lambda x: pd.Series({'pos':int(x[L].sum()),'errors':int((x[L]!=x.pred).sum()),'mF1':round(mf(x[L],x.pred),3)}),include_groups=False)
print(d.to_string())
# baselines
maj=tr.groupby('facility_id')[L].agg(lambda s:int(s.mean()>=0.5))
print('facility-majority rule',round(mf(te[L],te.facility_id.map(maj)),4))
print('always 1',round(mf(te[L],np.ones(len(te))),4))
print('persistence',round(mf(te[L],(te.occupancy_23>100).astype(int)),4))
# per-hospital persistence vs model errors
te['pers']=(te.occupancy_23>100).astype(int)
print('errors model',int((te.pred!=te[L]).sum()),'persistence',int((te.pers!=te[L]).sum()))
# threshold sweep on validation (Codex check 7)
mv=mk().fit(tr[cols],tr[L]); pv=mv.predict_proba(va[cols])[:,1]; pt=m.predict_proba(te[cols])[:,1]
for t in [0.3,0.4,0.5,0.6,0.7]:
    print(f'thr {t}: val {mf(va[L],(pv>=t).astype(int)):.4f}  test {mf(te[L],(pt>=t).astype(int)):.4f}')
# duplicates (Codex check 6)
print('exact dup rows (features+label):',int(te.duplicated(subset=cols+[L]).sum()),'all splits:',int(df.duplicated(subset=cols+[L]).sum()))
# LLM files
a=open(R+'results/direct_llm/claude_preds.csv','rb').read(); b=open(R+'results/direct_llm/chatgpt_preds.csv','rb').read()
print('LLM files byte-identical:',a==b, hashlib.md5(a).hexdigest())
print('label threshold: test labels exactly 100%:',int((te.occupancy_next_08==100).sum()))
e=te[te[L]!=te.pred][['facility_name','input_timestamp','occupancy_23','occupancy_next_08',L,'pred']]
print(e.sort_values('facility_name').to_string())
