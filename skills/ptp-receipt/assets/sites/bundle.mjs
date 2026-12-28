const hosting=JSON.parse(await readFile('.openai/hosting.json','utf8'));
if(!hosting.project_id || hosting.d1!=='DB' || hosting.r2!=null || hosting.static)
  throw Error('Sites 프로젝트 ID 및 D1 DB 바인딩을 확인하세요.');
await mkdir('dist/server',{recursive:true});
await mkdir('dist/.openai',{recursive:true});
await writeFile('dist/.openai/hosting.json',JSON.stringify(hosting));
await writeFile('worker/generated-assets.js','export const assets = '+JSON.stringify(assets)+';\n');
await build({entryPoints:['sites.mjs'],outfile:'dist/server/index.js',bundle:true,platform:'browser',format:'esm',target:'es2022',minify:true,legalComments:'inline'});
console.log('ChatGPT Sites',assets.uiVersion);
