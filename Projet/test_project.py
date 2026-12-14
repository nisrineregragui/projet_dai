import json
from pathlib import Path
from fastapi.testclient import TestClient
from maintai.api import app
from streamlit.testing.v1 import AppTest

def test_api(monkeypatch):
    data = json.loads(Path('exemple.json').read_text())
    client = TestClient(app)
    monkeypatch.setenv('MAINTAI_API_KEY','test')
    assert client.post('/predict',json=data).status_code==401
    client.headers.update({'X-API-Key':'test'})
    assert client.post('/predict',json=dict(data,rpm=-1)).status_code==422
    r = client.post('/predict',json=data).json()
    assert r['alert'] and r['threshold_min']==27
    assert client.post('/predict',json=dict(data,wear=250)).json()['rul_proxy_min']==0

def test_ui():
    ui = AppTest.from_file('ui/app.py',default_timeout=60).run()
    assert not ui.exception
    assert len(ui.metric)==3

