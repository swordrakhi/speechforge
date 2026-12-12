# syntax=docker/dockerfile:1
# Build context is the repo root: the landing page reads ml/artifacts/metrics.json.
FROM node:24-alpine AS build
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY ml/artifacts/metrics.json /src/ml/artifacts/metrics.json
COPY frontend/ ./
RUN npm run build:site

FROM nginx:1.29-alpine
ENV BACKEND_URL=http://backend:8000 \
    NGINX_RESOLVER=127.0.0.11
COPY frontend/nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /src/frontend/dist-site /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s CMD wget -qO- http://127.0.0.1:8080/ >/dev/null || exit 1
