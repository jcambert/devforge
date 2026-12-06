from pathlib import Path
import sys
from devforge import read_env, ROOT
zone=sys.argv[1] if len(sys.argv)>1 else read_env(ROOT/'.env').get('DOMAIN','devforge.test')
print('127.0.0.1 '+' '.join(f'{n}.{zone}' for n in ['bitbucket','jenkins','pulp','sonarqube','keycloak','grafana','kibana','docs','portal','secrets','arcane']))
