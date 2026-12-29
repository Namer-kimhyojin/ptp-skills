// Adds the browser engine to the page and rebuilds the Worker with matching file names.
import {build} from 'esbuild';
import {createHash} from 'node:crypto';
import {readFile,rm,writeFile} from 'node:fs/promises';
const common={bundle:true,minify:true,format:'esm',target:'es2022',legalComments:'inline'};
const bytes=async options=>(await build({...common,...options,write:false})).outputFiles[0].contents;
const name=data=>createHash('sha256').update(data).digest('hex').slice(0,12);
const {assets}=await import('./worker/generated-assets.js');
const before=assets.uiVersion;
const engine=await bytes({entryPoints:['browser-engine.mjs'],platform:'browser'});
const enginePath='/ledger-ui/engine-'+name(engine)+'.js';
await writeFile('public'+enginePath,engine);
const ui=await bytes({stdin:{contents:"import './browser-bridge.mjs';import './worker/ui.js';",resolveDir:process.cwd()},platform:'browser',external:[enginePath],define:{LEDGER_ENGINE:JSON.stringify(enginePath)}});
assets.uiVersion=name(ui);
await rm('public/ledger-ui/'+before+'.js',{force:true});
await writeFile('public/ledger-ui/'+assets.uiVersion+'.js',ui);
await writeFile('worker/generated-assets.js','export const assets = '+JSON.stringify(assets)+';\n');
await build({...common,entryPoints:['edge.mjs'],nodePaths:['./tools/node_modules'],outfile:'dist/worker.mjs',platform:'browser',define:{LEDGER_ENGINE:JSON.stringify(enginePath)}});
console.log('Browser engine',engine.length,'bytes · page',assets.uiVersion);
