ARG BITBUCKET_VERSION
FROM atlassian/bitbucket:${BITBUCKET_VERSION}
USER root
COPY certs/ca/ /tmp/devforge-ca/
COPY scripts/install-ca.sh /tmp/install-ca.sh
RUN sh /tmp/install-ca.sh java && rm /tmp/install-ca.sh
USER root
