import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const dir=path.dirname(fileURLToPath(import.meta.url));
const domain=process.env.DOMAIN || 'devforge.test';
const scheme=process.env.PUBLIC_SCHEME || 'http';
const port=process.env.PUBLIC_PORT || (scheme==='https'?'443':'80');
const adminPort=process.env.TRAEFIK_ADMIN_PORT || '8080';
if (!/^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$/i.test(domain) || !['http','https'].includes(scheme) || !/^\d+$/.test(port) || !/^\d+$/.test(adminPort)) throw Error('Invalid public configuration');
const suffix=(scheme==='https'&&port==='443')||(scheme==='http'&&port==='80')?'':`:${port}`;
const routes=[
 ['Bitbucket','Sources et pull requests','bitbucket','http://bitbucket:7990/status','/'],
 ['Jenkins','Intégration continue','jenkins','http://jenkins:8080/login','/'],
 ['Pulp','Dépôts et packages','pulp','http://pulp:80/pulp/api/v3/status/','/pulp/api/v3/status/'],
 ['SonarQube','Qualité du code','sonarqube','http://sonarqube:9000/api/system/status','/'],
 ['Keycloak','Identité et accès','keycloak','http://keycloak:8080/realms/master/.well-known/openid-configuration','/admin/'],
 ['Grafana','Métriques et journaux','grafana','http://grafana:3000/api/health','/'],
 ['Kibana','Exploration ELK','kibana','http://kibana:5601/api/status','/'],
 ['Docusaurus','Documentation DevForge','docs','http://docs:80/','/'],
 ['Arcane','Administration Docker','arcane','http://arcane:3552/api/health','/'],
 ['Traefik','Reverse proxy','traefik','http://traefik:8080/ping','/dashboard/']
];
if(process.env.FORGEJO_UI_ENABLED==='true')routes.push(['Forgejo','Dépôts Git et collaboration','forgejo','http://forgejo:3000/','/']);
if(process.env.OPENBAO_UI_ENABLED==='true')routes.push(['OpenBao','Coffre-fort de secrets','secrets','http://openbao:8200/v1/sys/health','/ui/']);
if(process.env.MONITORING_UI_ENABLED==='true')routes.push(
 ['Prometheus','Collecte de métriques (accès protégé)','prometheus','http://prometheus:9090/-/ready','/'],
 ['Grafana Alloy','Collecte de télémétrie (accès protégé)','alloy','http://alloy:12345/-/ready','/'],
 ['cAdvisor','Métriques des conteneurs (optionnel, accès protégé)','cadvisor','http://cadvisor:8080/healthz','/']
);

async function probe([name,description,id,target,href]) {
 let status='indisponible',code=null,version=null;
 try {
  const res=await fetch(target,{redirect:'manual',signal:AbortSignal.timeout(2500)}); code=res.status;
  if(id==='jenkins')version=res.headers.get('x-jenkins');
  if(id==='secrets' && [501,503].includes(code)) status=code===501?'non initialisé':'scellé';
  else if (code===401 || code===403) status='authentification';
  else if (code>=300 && code<400) status='redirection';
  else if (res.ok) {
   status='répond';
   if (id==='sonarqube') { const data=await res.json(); version=data.version||null; if(data.status!=='UP')status='initialisation'; }
   if (id==='bitbucket' && !['RUNNING','FIRST_RUN'].includes((await res.json()).state)) status='initialisation';
   if (id==='grafana')version=(await res.json()).version||null;
  } else status='erreur HTTP';
  await res.body?.cancel().catch(()=>{});
 } catch { status='indisponible'; }
 const url=id==='traefik'?`http://localhost:${adminPort}${href}`:`${scheme}://${id}.${domain}${suffix}${href}`;
 return {id,name,description,url,status,code,version};
}
const assets={'/':['index.html','text/html; charset=utf-8'],'/style.css':['style.css','text/css; charset=utf-8'],'/app.js':['app.js','text/javascript; charset=utf-8']};
let cache=null, pending=null;
async function statuses(){
 if(cache && Date.now()-cache.at<5000)return cache;
 if(!pending)pending=Promise.all(routes.map(probe)).then(services=>cache={at:Date.now(),services}).finally(()=>pending=null);
 return pending;
}
const server=http.createServer(async(req,res)=>{
 res.setHeader('X-Content-Type-Options','nosniff');res.setHeader('Cache-Control','no-store');res.setHeader('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'");
 if(req.method!=='GET'){res.writeHead(405).end();return;}
 try{
 if(req.url==='/health'){res.writeHead(200,{'Content-Type':'text/plain'}).end('OK');return;}
 if(req.url==='/api/services'){res.writeHead(200,{'Content-Type':'application/json; charset=utf-8'}).end(JSON.stringify(await statuses()));return;}
 if(!Object.hasOwn(assets,req.url)){res.writeHead(404).end();return;}
 const [file,type]=assets[req.url];res.writeHead(200,{'Content-Type':type}).end(await readFile(path.join(dir,file)));
 }catch{res.destroy();}
});
server.listen(Number(process.env.PORT||3000),'0.0.0.0',()=>console.log('Listening '+server.address().port));
