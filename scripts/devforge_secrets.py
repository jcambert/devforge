#!/usr/bin/env python3
"""OpenBao lifecycle helper; only stdlib. No secret output or CLI token arguments."""
import argparse, getpass, json, os, re, subprocess, sys, tempfile, urllib.request, urllib.error, ssl
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MAPPING = json.loads((ROOT/'openbao/secrets.json').read_text())

def dotenv(path):
    out = {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        match = re.fullmatch(r'([A-Za-z_][A-Za-z0-9_]*)=(.*)', line)
        if match and match[1] in MAPPING.values():
            if match[1] in out: raise ValueError('Variable dupliquée : '+match[1])
            v=match[2]
            if v not in ('','CHANGE_ME') and not re.fullmatch(r'[A-Za-z0-9._~+/=-]+',v): raise ValueError('Format non pris en charge : '+match[1])
            out[match[1]]=v
    return out

class Bao:
    def __init__(self,url,token,local=False):
        from urllib.parse import urlsplit
        p=urlsplit(url)
        if p.username or p.password or p.query or p.fragment or p.path not in ('','/') or not p.hostname: raise ValueError('URL OpenBao invalide')
        if p.scheme!='https' and not (local and p.scheme=='http' and p.hostname in ('localhost','127.0.0.1','::1')): raise ValueError('HTTPS requis, sauf laboratoire loopback explicite')
        self.url=url.rstrip('/'); self.token=token
        ctx=ssl.create_default_context()
        for f in (ROOT/'certs/ca').glob('*.crt'): ctx.load_verify_locations(cafile=str(f))
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*a,**kw): return None
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=ctx),NoRedirect())
    def request(self,path,body=None,missing=False):
        req=urllib.request.Request(self.url+'/v1/'+path,data=None if body is None else json.dumps(body).encode(),headers={'X-Vault-Token':self.token,'Content-Type':'application/json'})
        try:
            with self.opener.open(req,timeout=15) as r: return json.load(r) if r.status!=204 else {}
        except urllib.error.HTTPError as e:
            if missing and e.code==404:return None
            raise RuntimeError(f'OpenBao HTTP {e.code}: {path}') from None
    def read(self,name):
        r=self.request('devforge/data/infrastructure/'+name,missing=True)
        return None if r is None else r['data']['data']['value']
    def write(self,name,value):
        self.request('devforge/data/infrastructure/'+name,{'options':{'cas':0},'data':{'value':value}})

def migrate(bao,values):
    # Precheck every existing entry before writing anything; CAS prevents concurrent overwrite.
    pending=[]
    for name,key in MAPPING.items():
        value=values.get(key,'')
        if value in ('','CHANGE_ME'):
            if key=='JENKINS_AGENT_SECRET' and not value:continue
            raise ValueError('Secret absent : '+key)
        old=bao.read(name)
        if old is not None and old!=value:raise ValueError('Conflit (aucun écrasement) : '+key)
        if old is None:pending.append((name,value))
    for name,value in pending:bao.write(name,value)
    verify(bao,values)
    return len(pending)

def verify(bao,values):
    for name,key in MAPPING.items():
        value=values.get(key,'')
        if key=='JENKINS_AGENT_SECRET' and not value:continue
        if not value or value=='CHANGE_ME' or bao.read(name)!=value:raise ValueError('Vérification échouée : '+key)

def runtime(bao,agent=False):
    env={}
    for name,key in MAPPING.items():
        if key=='JENKINS_AGENT_SECRET' and not agent:continue
        value=bao.read(name)
        if not isinstance(value,str) or not value or value=='CHANGE_ME':raise ValueError('Secret OpenBao absent : '+key)
        env[key]=value
    return env

def clean(bao,path):
    values=dotenv(path);verify(bao,values)
    text=path.read_text(encoding='utf-8-sig')
    for key in values:text=re.sub(r'^'+re.escape(key)+r'=.*$',key+'=',text,flags=re.M)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.env.')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(text)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['migrate','verify','clean','up']);p.add_argument('--url',default='https://secrets.devforge.test');p.add_argument('--local-http',action='store_true');p.add_argument('--agent',action='store_true');p.add_argument('--tls',action='store_true');p.add_argument('--corporate',action='store_true');a=p.parse_args()
    bao=Bao(a.url,getpass.getpass('Token OpenBao (masqué): '),a.local_http)
    if a.action=='up':
        env=os.environ.copy();env.update(runtime(bao,a.agent));env.pop('BAO_TOKEN',None);env.pop('VAULT_TOKEN',None)
        args=[sys.executable,str(ROOT/'scripts/devforge.py'),'up','--modules','all']
        for flag in ('agent','tls','corporate'):
            if getattr(a,flag):args.append('--'+flag)
        return subprocess.call(args,cwd=ROOT,env=env)
    path=ROOT/'.env'
    if a.action=='migrate':print(f'{migrate(bao,dotenv(path))} entrées créées et vérifiées.')
    elif a.action=='verify':verify(bao,dotenv(path));print('Valeurs concordantes.')
    else:
        if input('Tapez EFFACER après sauvegarde chiffrée et vérification : ')!='EFFACER':raise ValueError('Annulé')
        clean(bao,path);print('Valeurs retirées du .env (clés conservées).')
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,RuntimeError,OSError) as e:print(str(e),file=sys.stderr);sys.exit(1)
