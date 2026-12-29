import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {generateKeyPair,exportJWK,SignJWT} from 'jose';
import app from '../dist/worker.mjs';
const root=new URL('../',import.meta.url);
const spec=JSON.parse(await readFile(new URL('wrangler-check.json',root)));
const origin='https://'+spec.vars.LEDGER_HOST;
const {privateKey,publicKey}=await generateKeyPair('RS256');
const jwk=await exportJWK(publicKey);
import {DatabaseSync} from 'node:sqlite';


import {freeStore} from '../free-store.mjs';
const sampleDb=process.argv[2];
const raw=new DatabaseSync(sampleDb||':memory:',{readOnly:!!sampleDb});
const db={
  prepare(sql){
    const stmt=raw.prepare(sql);
    return {
      args:[],
      bind(...values){this.args=values;return this},
      first(){return stmt.get(...this.args)??null},
      run(){return stmt.columns().length?{results:stmt.all(...this.args)}:{meta:stmt.run(...this.args)}}
    }
  },
  async batch(items){
    raw.exec('BEGIN');
    try {const out=items.map(x=>x.run());raw.exec('COMMIT');return out}
    catch(e){raw.exec('ROLLBACK');throw e}
  }
};
if(!sampleDb)raw.exec(await readFile(new URL("free-schema.sql",root),"utf8"));
// This file covers Cloudflare Access; auth-test.mjs covers the built-in passkeys.
const env={...spec.vars,LOGIN:undefined,ACCESS_ISSUER:'https://test-team.cloudflareaccess.com',ACCESS_AUD:'a'.repeat(64),LEDGER_DB:db,ALLOWED_EMAILS:'test@example.invalid',ASSETS:{fetch:async input=>{
  const path=new URL(input.url||input).pathname;
  return new Response(await readFile(new URL('public'+path,root)));
}}};
globalThis.fetch=async url=>{
  assert.equal(String(url),env.ACCESS_ISSUER+'/cdn-cgi/access/certs');
  return Response.json({keys:[{...jwk,kid:'test',alg:'RS256'}]});
};
async function sign(aud=env.ACCESS_AUD,expiry='5min',email='test@example.invalid'){
  return new SignJWT({email}).setProtectedHeader({alg:'RS256',kid:'test'})
   .setIssuer(env.ACCESS_ISSUER).setAudience(aud).setSubject('sample').setIssuedAt().setExpirationTime(expiry).sign(privateKey);
}
const valid=await sign();
env.ALLOWED_EMAILS='different@example.invalid';assert.equal((await call('/',valid)).status,403);env.ALLOWED_EMAILS='test@example.invalid';
env.ALLOWED_EMAILS='test@example.invalid,second@example.invalid';
assert.equal((await call('/',await sign(env.ACCESS_AUD,'5min','Second@example.invalid'))).status,200);
assert.equal((await call('/api/ledger',await sign(env.ACCESS_AUD,'5min','other@example.invalid'))).status,403);
function call(path,token=valid,opts={}){
  const headers=new Headers({'oai-authenticated-user-id':'ignored','oai-authenticated-user-email':'ignored@example.invalid'});
  if(token)headers.set('cf-access-jwt-assertion',token);
  if(opts.origin)headers.set('origin',opts.origin);
  const req=new Request((opts.base||origin)+path,{headers,method:opts.body?'POST':'GET',body:opts.body});
  return app.fetch(req,env);
}
for(const path of ['/','/api/ledger','/api/install-status','/ocr/worker.js','/api/ledger/image?id=x']){
  assert.equal((await call(path,null)).status,401,path);
}
assert.equal((await call('/',await sign('other-app'))).status,401);
assert.equal((await call('/',await sign(env.ACCESS_AUD,1))).status,401);
assert.equal((await call('/',valid,{base:'https://other.example.workers.dev'})).status,403);
assert.equal((await call('/api/ledger/save',valid,{origin:'https://other.invalid',body:'{}'})).status,403);
if(sampleDb){
  const migrated=await call('/api/ledger');
  assert.equal(migrated.status,200);
  const payload=await migrated.json();
  assert.equal(payload.records.length,1);
  const row=payload.records[0];
  assert.equal(row.date,'2026-12-02');
  assert.equal(row.time,'14:20:15');
  assert.equal(row.merchant,'검증용 카페 (가상)');
  assert.equal(row.amount,9000);
  assert.equal(payload.records[0].history.length,1);
  assert(payload.records[0].hasImage);
  const receipt=await call('/api/ledger/image?id='+encodeURIComponent(payload.records[0].id));
  assert.equal(receipt.status,200);
  const gold=await readFile(new URL('assets/gpt-qa-receipt.png',root));
  assert.deepEqual(Buffer.from(await receipt.arrayBuffer()),gold);
  for(const [name,url] of [
    ['monthly','/api/ledger/monthly-xlsx?year=2026&month=12'],
    ['annual','/api/ledger/annual-xlsx?year=2026']
  ]){
    const sheet=await call(url);
    assert.equal(sheet.status,200);
    await writeFile(sampleDb+'.'+name+'.xlsx',Buffer.from(await sheet.arrayBuffer()),{flag:'wx'});
  }
  raw.close();
  console.log('One synthetic receipt: JWT, ledger, amount, history, receipt bytes and Excel generation verified.');
  process.exit(0);
}
assert.equal(raw.prepare('SELECT COUNT(*) n FROM objects').get().n,0);
assert.equal((await call('/api/install-status')).status,503);
await freeStore(db).put('ledger/v1.json','{"revision":0,"records":[]}');
const check=await (await call('/api/install-status')).json();
assert.equal(check.ready,true);
const page=await (await call('/')).text();
assert(page.includes('/ledger-ui/'+check.build+'.js')&&!page.includes('__TEAM_NAME__'));
for(const name of ['/ledger-ui/'+check.build+'.js','/ocr/worker.js','/ocr/kor.traineddata.gz']){
  const res=await call(name);
  assert.equal(res.status,200);
  const bytes=new Uint8Array(await res.arrayBuffer());
  assert(bytes.length>50000);
  if(name.endsWith('.gz'))assert.deepEqual([...bytes.slice(0,2)],[31,139]);
}
const view=await (await call('/api/ledger')).json();
assert.deepEqual(view.records,[]);
assert.deepEqual(view.directory,[]);
assert.equal((await call('/ocr/worker.js',await sign(env.ACCESS_AUD,'1min','test@bad.example.invalid'))).status,403);
assert.equal(view.apiEnabled===true,false);
assert.equal((await call('/ocr/'+(await import('../worker/kordoc-assets.js')).kordocAssetVersion+'/det.onnx')).status,200);
const data=new FormData();
data.append('data',JSON.stringify({id:crypto.randomUUID(),date:'2026-12-15',amount:5500,merchant:'설치 점검',statusIntent:'hold'}));
const save=await call('/api/ledger/save',valid,{origin,body:data});
assert.equal(save.status,200);
const after=await (await call('/api/ledger')).json();
assert.equal(after.records.length,1);
assert.equal(after.records[0].amount,5500);
const origBatch=db.batch;
db.batch=async()=>{throw Error('D1_ERROR: daily limit reached')};
const stopped=await call('/api/ledger');
assert.equal(stopped.status,503);
assert((await stopped.json()).error.includes('한도'));
db.batch=origBatch;
assert.equal((await (await call('/api/ledger')).json()).records.length,1);
raw.close();console.log('Offline email list JWT, unauthorized email, assets, D1 SQL save/read passed');
