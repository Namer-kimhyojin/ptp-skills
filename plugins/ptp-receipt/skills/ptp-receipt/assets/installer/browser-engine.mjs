// Runs the ledger's own read and export code in the browser. Workers Free allows 10 ms of CPU per request,
// which spreadsheets, vouchers and a year of records exceed. Saving stays on the server.
import {ledger} from './worker/ledger.js';

export async function run(request,download){
  const url=new URL(request.url);
  let refused;
  const get=async name=>{
    const res=await download('/api/ledger-file?name='+encodeURIComponent(name));
    if(res.status===404)return null;
    if(!res.ok){refused=res;throw Error('대장을 불러오지 못했습니다.')}
    const body=new Uint8Array(await res.arrayBuffer());
    return {body,size:body.length,arrayBuffer:async()=>body.slice().buffer,json:async()=>JSON.parse(new TextDecoder().decode(body))};
  };
  const readOnly=()=>{throw Error('이 화면에서는 저장할 수 없습니다.')};
  try{return await ledger(request,{LEDGER_DB:{get,head:get,put:readOnly,delete:readOnly}},url)}
  catch(e){return refused||Response.json({error:String(e.message),cellIssues:e.cellIssues},{status:e.status??400})}
}
