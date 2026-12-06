#!/usr/bin/env python3
"""DevForge CLI. Python standard library only; does not print secrets."""
import argparse, os, re, secrets, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MODULES = ['edge','core','ci','quality','security','identity','monitoring','elk','docs-integrated','arcane']

def read_env(path):
    out = {}
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip() or line.lstrip().startswith('#'): continue
            k, sep, v = line.partition('=')
            if sep: out[k.strip()] = v.strip()
    return out

def initialize():
    target = ROOT / '.env'
    current = read_env(target)
    defaults = read_env(ROOT / '.env.example')
    for key in ('HTTP_PROXY','HTTPS_PROXY','NO_PROXY'):
        if key in current and 'DEVFORGE_'+key not in current: defaults['DEVFORGE_'+key]=current[key]
    additions = {k: (secrets.token_hex(32) if v=='CHANGE_ME' else v) for k,v in defaults.items() if k not in current}
    if not additions: print('.env déjà initialisé; aucune modification.'); return
    if target.exists():
        with target.open('a', encoding='utf-8') as f: f.write('\n# Ajouts DevForge v0.4.0\n'+''.join(f'{k}={v}\n' for k,v in additions.items()))
    else:
        with target.open('x',encoding='utf-8') as f: f.write(''.join(f'{k}={v}\n' for k,v in additions.items()))
    try: target.chmod(0o600)
    except OSError: pass
    print(f'.env : {len(additions)} variables ajoutées, valeurs existantes conservées.')

def run(cmd, env=None, capture=False, check=True):
    return subprocess.run(cmd,cwd=ROOT,env=env,check=check,text=True,capture_output=capture)

def plan(args):
    values=read_env(ROOT/'.env'); env=os.environ.copy()
    import json
    for key in json.loads((ROOT/'openbao/secrets.json').read_text()).values():
        if key in env: values[key]=env[key]
    selected=list(dict.fromkeys(args.modules.split(',')))
    if any(m not in MODULES+['forgejo','python-dev','all','docs'] for m in selected): raise ValueError('Module inconnu')
    if 'docs' in selected and len(selected)!=1: raise ValueError('docs autonome doit être seul')
    if 'all' in selected: selected=MODULES.copy()
    if 'docs' not in selected and 'edge' not in selected: selected.insert(0,'edge')
    if args.agent and ('ci' not in selected or 'security' not in selected): raise ValueError('Agent : sélectionner ci et security')
    if args.host_metrics and 'monitoring' not in selected: raise ValueError('host-metrics : sélectionner monitoring')
    monitoring_ui=getattr(args,'monitoring_ui',False)
    if monitoring_ui and (not args.tls or 'monitoring' not in selected):raise ValueError('monitoring-ui nécessite monitoring et TLS')
    tls=args.tls
    if tls and 'docs' in selected: raise ValueError('docs autonome écoute uniquement sur localhost:3000')
    port=values.get('HTTPS_PORT' if tls else 'HTTP_PORT','443' if tls else '80')
    if 'docs' not in selected and port!=('443' if tls else '80'): raise ValueError('Ports publics standard requis pour les alias DNS internes; configurer un DNS adapté pour les autres ports.')
    env.update(PUBLIC_SCHEME='https' if tls else 'http',PUBLIC_PORT=port,PUBLIC_SECURE='true' if tls else 'false',PUBLIC_ENTRYPOINT='websecure' if tls else 'web')
    # Ensure proxy exclusions follow configured domain. Docker predefined proxy build args do not persist in image history.
    domain=values.get('DOMAIN','devforge.test')
    no_proxy=','.join(filter(None,[values.get('DEVFORGE_NO_PROXY',''),'.'+domain,'localhost','127.0.0.1','jenkins','bitbucket','forgejo','pulp','sonarqube','keycloak','trivy','traefik','elasticsearch','logstash','loki','prometheus','grafana','kibana','docs','portal','alloy','cadvisor']))
    env['DEVFORGE_NO_PROXY']=no_proxy
    files=['compose.docs.yaml'] if selected==['docs'] else [f'compose.{m}.yaml' for m in selected]
    if tls: files.append('compose.tls-edge.yaml')
    if monitoring_ui:files.append('compose.monitoring-ui.yaml')
    base=['docker','compose']
    if (ROOT/'.env').exists(): base+=['--env-file','.env']
    for f in files: base+=['-f',f]
    if args.agent: base+=['--profile','agent']
    if args.host_metrics: base+=['--profile','host-metrics']
    if 'docs-integrated' in selected: base+=['--profile','docs']
    return base,env,selected,values

