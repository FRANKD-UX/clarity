FROM node:22-alpine@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400 AS web
WORKDIR /build/frontend
COPY frontend/package*.json frontend/.npmrc ./
RUN npm ci --no-fund
COPY frontend/ ./
COPY samples/ /build/samples/
RUN npm run build

FROM python:3.13-slim@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DATABASE_URL=sqlite:////data/clarity.db
WORKDIR /opt/clarity/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system clarity && useradd --system --gid clarity --no-create-home clarity \
    && install -d -o clarity -g clarity -m 0700 /data
COPY backend/app ./app
COPY samples/*.txt /opt/clarity/samples/
COPY --from=web /build/frontend/dist /opt/clarity/frontend/dist
USER clarity
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-8080}\" --no-access-log"]
