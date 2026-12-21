ARG BASE=python:3.12-slim
FROM ${BASE}
ARG APP_VERSION=3
ARG COMMIT_SHA=dev
ENV APP_VERSION=${APP_VERSION} COMMIT_SHA=${COMMIT_SHA} PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
RUN useradd -m appuser
USER appuser
EXPOSE 8000
CMD ["gunicorn", "-w", "2", "--threads", "4", "-b", "0.0.0.0:8000", "app:app"]
