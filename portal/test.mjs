import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {fileURLToPath} from 'node:url';

async function startPortal(t, monitoring=false,bao=false){
 const child=spawn(process.execPath,[fileURLToPath(new URL('./server.mjs',import.meta.url))],{env:{...process.env,PORT:'0',DOMAIN:'example.test',PUBLIC_SCHEME:'https',PUBLIC_PORT:'443',MONITORING_UI_ENABLED:monitoring?'true':'false',OPENBAO_UI_ENABLED:bao?'true':'false'},stdio:['ignore','pipe','inherit']});
 t.after(async()=>{if(child.exitCode===null){child.kill();await once(child,'exit');}});
 const port=await new Promise((resolve,reject)=>{let buf='';child.stdout.on('data',data=>{buf+=data;const m=buf.match(/Listening (\d+)/);if(m)resolve(m[1]);});child.once('error',reject);child.once('exit',code=>reject(Error('server exited '+code)));});
 return `http://127.0.0.1:${port}`;
}
test('portal serves local assets and fixed service inventory', {timeout:15000}, async t=>{
 const base=await startPortal(t);
 let r=await fetch(base+'/health');assert.equal(r.status,200);assert.equal(await r.text(),'OK');
 r=await fetch(base+'/');assert.equal(r.status,200);assert.match(r.headers.get('content-security-policy'),/default-src 'self'/);assert.match(await r.text(),/DEVFORGE/);
 for(const asset of ['/app.js','/style.css'])assert.equal((await fetch(base+asset)).status,200);
 r=await fetch(base+'/api/services');assert.equal(r.status,200);const body=await r.json();assert.equal(body.services.length,10);assert.equal(body.services.find(x=>x.id==='jenkins').url,'https://jenkins.example.test/');assert.equal(body.services.find(x=>x.id==='traefik').url,'http://localhost:8080/dashboard/');
 assert.equal((await fetch(base+'/api/services?url=http://169.254.169.254')).status,404);
 assert.equal((await fetch(base+'/health',{method:'POST'})).status,405);
});

test('optional monitoring links are present only when requested', {timeout:15000}, async t=>{
 const base=await startPortal(t,true);
 const r=await fetch(base+'/api/services');assert.equal(r.status,200);const body=await r.json();assert.equal(body.services.length,13);assert.equal(body.services.find(x=>x.id==='alloy').url,'https://alloy.example.test/');assert.equal(body.services.find(x=>x.id==='cadvisor').url,'https://cadvisor.example.test/');
});

test('OpenBao portal entry is opt-in', {timeout:15000}, async t=>{
 const base=await startPortal(t,false,true);const r=await fetch(base+'/api/services');const body=await r.json();assert.equal(body.services.length,11);assert.equal(body.services.find(x=>x.id==='secrets').url,'https://secrets.example.test/ui/');
});

test('Forgejo appears only when enabled', {timeout:15000}, async t=>{
 const old=process.env.FORGEJO_UI_ENABLED;process.env.FORGEJO_UI_ENABLED='true';
 try { const base=await startPortal(t); const r=await fetch(base+'/api/services');const body=await r.json();assert.equal(body.services.length,11);assert.equal(body.services.find(x=>x.id==='forgejo').url,'https://forgejo.example.test/'); }
 finally { if(old===undefined)delete process.env.FORGEJO_UI_ENABLED;else process.env.FORGEJO_UI_ENABLED=old; }
});
