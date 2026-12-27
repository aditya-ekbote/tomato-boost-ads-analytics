FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TOMATO_DB_PATH=/data/tomato.duckdb TOMATO_HOST=0.0.0.0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOMATO_RATE_PER_MINUTE=60
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 tomato
COPY backend/ backend/
COPY frontend/ frontend/
COPY reports/ reports/
COPY sql/questions/ sql/questions/
COPY semantic_layer/ semantic_layer/
COPY analysis/results/ analysis/results/
COPY .streamlit/config.toml .streamlit/config.toml
COPY scripts/serve.py scripts/serve.py
USER tomato
CMD ["python","scripts/serve.py"]

