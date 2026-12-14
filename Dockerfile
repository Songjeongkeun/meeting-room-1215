# 1단계: React 화면 빌드
FROM node:20-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# 2단계: FastAPI 서버 + 빌드된 화면
FROM python:3.12-slim
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY --from=frontend /frontend/dist ./frontend/dist

ARG GIT_SHA=""
ENV GIT_SHA=${GIT_SHA} \
    DB_PATH=/app/data/reservations.db \
    STATIC_DIR=/app/frontend/dist \
    PYTHONUNBUFFERED=1

RUN mkdir -p /app/data
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
