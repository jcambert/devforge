ARG JENKINS_VERSION
FROM jenkins/jenkins:${JENKINS_VERSION}
USER root
COPY certs/ca/ /tmp/devforge-ca/
COPY scripts/install-ca.sh /tmp/install-ca.sh
RUN sh /tmp/install-ca.sh java && rm /tmp/install-ca.sh
RUN mkdir -p /opt/devforge/jenkins && chown jenkins:jenkins /opt/devforge/jenkins
COPY --chown=jenkins:jenkins jenkins/ /opt/devforge/jenkins/
USER jenkins
ARG DEVFORGE_JENKINS_PLUGIN_JAVA_OPTS=""
RUN sh /opt/devforge/jenkins/install-plugins.sh