def preflight(args, selected, values, env):
    if selected!=['docs'] and not (ROOT/'.env').exists(): raise ValueError('Exécuter python scripts/devforge.py init')
    if args.tls:
        for f in ['certs/tls/server.crt','certs/tls/server.key','traefik/dynamic/tls.yaml']:
            if not (ROOT/f).is_file(): raise ValueError('TLS : fichier manquant '+f)
    if getattr(args,'monitoring_ui',False) and not (ROOT/'certs/monitoring.htpasswd').is_file():raise ValueError('Créer certs/monitoring.htpasswd (hash bcrypt, voir guide portail)')
    if args.agent and not values.get('JENKINS_AGENT_SECRET'): raise ValueError('Créer le nœud Jenkins python-agent et renseigner JENKINS_AGENT_SECRET')
    for f in (ROOT/'certs/ca').glob('*.crt'):
        text=f.read_text(encoding='ascii')
        if text.count('-----BEGIN CERTIFICATE-----')!=1 or 'PRIVATE KEY' in text or '-----END CERTIFICATE-----' not in text: raise ValueError(f'CA PEM invalide ou chaîne multiple : {f.name}')
    if args.corporate and not list((ROOT/'certs/ca').glob('*.crt')): raise ValueError('Mode entreprise : ajouter les CA approuvées dans certs/ca')
    info=run(['docker','info','--format','{{.OSType}}'],capture=True).stdout.strip()
    if info!='linux': raise ValueError('Docker doit utiliser des conteneurs Linux')
    run(['docker','compose','version'])
    groups={'python-dev':['PYTHON_DEV_PASSWORD'],'forgejo':['FORGEJO_DB_PASSWORD'],'arcane':['ARCANE_ENCRYPTION_KEY'],'core':['PULP_SECRET_KEY','BITBUCKET_DB_PASSWORD'],'quality':['SONAR_DB_PASSWORD'],'identity':['KEYCLOAK_ADMIN_PASSWORD','KEYCLOAK_DB_PASSWORD'],'monitoring':['GRAFANA_ADMIN_PASSWORD'],'elk':['ELASTIC_PASSWORD','KIBANA_SYSTEM_PASSWORD','LOGSTASH_PASSWORD','KIBANA_ENCRYPTION_KEY','KIBANA_SAVED_OBJECTS_KEY','KIBANA_REPORTING_KEY']}
    for module in selected:
        for k in groups.get(module,[]):
            if values.get(k,'') in ('','CHANGE_ME'):raise ValueError('Secret absent ou non initialisé : '+k)
    if args.tls:
        import shutil
        if shutil.which('openssl'):
            cert=str(ROOT/'certs/tls/server.crt');key=str(ROOT/'certs/tls/server.key')
            run(['openssl','x509','-in',cert,'-noout','-checkend','0'],capture=True)
            public=run(['openssl','x509','-in',cert,'-pubkey','-noout'],capture=True).stdout.strip()
            private=run(['openssl','pkey','-in',key,'-pubout','-passin','pass:'],capture=True).stdout.strip()
            if public!=private:raise ValueError('Certificat et clé serveur ne correspondent pas')
            domain=values.get('DOMAIN','devforge.test')
            for name in ('bitbucket','jenkins','pulp','sonarqube','keycloak','grafana','kibana','docs','portal','arcane')+(('forgejo',) if 'forgejo' in selected else ())+ (('prometheus','alloy','cadvisor') if getattr(args,'monitoring_ui',False) else ()):
                output=run(['openssl','x509','-in',cert,'-noout','-checkhost',name+'.'+domain],capture=True).stdout
                if 'does match certificate' not in output:raise ValueError('Nom non couvert par certificat : '+name+'.'+domain)
        else:print('OpenSSL hôte absent : validation paire/SAN à réaliser manuellement avant démarrage.')
    if 'quality' in selected or 'elk' in selected:
        print('Vérifier vm.max_map_count >= 524288 (SonarQube) et les limites hôte; voir documentation.')

