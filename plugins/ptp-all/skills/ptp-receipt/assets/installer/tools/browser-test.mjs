// The browser engine must give the same answers as the Worker code it replaces.
import assert from 'node:assert/strict';
import {readdir,readFile} from 'node:fs/promises';
import {DatabaseSync} from 'node:sqlite';
import {unzipSync} from 'fflate';
import app from '../worker/index.js';
import {freeStore} from '../free-store.mjs';
const root=new URL('../',import.meta.url);
const file=(await readdir(new URL('public/ledger-ui/',root))).filter(x=>x.startsWith('engine-'));
assert.equal(file.length,1);
const {run}=await import(new URL('public/ledger-ui/'+file[0],root));
const raw=new DatabaseSync(':memory:');
raw.exec(await readFile(new URL('free-schema.sql',root),'utf8'));
const db={
  prepare(sql){const s=raw.prepare(sql);return {args:[],bind(...v){this.args=v.map(x=>x instanceof ArrayBuffer?new Uint8Array(x):x);return this},
    first(){return s.get(...this.args)??null},run(){return s.columns().length?{results:s.all(...this.args)}:{meta:s.run(...this.args)}}}},
  async batch(items){raw.exec('BEGIN');const out=items.map(x=>x.run());raw.exec('COMMIT');return out}
};
const store=freeStore(db),env={LEDGER_DB:store},origin='https://rct.example.workers.dev';
await store.put('ledger/v1.json','{"revision":0,"records":[]}');
const headers={origin,'oai-authenticated-user-id':'x','oai-authenticated-user-email':'a@example.invalid'};
const image=await readFile(new URL('assets/gpt-qa-receipt.png',root));
for(let i=0;i<6;i++){
  const body=new FormData();
  body.append('data',JSON.stringify({id:crypto.randomUUID(),date:'2026-12-1'+i,time:'12:00:00',amount:5500+i,merchant:'점검 '+i,statusIntent:'hold'}));
  if(i<2)body.append('image',new File([image],'r.png',{type:'image/png'}));
  assert.equal((await app.fetch(new Request(origin+'/api/ledger/save',{method:'POST',headers,body}),env)).status,200);
}
let reads=0;
const download=async path=>{
  reads++;
  const item=await store.get(new URL(path,origin).searchParams.get('name'));
  return item?new Response(item.body):new Response('',{status:404});
};
const unzip=bytes=>Object.fromEntries(Object.entries(unzipSync(bytes)).map(([k,v])=>[k,Buffer.from(v).toString('base64')]));
const {records}=await (await app.fetch(new Request(origin+'/api/ledger',{headers}),env)).json();
for(const path of ['','/xlsx?year=2026','/annual-xlsx?year=2026','/monthly-xlsx?year=2026&month=12','/monthly-xlsx?year=2026&month=12&scope=allowance',
  '/hwpx-readiness?year=2026&month=12&perPage=1','/hwpx?year=2026&month=12&perPage=1','/print-record?id='+records[0].id+'&version='+records[0].version,'/monthly-xlsx?year=1']){
  const make=()=>new Request(origin+'/api/ledger'+path,{headers});
  const [a,b]=[await app.fetch(make(),env),await run(make(),download)];
  assert.equal(b.status,a.status,path);
  assert.equal(b.headers.get('content-disposition'),a.headers.get('content-disposition'),path);
  const [x,y]=(await Promise.all([a.arrayBuffer(),b.arrayBuffer()])).map(v=>new Uint8Array(v));
  if(a.ok&&path.includes('xlsx'))assert.deepEqual(unzip(y),unzip(x),path);
  else assert.deepEqual(JSON.parse(new TextDecoder().decode(y)),JSON.parse(new TextDecoder().decode(x)),path);
}
assert(reads);
const denied=await run(new Request(origin+'/api/ledger'),async()=>new Response('',{status:401}));
assert.equal(denied.status,401);
raw.close();
console.log('Browser engine: ledger view, readiness, errors and spreadsheets match the server');
