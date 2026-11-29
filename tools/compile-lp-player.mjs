import {spawn} from 'node:child_process';
import {mkdir,writeFile,readFile,stat} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url)),out=new URL('../projects/lp-player/build/',import.meta.url);
// A clone can compile the committed pair without private media or its manifest.
// If the local manifest exists, retain the full source/output freshness gate.
const manifest=new URL('../projects/lp-player/validation.json',import.meta.url);
let hasManifest;
try{await stat(manifest);hasManifest=true;}catch(error){if(error.code!=='ENOENT')throw error;hasManifest=false;}
if(hasManifest){
 await import('./check-lp-player.mjs');
}else{
 const [sketch,assets]=await Promise.all(['lp_player.ino','lp_assets.h'].map(name=>readFile(new URL('../firmware/lp_player/'+name,import.meta.url),'utf8')));
 const sketchId=sketch.match(/static_assert\s*\(\s*LP_PACKAGE_ID\s*==\s*(0x[0-9a-f]+)u\b/i)?.[1];
 const assetsId=assets.match(/constexpr\s+uint32_t\s+LP_PACKAGE_ID\s*=\s*(0x[0-9a-f]+)u\b/i)?.[1];
 if(!sketchId||!assetsId||BigInt(sketchId)!==BigInt(assetsId))throw Error('Firmware pair missing matching LP_PACKAGE_ID. Restore both files from the same commit.');
 console.log(`Packaged firmware mode: ${sketchId}; private source freshness cannot be checked without validation.json.`);
}
await mkdir(out,{recursive:true});
const args=['compile','--fqbn','nucode:nrf52:nu40dk','--build-path',fileURLToPath(new URL('../projects/lp-player/build-cache/',import.meta.url)),'--output-dir',fileURLToPath(out),'firmware/lp_player'];
const child=spawn('arduino-cli',args,{cwd:root});let log='';child.stdout.on('data',d=>log+=d);child.stderr.on('data',d=>log+=d);
const code=await new Promise((resolve,reject)=>{child.on('error',reject);child.on('close',resolve);});
await writeFile(new URL('compile.log',out),log);
if(code!==0)throw Error('Compile failed: projects/lp-player/build/compile.log');
const flash=log.match(/Sketch uses (\d+) bytes.*Maximum is (\d+)/),ram=log.match(/Global variables use (\d+) bytes.*leaving (\d+) bytes.*Maximum is (\d+)/);
const report={compileSucceeded:true,fqbn:'nucode:nrf52:nu40dk',flashBytes:flash?+flash[1]:null,staticRAMBytes:ram?+ram[1]:null,ramRemainingBytes:ram?+ram[2]:null,uploaded:false};
await writeFile(new URL('report.json',out),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
