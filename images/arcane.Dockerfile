ARG ARCANE_IMAGE=ghcr.io/getarcaneapp/manager:v3.2.1
FROM node:22-bookworm AS ca
COPY certs/ca/ /tmp/devforge-ca/
COPY scripts/install-ca.sh /tmp/install-ca.sh
RUN sh /tmp/install-ca.sh
FROM ${ARCANE_IMAGE}
COPY --from=ca /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/devforge-ca-bundle.crt
ENV SSL_CERT_FILE=/etc/ssl/certs/devforge-ca-bundle.crt
