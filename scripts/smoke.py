"""HTTP/TLS smoke checks using host trust store; no insecure TLS bypass."""
import json, ssl, time, urllib.request, urllib.error, subprocess
from pathlib import Path

def check(base,env,selected,values,tls):
    root=Path(__file__).resolve().parents[1];ctx=ssl.create_default_context()
    for cert in (root/'certs/ca').glob('*.crt'):ctx.load_verify_locations(cafile=str(cert))
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=ctx))
    domain=values.get('DOMAIN','devforge.test');scheme='https' if tls else 'http'
    targets=[]
    if selected==['docs']:targets=[('docs','http://localhost:3000/')]
    else:
        targets=[('traefik',f'http://127.0.0.1:{values.get("TRAEFIK_ADMIN_PORT","8080")}/ping')]
        targets.append(('portal',f'{scheme}://portal.{domain}/health'))
        if 'python-dev' in selected:targets.append(('python-dev','http://127.0.0.1:8090/healthz'))
        routes={'forgejo':[('forgejo','/')],'core':[('bitbucket','/status'),('pulp','/pulp/api/v3/status/')],'ci':[('jenkins','/login')],'quality':[('sonarqube','/api/system/status')],'identity':[('keycloak','/realms/master/.well-known/openid-configuration')],'monitoring':[('grafana','/api/health')],'elk':[('kibana','/api/status')],'docs-integrated':[('docs','/')]}
        for module in selected:
            for name,path in routes.get(module,[]):targets.append((name,f'{scheme}://{name}.{domain}{path}'))
    failed=[]
    for name,url in targets:
        for attempt in range(30):
            try:
                with opener.open(url,timeout=10) as res:
                    body=res.read(100000)
                    if res.status!=200:raise ValueError(f'HTTP {res.status}')
                    if name=='sonarqube' and json.loads(body).get('status')!='UP':raise ValueError('SonarQube not UP')
                    if name=='bitbucket' and json.loads(body).get('state') not in ('RUNNING','FIRST_RUN'):raise ValueError('Bitbucket not ready')
                    if name=='pulp' and not json.loads(body).get('versions'):raise ValueError('Pulp versions missing')
                    print(f'PASS {name}');break
            except (OSError,ValueError,urllib.error.URLError) as exc:
                if attempt==29:failed.append(name);print(f'FAIL {name}: {exc}')
                else:time.sleep(5)
    subprocess.run(base+['ps','-a'],cwd=root,env=env,check=True)
    if failed:raise ValueError('Smoke checks failed: '+', '.join(failed))
