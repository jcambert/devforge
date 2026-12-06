import sys, pathlib, tempfile, unittest, json, os
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import devforge_secrets as s
class FakeBao:
 def __init__(self):self.data={}
 def read(self,k):return self.data.get(k)
 def write(self,k,v):
  if k in self.data:raise RuntimeError('CAS')
  self.data[k]=v
class SecretsTests(unittest.TestCase):
 def setUp(self):self.b=FakeBao();self.values={k:'test-'+k for k in s.MAPPING.values()};self.values['JENKINS_AGENT_SECRET']=''
 def test_migrate_idempotent(self):
  self.assertEqual(s.migrate(self.b,self.values),len([v for v in self.values.values() if v]));self.assertEqual(s.migrate(self.b,self.values),0);self.assertEqual(s.runtime(self.b),{k:v for k,v in self.values.items() if v})
 def test_conflict_prevents_writes(self):
  k="logstash-password";self.b.data[k]='conflict'
  with self.assertRaises(ValueError):s.migrate(self.b,self.values)
  self.assertEqual(self.b.data,{k:'conflict'})
 def test_missing_agent(self):
  s.migrate(self.b,self.values)
  with self.assertRaises(ValueError):s.runtime(self.b,True)
 def test_clean_preserves_other_config(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t)/'.env';p.write_text('DOMAIN=example.test\n'+''.join(f'{k}={v}\n' for k,v in self.values.items()));s.migrate(self.b,self.values);s.clean(self.b,p);self.assertIn('DOMAIN=example.test',p.read_text());self.assertEqual(set(s.dotenv(p).values()),{''})
 def test_clean_refuses_unverified(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t)/'.env';p.write_text('PULP_SECRET_KEY=secret\n');before=p.read_bytes()
   with self.assertRaises(ValueError):s.clean(self.b,p)
   self.assertEqual(p.read_bytes(),before)
 def test_http_guard(self):
  for url in ('http://example.test','http://127.0.0.1','https://user:pass@example.test','https://example.test/path'):
   with self.assertRaises(ValueError):s.Bao(url,'test')
  s.Bao('http://127.0.0.1:8200','test',True)
 def test_dotenv_rejects_complex_and_duplicate(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t)/'.env'
   for text in ['PULP_SECRET_KEY="quoted"\n','PULP_SECRET_KEY=a\nPULP_SECRET_KEY=b\n']:
    p.write_text(text)
    with self.assertRaises(ValueError):s.dotenv(p)
 def test_api_cas_payload(self):
  b=s.Bao('https://example.test','test')
  with patch.object(b,'request') as req:
   b.write('pulp-secret-key','fake');req.assert_called_once_with('devforge/data/infrastructure/pulp-secret-key',{'options':{'cas':0},'data':{'value':'fake'}})
