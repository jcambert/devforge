"""Optional Python equivalent; no third-party dependency."""
import argparse,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--domain',default='devforge.test');p.add_argument('--exclude-service',action='append',default=[])
for name in ['tls','vault','host','postgres','jenkins']:p.add_argument('--'+name,action='store_true')
a=p.parse_args();root=Path(__file__).resolve().parents[1]/'monitoring'
if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9.-]*[a-zA-Z0-9]',a.domain):p.error('Invalid domain')
for name in ['http','reachable','sonar','tcp','tls','vault','host','postgres','jenkins']:
 items=[]
 if name in ['http','reachable','sonar','tcp'] or getattr(a,name):
  items=[x for x in json.loads((root/'examples'/f'{name}.json').read_text()) if x['labels']['service'] not in a.exclude_service and (name!='tls' or x['labels']['service']!='secrets' or a.vault)]
  if name=='tls':
   for item in items:item['targets']=[v.replace('devforge.test',a.domain) for v in item['targets']]
 path=root/'targets'/f'{name}.json';tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(items,indent=2)+'\n');tmp.replace(path)
