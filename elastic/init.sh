#!/bin/bash
set -euo pipefail
api() { curl --fail --silent --show-error -u "elastic:$ELASTIC_PASSWORD" -H 'Content-Type: application/json' "$@"; }
# Secrets are generated hexadecimal strings by init.py. Reject unsafe custom values.
for value in "$KIBANA_SYSTEM_PASSWORD" "$LOGSTASH_PASSWORD"; do [[ "$value" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 1; done
api -X POST http://elasticsearch:9200/_security/user/kibana_system/_password -d "{\"password\":\"$KIBANA_SYSTEM_PASSWORD\"}"
api -X PUT http://elasticsearch:9200/_security/role/devforge_log_writer -d '{"cluster":["monitor","manage_index_templates"],"indices":[{"names":["docker-logs-*"],"privileges":["write","create","create_index","view_index_metadata"]}]}'
api -X PUT http://elasticsearch:9200/_security/user/devforge_logstash -d "{\"password\":\"$LOGSTASH_PASSWORD\",\"roles\":[\"devforge_log_writer\"]}"
