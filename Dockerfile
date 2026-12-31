FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv
WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY config config
COPY models models
COPY ml/reasons.py ml/reasons.py
COPY services/decision services/decision
COPY data/raw/customers.parquet data/raw/merchants.parquet data/raw/orders.parquet data/raw/

RUN useradd --create-home app && chown app /app
USER app
ENV PYTHONPATH=services/decision
EXPOSE 8000

CMD [".venv/bin/uvicorn","api:app","--host","0.0.0.0","--port","8000"]