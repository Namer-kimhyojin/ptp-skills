const script=`
const $=id=>document.getElementById(id);
const dec=t=>Uint8Array.from(atob(t.replaceAll('-','+').replaceAll('_','/')),c=>c.charCodeAt(0));
const enc=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replaceAll('+','-').replaceAll('/','_').replaceAll('=','');
const say=(t,bad)=>{$('note').textContent=t;$('note').className=bad?'bad':''};
async function post(path,data={}){
  const res=await fetch('/auth/'+path,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(data)});
  const out=await res.json();
  if(!res.ok)throw Error(out.error);
  return out;
}
const ids=list=>(list||[]).map(x=>({...x,id:dec(x.id)}));
const pack=(c,fields)=>({id:c.id,rawId:enc(c.rawId),type:c.type,clientExtensionResults:{},
  response:Object.fromEntries(fields.filter(k=>c.response[k]).map(k=>[k,enc(c.response[k])]))});
async function run(button,work){
  button.disabled=true;say('');
  try{await work()}
  catch(e){say(['NotAllowedError','AbortError'].includes(e.name)?'취소되었거나 시간이 지났습니다. 다시 눌러 주세요.':
    e.name==='InvalidStateError'?'이 기기에는 이미 패스키가 있습니다. 로그인해 주세요.':e.message,true)}
  finally{button.disabled=false}
}
const invite=location.hash.slice(1);
if($('login')){
  if(invite){$('login').hidden=true;$('join').hidden=false;$('lead').textContent='이 기기의 지문·얼굴·PIN으로 패스키를 등록합니다. 초대 링크는 한 번만 쓸 수 있습니다.'}
  if(!window.PublicKeyCredential){say('이 브라우저는 패스키를 지원하지 않습니다. 최신 Chrome, Edge, Safari에서 열어 주세요.',true)}
  $('login').onclick=e=>run(e.target,async()=>{
    const o=await post('login-options');
    const c=await navigator.credentials.get({publicKey:{...o,challenge:dec(o.challenge),allowCredentials:ids(o.allowCredentials)}});
    await post('login',{response:pack(c,['clientDataJSON','authenticatorData','signature','userHandle'])});
    location.replace('/');
  });
  $('join').onclick=e=>run(e.target,async()=>{
    const o=await post('register-options',{invite});
    const c=await navigator.credentials.create({publicKey:{...o,challenge:dec(o.challenge),user:{...o.user,id:dec(o.user.id)},excludeCredentials:ids(o.excludeCredentials)}});
    await post('register',{invite,response:pack(c,['clientDataJSON','attestationObject'])});
    location.replace('/');
  });
}else{
  $('device').onclick=e=>run(e.target,async()=>{
    const {link}=await post('device');
    $('link').value=link;$('link').hidden=false;$('link').select();
    say('추가할 기기에서 10분 안에 이 링크를 여세요. 다른 사람에게 보내지 마세요.');
  });
  $('logout').onclick=e=>run(e.target,async()=>{await post('logout');location.replace('/auth/')});
}`;
const style=`body{margin:0;min-height:100vh;display:grid;place-items:center;background:#f5f6f8;color:#1c2330;font:16px/1.6 system-ui,"Malgun Gothic",sans-serif}
main{box-sizing:border-box;width:min(400px,calc(100vw - 32px));padding:32px;background:#fff;border:1px solid #dde1e7;border-radius:12px}
h1{margin:0 0 8px;font-size:22px}p{margin:0 0 20px;word-break:keep-all;overflow-wrap:anywhere}
button,a.go{box-sizing:border-box;display:block;width:100%;min-height:48px;margin-top:10px;padding:10px;border:1px solid #1f4e8c;border-radius:8px;background:#1f4e8c;color:#fff;font:inherit;font-weight:600;text-align:center;text-decoration:none;cursor:pointer}
button.sub{background:#fff;color:#1f4e8c}button:disabled{opacity:.6}[hidden]{display:none!important}
:focus-visible{outline:3px solid #8db4e8;outline-offset:2px}
input{box-sizing:border-box;width:100%;margin-top:12px;padding:10px;font:14px monospace}#note{min-height:1.6em;margin:16px 0 0}.bad{color:#b3261e}`;
const escape=text=>text.replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');

export function authPage(email){
  const nonce=crypto.randomUUID();
  const body=email?`<p>${escape(email)} 계정으로 로그인했습니다.</p><a class="go" href="/">대장 열기</a>
<button class="sub" id="device">다른 기기 추가</button><input id="link" readonly hidden aria-label="기기 추가 링크"><button class="sub" id="logout">로그아웃</button>`:
`<p id="lead">등록한 패스키로 로그인합니다. 처음이라면 관리자에게 받은 초대 링크로 여세요.</p><button id="login">패스키로 로그인</button><button id="join" hidden>이 기기에 패스키 등록</button>`;
  return new Response(`<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="robots" content="noindex"><title>업추비 대장 로그인</title>
<style nonce="${nonce}">${style}</style><main><h1>업추비 대장</h1>${body}<p id="note" role="status"></p></main><script nonce="${nonce}">${script}</script></html>`,{headers:{
    'content-type':'text/html; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff','referrer-policy':'no-referrer',
    'content-security-policy':`default-src 'none'; script-src 'nonce-${nonce}'; style-src 'nonce-${nonce}'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`}});
}
