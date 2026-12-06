#!/bin/sh
set -eu
# Explicit Java proxy options are optional; TLS verification remains enabled.
# BuildKit predefined HTTPS_PROXY is supported for simple host:port proxies.
if [ -n "${DEVFORGE_JENKINS_PLUGIN_JAVA_OPTS:-}" ]; then
  JAVA_OPTS="${JAVA_OPTS:-} ${DEVFORGE_JENKINS_PLUGIN_JAVA_OPTS}"
else
  for scheme in http https; do
    if [ "$scheme" = https ]; then proxy="${HTTPS_PROXY:-${https_proxy:-}}"; else proxy="${HTTP_PROXY:-${http_proxy:-}}"; fi
    [ -n "$proxy" ] || continue
    case "$proxy" in http://*) ;; *://*) echo 'Seul le proxy HTTP simple est traduit automatiquement.' >&2; exit 1;; esac
    authority=${proxy#*://}; authority=${authority%/}
    case "$authority" in *@*|*/*|*\[*|*\]*) echo 'Proxy complexe : configurer un miroir ou des options Java approuvées.' >&2; exit 1;; esac
    host=${authority%:*}; port=${authority##*:}
    if [ "$host" = "$port" ]; then port=80; fi
    case "$host" in ''|*[!A-Za-z0-9._-]*) echo 'Hôte proxy invalide' >&2; exit 1;; esac
    case "$port" in ''|*[!0-9]*) echo 'Port proxy invalide' >&2; exit 1;; esac
    JAVA_OPTS="${JAVA_OPTS:-} -D${scheme}.proxyHost=$host -D${scheme}.proxyPort=$port"
  done
fi
export JAVA_OPTS
plugin_dir=/usr/share/jenkins/ref/plugins
config=/opt/devforge/jenkins
if [ -s "$config/plugins.lock.txt" ]; then
  jenkins-plugin-cli --plugin-file "$config/plugins.lock.txt" --plugin-download-directory "$plugin_dir" --latest false
  java "$config/PluginInventory.java" "$plugin_dir" "$config/plugins.txt" "$config/plugins.lock.txt" > "$config/plugins.resolved.txt"
else
  jenkins-plugin-cli --plugin-file "$config/plugins.txt" --plugin-download-directory "$plugin_dir"
  java "$config/PluginInventory.java" "$plugin_dir" "$config/plugins.txt" > "$config/plugins.resolved.txt"
fi
