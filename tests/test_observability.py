import unittest,json,pathlib,yaml
R=pathlib.Path(__file__).resolve().parents[1]
def y(p):return yaml.safe_load((R/p).read_text())
class MonitoringTests(unittest.TestCase):
 def test_arcane(self):
  a=y('compose.arcane.yaml')['services']['arcane'];self.assertNotIn('ports',a);self.assertEqual(a['environment']['ARCANE_AUTO_UPDATE'],'false');self.assertEqual(a['environment']['ARCANE_AUTO_HEAL_ENABLED'],'false');self.assertIn('ARCANE_ENCRYPTION_KEY',json.loads((R/'openbao/secrets.json').read_text()).values());self.assertIn('arcane.${DOMAIN:-devforge.test}',y('compose.edge.yaml')['services']['traefik']['networks']['edge']['aliases'])
 def test_probes(self):
  conf=y('monitoring/blackbox.yml')['modules'];self.assertTrue(conf['https_verified']['http']['fail_if_not_ssl']);self.assertNotIn('insecure_skip_verify',str(conf));p=y('prometheus/prometheus.yml');jobs={x['job_name']:x for x in p['scrape_configs']};self.assertIn('alertmanager',jobs);self.assertEqual(jobs['tls']['params']['module'],['https_verified']);self.assertIn('file_sd_configs',jobs['tls']);self.assertEqual(json.loads((R/'monitoring/targets/tls.json').read_text()),[])
 def test_dashboards(self):
  files=list((R/'grafana/dashboards').glob('df-*.json'));self.assertEqual(len(files),13);uids=set()
  for f in files:
   d=json.loads(f.read_text());self.assertNotIn(d['uid'],uids);uids.add(d['uid']);self.assertTrue(d['panels']);self.assertTrue(all(x['targets'][0]['expr'] for x in d['panels']))
 def test_exporters_isolated(self):
  for name,s in y('compose.postgres-monitoring.yaml')['services'].items():self.assertNotIn('ports',s);self.assertNotIn('edge',s['networks']);self.assertEqual(s['environment']['DATA_SOURCE_USER'],'devforge_monitor')
 def test_optional_targets(self):
  for f in ['vault','host','postgres','jenkins']:self.assertEqual(json.loads((R/f'monitoring/targets/{f}.json').read_text()),[])
