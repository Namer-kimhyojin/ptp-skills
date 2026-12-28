import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readdir,readFile} from 'node:fs/promises';
import app from './dist/server/index.js';

const sqlFiles=(await readdir('./drizzle')).filter(k=>k.endsWith('.sql')).sort();
assert.ok(sqlFiles.length);
const raw=new DatabaseSync(':memory:');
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

for(const name of sqlFiles)raw.exec(await readFile('./drizzle/'+name,'utf8'));
function request(path,logged=true,opts={}){
  const headers=new Headers(logged?{'oai-authenticated-user-id':'local-example'}:{});
  if(opts.origin)headers.set('origin',opts.origin);
  return app.fetch(new Request('https://ledger.example.org'+path,{headers,method:opts.method||'GET'}),{DB:db});
}
for (const path of ['/','/api/ledger','/ledger-ui.js','/ocr/worker.js']){
  assert.equal((await request(path,false)).status,401);
}
assert.equal((await request('/api/ledger/save',true,{method:'POST',origin:'https://other.invalid'})).status,403);
const html=await (await request('/')).text();
assert(!html.includes('__TEAM_NAME__'));
assert.equal((await request('/ledger-ui.js')).status,200);
assert.equal((await request('/ocr/kor.traineddata.gz')).status,200);
for(let i=0;i<2;i++){
  const res=await request('/api/ledger');
  assert.equal(res.status,200,await res.clone().text().then(s=>s.slice(0,120)));
  const result=await res.json();
  assert.deepEqual(result.records,[]);
  assert.deepEqual(result.directory,[]);
}
assert.equal(raw.prepare("SELECT COUNT(*) n FROM objects WHERE name='ledger/v1.json'").get().n,1);
console.log('Sites local QA: sign-in, origin checks, UI, OCR assets, single empty D1 ledger initialization passed.');
raw.close();
