import os
import secrets
from functools import lru_cache
import joblib
from fastapi import FastAPI, Security, HTTPException
from fastapi.security import APIKeyHeader
from maintai import Cycle, predict

app = FastAPI(title="MaintAI")
key = APIKeyHeader(name="X-API-Key",auto_error=False)

@lru_cache
def models():
    return joblib.load('models.joblib')

@app.post('/predict')
def analyse(cycle: Cycle, token: str | None = Security(key)):
    expected = os.getenv('MAINTAI_API_KEY')
    if not expected or not token or not secrets.compare_digest(token.encode(),expected.encode()):
        raise HTTPException(401,'Accès refusé')
    return predict([cycle],models())[0]
