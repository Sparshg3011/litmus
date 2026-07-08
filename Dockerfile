# the reproduction backend as one deployable container: fastapi + the analysis
# stack, running pipelines in subprocess mode (no docker-in-docker needed).
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && pip install --no-cache-dir numpy pandas scikit-learn statsmodels scipy matplotlib

COPY agent/ agent/
COPY api/ api/
COPY bench/ bench/
COPY sandbox/ sandbox/

# the explorer executes model-generated code, so keep it off root even inside
# the container: run as an unprivileged user that owns only /app
RUN useradd --create-home --uid 10001 app \
 && mkdir -p results \
 && chown -R app:app /app
USER app

ENV SANDBOX_MODE=subprocess PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
