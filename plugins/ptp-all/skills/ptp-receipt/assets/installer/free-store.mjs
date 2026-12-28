// Use only the D1 binding. Keep ledger updates conditional even across concurrent requests.
export function freeStore(db) {
  if (!db) throw Error('대장 DB 연결을 확인하세요.');
  const statement = (sql, ...args) => db.prepare(sql).bind(...args);
  const head = name => statement('SELECT etag,size,parts FROM objects WHERE name=?',name).first();
  return {
    head,
    async get(name) {
      const [meta,pieces] = await db.batch([
        statement('SELECT etag,size,parts FROM objects WHERE name=?',name),
        statement('SELECT part,data FROM pieces WHERE etag=(SELECT etag FROM objects WHERE name=?) ORDER BY part',name)
      ]);
      const row=meta.results[0];
      if (!row) return null;
      if (pieces.results.length!==row.parts) throw Error('저장된 파일 조각 수가 다릅니다.');
      const data=new Uint8Array(row.size);
      let cursor=0;
      for (const [i,chunk] of pieces.results.entries()) {
        if (i!==chunk.part) throw Error('파일 순서를 확인하세요.');
        data.set(chunk.data,cursor);
        cursor+=chunk.data.length ?? chunk.data.byteLength;
      }
      if (cursor!==row.size) throw Error('파일 길이가 다릅니다.');
      return {...row, body:data, arrayBuffer:async()=>data.buffer, json:async()=>JSON.parse(new TextDecoder().decode(data))};
    },
    async put(name,value,{onlyIf}={}) {
      const data=typeof value==='string'?new TextEncoder().encode(value):new Uint8Array(value);
      if (data.length>24*1024*1024) throw Object.assign(Error('한 파일의 저장 한도(24 MiB)를 초과했습니다.'),{status:413});
      const etag=crypto.randomUUID();
      const chunkSize=1024*1024;
      const parts=Math.ceil(data.length/chunkSize);
      const args=[name,etag,data.length,parts];
      let save='INSERT INTO objects(name,etag,size,parts) VALUES(?,?,?,?)';
      if (onlyIf?.etagMatches) {
        save='UPDATE objects SET etag=?,size=?,parts=? WHERE name=? AND etag=?';
        args.splice(0,args.length,etag,data.length,parts,name,onlyIf.etagMatches);
      } else if (onlyIf?.etagDoesNotMatch==='*') {
        save+=' ON CONFLICT(name) DO NOTHING';
      } else if (!onlyIf) {
        save+=' ON CONFLICT(name) DO UPDATE SET etag=excluded.etag,size=excluded.size,parts=excluded.parts';
      } else throw Error('저장 조건을 확인하세요.');
      // The trigger runs in the same transaction. A failed write preserves the old revision.
      const batch=[statement(save,...args),
        statement('DELETE FROM pieces WHERE etag IN (SELECT etag FROM objects WHERE name=? AND etag=?)',name,etag)];
      for (let part=0;part<parts;part++) {
        batch.push(statement('INSERT INTO pieces(etag,part,data) SELECT etag,?,? FROM objects WHERE name=? AND etag=?',
          part,data.slice(part*chunkSize,(part+1)*chunkSize).buffer,name,etag));
      }
      return (await db.batch(batch))[0].meta.changes ? {etag,size:data.length} : null;
    },
    async delete(names) {
      await db.batch([names].flat().map(name=>statement('DELETE FROM objects WHERE name=?',name)));
    }
  };
}
