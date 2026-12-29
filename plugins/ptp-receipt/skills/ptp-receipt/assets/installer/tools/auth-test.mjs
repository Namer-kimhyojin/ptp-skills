// Built-in passkey login against a software authenticator and an in-memory database.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash,generateKeyPairSync,randomBytes,sign} from 'node:crypto';
import {DatabaseSync} from 'node:sqlite';
import app from '../dist/worker.mjs';
import {freeStore} from '../free-store.mjs';
const root=new URL('../',import.meta.url);
const raw=new DatabaseSync(':memory:');
const db={
  prepare(sql){
    const stmt=raw.prepare(sql);
    return {args:[],bind(...values){this.args=values.map(v=>v instanceof ArrayBuffer?new Uint8Array(v):v);return this},
      first(){return stmt.get(...this.args)??null},
      run(){return stmt.columns().length?{results:stmt.all(...this.args)}:{meta:stmt.run(...this.args)}}};
  },
  async batch(items){
    raw.exec('BEGIN');
    try{const out=items.map(x=>x.run());raw.exec('COMMIT');return out}
    catch(e){raw.exec('ROLLBACK');throw e}
  }
};
for(const name of ['free-schema.sql','auth-schema.sql'])raw.exec(await readFile(new URL(name,root),'utf8'));
const secret=()=>randomBytes(32).toString('base64url');
raw.prepare("INSERT INTO auth_config VALUES('challenge',?)").run(secret());
await freeStore(db).put('ledger/v1.json','{"revision":0,"records":[]}');
const host='rct.example.workers.dev',origin='https://'+host;
const env={LEDGER_HOST:host,LOGIN:'passkey',ALLOWED_EMAILS:'a@example.invalid,b@example.invalid',LEDGER_DB:db,ASSETS:{fetch:async()=>new Response('asset')}};
const sha=x=>createHash('sha256').update(x).digest();
const invite=(email,age=600)=>{const t=secret();raw.prepare('INSERT INTO auth_invites(hash,email,expires) VALUES(?,?,?)').run(sha(t).toString('hex'),email,Math.floor(Date.now()/1000)+age);return t};
async function call(path,{body,cookie,from=origin,headers={}}={}){
  const h=new Headers(headers);
  if(cookie)h.set('cookie',cookie);
  if(body!==undefined&&from)h.set('origin',from);
  return app.fetch(new Request(origin+path,{method:body===undefined?'GET':'POST',headers:h,body:body===undefined?undefined:JSON.stringify(body),redirect:'manual'}),env);
}
const head=(type,n)=>n<24?Buffer.from([type<<5|n]):n<256?Buffer.from([type<<5|24,n]):Buffer.from([type<<5|25,n>>8,n&255]);
const cbor=v=>typeof v==='number'?(v<0?head(1,-1-v):head(0,v)):typeof v==='string'?Buffer.concat([head(3,v.length),Buffer.from(v)]):
  Buffer.isBuffer(v)?Buffer.concat([head(2,v.length),v]):Buffer.concat([head(5,v.length),...v.flat().map(cbor)]);
function device(){
  const {privateKey,publicKey}=generateKeyPairSync('ec',{namedCurve:'P-256'});
  const jwk=publicKey.export({format:'jwk'}),id=randomBytes(16);
  let counter=0;
  const client=(type,challenge,at)=>Buffer.from(JSON.stringify({type,challenge,origin:at,crossOrigin:false}));
  const auth=(flags,rp)=>{const n=Buffer.alloc(4);n.writeUInt32BE(++counter);return Buffer.concat([sha(rp),Buffer.from([flags]),n])};
  const wrap=response=>({id:id.toString('base64url'),rawId:id.toString('base64url'),type:'public-key',clientExtensionResults:{},response:Object.fromEntries(Object.entries(response).map(([k,v])=>[k,v.toString('base64url')]))});
  return {
    create({challenge},{at=origin,flags=0x45,rp=host}={}){
      const key=cbor([[1,2],[3,-7],[-1,1],[-2,Buffer.from(jwk.x,'base64url')],[-3,Buffer.from(jwk.y,'base64url')]]);
      const authData=Buffer.concat([auth(flags,rp),Buffer.alloc(16),Buffer.from([0,id.length]),id,key]);
      return wrap({clientDataJSON:client('webauthn.create',challenge,at),attestationObject:cbor([['fmt','none'],['attStmt',[]],['authData',authData]])});
    },
    get({challenge},{at=origin,flags=5,rp=host}={}){
      const clientDataJSON=client('webauthn.get',challenge,at),authenticatorData=auth(flags,rp);
      return wrap({clientDataJSON,authenticatorData,signature:sign('sha256',Buffer.concat([authenticatorData,sha(clientDataJSON)]),privateKey)});
    }
  };
}
const options=async(path,body={})=>{const r=await call(path,{body});assert.equal(r.status,200,await r.clone().text());return r.json()};
const cookieOf=r=>{const c=r.headers.get('set-cookie');assert.match(c,/^__Host-ledger=[\w-]{43}; Path=\/; Max-Age=43200; Secure; HttpOnly; SameSite=Lax$/);return c.split(';')[0]};

