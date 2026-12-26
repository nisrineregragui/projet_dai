FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml ./
COPY maintai/ maintai/
RUN pip install --no-cache-dir .
COPY data/ data/
COPY docs/fiches.json docs/
COPY web/ web/
COPY models.joblib metrics.json ./
USER 10001
EXPOSE 8090
HEALTHCHECK --interval=30s --timeout=8s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8090/health')"
CMD ["python","-m","uvicorn","maintai.api:app","--host","0.0.0.0","--port","8090","--no-access-log"]
