ARG UV_VERSION=0.13.12
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uvbin
FROM codercom/code-server:4.109.5
USER root
COPY certs/ca/ /tmp/devforge-ca/
COPY scripts/install-ca.sh /tmp/install-ca.sh
RUN sh /tmp/install-ca.sh && rm /tmp/install-ca.sh \
    && apt-get update && apt-get install -y --no-install-recommends python3 python3-venv git curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /home/coder/.config /home/coder/.local/share/code-server \
    && chown -R coder:coder /home/coder/.config /home/coder/.local/share/code-server
COPY --from=uvbin /uv /uvx /usr/local/bin/
ENV UV_SYSTEM_CERTS=true REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /opt/devforge && uv venv --python /usr/bin/python3 /opt/devforge/pulp-tools \
    && uv pip install --python /opt/devforge/pulp-tools/bin/python 'pulp-cli==0.41.2' 'twine==7.0.0'
RUN mkdir -p /opt/devforge/default-extensions && chown -R coder:coder /opt/devforge/default-extensions
COPY --chown=coder:coder scripts/python-dev-seed-extensions.py /opt/devforge/seed-extensions.py
COPY scripts/python-dev-entrypoint.sh /usr/local/bin/devforge-python-entrypoint
USER coder
RUN set -eu; \
    for extension in \
      ms-python.vscode-python-envs@1.20.1 \
      ms-python.debugpy@2026.6.0 \
      ms-python.python@2026.10.0 \
      detachhead.basedpyright@1.40.2 \
      charliermarsh.ruff@2026.98.0 \
      redhat.vscode-yaml@2.0.0 \
      tamasfe.even-better-toml@0.21.2 \
      jeff-hykin.better-dockerfile-syntax@1.0.2 \
      SonarSource.sonarlint-vscode@6.4.0 \
      EditorConfig.EditorConfig@0.18.2; do \
      code-server --extensions-dir /opt/devforge/default-extensions --install-extension "$extension"; \
    done
ENTRYPOINT ["/bin/sh", "/usr/local/bin/devforge-python-entrypoint"]
CMD ["--bind-addr", "0.0.0.0:8080", "."]

COPY --chown=coder:coder python-dev-extension/ /opt/devforge/default-extensions/devforge.assistant-devforge-0.1.0/
RUN python3 -c 'import json,pathlib; p=pathlib.Path("/opt/devforge/default-extensions/extensions.json"); d=json.loads(p.read_text()); n="devforge.assistant-devforge-0.1.0"; q=p.parent/n; d.append({"identifier":{"id":"devforge.assistant-devforge"},"version":"0.1.0","location":{"$mid":1,"fsPath":str(q),"external":q.as_uri(),"path":str(q),"scheme":"file"},"relativeLocation":n,"metadata":{"installedTimestamp":0,"source":"vsix","isPreReleaseVersion":False}}); p.write_text(json.dumps(d),encoding="utf-8")'
