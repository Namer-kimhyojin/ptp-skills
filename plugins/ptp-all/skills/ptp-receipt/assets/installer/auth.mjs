// Passkey login kept in the team's own D1, so no separate login service is needed.
// Invites, sessions and the challenge key are random; only hashes of invites and sessions are stored.
import {generateRegistrationOptions,verifyRegistrationResponse,generateAuthenticationOptions,verifyAuthenticationResponse} from '@simplewebauthn/server';
import {authPage} from './auth-page.mjs';

const COOKIE='__Host-ledger';
const SESSION=12*3600,CHALLENGE=300,DEVICE=600;
const encoder=new TextEncoder();
const now=()=>Math.floor(Date.now()/1000);
const b64=bytes=>btoa(String.fromCharCode(...new Uint8Array(bytes))).replaceAll('+','-').replaceAll('/','_').replaceAll('=','');
const unb64=text=>Uint8Array.from(atob(text.replaceAll('-','+').replaceAll('_','/')),c=>c.charCodeAt(0));
const random=()=>b64(crypto.getRandomValues(new Uint8Array(32)));
const hash=async text=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(text)))].map(b=>b.toString(16).padStart(2,'0')).join('');
const reply=(data,status=200,headers={})=>Response.json(data,{status,headers:{'cache-control':'no-store','x-content-type-options':'nosniff',...headers}});
const fail=(error,status=400)=>reply({error},status);
const cookie=(value,age)=>`${COOKIE}=${value}; Path=/; Max-Age=${age}; Secure; HttpOnly; SameSite=Lax`;
const allowed=(env,email)=>(env.ALLOWED_EMAILS||'').split(',').filter(Boolean).includes(email);

async function signer(db){
  const row=await db.prepare("SELECT value FROM auth_config WHERE name='challenge'").bind().first();
  if(!row)throw Error('로그인 설정이 없습니다.');
  return crypto.subtle.importKey('raw',unb64(row.value),{name:'HMAC',hash:'SHA-256'},false,['sign','verify']);
}
// Signed, expiring challenges need no database write before someone proves who they are.
async function issue(db,purpose){
  const body=new Uint8Array(24);
  new DataView(body.buffer).setUint32(4,now()+CHALLENGE);
  crypto.getRandomValues(body.subarray(8));
  const mac=await crypto.subtle.sign('HMAC',await signer(db),new Uint8Array([...encoder.encode(purpose),...body]));
  return new Uint8Array([...body,...new Uint8Array(mac)]);
}
const checker=(db,purpose)=>async challenge=>{
  const raw=unb64(challenge);
  if(raw.length!==56||new DataView(raw.buffer).getUint32(4)<now())return false;
  return crypto.subtle.verify('HMAC',await signer(db),raw.slice(24),new Uint8Array([...encoder.encode(purpose),...raw.slice(0,24)]));
};

async function invitation(env,token){
  if(typeof token!=='string'||!/^[\w-]{43}$/.test(token))return null;
  const id=await hash(token);
  const row=await env.LEDGER_DB.prepare('SELECT email FROM auth_invites WHERE hash=? AND used IS NULL AND expires>?').bind(id,now()).first();
  return row&&allowed(env,row.email)?{id,email:row.email}:null;
}
async function openSession(db,passkey){
  const token=random();
  return {token,save:db.prepare('INSERT INTO auth_sessions(hash,passkey,expires) SELECT ?,id,? FROM auth_passkeys WHERE id=?').bind(await hash(token),now()+SESSION,passkey)};
}
const sessionToken=request=>(request.headers.get('cookie')||'').split(/;\s*/).find(x=>x.startsWith(COOKIE+'='))?.slice(COOKIE.length+1);

export async function sessionUser(request,env){
  const token=sessionToken(request);
  if(!token||!/^[\w-]{43}$/.test(token))return null;
  const row=await env.LEDGER_DB.prepare('SELECT p.email FROM auth_sessions s JOIN auth_passkeys p ON p.id=s.passkey WHERE s.hash=? AND s.expires>?').bind(await hash(token),now()).first();
  return row?{email:row.email,sub:await hash('ledger-user:'+row.email)}:null;
}

