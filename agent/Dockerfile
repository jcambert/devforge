ARG UV_VERSION=0.13.12
ARG TRIVY_VERSION=0.69.3
ARG AGENT_VERSION=jdk21
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uvbin
FROM aquasec/trivy:${TRIVY_VERSION} AS scanner
FROM jenkins/inbound-agent:${AGENT_VERSION}
USER root
COPY certs/ca/ /tmp/devforge-ca/
COPY scripts/install-ca.sh /tmp/install-ca.sh
RUN sh /tmp/install-ca.sh java && rm /tmp/install-ca.sh && apt-get update && apt-get install -y --no-install-recommends python3 python3-venv python3-pip git curl openssh-client && rm -rf /var/lib/apt/lists/*
COPY --from=scanner /usr/local/bin/trivy /usr/local/bin/trivy
COPY --from=uvbin /uv /uvx /usr/local/bin/
ENV PIP_CERT=/etc/ssl/certs/ca-certificates.crt REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt UV_SYSTEM_CERTS=true
USER jenkins
COPY --chown=jenkins:jenkins agent/start.sh /opt/devforge-agent-start.sh
ENTRYPOINT ["/bin/sh", "/opt/devforge-agent-start.sh"]
