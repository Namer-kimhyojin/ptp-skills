import {DatabaseSync} from 'node:sqlite';
import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import {freeStore} from '../free-store.mjs';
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
try{
  const sql=await readFile(new URL('../free-schema.sql',import.meta.url),'utf8');
  raw.exec(sql);
  const bucket=freeStore(db);
  const key='ledger/v1.json';
  const first=await bucket.put(key,'{"records":[]}',{onlyIf:{etagDoesNotMatch:'*'}});
  assert(first.etag);
  assert.equal(await bucket.put(key,'bad',{onlyIf:{etagDoesNotMatch:'*'}}),null);
  assert.deepEqual(await (await bucket.get(key)).json(),{records:[]});
  const next=await Promise.all([1,2].map(n=>bucket.put(key,JSON.stringify({n}),{onlyIf:{etagMatches:first.etag}})));
  assert.equal(next.filter(Boolean).length,1);
  assert.equal((await (await bucket.get(key)).json()).n,next[0]?1:2);
  const bytes=new Uint8Array(6000000).fill(26);bytes[5979999]=222;
  await bucket.put('image',bytes,{onlyIf:{etagDoesNotMatch:'*'}});
  assert.deepEqual(new Uint8Array(await (await bucket.get('image')).arrayBuffer()),bytes);
  await bucket.put('image',bytes.slice(0,6));
  assert.equal((await bucket.head('image')).size,6);
  await bucket.delete(['image']);
  assert.equal(await bucket.get('image'),null);
  assert.equal((await db.prepare('SELECT COUNT(*) AS n FROM pieces').first()).n,1);
  console.log('SQLite local: insert, concurrency, 6MB receipt, replacement, deletion and integrity checks passed.');
}finally{raw.close()}
