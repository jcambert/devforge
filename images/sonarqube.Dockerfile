ARG SONAR_VERSION
FROM sonarqube:${SONAR_VERSION}
USER root
COPY certs/ca/ /tmp/devforge-ca/
COPY scripts/install-ca.sh /tmp/install-ca.sh
RUN sh /tmp/install-ca.sh java && rm /tmp/install-ca.sh
USER sonarqube
