const server=globalThis.fetch.bind(globalThis);
const heavy=/^\/api\/ledger(?:|\/(?:xlsx|annual-xlsx|monthly-xlsx|print-record|hwpx|hwpx-readiness))$/;
let engine;
globalThis.fetch=async(input,init)=>{
  if(typeof input!=='string')return server(input,init);
  const url=new URL(input,location.origin),method=(init?.method||'GET').toUpperCase();
  const local=url.origin===location.origin&&(method==='GET'&&heavy.test(url.pathname)||method==='POST'&&url.pathname==='/api/ledger/selected-vouchers');
  if(!local)return server(input,init);
  let run;
  try{({run}=await(engine??=import(LEDGER_ENGINE)))}
  catch{engine=undefined;return server(input,init)}
  return run(new Request(url,init),path=>server(path,{cache:'no-store'}));
};
