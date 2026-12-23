FROM node:24-bookworm-slim AS dashboard
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/app app
COPY web/next.config.mjs .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/* && useradd -m explorer && mkdir /data && chown explorer /data
COPY requirements-studio.txt requirements-services.txt ./
RUN pip install --no-cache-dir -r requirements-services.txt
COPY --from=dashboard /web/out web/out
COPY repomind repomind
COPY demo demo
ENV REPOMIND_CONTAINER=1 REPOMIND_DATA=/data PYTHONDONTWRITEBYTECODE=1
RUN mkdir /app/.cache && chown explorer /app/.cache
USER explorer
EXPOSE 8780
CMD ["python","-m","repomind.studio","demo"]
