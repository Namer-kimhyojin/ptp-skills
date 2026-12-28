import {kordocAssets,kordocAssetPath} from './worker/kordoc-assets.js';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const folder='public'+kordocAssetPath;
await mkdir(folder,{recursive:true});
const ok=(b,f)=>b.length===f.size&&createHash('sha256').update(b).digest('hex')===f.hash;
for(const [name,file] of Object.entries(kordocAssets)){
const path=folder+name;
if(await readFile(path).then(b=>ok(b,file)).catch(()=>false))continue;
try{
const res=await fetch(file.url,{signal:AbortSignal.timeout(40000)});
if(!res.ok)throw Error('http '+res.status);
const bytes=Buffer.from(await res.arrayBuffer());
if(!ok(bytes,file))throw Error('size or SHA256');
await writeFile(path,bytes);console.log(name,'verified',bytes.length);
}catch(e){console.log(name,e.cause?.code||e.message.slice(0,30));process.exitCode=1}
}
