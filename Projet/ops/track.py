"""Journal MLflow local. Lancer depuis la racine après entraînement."""
import json
from pathlib import Path
import mlflow
r = json.loads(Path('metrics.json').read_text())
mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("MaintAI")
with mlflow.start_run() as run:
    mlflow.log_params(dict(seed=42, trees=180, threshold=r['seuil'], data_sha256=r['data_sha256'],
                           model_sha256=r['model_sha256'], cost_fn=10, cost_fp=1))
    for key in ('modele','reference'):
        mlflow.log_metrics({key+'_'+k:v for k,v in r[key].items()})
    for name in ('metrics.json','models.joblib','pyproject.toml','maintai/train.py','maintai/evaluation.py','maintai/__init__.py','dvc.lock'):
        if Path(name).exists():
            mlflow.log_artifact(name)
    print(run.info.run_id)
