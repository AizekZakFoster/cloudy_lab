# Для локального стенда без Docker Hub: --build-arg BASE=lab-base:3.12
ARG BASE=python:3.12-slim
FROM ${BASE}
ARG APP_VERSION=1
ARG COMMIT_SHA=dev
ENV APP_VERSION=${APP_VERSION} COMMIT_SHA=${COMMIT_SHA}
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
RUN useradd -m appuser
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=3 CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2)"
CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:app"]
