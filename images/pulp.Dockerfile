ARG PULP_VERSION
FROM pulp/pulp:${PULP_VERSION}
USER root
COPY certs/ca/ /tmp/devforge-ca/
COPY scripts/install-ca.sh /tmp/install-ca.sh
RUN sh /tmp/install-ca.sh && rm /tmp/install-ca.sh
USER root
ENV REQUESTS_CA_BUNDLE=/etc/pki/tls/certs/ca-bundle.crt
