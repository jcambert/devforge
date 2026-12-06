#!/bin/sh
set -eu
if command -v update-ca-certificates >/dev/null 2>&1; then
  dest=/usr/local/share/ca-certificates
  refresh=update-ca-certificates
elif command -v update-ca-trust >/dev/null 2>&1; then
  dest=/etc/pki/ca-trust/source/anchors
  refresh=update-ca-trust
else
  echo "No supported system CA updater in base image" >&2; exit 1
fi
mkdir -p "$dest"
for f in /tmp/devforge-ca/*.crt; do
  [ -f "$f" ] || continue
  grep -q 'BEGIN CERTIFICATE' "$f" || { echo "Invalid PEM: $f" >&2; exit 1; }
  if grep -q 'PRIVATE KEY' "$f"; then echo "Private key in CA folder" >&2; exit 1; fi
  cp "$f" "$dest/devforge-$(basename "$f")"
  if [ "${1:-}" = java ]; then
    keytool -importcert -noprompt -trustcacerts -cacerts -storepass changeit -alias "devforge-$(basename "$f")" -file "$f"
  fi
done
"$refresh"
rm -rf /tmp/devforge-ca