// Nothing but the login page is reachable without a session, even with forged identity headers.
const forged={'cf-access-jwt-assertion':'x','oai-authenticated-user-email':'a@example.invalid','oai-authenticated-user-id':'x'};
for(const path of ['/api/ledger','/api/install-status','/ocr/worker.js','/ledger-ui.js','/api/ledger/image?id=x'])assert.equal((await call(path,{headers:forged})).status,401,path);
const front=await call('/',{headers:forged});
assert.equal(front.status,302);assert.equal(front.headers.get('location'),origin+'/auth/');
assert.equal((await call('/auth/')).status,200);
assert.equal((await call('/auth/device',{body:{}})).status,401);
assert.equal((await call('/auth/login-options',{body:{},from:'https://other.invalid'})).status,403);
assert.equal((await call('/auth/login-options',{body:{},from:null})).status,403);

// Registration needs a live invite for an allowed person, this site, and user verification.
for(const token of [undefined,'x',secret(),invite('a@example.invalid',-1),invite('outsider@example.invalid')])
  assert.equal((await call('/auth/register-options',{body:{invite:token}})).status,403);
const first=invite('a@example.invalid'),phone=device();
let o=await options('/auth/register-options',{invite:first});
for(const bad of [{at:'https://evil.invalid'},{rp:'evil.invalid'},{flags:0x41}])
  assert.equal((await call('/auth/register',{body:{invite:first,response:phone.create(o,bad)}})).status,400);
const second=invite('b@example.invalid');
assert.equal((await call('/auth/register',{body:{invite:second,response:phone.create(o)}})).status,400,'challenge belongs to another invite');
const race=await Promise.all([phone,device()].map(d=>call('/auth/register',{body:{invite:first,response:d.create(o)}})));
assert.deepEqual(race.map(r=>r.status).sort(),[200,409]);
assert.equal(raw.prepare('SELECT count(*) n FROM auth_passkeys').get().n,1);
assert.equal((await call('/auth/register-options',{body:{invite:first}})).status,403);

// Login, replay, wrong site, missing verification.
const laptop=device(),own=invite('b@example.invalid');
o=await options('/auth/register-options',{invite:own});
const joined=await call('/auth/register',{body:{invite:own,response:laptop.create(o)}});
assert.equal(joined.status,200);
assert.equal((await call('/api/ledger',{cookie:cookieOf(joined)})).status,200);
o=await options('/auth/login-options');
for(const bad of [{at:'https://evil.invalid'},{rp:'evil.invalid'},{flags:1}])assert.equal((await call('/auth/login',{body:{response:laptop.get(o,bad)}})).status,400);
assert.equal((await call('/auth/login',{body:{response:laptop.get({challenge:secret()})}})).status,400);
const response=laptop.get(o),login=await call('/auth/login',{body:{response}});
assert.equal(login.status,200);
assert.equal((await call('/auth/login',{body:{response}})).status,400,'replay');
assert.equal((await call('/auth/login',{body:{response:laptop.get(o)}})).status,400,'spent challenge');
assert.equal((await call('/auth/login',{body:{response:device().get(await options('/auth/login-options'))}})).status,403);
const cookie=cookieOf(login);
const page=await (await call('/auth/',{cookie})).text();
assert(page.includes('b@example.invalid'));
assert.equal((await (await call('/api/install-status',{cookie})).json()).ready,true);
const form=await app.fetch(new Request(origin+'/api/ledger/save',{method:'POST',headers:{cookie,origin:'https://other.invalid'},body:'{}'}),env);
assert.equal(form.status,403);

// The browser engine can read ledger files only, and only when signed in.
const fileAt=name=>'/api/ledger-file?name='+encodeURIComponent(name);
assert.equal((await call(fileAt('ledger/v1.json'))).status,401);
assert.equal(await (await call(fileAt('ledger/v1.json'),{cookie})).text(),'{"revision":0,"records":[]}');
for(const name of ['','pending','auth_config','ledger/../x','ledger/images/x'])assert.equal((await call(fileAt(name),{cookie})).status,404);

// A signed-in person can add a device for themselves only.
const {link}=await (await call('/auth/device',{body:{},cookie})).json();
assert(link.startsWith(origin+'/auth/#'));
const extra=device(),token=link.split('#')[1];
assert.equal((await call('/auth/register',{body:{invite:token,response:extra.create(await options('/auth/register-options',{invite:token}))}})).status,200);
assert.equal(raw.prepare("SELECT count(*) n FROM auth_passkeys WHERE email='b@example.invalid'").get().n,2);

// Removal from the list, expiry and logout end access.
env.ALLOWED_EMAILS='a@example.invalid';
assert.equal((await call('/api/ledger',{cookie})).status,403);
assert.equal((await call('/auth/login',{body:{response:laptop.get(await options('/auth/login-options'))}})).status,403);
assert.equal((await call('/auth/device',{body:{},cookie})).status,401);
env.ALLOWED_EMAILS='a@example.invalid,b@example.invalid';
assert.equal((await call('/api/ledger',{cookie})).status,200);
await call('/auth/logout',{body:{},cookie});
assert.equal((await call('/api/ledger',{cookie})).status,401);
const again=cookieOf(await call('/auth/login',{body:{response:laptop.get(await options('/auth/login-options'))}}));
raw.exec('UPDATE auth_sessions SET expires=1');
assert.equal((await call('/api/ledger',{cookie:again})).status,401);
delete env.LOGIN;
assert.equal((await call('/api/ledger',{cookie:again})).status,401);
assert.equal((await call('/auth/')).status,401);
for(const t of [first,token,cookie.split('=')[1]])
  for(const name of ['auth_invites','auth_sessions','auth_config'])assert(!JSON.stringify(raw.prepare('SELECT * FROM '+name).all()).includes(t));
raw.close();
console.log('Built-in passkeys: invite, login, replay, origin, removal, expiry and logout checks passed');
