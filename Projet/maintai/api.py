import io
import json
import os
import secrets
import time
import hashlib
from pathlib import Path
from collections import deque
from functools import lru_cache
from threading import Lock

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, Body, Security, HTTPException, Depends, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field, ConfigDict
from maintai import Cycle, predict, features, cycles, DATA
from maintai.assistant import answer, extract, DOCS

app = FastAPI(title='MaintAI',version='1.0.0')
app.mount('/web',StaticFiles(directory='web'),name='web')
key = APIKeyHeader(name='X-API-Key',auto_error=False)
report = json.loads(Path('metrics.json').read_text())
latency, recent = deque(maxlen=200), deque(maxlen=200)
lock = Lock()
requests_by_ip = {}

@app.middleware('http')
async def monitor(request: Request, call_next):
    start = time.monotonic()
    if int(request.headers.get('content-length','0') or 0)>2000000:
        return JSONResponse({'detail':'Fichier trop grand'},413)
    ip = request.client.host if request.client else 'local'
    minute = int(start//60)
    with lock:
        if requests_by_ip.get('_minute') != minute:
            requests_by_ip.clear()
            requests_by_ip['_minute'] = minute
        requests_by_ip[ip] = requests_by_ip.get(ip,0)+1
        if requests_by_ip[ip]>150:
            return JSONResponse({'detail':'Attends une minute avant de réessayer.'},429)
    response = await call_next(request)
    response.headers['Content-Security-Policy'] = "frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
    response.headers['Referrer-Policy']='no-referrer'
    if request.url.path.startswith('/v1/'):
        response.headers['Cache-Control']='no-store'
        with lock:
            latency.append((time.monotonic()-start)*1000)
    return response

def role(token: str | None = Security(key)):
    for name,env in [('admin','MAINTAI_ADMIN_KEY'),('operator','MAINTAI_API_KEY')]:
        expected = os.getenv(env)
        if expected and token and secrets.compare_digest(token.encode(),expected.encode()):
            return name
    raise HTTPException(401,'Clé absente ou incorrecte')

def admin(user=Depends(role)):
    if user!='admin':
        raise HTTPException(403,'Accès réservé au responsable')

@lru_cache
def models():
    data = Path('models.joblib').read_bytes()
    if hashlib.sha256(data).hexdigest()!=report['model_sha256']:
        raise HTTPException(503,'Modèle incohérent avec les métriques')
    return joblib.load(io.BytesIO(data))

@app.get('/')
def home():
    return FileResponse('web/index.html')

@app.get('/health')
def health():
    models()
    return {'status':'ok','version':'1.0.0'}

@app.get('/v1/report')
def scores(user=Depends(role)):
    return dict(report,role=user,docs=DOCS)

@app.post('/predict')
@app.post('/v1/predict')
def analyse(cycle: Cycle,user=Depends(role)):
    result = predict([cycle],models())[0]
    with lock:
        recent.append(cycle.model_dump(exclude={'type'}))
    return result

@app.post('/v1/explain')
def explain(cycle: Cycle,user=Depends(role)):
    result = analyse(cycle,user)
    forest = models()[0]
    frame = features([cycle])
    contributions = np.zeros(frame.shape[1])
    base = 0.
    for estimator in forest.estimators_:
        tree = estimator.tree_
        path = estimator.decision_path(frame.values).indices
        positive = tree.value[:,0,1]/tree.value[:,0].sum(axis=1)
        base += positive[0]
        for parent,child in zip(path,path[1:]):
            contributions[tree.feature[parent]] += positive[child]-positive[parent]
    n = len(forest.estimators_)
    return dict(result,base=base/n,contributions=dict(zip(frame.columns,contributions/n)))

@app.get('/v1/monitor',dependencies=[Depends(admin)])
def monitoring():
    with lock:
        times,rows = list(latency),list(recent)
    drift = {}
    if len(rows)>=20:
        for k,mean in pd.DataFrame(rows).mean().items():
            drift[k] = float((mean-report['mean'][k])/report['std'][k])
    return dict(cycles=len(rows),requests=len(times),p95_ms=round(float(np.percentile(times,95)),1) if times else 0, drift=drift)

@app.get('/v1/sample',dependencies=[Depends(role)])
def sample():
    return FileResponse(DATA,filename=DATA.name)

@app.post('/v1/batch',dependencies=[Depends(role)])
def batch(payload: list[Cycle] = Body(max_length=10000,min_length=1)):
    return predict(payload,models())

@app.post('/v1/csv',dependencies=[Depends(role)])
async def csv(request: Request):
    buf = bytearray()
    async for chunk in request.stream():
        buf.extend(chunk)
        if len(buf)>2000000:
            raise HTTPException(413,'Maximum 2 Mo')
    from starlette.concurrency import run_in_threadpool
    return await run_in_threadpool(parse_csv,buf)

def parse_csv(buf):
    try:
        df = pd.read_csv(io.BytesIO(buf),nrows=10001)
        if not 1<=len(df)<=10000:
            raise ValueError()
        rows = cycles(df)
    except (KeyError,ValueError,TypeError):
        raise HTTPException(422,'CSV invalide. Vérifie les six colonnes, les unités et la limite de 10 000 lignes.')
    return [r.model_dump() | p for r,p in zip(rows,predict(rows,models()))]

class Message(BaseModel):
    model_config = ConfigDict(extra='forbid')
    text: str = Field(min_length=2,max_length=500)
    ai: bool = False

def process(fn,message):
    import httpx
    try:
        return fn(message.text,message.ai)
    except (httpx.HTTPError,KeyError,TypeError,AttributeError):
        raise HTTPException(503,'Ollama indisponible. Désactive Ollama ou vérifie les modèles.')
    except ValueError:
        raise HTTPException(422,'Demande refusée ou résultat invalide. Vérifie le texte et les unités en K.')

@app.post('/v1/ask',dependencies=[Depends(role)])
def ask(message: Message):
    return process(answer,message)

@app.post('/v1/extract',dependencies=[Depends(role)])
def incident(message: Message):
    return process(extract,message)

