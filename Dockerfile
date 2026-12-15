FROM node:24-bookworm-slim AS ui
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund --include=optional
COPY frontend/ frontend/
RUN ./node_modules/.bin/vite build frontend

FROM python:3.14-slim
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock
COPY backend/ backend/
COPY migrations/ migrations/
COPY alembic.ini ./
COPY --from=ui /build/frontend/dist frontend/dist
USER 10001:10001
EXPOSE 8001
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8001","--no-access-log","--no-proxy-headers"]