async function action(request,env,url){
  const db=env.LEDGER_DB,rpID=url.hostname,expectedOrigin=url.origin;
  const text=await request.text();
  if(text.length>20000)return fail('요청이 너무 큽니다.',413);
  const input=JSON.parse(text||'{}');
  switch(url.pathname){
  case '/auth/login-options':
    return reply(await generateAuthenticationOptions({rpID,userVerification:'required',challenge:await issue(db,'login')}));
  case '/auth/login':{
    const id=input.response?.id;
    const saved=typeof id==='string'&&await db.prepare('SELECT id,email,key,counter FROM auth_passkeys WHERE id=?').bind(id).first();
    if(!saved||!allowed(env,saved.email))return fail('등록된 패스키가 아닙니다. 초대 링크로 먼저 등록하세요.',403);
    const result=await verifyAuthenticationResponse({response:input.response,expectedChallenge:checker(db,'login'),expectedOrigin,expectedRPID:rpID,
      requireUserVerification:true,credential:{id:saved.id,publicKey:new Uint8Array(saved.key),counter:saved.counter}});
    if(!result.verified)return fail('패스키를 확인하지 못했습니다.',403);
    // Recording the challenge as spent and opening the session succeed or fail together.
    const challenge=JSON.parse(new TextDecoder().decode(unb64(input.response.response.clientDataJSON))).challenge;
    const session=await openSession(db,saved.id);
    await db.batch([
      db.prepare("DELETE FROM auth_config WHERE name LIKE 'spent:%' AND CAST(value AS INTEGER)<?").bind(now()),
      db.prepare('DELETE FROM auth_sessions WHERE expires<?').bind(now()),
      db.prepare('INSERT INTO auth_config(name,value) VALUES(?,?)').bind('spent:'+await hash(challenge),String(now()+CHALLENGE)),
      db.prepare('UPDATE auth_passkeys SET counter=? WHERE id=?').bind(result.authenticationInfo.newCounter,saved.id),
      session.save
    ]);
    return reply({ok:true},200,{'set-cookie':cookie(session.token,SESSION)});
  }
  case '/auth/register-options':{
    const invite=await invitation(env,input.invite);
    if(!invite)return fail('초대 링크가 만료되었거나 이미 사용되었습니다. 관리자에게 새 링크를 요청하세요.',403);
    const known=await db.prepare('SELECT id FROM auth_passkeys WHERE email=?').bind(invite.email).run();
    return reply(await generateRegistrationOptions({rpName:'업추비 대장',rpID,userName:invite.email,
      userID:encoder.encode((await hash('ledger-user:'+invite.email)).slice(0,32)),challenge:await issue(db,'register:'+invite.id),attestationType:'none',
      excludeCredentials:known.results.map(x=>({id:x.id})),authenticatorSelection:{residentKey:'required',userVerification:'required'}}));
  }
  case '/auth/register':{
    const invite=await invitation(env,input.invite);
    if(!invite)return fail('초대 링크가 만료되었거나 이미 사용되었습니다. 관리자에게 새 링크를 요청하세요.',403);
    const result=await verifyRegistrationResponse({response:input.response,expectedChallenge:checker(db,'register:'+invite.id),expectedOrigin,expectedRPID:rpID,requireUserVerification:true});
    if(!result.verified)return fail('패스키를 확인하지 못했습니다.',403);
    const {id,publicKey,counter}=result.registrationInfo.credential;
    const session=await openSession(db,id);
    const claim=crypto.randomUUID();
    // Only the request that claims the invite can add a passkey.
    const saved=await db.batch([
      db.prepare('UPDATE auth_invites SET used=? WHERE hash=? AND used IS NULL AND expires>?').bind(claim,invite.id,now()),
      db.prepare('INSERT INTO auth_passkeys(id,email,key,counter,created) SELECT ?,email,?,?,? FROM auth_invites WHERE hash=? AND used=?')
        .bind(id,publicKey.slice().buffer,counter,now(),invite.id,claim),
      db.prepare('DELETE FROM auth_invites WHERE expires<?').bind(now()),
      session.save
    ]);
    if(saved[1].meta.changes!==1)return fail('이미 사용된 초대 링크입니다.',409);
    return reply({ok:true},200,{'set-cookie':cookie(session.token,SESSION)});
  }
  case '/auth/device':{
    const user=await sessionUser(request,env);
    if(!user||!allowed(env,user.email))return fail('먼저 로그인하세요.',401);
    const token=random();
    await db.prepare('INSERT INTO auth_invites(hash,email,expires) VALUES(?,?,?)').bind(await hash(token),user.email,now()+DEVICE).run();
    return reply({link:url.origin+'/auth/#'+token});
  }
  case '/auth/logout':{
    const token=sessionToken(request);
    if(token)await db.prepare('DELETE FROM auth_sessions WHERE hash=?').bind(await hash(token)).run();
    return reply({ok:true},200,{'set-cookie':cookie('',0)});
  }
  }
  return fail('없는 주소입니다.',404);
}

// Returns a response for login routes, or null when the request is not one.
export async function authRoute(request,env,url){
  if(url.pathname==='/auth')return Response.redirect(url.origin+'/auth/',302);
  if(!url.pathname.startsWith('/auth/'))return null;
  if(url.pathname==='/auth/'&&request.method==='GET'){
    const user=await sessionUser(request,env);
    return authPage(user&&allowed(env,user.email)?user.email:null);
  }
  if(request.method!=='POST')return fail('없는 주소입니다.',404);
  if(request.headers.get('origin')!==url.origin)return fail('다른 사이트의 요청입니다.',403);
  try{return await action(request,env,url)}
  catch(e){
    if(/D1_ERROR|SQLITE_FULL|exceeded.*quota|daily.*limit/i.test(e?.message||'')&&!/UNIQUE/i.test(e.message))
      return fail('무료 저장소 한도 또는 DB 오류로 중단했습니다. 잠시 뒤 다시 시도하세요.',503);
    return fail('패스키를 확인하지 못했습니다. 다시 시도하세요.');
  }
}
