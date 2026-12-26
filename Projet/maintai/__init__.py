import json
from pathlib import Path
from typing import Literal
import joblib
import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

MODES = ['TWF','HDF','PWF','OSF','RNF']
DATA = Path('data/ai4i2020.csv')

class Cycle(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False, strict=True)
    type: Literal['L','M','H']
    air: float = Field(gt=0, le=500)
    process: float = Field(gt=0, le=600)
    rpm: float = Field(gt=0, le=10000)
    torque: float = Field(ge=0, le=300)
    wear: float = Field(ge=0, le=1000)

def cycles(df):
    names = ['Type','Air temperature [K]','Process temperature [K]',
             'Rotational speed [rpm]','Torque [Nm]','Tool wear [min]']
    df = df.rename(columns=dict(zip(names,Cycle.model_fields)))
    return [Cycle.model_validate(row) for row in df[list(Cycle.model_fields)].to_dict('records')]

def features(rows):
    x = pd.DataFrame([r.model_dump() for r in rows])
    x['load'] = x.wear*x.torque / x.type.map({'L':11000,'M':12000,'H':13000})
    x['type'] = x.type.map({'L':0,'M':1,'H':2})
    x['delta'] = x.process-x.air
    x['power'] = x.rpm*x.torque*np.pi/30
    return x

def predict(rows, bundle):
    detector, diagnostic, reg, limit = bundle
    x = features(rows)
    scores = detector.predict_proba(x)[:,1]
    modes = diagnostic.predict(x)
    times = reg.predict(x).clip(0,240)
    return [dict(probability=round(float(p),6), alert=bool(p>=limit),
                 mode=str(m) if p>=limit else None,
                 rul_proxy_min=round(float(t),1) if r.wear<240 else 0.,
                 threshold_min=max(0.,240-r.wear))
            for p,m,t,r in zip(scores,modes,times,rows)]

def cli():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('file',type=Path)
    args = parser.parse_args()
    rows = (cycles(pd.read_csv(args.file)) if args.file.suffix.lower()=='.csv'
            else [Cycle.model_validate_json(args.file.read_bytes())])
    print(json.dumps(predict(rows,joblib.load('models.joblib')),indent=2))