def check_ports(base, env, selected, values):
    """Best-effort local TCP check; Compose ultimately owns the port allocation."""
    import socket
    host=env.get('DOCKER_HOST') or run(['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'],env,capture=True).stdout.strip()
    if not host.startswith(('npipe://','unix://')):
        print('Contexte Docker distant ou inconnu : contrôle des ports hôte ignoré.');return
    targets=[('docs',3000)] if selected==['docs'] else [('traefik',int(values.get(k,d))) for k,d in [('HTTP_PORT','80'),('HTTPS_PORT','443'),('TRAEFIK_ADMIN_PORT','8080')]]
    if 'core' in selected:targets.append(('bitbucket',7999))
    if 'python-dev' in selected:targets.append(('python-dev',8090))
    ports=[port for _,port in targets]
    if len(ports)!=len(set(ports)) or any(not 1<=p<=65535 for p in ports):raise ValueError('Ports locaux invalides ou dupliqués')
    for service,port in targets:
        with socket.socket() as sock:
            sock.settimeout(.3)
            if sock.connect_ex(('127.0.0.1',port))!=0:continue
        ids=run(base+['ps','--status','running','-q',service],env,capture=True).stdout.split()
        allowed=False
        for cid in ids:
            output=run(['docker','port',cid],env,capture=True).stdout
            if re.search(r':'+str(port)+r'\s*$',output,re.M):allowed=True;break
        if not allowed:raise ValueError(f'Port local {port} occupé par un autre processus/service (attendu : {service})')
    print('Contrôle TCP local : pas de conflit détecté (réservations système non garanties).')

