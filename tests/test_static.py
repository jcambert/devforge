import unittest, pathlib, sys, json, yaml, tempfile, shutil, os
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import devforge
yaml.SafeLoader.add_constructor("!reset", lambda loader,node: None)
class StaticTests(unittest.TestCase):
 def load(self,name):return yaml.safe_load((ROOT/name).read_text())
 def test_yaml(self):
  for f in ROOT.rglob('*.yaml'):self.assertIsInstance(yaml.safe_load(f.read_text()),dict,f.name)
  for f in ROOT.rglob('*.yml'):self.assertIsInstance(yaml.safe_load(f.read_text()),dict,f.name)
 def test_modules_equivalent(self):
  full=self.load('compose.yaml');services={}
  for m in devforge.MODULES:
   part=self.load(f'compose.{m}.yaml');services.update(part['services'])
   for n,s in part['services'].items():
    self.assertTrue(set(s.get('networks',[]))<=set(part.get('networks',{})),n)
  self.assertEqual(full['services'],services)
  self.assertEqual(len(services),26)
 def test_forgejo_is_optional_and_uses_separate_data(self):
  from types import SimpleNamespace
  base,_,selected,_=devforge.plan(SimpleNamespace(modules='forgejo,ci',agent=False,host_metrics=False,tls=False))
  self.assertEqual(selected,['edge','forgejo','ci']);self.assertIn('compose.forgejo.yaml',base);self.assertNotIn('compose.core.yaml',base)
  s=self.load('compose.forgejo.yaml')['services'];self.assertNotIn('ports',s['forgejo']);self.assertEqual(s['forgejo']['depends_on']['forgejo-db']['condition'],'service_healthy')
  self.assertIn('forgejo-data:/data',s['forgejo']['volumes']);self.assertEqual(s['forgejo']['environment']['FORGEJO__server__DISABLE_SSH'],'true')
  self.assertEqual(s['forgejo']['environment']['FORGEJO__service__ENABLE_REVERSE_PROXY_AUTHENTICATION'],'false')
 def test_dependency_graph(self):
  d=self.load('compose.yaml');s=d['services']
  for n,x in s.items():
   for dep in x.get('depends_on',[]):self.assertIn(dep,s,n)
   for v in x.get('volumes',[]):
    src=v.split(':')[0]
    if src.startswith('./'):self.assertTrue((ROOT/src).exists(),src)
    elif not src.startswith('/'):self.assertIn(src,d['volumes'])
   if 'build' in x:self.assertTrue((ROOT/x['build']['dockerfile']).exists())
 def test_docs_independent(self):
  d=self.load('compose.docs.yaml');self.assertEqual(list(d['services']),['docs']);self.assertEqual(d['services']['docs']['build']['context'],'.');self.assertNotIn(':?',(ROOT/'compose.docs.yaml').read_text())
 def test_tls_overlay(self):
  d=self.load('compose.tls.yaml');s=d['services'];full=self.load('compose.yaml')['services']
  self.assertTrue(set(s)<=set(full))
  for n,x in s.items():
   if n!='traefik':self.assertEqual(x['labels'][f'traefik.http.routers.{n}.entrypoints'],'websecure');self.assertEqual(x['labels'][f'traefik.http.routers.{n}.tls'],'true')
  self.assertTrue(any('redirections.entrypoint.to=websecure' in x for x in s['traefik']['command']))
 def test_certificates_before_network(self):
  for f in [ROOT/'documentation/Dockerfile',ROOT/'agent/Dockerfile',*ROOT.glob('images/*.Dockerfile')]:
   t=f.read_text();self.assertIn('certs/ca/',t)
   if 'apt-get update' in t:self.assertLess(t.index('sh /tmp/install-ca.sh'),t.index('apt-get update'))
   if 'npm install' in t:self.assertLess(t.index('sh /tmp/install-ca.sh'),t.index('npm install'))
   self.assertNotIn('strict-ssl=false',t)
 def test_mermaid(self):
  d=json.loads((ROOT/'documentation/package.json').read_text());self.assertEqual(d['dependencies']['@mermaid-js/layout-elk'],'0.1.9');self.assertEqual(d['version'],'0.4.0')
 def test_elastic_auth(self):
  s=self.load('compose.elk.yaml')['services'];self.assertEqual(s['elasticsearch']['environment']['xpack.security.enabled'],'true');self.assertEqual(s['kibana']['environment']['ELASTICSEARCH_USERNAME'],'kibana_system');self.assertEqual(s['logstash']['depends_on']['elastic-init']['condition'],'service_completed_successfully')
 def test_init_preserves(self):
  original=devforge.ROOT
  with tempfile.TemporaryDirectory() as tmp:
   devforge.ROOT=pathlib.Path(tmp)
   try:
    shutil.copy(ROOT/'.env.example',devforge.ROOT/'.env.example');(devforge.ROOT/'.env').write_text('BITBUCKET_DB_PASSWORD=keep\nHTTP_PROXY=http://proxy:8080\n');devforge.initialize();v=devforge.read_env(devforge.ROOT/'.env');self.assertEqual(v['BITBUCKET_DB_PASSWORD'],'keep');self.assertEqual(v['DEVFORGE_HTTP_PROXY'],'http://proxy:8080');self.assertNotEqual(v['ELASTIC_PASSWORD'],'CHANGE_ME');before=(devforge.ROOT/'.env').read_bytes();devforge.initialize();self.assertEqual(before,(devforge.ROOT/'.env').read_bytes())
   finally:devforge.ROOT=original
 def test_cli_tls_and_docs_selection(self):
  from types import SimpleNamespace
  a=SimpleNamespace(modules='core',agent=False,host_metrics=False,tls=True)
  base,env,selected,values=devforge.plan(a)
  self.assertEqual(selected,['edge','core']);self.assertIn('compose.tls-edge.yaml',base);self.assertEqual(env['PUBLIC_ENTRYPOINT'],'websecure');self.assertEqual(env['PUBLIC_PORT'],'443')
  a.modules='docs';a.tls=False
  base,env,selected,values=devforge.plan(a);self.assertEqual(selected,['docs']);self.assertIn('compose.docs.yaml',base);self.assertNotIn('compose.core.yaml',base)
 def test_no_secret_files(self):
  self.assertFalse((ROOT/'.env').exists());self.assertFalse(list((ROOT/'certs/tls').glob('*.key')))
 def test_traefik_dashboard_and_portal(self):
  s=self.load('compose.edge.yaml')['services'];self.assertEqual(s['traefik']['labels'],{'traefik.enable':'false'});self.assertEqual(self.load('traefik/dynamic/dashboard.yaml')['http']['routers']['dashboard']['service'],'api@internal');self.assertIn('portal.${DOMAIN:-devforge.test}',s['traefik']['networks']['edge']['aliases']);self.assertNotIn('ports',s['portal'])
 def test_jenkins_plugins_and_agent_guard(self):
  ids=(ROOT/'jenkins/plugins.txt').read_text().split();self.assertEqual(len(ids),len(set(ids)));self.assertTrue({'workflow-aggregator','cloudbees-bitbucket-branch-source','configuration-as-code','sonar','oic-auth','prometheus','coverage'}<=set(ids));dockerfile=(ROOT/'images/jenkins.Dockerfile').read_text();self.assertLess(dockerfile.index('install-ca.sh java'),dockerfile.index('RUN sh /opt/devforge/jenkins/install-plugins.sh'));self.assertIn('jenkins-plugin-cli', (ROOT/'jenkins/install-plugins.sh').read_text());self.assertNotIn('runSetupWizard=false',dockerfile);s=self.load('compose.ci.yaml')['services'];self.assertEqual(s['jenkins-agent-python']['restart'],'on-failure:5');self.assertIn('exit 0',(ROOT/'agent/start.sh').read_text())
 def test_all_includes_docs_but_agent_opt_in(self):
  from types import SimpleNamespace
  base,env,selected,values=devforge.plan(SimpleNamespace(modules='all',agent=False,host_metrics=False,tls=True));self.assertIn('docs-integrated',selected);self.assertIn('docs',base);self.assertNotIn('agent',base)
 def test_cli_port_collision(self):
  from types import SimpleNamespace
  from unittest.mock import patch
  with patch.object(devforge,'run',return_value=SimpleNamespace(stdout='unix:///var/run/docker.sock')):
   with self.assertRaisesRegex(ValueError,'dupliqués'):devforge.check_ports([],{},['edge'],{'HTTP_PORT':'8080','TRAEFIK_ADMIN_PORT':'8080'})
 def test_monitoring_ui_is_opt_in_and_authenticated(self):
  from types import SimpleNamespace
  base,_,_,_=devforge.plan(SimpleNamespace(modules='monitoring',agent=False,host_metrics=False,tls=True,monitoring_ui=True));self.assertIn('compose.monitoring-ui.yaml',base)
  with self.assertRaises(ValueError):devforge.plan(SimpleNamespace(modules='monitoring',agent=False,host_metrics=False,tls=False,monitoring_ui=True))
  overlay=self.load('compose.monitoring-ui.yaml')['services'];full=self.load('compose.yaml')['services'];self.assertNotIn('labels',full['prometheus'])
  for n in ('prometheus','alloy','cadvisor'):
   labels=overlay[n]['labels'];self.assertEqual(labels[f'traefik.http.routers.{n}.tls'],'true');self.assertEqual(labels[f'traefik.http.routers.{n}.middlewares'],f'{n}-auth@docker');self.assertIn(f'traefik.http.middlewares.{n}-auth.basicauth.usersfile',labels);self.assertNotIn('ports',overlay[n])
if __name__=='__main__':unittest.main()
