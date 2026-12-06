ARG NODE_VERSION=22-bookworm
ARG NGINX_VERSION=1.28-alpine
FROM node:${NODE_VERSION} AS deps
USER root
WORKDIR /app
COPY certs/ca/ /tmp/devforge-ca/
COPY scripts/install-ca.sh /tmp/install-ca.sh
RUN sh /tmp/install-ca.sh && rm /tmp/install-ca.sh
ENV NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt NPM_CONFIG_CAFILE=/etc/ssl/certs/ca-certificates.crt NPM_CONFIG_STRICT_SSL=true NODE_OPTIONS=--max-old-space-size=4096
COPY documentation/package*.json ./
FROM deps AS lockgen
RUN npm install --package-lock-only --no-audit --no-fund
FROM scratch AS lock-export
COPY --from=lockgen /app/package-lock.json /package-lock.json
FROM deps AS build
RUN if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; else npm install --no-audit --no-fund; fi
RUN test -d node_modules/@mermaid-js/layout-elk && test -d node_modules/@docusaurus/theme-mermaid
COPY documentation/ ./
RUN npm run build && test -f build/index.html
FROM nginx:${NGINX_VERSION}
COPY --from=build /app/build/ /usr/share/nginx/html/
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