def doctor(base,env):
    run(base+['ps','-a'],env)
    ids=run(base+['ps','-a','-q'],env,capture=True).stdout.split()
    fmt='{{.Name}} state={{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}} {{if .State.Health}}health={{.State.Health.Status}}{{end}}'
    for cid in ids:run(['docker','inspect','--format',fmt,cid],env)
    print('elastic-init et agent sans secret peuvent sortir à 0. Examiner les logs des autres services arrêtés.')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['init','hosts','config','preflight','up','ps','logs','stop','down','lock-npm','lock-images','smoke','doctor']);parser.add_argument('--modules',default='all');parser.add_argument('--tls',action='store_true');parser.add_argument('--corporate',action='store_true');parser.add_argument('--agent',action='store_true');parser.add_argument('--host-metrics',action='store_true');parser.add_argument('--monitoring-ui',action='store_true');parser.add_argument('--service',default='');args=parser.parse_args()
    if args.action=='init': initialize();return
    if args.action=='hosts':
        d=read_env(ROOT/'.env').get('DOMAIN','devforge.test');print('127.0.0.1 '+' '.join(f'{x}.{d}' for x in ['bitbucket','jenkins','pulp','sonarqube','keycloak','grafana','kibana','docs','portal','secrets','arcane','forgejo']+(['prometheus','alloy','cadvisor'] if args.monitoring_ui else [])));return
    base,env,selected,values=plan(args)
    proxyargs=[]
    for key in ('HTTP_PROXY','HTTPS_PROXY','NO_PROXY'):
        v=env.get('DEVFORGE_'+key,values.get('DEVFORGE_'+key,''))
        if v: proxyargs+=['--build-arg',key+'='+v,'--build-arg',key.lower()+'='+v]
    if args.action in ('preflight','up','smoke','lock-images'):
        preflight(args,selected,values,env);run(base+['config','-q'],env)
        if args.action in ('preflight','up'):check_ports(base,env,selected,values)
    if args.action=='config':run(base+['config','-q'],env)
    elif args.action=='preflight':print('Prévalidation locale terminée (pas une recette runtime).')
    elif args.action=='up':
        # Start reverse proxy before long builds or failures in independent services.
        if 'edge' in selected:run(base+['up','-d','--wait','--wait-timeout','90','--no-deps','traefik'],env)
        run(base+['build']+proxyargs,env)
        run(base+['up','-d','--no-build'],env)
    elif args.action=='ps':run(base+['ps','-a'],env)
    elif args.action=='doctor':doctor(base,env)
    elif args.action=='logs':run(base+['logs','--tail=100']+([args.service] if args.service else []),env)
    elif args.action=='stop':run(base+['stop']+([args.service] if args.service else []),env)
    elif args.action=='down':run(base+['down'],env)
    elif args.action=='lock-npm':
        # Generate real npm lock using same CA-aware Dockerfile target, export it before normal build.
        cmd=['docker','build','-f','documentation/Dockerfile','--target','lock-export','--output','type=local,dest=documentation','--build-arg','NODE_VERSION='+values.get('NODE_VERSION','22-bookworm'),'--build-arg','NGINX_VERSION='+values.get('NGINX_VERSION','1.28-alpine')]+proxyargs+['.'];run(cmd,env)
    elif args.action=='lock-images':
        # Registry manifest resolution of source images (includes Dockerfile bases).
        import json
        cfg=json.loads(run(base+['config','--format','json'],env,capture=True).stdout)
        refs=set()
        for svc in cfg['services'].values():
            if 'build' not in svc and 'image' in svc:refs.add(svc['image'])
        refs.update(['jenkins/jenkins:'+values.get('JENKINS_VERSION','lts-jdk21'),'jenkins/inbound-agent:'+values.get('AGENT_VERSION','jdk21'),'pulp/pulp:'+values.get('PULP_VERSION','stable'),'atlassian/bitbucket:'+values.get('BITBUCKET_VERSION','9.4.0'),'sonarqube:'+values.get('SONAR_VERSION','community'),'aquasec/trivy:'+values.get('TRIVY_VERSION','0.69.3'),'node:'+values.get('NODE_VERSION','22-bookworm'),'nginx:'+values.get('NGINX_VERSION','1.28-alpine')])
        lock={}
        for ref in sorted(refs):
            out=run(['docker','buildx','imagetools','inspect',ref],env,capture=True).stdout
            match=re.search(r'^Digest:\s+(sha256:[a-f0-9]{64})',out,re.M)
            if not match:raise ValueError('Digest introuvable : '+ref)
            lock[ref]=match.group(1)
        (ROOT/'images.lock.json').write_text(json.dumps(lock,indent=2)+'\n')
        mapping={'TRAEFIK_VERSION':'traefik','PULP_VERSION':'pulp/pulp','BITBUCKET_VERSION':'atlassian/bitbucket','KEYCLOAK_VERSION':'quay.io/keycloak/keycloak','TRIVY_VERSION':'aquasec/trivy','ELASTIC_VERSION':'docker.elastic.co/elasticsearch/elasticsearch','LOKI_VERSION':'grafana/loki','JENKINS_VERSION':'jenkins/jenkins','AGENT_VERSION':'jenkins/inbound-agent','SONAR_VERSION':'sonarqube','POSTGRES_VERSION':'postgres','ALLOY_VERSION':'grafana/alloy','PROMETHEUS_VERSION':'prom/prometheus','GRAFANA_VERSION':'grafana/grafana','CADVISOR_VERSION':'ghcr.io/google/cadvisor','NODE_VERSION':'node','NGINX_VERSION':'nginx'}
        pins={}
        for k,repo in mapping.items():
            tag=values.get(k,read_env(ROOT/'.env.example').get(k,''));ref=repo+':'+tag
            if ref in lock and k!='ELASTIC_VERSION':pins[k]=tag+'@'+lock[ref]
        # Elastic images share a tag but have distinct digests. Pin separately via override.
        overrides={'services':{n:{'image':svc['image']+'@'+lock[svc['image']]} for n,svc in cfg['services'].items() if 'build' not in svc and svc.get('image') in lock}}
        (ROOT/'compose.lock.json').write_text(json.dumps(overrides,indent=2)+'\n')
        (ROOT/'versions.lock.env').write_text(''.join(f'{k}={v}\n' for k,v in pins.items()))
        print('Inventaire + versions.lock.env + compose.lock.json générés. Qualification requise.')
    elif args.action=='smoke':
        import smoke
        smoke.check(base,env,selected,values,args.tls)
if __name__=='__main__':
    try:main()
    except (ValueError,subprocess.CalledProcessError,OSError) as exc:print('Échec :',type(exc).__name__,str(exc) if not isinstance(exc,subprocess.CalledProcessError) else f'code {exc.returncode}',file=sys.stderr);sys.exit(1)
