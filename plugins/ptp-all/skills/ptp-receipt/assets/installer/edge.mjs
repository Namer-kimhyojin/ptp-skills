import {freeStore} from './free-store.mjs';
import {authRoute,sessionUser} from './auth.mjs';
import {createRemoteJWKSet,jwtVerify} from 'jose';
import app from './worker/index.js';
import {assets} from './worker/generated-assets.js';
import {kordocAssetPath,kordocAssets} from './worker/kordoc-assets.js';

// LEDGER_ENGINE is filled in by browser-build.mjs.
const staticRoutes=new Set([
  ...(typeof LEDGER_ENGINE==='string'?[LEDGER_ENGINE]:[]),
  '/ledger-ui/'+assets.uiVersion+'.js',
  ...['worker.js','core.wasm.js','eng.traineddata.gz','kor.traineddata.gz'].map(name=>'/ocr/'+name),
  ...['engine.js','ort-wasm-simd-threaded.mjs',...Object.keys(kordocAssets)].map(name=>kordocAssetPath+name)
]);
let keys,issuer;
const deny=code=>new Response('접근 권한을 확인하세요.',{status:code,headers:{'cache-control':'no-store'}});
async function identity(request,env){
  const token=request.headers.get('Cf-Access-Jwt-Assertion');
  if(!token||!env.ACCESS_AUD||!/^https:\/\/[a-z0-9-]+\.cloudflareaccess\.com$/.test(env.ACCESS_ISSUER))return null;
  if(issuer!==env.ACCESS_ISSUER){
    issuer=env.ACCESS_ISSUER;
    keys=createRemoteJWKSet(new URL('/cdn-cgi/access/certs',issuer));
  }
  const {payload}=await jwtVerify(token,keys,{
    issuer:env.ACCESS_ISSUER,audience:env.ACCESS_AUD,algorithms:['RS256'],requiredClaims:['exp','sub','iat']
  });
  if(typeof payload.sub!=='string'||!payload.sub.trim()||typeof payload.email!=='string'||!payload.email.trim())return null;
  return payload;
}
export default {
 async fetch(request,env){
  const url=new URL(request.url);
  if(url.protocol!=='https:'||url.host!==env.LEDGER_HOST)return deny(403);
  // Exactly one login: passkeys stored in this D1, or Cloudflare Access when it is configured.
  const own=env.LOGIN==='passkey';
  if(own&&!env.LEDGER_DB)return deny(503);
  if(own){
    const page=await authRoute(request,env,url).catch(()=>deny(503));
    if(page)return page;
  }
  const user=await (own?sessionUser:identity)(request,env).catch(()=>null);
  if(!user)return own&&request.method==='GET'&&url.pathname==='/'?Response.redirect(url.origin+'/auth/',302):deny(401);
  const allowed=(env.ALLOWED_EMAILS||'').split(',').filter(Boolean);
  if(!allowed.includes(user.email.trim().toLowerCase()))return deny(403);
  if(!env.LEDGER_DB||!env.ASSETS)return deny(503);
  env={LEDGER_DB:freeStore(env.LEDGER_DB),ASSETS:env.ASSETS};
  if(request.method==='GET'&&url.pathname==='/api/install-status'){
    if(!env.LEDGER_DB||!env.ASSETS)return deny(503);
    try{
      if(!await env.LEDGER_DB.head('ledger/v1.json'))return deny(503);
      return Response.json({ready:true,build:assets.uiVersion},{headers:{'cache-control':'no-store'}});
    }catch{return deny(503)}
  }
  if(request.method==='GET'&&url.pathname==='/api/ledger-file'){
    // Everyone on the list already sees the whole ledger; only its own files can be named here.
    const name=url.searchParams.get('name')||'';
    if(name!=='ledger/v1.json'&&!/^ledger\/images\/[0-9a-f]{64}$/.test(name))return deny(404);
    const file=await env.LEDGER_DB.get(name).catch(()=>undefined);
    if(file===undefined)return deny(503);
    return file?new Response(file.body,{headers:{'content-type':'application/octet-stream','cache-control':'private, no-store','x-content-type-options':'nosniff'}}):deny(404);
  }
  let res;
  if(['GET','HEAD'].includes(request.method)&&(staticRoutes.has(url.pathname)||url.pathname==='/ledger-ui.js')){
    const path=url.pathname==='/ledger-ui.js'?'/ledger-ui/'+assets.uiVersion+'.js':url.pathname;
    res=await env.ASSETS.fetch(new URL(path,url));
  }else{
    const headers=new Headers(request.headers);
    headers.delete('cookie');
    headers.delete('cf-access-jwt-assertion');
    headers.set('oai-authenticated-user-id',user.sub);
    headers.set('oai-authenticated-user-email',user.email.toLowerCase());
    res=await app.fetch(new Request(request,{headers}),env);
  }
  if(res.status>=400 && res.headers.get('content-type')?.includes('application/json')){
    const detail=await res.clone().json().catch(()=>null);
    if(/D1_ERROR|SQLITE_FULL|exceeded.*quota|daily.*limit/i.test(detail?.error||'')){
      return Response.json({error:'무료 저장소 한도 또는 DB 오류로 처리를 중단했습니다. 대장을 다시 조회해 저장 여부를 확인하세요.'},
        {status:503,headers:{'cache-control':'no-store','x-content-type-options':'nosniff'}});
    }
  }
  const out=new Response(res.body,res);
  out.headers.set('cache-control',staticRoutes.has(url.pathname)?'private, max-age=86400, immutable':'private, no-store');
  out.headers.set('x-content-type-options','nosniff');
  out.headers.set('referrer-policy','same-origin');
  if(url.pathname.endsWith('.mjs')||url.pathname.endsWith('.js'))out.headers.set('content-type','text/javascript; charset=utf-8');
  if(url.pathname.endsWith('.gz')){
    out.headers.delete('content-encoding');
    out.headers.set('content-type','application/octet-stream');
  }
  return out;
 }
};
