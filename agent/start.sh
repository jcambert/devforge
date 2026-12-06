#!/bin/sh
set -eu
if [ -z "${JENKINS_SECRET:-}" ] || [ "${JENKINS_SECRET:-}" = "CHANGE_ME" ]; then
  echo 'Agent non configuré : définir JENKINS_AGENT_SECRET et recréer le conteneur.' >&2
  exit 0
fi
exec /usr/local/bin/jenkins-agent "$@"
