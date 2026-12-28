import app from './worker/index.js';
import {assets} from './worker/generated-assets.js';
import {freeStore} from './free-store.mjs';

const files = new Map([
  ['/ledger-ui/'+assets.uiVersion+'.js','ui'],
  ['/ledger-ui.js','ui'],
  ...['worker.js','core.wasm.js','eng.traineddata.gz','kor.traineddata.gz'].map(name=>['/ocr/'+name,name])
]);
import {kordocAssetPath} from './worker/kordoc-assets.js';
for (const name of ['engine.js','ort-wasm-simd-threaded.mjs']) files.set(kordocAssetPath+name,name);

export default {
  async fetch(request,env) {
    const url=new URL(request.url);
    const deny=status=>new Response(null,{status,headers:{'cache-control':'no-store'}});
    if(!request.headers.get('oai-authenticated-user-id'))return deny(401);
    if(!['GET','HEAD'].includes(request.method)&&request.headers.get('origin')!==url.origin)return deny(403);
    if(!env.DB)return deny(503);
    const asset=files.get(url.pathname);
    if(asset && ['GET','HEAD'].includes(request.method)){
      const mime=asset.endsWith('.gz')?'application/octet-stream':'text/javascript; charset=utf-8';
      return new Response(request.method==='HEAD'?null:Uint8Array.from(atob(assets[asset]),c=>c.charCodeAt(0)),
        {headers:{'content-type':mime,'cache-control':'private, max-age=3600','x-content-type-options':'nosniff'}});
    }
    const store=freeStore(env.DB);
    if(url.pathname==='/api/ledger' || url.pathname.startsWith('/api/ledger/')){
      if(!await store.head('ledger/v1.json')){
        await store.put('ledger/v1.json','{"revision":0,"records":[],"directory":[],"directorySchema":2,"receiptTimeSchema":1}',{onlyIf:{etagDoesNotMatch:'*'}});
      }
    }
    return app.fetch(request,{LEDGER_DB:store});
  }
};
