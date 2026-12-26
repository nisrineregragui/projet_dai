from hashlib import sha256
from pathlib import Path
from maintai.evaluation import select_threshold
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import recall_score, precision_score, f1_score, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from lightgbm import LGBMClassifier
from catboost import CatBoostRegressor
from maintai import DATA, MODES, cycles, features

def train():
    d = pd.read_csv(DATA)
    x = features(cycles(d))
    y = d['Machine failure']
    life = (240-x.wear).clip(lower=0)
    # Une seule partition commune, stratifiée par mode et statut.
    counts = d[MODES].sum(axis=1)
    mode = d[MODES].idxmax(axis=1).where(counts==1,'-')
    strata = mode.where(mode!='-',y.astype(str))
    a,b = train_test_split(d.index,test_size=.2,random_state=42,stratify=strata)
    u,v = train_test_split(a,test_size=.2,random_state=42,stratify=strata[a])
    def forest(ids):
        return RandomForestClassifier(n_estimators=180,random_state=42,n_jobs=2).fit(x.loc[ids],y[ids])
    scores = forest(u).predict_proba(x.loc[v])[:,1]
    best,options = select_threshold(y[v],scores)
    limit = best['threshold']
    detector = forest(a)
    i,j = [ids[counts[ids]==1] for ids in (a,b)]
    diag = LGBMClassifier(n_estimators=80,num_leaves=9,min_child_samples=4,
                          random_state=42,verbosity=-1,n_jobs=2).fit(x.loc[i],mode[i])
    reg = CatBoostRegressor(iterations=180,depth=5,verbose=False,thread_count=2,
                            allow_writing_files=False,random_seed=42).fit(x.loc[a],life[a])
    z = x.loc[j]
    rules = np.select([(z.delta<8.6)&(z.rpm<1380),~z.power.between(3500,9000),
                       z.load>1,z.wear>=200],['HDF','PWF','OSF','TWF'],'RNF')
    def metrics(alert,diagnosis,time):
        r = recall_score(y[b],alert)
        p = precision_score(y[b],alert,zero_division=0)
        f = f1_score(mode[j],diagnosis,labels=MODES,average='macro')
        e = mean_absolute_error(life[b],time)
        s = r2_score(life[b],time)
        return dict(rappel=r,precision=p,F1_macro=f,MAE_proxy=e,R2_proxy=s,
                    pannes_manquees=int((~alert & (y[b]==1)).sum()),
                    fausses_alertes=int((alert & (y[b]==0)).sum()))
    report = dict(seuil=limit,test=len(b),diagnostic=mode[j].value_counts().to_dict(),
        modele=metrics(detector.predict_proba(x.loc[b])[:,1]>=limit,diag.predict(z),
                       np.where(x.wear[b]>=240,0,reg.predict(x.loc[b]).clip(0,240))),
        reference=metrics((x.wear[b]>200)|(x.torque[b]>60),rules,life[b]))
    joblib.dump((detector,diag,reg,limit),'models.joblib',compress=3)
    report.update(validation=best, sweep=options,
                  data_sha256=sha256(DATA.read_bytes()).hexdigest(),
                  model_sha256=sha256(Path('models.joblib').read_bytes()).hexdigest(),
                  mean=x.loc[a].mean().to_dict(), std=x.loc[a].std().to_dict(),
                  failures_in_test=int(y[b].sum()))
    print(best,report['modele'])
    with open('metrics.json','w') as file:
        json.dump(report,file,indent=2)

if __name__=='__main__':
    train()

