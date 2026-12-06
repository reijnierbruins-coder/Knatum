FROM node:22-bookworm-slim AS frontend
WORKDIR /src
COPY package.json ./
RUN npm install --no-audit --no-fund
COPY esbuild.mjs ./
COPY app/static ./app/static
RUN npm run build && mkdir -p /src/dist && cp app/static/index.html app/static/styles.css app/static/nav.css app/static/bottom-nav.js /src/dist/ && cp -a app/static/logos /src/dist/logos

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/main.py /app/main.py
COPY --from=frontend /src/dist /app/static
RUN useradd --system --uid 10001 --home-dir /app knatum && chown -R knatum:knatum /app
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/knatum-api/health',timeout=3)" || exit 1
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
