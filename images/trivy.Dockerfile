ARG TRIVY_VERSION
FROM aquasec/trivy:${TRIVY_VERSION}
COPY certs/ca/ /tmp/devforge-ca/
RUN set -eu; mkdir -p /tmp/devforge-trust; cp /etc/ssl/certs/ca-certificates.crt /tmp/devforge-trust/bundle.crt; for f in /tmp/devforge-ca/*.crt; do [ -f "$f" ] || continue; printf '\n' >> /tmp/devforge-trust/bundle.crt; cat "$f" >> /tmp/devforge-trust/bundle.crt; done; rm -rf /tmp/devforge-ca
ENV SSL_CERT_FILE=/tmp/devforge-trust/bundle.crt
