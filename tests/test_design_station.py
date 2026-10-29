"""CDH-0033: observed station behavior in one native Chrome/Metal session.

The fixture materializes the embedded Node modules in pytest's temporary tree.
It runs the actual station with the existing pinned local Three 0.182.0 package.
Missing browser, GPU timer, baseline, or local assets are failures, never skips.
"""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
BASELINE_REVISION = "9c360af"
BASELINE_SHA256 = "d66f537a1d5090e0442f02266041d1b918539a14ec37aa913d666d0343fc1e6c"

MODULES = {
    "lib.mjs": r"""import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import http from 'node:http';
import crypto from 'node:crypto';
import {spawn} from 'node:child_process';

export const ROOT=path.dirname(fileURLToPath(import.meta.url));
export const DESIGN=path.resolve('docs/design/cockpit-v0');
export const VENDOR=path.resolve('logs/scratch/vendor/package');
export const BASELINE=path.join(ROOT,'baseline-9c360af.html');
export const SOURCE=path.join(DESIGN,'station/index.html');
export const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
export const pause=ms=>new Promise(r=>setTimeout(r,ms));
export const stats=values=>{const sorted=[...values].sort((a,b)=>a-b);return{count:values.length,mean:values.length?values.reduce((a,b)=>a+b,0)/values.length:null,p50:sorted[Math.floor(sorted.length*.5)]??null,p95:sorted[Math.floor(sorted.length*.95)]??null,max:sorted.at(-1)??null}};
export const REQUIREMENTS={desktopGpuMeanMs:10,desktopGpuP95Ms:12,performanceDurationMs:30000,replaySpeed:2,contrastMinimum:4.5,focusStops:54,chipMaximumWidth:215,chipMaximumHeight:57};

// These hooks exist only in localized fixtures. The real camera, renderer,
// composer, controls, state and DOM remain the code under test.
const HOOKS=String.raw`
{
 const gl=renderer.getContext(),ext=gl.getExtension('EXT_disjoint_timer_query_webgl2'),queries=[];
 const cost={enabled:false,cpu:[],gpu:[],invalid:0,totalRenderCalls:0,draws:[]};
 const original=composer.render.bind(composer);
 function drain(){if(!ext)return;for(let i=queries.length-1;i>=0;i--){const q=queries[i];if(gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE)){if(gl.getParameter(ext.GPU_DISJOINT_EXT))cost.invalid++;else cost.gpu.push(gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6);gl.deleteQuery(q);queries.splice(i,1)}}}
 composer.render=(...args)=>{cost.totalRenderCalls++;drain();if(!cost.enabled)return original(...args);const q=ext?gl.createQuery():null;if(q)gl.beginQuery(ext.TIME_ELAPSED_EXT,q);const t=performance.now();const value=original(...args);cost.cpu.push(performance.now()-t);cost.draws.push({...renderer.info.render});if(q){gl.endQuery(ext.TIME_ELAPSED_EXT);queries.push(q)}return value};
 const normal=t=>String(t||'').replace(/\s+/g,' ').trim();
 const visible=e=>{if(!e)return false;const r=e.getBoundingClientRect();let a=e;while(a){const s=getComputedStyle(a);if(s.display==='none'||s.visibility==='hidden'||Number(s.opacity)===0)return false;a=a.parentElement}return r.width>0&&r.height>0};
 let firstHydration=null,hydrationAvailable=true;
 const sourceFrame=frame;
 frame=function(t){sourceFrame(t);if(!firstHydration&&hydrationAvailable&&window.stationDiagnostics){const diagnostics=stationDiagnostics.snapshot();hydrationAvailable='choreography' in diagnostics;if(diagnostics.hydrated&&diagnostics.choreography)firstHydration={at:performance.now(),clock,diagnostics,runStates:[...runs.values()].map(r=>({id:r.id,closed:r.closed,fixture:r.fixture||null,historical:r.historical})),roomWords:Object.entries(roomObjs).map(([id,o])=>({id,state:o.chipEl.querySelector('.state')?.textContent}))}}};
 window.__stationTest={
   ready:()=>events.length>0&&!!fixtures.guard&&!!fixtures.michou,
   state:()=>({reduced,paused,clock,following,paneOpen,calm:document.body.classList.contains('calm'),target:target.toArray(),wantTarget:wantTarget.toArray(),zoom,wantZoom,camera:{type:camera.type,position:camera.position.toArray(),quaternion:camera.quaternion.toArray(),projection:camera.projectionMatrix.toArray()},renderCalls:cost.totalRenderCalls,diagnostics:window.stationDiagnostics?.snapshot?.()||null}),
   roomId:e=>Object.entries(roomObjs).find(([,o])=>o.chipEl===e)?.[0]||null,
   controls:{follow,unfollow,setPaused,setCalm,togglePane,resetReplay},
   observationReset:()=>{firstHydration=null;hydrationAvailable=true},
   firstHydration:()=>firstHydration,
   observe:()=>({clock,wordRenderAt:frame.lastWords||0,diagnostics:window.stationDiagnostics?.snapshot?.()||null,rooms:Object.entries(roomObjs).map(([id,o])=>({id,state:o.chipEl.querySelector('.state')?.textContent,aria:o.chipEl.getAttribute('aria-label')}))}),
   renderer:()=>{const info=gl.getExtension('WEBGL_debug_renderer_info');return{webgl2:gl instanceof WebGL2RenderingContext,renderer:info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER),vendor:info?gl.getParameter(info.UNMASKED_VENDOR_WEBGL):gl.getParameter(gl.VENDOR),gpuTimer:!!ext}},
   costStart:()=>{if(queries.length)throw Error('Previous GPU queries were not drained');cost.cpu=[];cost.gpu=[];cost.draws=[];cost.invalid=0;cost.enabled=true},
   costStop:()=>{cost.enabled=false;drain()},
   costResult:()=>{drain();return{cpu:cost.cpu,gpu:cost.gpu,invalid:cost.invalid,pending:queries.length,draws:cost.draws}},
   screens:()=>[...document.querySelectorAll('[data-station-screen],.logic-screen')].map(e=>({room:e.dataset.room||e.dataset.stationScreen||null,visible:visible(e),text:normal(e.textContent),rows:[...(e.querySelector('[data-station-rows],.console-rows')?.children||[])].map(r=>({run:r.dataset.run||null,text:normal(r.textContent)})),rect:(()=>{const r=e.getBoundingClientRect();return{x:r.x,y:r.y,width:r.width,height:r.height}})()})),
   paneRows:()=>[...document.querySelector('#panerows').children].map(e=>({run:e.dataset.run||null,text:normal(e.textContent)})),
   visible
 };
 window.__freeze=false;
}
`;

export function localize(source){
  const pattern=/<script\b([^>]*\btype=["']module["'][^>]*)>([\s\S]*?)<\/script>/g;
  const scripts=[...source.matchAll(pattern)];
  if(scripts.length!==1)throw Error('Expected exactly one station module');
  const match=scripts[0];
  if(!/function\s+frame\s*\(t\)\s*\{/.test(match[2]))throw Error('Station frame hook changed');
  const module=match[2].replace(/function\s+frame\s*\(t\)\s*\{/,'function frame(t) { if(window.__freeze){requestAnimationFrame(frame);return;}')+'\n'+HOOKS;
  return(source.slice(0,match.index)+`<script${match[1]}>`+module+'</script>'+source.slice(match.index+match[0].length)).replaceAll('https://cdn.jsdelivr.net/npm/three@0.182.0/','/package/');
}

export async function createBrowser(options){
  const out=path.resolve(options.out);fs.mkdirSync(out,{recursive:true});
  const sourcePath=path.resolve(options.source||SOURCE),baselinePath=path.resolve(options.baseline||BASELINE);
  const source=fs.readFileSync(sourcePath,'utf8'),baseline=fs.readFileSync(baselinePath,'utf8');
  const version=JSON.parse(fs.readFileSync(path.join(VENDOR,'package.json'),'utf8')).version;
  if(version!=='0.182.0')throw Error('Expected existing local three@0.182.0, got '+version);
  const chromePath=options.chrome||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
  if(!fs.existsSync(chromePath))throw Error('Missing Chrome prerequisite: '+chromePath);
  const fixtures={candidate:localize(source),baseline:localize(baseline)};
  for(const [name,bytes]of Object.entries({source,baseline,...Object.fromEntries(Object.entries(fixtures).map(([k,v])=>[k+'-fixture',v]))}))fs.writeFileSync(path.join(out,name+'.html'),bytes);
  const manifest={label:options.label,created:new Date().toISOString(),requirements:REQUIREMENTS,source:{path:sourcePath,sha256:sha(source)},baseline:{path:baselinePath,revision:'9c360af',sha256:sha(baseline)},fixtures:Object.fromEntries(Object.entries(fixtures).map(([k,v])=>[k,sha(v)])),threeVersion:version,checks:[],captures:[],errors:[],requests:[],dependencies:{},runtime:{node:process.version},scope:'Real local station page; GPU timer covers WebGL composer, not CSS compositor. No external resources are allowed.'};
  const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.svg':'image/svg+xml','.jsonl':'application/x-ndjson','.json':'application/json'};
  const server=http.createServer((req,res)=>{
    const url=new URL(req.url,'http://127.0.0.1'),pathname=decodeURIComponent(url.pathname);
    if(pathname==='/favicon.ico'){res.writeHead(204);res.end();return;}
    let bytes,file;
    if(pathname==='/station/index.html')bytes=fixtures[url.searchParams.get('variant')||'candidate'];
    else{
      file=pathname.startsWith('/package/')?path.resolve(VENDOR,'.'+pathname.slice(8)):path.resolve(DESIGN,'.'+pathname);
      if(!(file.startsWith(VENDOR+'/')||file.startsWith(DESIGN+'/'))||!mime[path.extname(file)]||!fs.existsSync(file)||!fs.statSync(file).isFile()){res.writeHead(404);res.end('not found');return;}
      bytes=fs.readFileSync(file);manifest.dependencies[file]=sha(bytes);
    }
    if(bytes===undefined){res.writeHead(404);res.end('fixture not found');return;}
    res.writeHead(200,{'Content-Type':mime[path.extname(pathname)]||'text/html','Cache-Control':'no-store','Content-Security-Policy':"default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; font-src 'none'; connect-src 'self'"});res.end(bytes);
  });
  let chrome,origin;const pending=new Map(),contexts=new Map();let seq=0,buffer='',closing=false;
  const flush=()=>{fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify(manifest,null,2)+'\n')};
  const send=(method,params={},sessionId)=>new Promise((resolve,reject)=>{const id=++seq,timer=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout '+method))},90000);pending.set(id,{resolve,reject,timer});chrome.stdio[3].write(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})})+'\0')});
  const receive=message=>{
    if(message.id){const p=pending.get(message.id);if(!p)return;clearTimeout(p.timer);pending.delete(message.id);if(message.error)p.reject(Error(JSON.stringify(message.error)));else p.resolve(message.result);return;}
    const context=contexts.get(message.sessionId);if(!context)return;
    if(message.method==='Runtime.exceptionThrown')manifest.errors.push({...context,kind:'pageerror',detail:message.params.exceptionDetails});
    if(message.method==='Runtime.consoleAPICalled'&&message.params.type==='error')manifest.errors.push({...context,kind:'console.error',detail:message.params.args.map(x=>x.value||x.description)});
    if(message.method==='Network.responseReceived'&&message.params.response.status>=400)manifest.errors.push({...context,kind:'http',url:message.params.response.url,status:message.params.response.status});
    if(message.method==='Network.loadingFailed'&&!message.params.canceled)manifest.errors.push({...context,kind:'request-failed',error:message.params.errorText});
    if(message.method==='Network.requestWillBeSent'){
      const url=message.params.request.url;if(url.startsWith('http')){manifest.requests.push({...context,url,path:url.startsWith(origin)?url.slice(origin.length):url,time:message.params.timestamp});if(!url.startsWith(origin+'/'))manifest.errors.push({...context,kind:'external-request',url});}
    }
  };
  const evaluate=async(s,expression)=>{const result=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true},s);if(result.exceptionDetails)throw Error(JSON.stringify(result.exceptionDetails));return result.result.value};
  const raf=s=>evaluate(s,'new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
  const key=async(s,k)=>{const code=['Escape','Enter','Tab'].includes(k)?k:/^\d$/.test(k)?'Digit'+k:'Key'+k.toUpperCase();for(const type of ['keyDown','keyUp'])await send('Input.dispatchKeyEvent',{type,key:k,code,text:type==='keyDown'?(k==='Enter'?'\r':k.length===1?k:undefined):undefined,windowsVirtualKeyCode:k==='Tab'?9:k==='Enter'?13:k==='Escape'?27:undefined},s);await raf(s)};
  const waitReady=async s=>{await evaluate(s,`new Promise((resolve,reject)=>{const start=performance.now(),timer=setInterval(()=>{if(window.__stationTest?.ready()){clearInterval(timer);__stationTest.controls.setPaused(true);resolve()}else if(performance.now()-start>15000){clearInterval(timer);reject(Error('station load timeout'))}},25)})`);await raf(s)};
  const reset=async s=>{await evaluate(s,'__stationTest.controls.setPaused(true);__stationTest.observationReset()');await key(s,'r');await pause(650);await raf(s)};
  const open=async(width,height,{variant='candidate',reduced=false,at='19:45:00',speed=2,dpr=1,context='',query={}}={})=>{
    const url=new URL(origin+'/station/index.html');for(const[key,value]of Object.entries({variant,at,speed}))url.searchParams.set(key,String(value));
    for(const[key,value]of Object.entries(query)){if(!/^[a-zA-Z][a-zA-Z0-9_-]*$/.test(key)||['variant','at','speed'].includes(key))throw Error('Reserved or invalid fixture query: '+key);url.searchParams.set(key,String(value))}
    const{targetId}=await send('Target.createTarget',{url:'about:blank'}),{sessionId:s}=await send('Target.attachToTarget',{targetId,flatten:true});const meta={variant,width,height,reduced,dpr,context,targetId,query};contexts.set(s,meta);
    for(const domain of ['Page','Runtime','Network','Performance'])await send(domain+'.enable',{},s);
    await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:dpr,mobile:false},s);await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:reduced?'reduce':'no-preference'}]},s);await send('Page.bringToFront',{},s);
    await send('Page.navigate',{url:url.href},s);await waitReady(s);await reset(s);
    return{targetId,s,...meta};
  };
  const resize=async(page,width,height,{frames=2}={})=>{await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:page.dpr||1,mobile:false},page.s);Object.assign(page,{width,height});Object.assign(contexts.get(page.s),{width,height});await evaluate(page.s,`new Promise(resolve=>{let left=${frames};const next=()=>{if(--left<=0)resolve();else requestAnimationFrame(next)};requestAnimationFrame(next)})`);return evaluate(page.s,'({width:innerWidth,height:innerHeight})')};
  const motion=async(page,reduced)=>{await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:reduced?'reduce':'no-preference'}]},page.s);page.reduced=reduced;contexts.get(page.s).reduced=reduced;await raf(page.s)};
  const close=async page=>{await send('Target.closeTarget',{targetId:page.targetId});contexts.delete(page.s)};
  const capture=async(s,name)=>{const shot=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false},s),bytes=Buffer.from(shot.data,'base64'),file=path.join(out,name+'.png');fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file,bytes);manifest.captures.push({file:path.relative(out,file),sha256:sha(bytes)});return bytes};
  const record=check=>{manifest.checks.push(check);flush();console.log(JSON.stringify({kind:check.kind,name:check.name,result:check.result,...check.summary}))};
  const finish=async()=>{
    if(closing)return;closing=true;
    manifest.sourceAfterSha256=sha(fs.readFileSync(sourcePath));manifest.sourceUnchanged=manifest.sourceAfterSha256===manifest.source.sha256;
    if(!manifest.sourceUnchanged){manifest.errors.push({kind:'source-changed-during-run'});manifest.result='FAIL'}
    if(chrome){let timer;try{await Promise.race([send('Browser.close'),new Promise(resolve=>{timer=setTimeout(resolve,4000)})])}catch{}finally{clearTimeout(timer);if(chrome.exitCode===null&&chrome.signalCode===null)chrome.kill('SIGKILL')}}
    server.closeAllConnections();await new Promise(resolve=>server.close(resolve));flush();
  };
  try{
    await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve)});origin='http://127.0.0.1:'+server.address().port;manifest.origin=origin;
    const profile=fs.mkdtempSync(path.join(out,'isolated-profile-'));
    chrome=spawn(chromePath,['--headless','--no-sandbox','--remote-debugging-pipe','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync','--disable-extensions','--use-gl=angle','--use-angle=metal','--proxy-server=http://127.0.0.1:9','--proxy-bypass-list=127.0.0.1','--user-data-dir='+profile],{stdio:['ignore','ignore','pipe','pipe','pipe']});
    chrome.stderr.pipe(fs.createWriteStream(path.join(out,'chrome.log')));
    chrome.stdio[4].on('data',chunk=>{buffer+=chunk.toString();let n;while((n=buffer.indexOf('\0'))>=0){const item=buffer.slice(0,n);buffer=buffer.slice(n+1);if(item)receive(JSON.parse(item))}});
    chrome.on('exit',(code,signal)=>{for(const p of pending.values()){clearTimeout(p.timer);p.reject(Error('Chrome exited '+code+' '+signal))}pending.clear()});
    manifest.runtime.browser=await send('Browser.getVersion');flush();
    return{out,manifest,send,evaluate,raf,key,reset,open,resize,motion,close,capture,record,finish,flush};
  }catch(error){manifest.result='ERROR';manifest.failure=error.stack;flush();if(chrome)chrome.kill();server.close();throw error}
}
""",  # noqa: E501 (embedded browser fixture)
    "run.mjs": r"""import fs from 'node:fs';
import path from 'node:path';
import {createBrowser,ROOT,SOURCE,BASELINE,REQUIREMENTS} from './lib.mjs';
import {performanceChecks} from './performance.mjs';
import {behaviorChecks} from './behavior.mjs';
import {contrastChecks} from './contrast.mjs';
import {historicalGeometryChecks} from './historical.mjs';
import {choreographyChecks} from './choreography.mjs';
import {screenInteractionChecks} from './screen-interactions.mjs';

const args=process.argv.slice(2),options={label:'candidate',source:SOURCE,baseline:BASELINE,checks:'performance,behavior,historical,choreography,screens,contrast',duration:30000,screensRequired:false,baselineOnly:false};
for(let i=0;i<args.length;i++){
  const key=args[i];
  if(key==='--baseline-only')options.baselineOnly=true;
  else if(key==='--screens-required')options.screensRequired=true;
  else if(key==='--diagnostic')options.diagnostic=true;
  else if(key==='--contrast-probe')options.contrastProbe=true;
  else if(key==='--contrast-phone-probe')options.contrastPhoneProbe=true;
  else if(['--label','--source','--baseline','--checks','--out','--duration-ms'].includes(key)){
    const value=args[++i];if(value===undefined)throw Error('Missing value for '+key);
    options[key==='--duration-ms'?'duration':key.slice(2)]=key==='--duration-ms'?Number(value):value;
  }else throw Error('Unknown option '+key);
}
if(options.duration!==REQUIREMENTS.performanceDurationMs&&!options.diagnostic)throw Error('A non-30-second sample requires --diagnostic and cannot certify PASS');
if((options.contrastProbe||options.contrastPhoneProbe)&&!options.diagnostic)throw Error('A targeted contrast probe requires --diagnostic and cannot certify PASS');
if(!Number.isFinite(options.duration)||options.duration<1000)throw Error('Invalid observation duration');
if(!/^[a-zA-Z0-9_-]+$/.test(options.label))throw Error('Use a simple artifact label');
const checks=options.checks.split(',');for(const c of checks)if(!['performance','behavior','historical','choreography','screens','contrast'].includes(c))throw Error('Unknown check '+c);
options.out=options.out||path.join(ROOT,'runs',options.label);
if(fs.existsSync(path.join(options.out,'manifest.json')))throw Error('Artifact label already exists; use a new label to preserve evidence');
let b;const failures=[];
const watchdog=setTimeout(()=>{if(!b)process.exit(1);b.manifest.result='FAIL';b.manifest.failure='Station harness exceeded the 840-second bound';b.manifest.errors.push({kind:'watchdog',seconds:840});b.finish().finally(()=>process.exit(1))},840000);
try{
  b=await createBrowser(options);
  for(const name of checks){
    try{
      if(name==='performance')await performanceChecks(b,options);
      if(name==='behavior')await behaviorChecks(b,options);
      if(name==='contrast')await contrastChecks(b,options);
      if(name==='historical')await historicalGeometryChecks(b,options);
      if(name==='choreography')await choreographyChecks(b,options);
      if(name==='screens'&&options.screensRequired)await screenInteractionChecks(b,options);
    }catch(error){failures.push({name,error:error.stack});b.record({kind:'suite-failure',name,result:'FAIL',failure:error.stack})}
  }
  b.manifest.failures=failures;
  b.manifest.network={externalRequests:b.manifest.requests.filter(x=>!x.url.startsWith(b.manifest.origin+'/')).length,localPaths:[...new Set(b.manifest.requests.map(x=>x.path.split('?')[0]))].sort()};
  b.manifest.result=failures.length||b.manifest.errors.length?'FAIL':options.diagnostic?'DIAGNOSTIC':options.baselineOnly?'BASELINE':'PASS';
  b.manifest.selectedChecks=checks;b.manifest.screensRequired=options.screensRequired;b.manifest.certifiedDuration=options.duration===30000&&!options.diagnostic;
}finally{clearTimeout(watchdog);if(b)await b.finish()}
console.log(JSON.stringify({result:b.manifest.result,manifest:path.join(b.out,'manifest.json'),failures:failures.map(x=>x.name),pageErrors:b.manifest.errors.length,checks:b.manifest.checks.length,sourceSha256:b.manifest.source.sha256}));
if(b.manifest.result==='FAIL')process.exitCode=1;
""",  # noqa: E501 (embedded browser fixture)
    "performance.mjs": r"""import assert from 'node:assert/strict';
import {pause,stats,REQUIREMENTS} from './lib.mjs';

export async function performanceChecks(b,{baselineOnly=false,duration=30000}={}){
  const samples=[];
  const plan=baselineOnly?[['baseline',1440,900],['baseline',400,700]]:[['baseline',400,700],['candidate',400,700],['candidate',1440,900]];
  for(const[variant,width,height]of plan){
    const page=await b.open(width,height,{variant,at:'19:41:20',speed:2,context:'performance'});
    try{
      await pause(1000);const renderer=await b.evaluate(page.s,'__stationTest.renderer()');
      assert(renderer.webgl2&&renderer.gpuTimer,'A real WebGL2 GPU timer is required: '+JSON.stringify(renderer));
      assert(renderer.renderer.includes('Metal'),'The station gate requires Chromium on Metal: '+renderer.renderer);
      const requestStart=b.manifest.requests.filter(x=>x.targetId===page.targetId).length;
      const before=await b.send('Performance.getMetrics',{},page.s);
      const result=await b.evaluate(page.s,`new Promise(resolve=>{__stationTest.costStart();__stationTest.controls.setPaused(false);const start=performance.now(),clockStart=__stationTest.state().clock,frames=[];let last;function sample(t){if(last!==undefined)frames.push(t-last);last=t;if(t-start>=${duration}){__stationTest.controls.setPaused(true);__stationTest.costStop();resolve({elapsed:t-start,clockStart,clockEnd:__stationTest.state().clock,frames,state:__stationTest.state()})}else requestAnimationFrame(sample)}requestAnimationFrame(sample)})`);
      for(let i=0;i<60;i++){const pending=await b.evaluate(page.s,'__stationTest.costResult().pending');if(!pending)break;await pause(50)}
      const cost=await b.evaluate(page.s,'__stationTest.costResult()'),after=await b.send('Performance.getMetrics',{},page.s),old=Object.fromEntries(before.metrics.map(x=>[x.name,x.value]));
      const networkDuringSample=b.manifest.requests.filter(x=>x.targetId===page.targetId).slice(requestStart);
      const row={kind:'performance',name:variant+'-'+width,result:'MEASURED',variant,width,height,duration,renderer,...result,gpu:stats(cost.gpu),cpuRender:stats(cost.cpu),raf:stats(result.frames),gpuSamples:cost.gpu,cpuSamples:cost.cpu,invalidGpuQueries:cost.invalid,pendingGpuQueries:cost.pending,networkDuringSample,cpuMetrics:Object.fromEntries(after.metrics.filter(x=>x.name.endsWith('Duration')).map(x=>[x.name,x.value-(old[x.name]||0)]))};
      row.summary={variant,width,gpuMean:row.gpu.mean,gpuP95:row.gpu.p95,rafMean:row.raf.mean,rafP95:row.raf.p95,gpuSamples:row.gpu.count};
      samples.push(row);b.record(row);
      assert.equal(cost.invalid,0,'Disjoint GPU queries make the sample invalid');assert.equal(cost.pending,0,'GPU queries did not drain');assert.equal(cost.gpu.length,cost.cpu.length,'Some rendered frames lack GPU measurements');
      assert(cost.gpu.length>=duration/100,'Too few real rendered frames');assert(result.elapsed>=duration);
      assert(Math.abs((result.clockEnd-result.clockStart)-result.elapsed*2)<250,'Replay did not advance at x2');
      assert.equal(networkDuringSample.length,0,'New network activity during replay');
    }finally{await b.close(page)}
  }
  if(!baselineOnly&&duration===REQUIREMENTS.performanceDurationMs){
    const desktop=samples.find(x=>x.variant==='candidate'&&x.width===1440),phone=samples.find(x=>x.variant==='candidate'&&x.width===400),baseline=samples.find(x=>x.variant==='baseline'&&x.width===400);
    const failures=[];
    if(desktop.gpu.mean>10)failures.push('Desktop GPU mean '+desktop.gpu.mean+' > 10 ms');
    if(desktop.gpu.p95>12)failures.push('Desktop GPU P95 '+desktop.gpu.p95+' > 12 ms');
    if(phone.gpu.mean>baseline.gpu.mean)failures.push('Phone GPU mean '+phone.gpu.mean+' > paired baseline '+baseline.gpu.mean);
    if(phone.gpu.p95>baseline.gpu.p95)failures.push('Phone GPU P95 '+phone.gpu.p95+' > paired baseline '+baseline.gpu.p95);
    b.record({kind:'performance-budget',name:'desktop-and-paired-phone',result:failures.length?'FAIL':'PASS',failures,summary:{desktopMean:desktop.gpu.mean,desktopP95:desktop.gpu.p95,phoneMean:phone.gpu.mean,phoneP95:phone.gpu.p95,baselinePhoneMean:baseline.gpu.mean,baselinePhoneP95:baseline.gpu.p95}});
    assert.equal(failures.length,0,failures.join('\n'));
  }
  return samples;
}
""",  # noqa: E501 (embedded browser fixture)
    "behavior.mjs": r"""import assert from 'node:assert/strict';
import {pause,REQUIREMENTS} from './lib.mjs';
import {png} from './png.mjs';

const ROOM_IDS=['bridge','workshop','review','airlock','archive','dock','engine'];
const START=Date.parse('2026-10-08T19:45:00-07:00');
const CALM_SETTLE_MS=2000;
const calmWordsProgram=`({clock:__stationTest.state().clock,rooms:[...document.querySelectorAll('#labels .chip-room')].map(e=>({id:__stationTest.roomId(e),state:e.querySelector('.state')?.textContent,aria:e.getAttribute('aria-label')})),wall:document.querySelector('#wall').textContent})`;
const geometry=`(()=>{const chips=Object.entries(roomObjs).map(([id,o])=>{const e=o.chipEl,r=e.getBoundingClientRect();return{id,text:e.textContent,left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height,visible:__stationTest.visible(e)}});const overlaps=[];for(let i=0;i<chips.length;i++)for(let j=i+1;j<chips.length;j++){const a=chips[i],b=chips[j],w=Math.min(a.right,b.right)-Math.max(a.left,b.left),h=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);if(w>0&&h>0)overlaps.push({a:a.id,b:b.id,width:w,height:h})}return{chips,overlaps}})()`;
// The fixture hook supplies identities while geometry always comes from DOM.
const geometryProgram=geometry.replace('Object.entries(roomObjs).map(([id,o])=>{const e=o.chipEl',"[...document.querySelectorAll('#labels .chip-room')].map(e=>{const id=__stationTest.roomId(e)");
const focusProgram=`(()=>{const e=document.activeElement,s=getComputedStyle(e),r=e.getBoundingClientRect(),top=document.querySelector('.hud.top').getBoundingClientRect(),bottom=document.querySelector('.hud.bottom').getBoundingClientRect();const hit=b=>Math.min(r.right,b.right)>Math.max(r.left,b.left)&&Math.min(r.bottom,b.bottom)>Math.max(r.top,b.top);return{id:__stationTest.roomId(e)||e.id||e.tagName,chip:e.matches('.chip-room'),ring:[s.outlineWidth,s.outlineStyle,s.outlineColor,s.outlineOffset],rect:{left:r.left,top:r.top,right:r.right,bottom:r.bottom},inViewport:r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight,underHud:e.matches('.chip-room')&&(hit(top)||hit(bottom)),hit:e.contains(document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2))}})()`;
const focusInventoryProgram=`(()=>[...document.querySelectorAll('*')].filter(e=>e.tabIndex>=0&&!e.matches(':disabled')&&!e.closest('[inert]')&&__stationTest.visible(e)&&e.getClientRects().length>0).map(e=>({id:__stationTest.roomId(e)||e.id||e.tagName,tag:e.tagName,role:e.getAttribute('role'),tabIndex:e.tabIndex})))()`;
const pixelDifference=(a,b)=>{const x=png(a),y=png(b);assert.equal(x.w,y.w);assert.equal(x.h,y.h);let count=0;for(let row=0;row<x.h;row++)for(let col=0;col<x.w;col++)if(x.pixel(col,row).some((v,i)=>v!==y.pixel(col,row)[i]))count++;return count};

async function screenParity(b,page,id,required){
  const screens=await b.evaluate(page.s,'__stationTest.screens()'),rows=await b.evaluate(page.s,'__stationTest.paneRows()');
  if(page.width<=720){assert(screens.every(x=>!x.visible),'Screens must be hidden on the phone');return{room:id,hiddenOnPhone:true,screens}}
  if(!required)return{room:id,screens,required:false};
  const matches=screens.filter(x=>x.room===id&&x.visible);
  assert(matches.length>0,'No visible screen for followed room '+id);
  for(const screen of matches)assert.deepEqual(screen.rows,rows,'Screen rows differ from the actual pane for '+id);
  const outsideRows=await b.evaluate(page.s,`(()=>{const all=[];for(const screen of document.querySelectorAll('[data-station-screen],.logic-screen')){if(!__stationTest.visible(screen))continue;const walker=document.createTreeWalker(screen,NodeFilter.SHOW_TEXT);let n;while(n=walker.nextNode())if(n.textContent.trim()&&!n.parentElement.closest('[data-station-rows],.console-rows'))all.push(n.textContent.trim())}return all})()`);
  assert.deepEqual(outsideRows,[],'In-world screens must show rows only, without duplicate room labels');
  return{room:id,screens,rows,parity:true,rowsOnly:true};
}

async function reducedPair(b,page,state){
  await b.reset(page.s);if(state==='follow'){await b.key(page.s,'2');await pause(550)}
  const beforeState=await b.evaluate(page.s,'__stationTest.state()');assert(beforeState.reduced&&beforeState.paused);
  const name='motion/'+page.width+'-'+state;
  const before=await b.capture(page.s,name+'-before');await pause(4000);const after=await b.capture(page.s,name+'-after');
  const changedPixels=pixelDifference(before,after),afterState=await b.evaluate(page.s,'__stationTest.state()');
  b.record({kind:'reduced-motion',name:page.width+'-'+state,result:changedPixels?'FAIL':'PASS',seconds:4,changedPixels,beforeState,afterState,summary:{width:page.width,state,changedPixels}});
  assert.equal(changedPixels,0,'Reduced whole-stage pixels changed at '+page.width+' '+state);
  if(beforeState.diagnostics?.choreography)assert.deepEqual(afterState.diagnostics.choreography,beforeState.diagnostics.choreography,'Reduced choreography clocks, positions or props changed at '+page.width+' '+state);
  if(beforeState.diagnostics?.logic)assert.deepEqual(afterState.diagnostics.logic,beforeState.diagnostics.logic,'Reduced logic-screen clocks, positions or rows changed at '+page.width+' '+state);
}

export async function behaviorChecks(b,{screensRequired=false}={}){
  const failures=[];let focusStops=0;
  for(const[width,height]of [[400,700],[800,600],[1440,900]])for(const reduced of [false,true]){
    const name=width+(reduced?'-reduced':''),page=await b.open(width,height,{reduced,context:'behavior'});let calmCapture,calmWords;
    try{
      const g=await b.evaluate(page.s,geometryProgram);
      const oversized=g.chips.filter(x=>x.width>215.01||x.height>57.01);
      const invisible=g.chips.filter(x=>!x.visible||x.width<=0||x.height<=0);
      const outOfBounds=g.chips.filter(x=>x.left<0||x.right>width||x.top<0||x.bottom>height);
      b.record({kind:'chip-geometry',name,result:g.overlaps.length||oversized.length||invisible.length||outOfBounds.length?'FAIL':'PASS',...g,oversized,invisible,outOfBounds,summary:{width,reduced,overlaps:g.overlaps.length,oversized:oversized.length,invisible:invisible.length,outOfBounds:outOfBounds.length}});
      assert.deepEqual(g.chips.map(x=>x.id).sort(),[...ROOM_IDS].sort());
      assert.equal(invisible.length,0,'Chip visibility changed: '+JSON.stringify(invisible));
      assert.equal(g.overlaps.length,0,JSON.stringify(g.overlaps));
      assert.equal(oversized.length,0,'Chip width/height budget changed: '+JSON.stringify({limits:{width:215.01,height:57.01},oversized,geometry:g}));
      assert.equal(outOfBounds.length,0,'Original chips escaped the viewport: '+JSON.stringify(outOfBounds));
      await b.capture(page.s,'candidate/'+name+'-deck');
      const inventory=await b.evaluate(page.s,focusInventoryProgram),expected=[...ROOM_IDS,'pause','trayopen'].sort(),actual=inventory.map(x=>x.id).sort();
      b.record({kind:'focus-inventory',name,result:JSON.stringify(actual)===JSON.stringify(expected)?'PASS':'FAIL',inventory,expected,summary:{width,reduced,eligibleStops:inventory.length}});
      assert.deepEqual(actual,expected,'The stage has additional or missing sequential keyboard stops: '+JSON.stringify(inventory));
      const stops=[];
      for(let i=0;i<9;i++){await b.key(page.s,'Tab');await pause(180);await b.raf(page.s);const f=await b.evaluate(page.s,focusProgram);stops.push(f);assert.deepEqual(f.ring,['2px','solid','rgb(57, 208, 255)','-2px']);assert(f.inViewport&&f.hit&&!f.underHud,JSON.stringify(f))}
      assert.deepEqual(stops.map(x=>x.id).sort(),[...ROOM_IDS,'pause','trayopen'].sort());focusStops+=stops.length;
      b.record({kind:'focus',name,result:'PASS',stops,summary:{width,reduced,stops:stops.length}});
      for(let i=0;i<9&&!await b.evaluate(page.s,"document.activeElement.matches('.chip-room')");i++)await b.key(page.s,'Tab');
      const selected=await b.evaluate(page.s,'__stationTest.roomId(document.activeElement)');assert(selected);
      await b.key(page.s,'Enter');await pause(550);let state=await b.evaluate(page.s,'__stationTest.state()');assert.equal(state.following,selected);assert(await b.evaluate(page.s,"!document.querySelector('#pane').hidden"));
      await b.key(page.s,'Escape');await pause(550);state=await b.evaluate(page.s,'__stationTest.state()');assert(!state.following&&!state.paneOpen);assert.equal(await b.evaluate(page.s,'__stationTest.roomId(document.activeElement)'),selected);
      await b.key(page.s,'a');await pause(300);assert((await b.evaluate(page.s,'__stationTest.state()')).paneOpen);
      await b.key(page.s,'Escape');await pause(300);assert(!(await b.evaluate(page.s,'__stationTest.state()')).paneOpen);
      await b.key(page.s,'p');assert(!(await b.evaluate(page.s,'__stationTest.state()')).paused);await pause(100);await b.key(page.s,'p');assert((await b.evaluate(page.s,'__stationTest.state()')).paused);
      await b.reset(page.s);assert.equal((await b.evaluate(page.s,'__stationTest.state()')).clock,START);
      const parity=[];
      for(let i=0;i<ROOM_IDS.length;i++){await b.key(page.s,String(i+1));await pause(550);assert.equal((await b.evaluate(page.s,'__stationTest.state()')).following,ROOM_IDS[i]);parity.push(await screenParity(b,page,ROOM_IDS[i],screensRequired))}
      await b.key(page.s,'Escape');await pause(550);
      b.record({kind:'keyboard-and-screens',name,result:'PASS',keys:['Enter','Escape','a','p','r','1','2','3','4','5','6','7'],parity,summary:{width,reduced,followedRooms:7}});
      if(reduced){await reducedPair(b,page,'deck');await reducedPair(b,page,'follow');await b.key(page.s,'Escape');await pause(50)}
      await b.reset(page.s);await pause(CALM_SETTLE_MS);await b.evaluate(page.s,'document.activeElement?.blur()');await b.key(page.s,'c');await pause(350);
      const calm=await b.evaluate(page.s,`({state:__stationTest.state(),stage:getComputedStyle(document.querySelector('#stage')).display,labels:getComputedStyle(document.querySelector('#labels')).display,rooms:document.querySelectorAll('#wallgrid>.room').length,overflow:document.documentElement.scrollWidth-innerWidth,screens:__stationTest.screens()})`);
      assert(calm.state.calm&&calm.stage==='none'&&calm.labels==='none');assert.equal(calm.rooms,7);assert.equal(calm.overflow,0);assert(calm.screens.every(x=>!x.visible));
      const renderCalls=calm.state.renderCalls;await pause(350);assert.equal((await b.evaluate(page.s,'__stationTest.state()')).renderCalls,renderCalls,'Calm still rendered the stage');
      calmCapture=await b.capture(page.s,'candidate/'+name+'-calm');
      calmWords=await b.evaluate(page.s,calmWordsProgram);
      b.record({kind:'calm',name,result:'PASS',...calm,words:calmWords,settleMsAfterReset:CALM_SETTLE_MS,summary:{width,reduced,rooms:calm.rooms,overflow:calm.overflow,renderCallsDuringCalm:0}});
      await b.key(page.s,'c');assert(!(await b.evaluate(page.s,'__stationTest.state()')).calm);
    }catch(error){failures.push({name,error:error.stack});b.record({kind:'behavior-failure',name,result:'FAIL',failure:error.stack})}finally{await b.close(page)}
    if(calmCapture){
      const reference=await b.open(width,height,{variant:'baseline',reduced,context:'calm-reference'});
      try{
        await pause(CALM_SETTLE_MS);await b.capture(reference.s,'baseline/'+name+'-deck');await b.key(reference.s,'c');await pause(350);const baseline=await b.capture(reference.s,'baseline/'+name+'-calm'),changedPixels=pixelDifference(baseline,calmCapture),baselineWords=await b.evaluate(reference.s,calmWordsProgram);
        b.record({kind:'calm-baseline-pixels',name,result:changedPixels?'FAIL':'PASS',changedPixels,settleMsAfterReset:CALM_SETTLE_MS,candidateWords:calmWords,baselineWords,summary:{width,reduced,changedPixels}});assert.deepEqual(calmWords,baselineWords,'Calm words differ from 9c360af');assert.equal(changedPixels,0,'Calm differs from 9c360af');
      }catch(error){failures.push({name:name+'-calm-reference',error:error.stack})}finally{await b.close(reference)}
    }
  }
  b.record({kind:'focus-total',name:'all-sizes-and-motion-preferences',result:focusStops===54?'PASS':'FAIL',focusStops,summary:{focusStops,required:REQUIREMENTS.focusStops}});
  assert.equal(focusStops,54,JSON.stringify(failures));assert.equal(failures.length,0,JSON.stringify(failures));
}
""",  # noqa: E501 (embedded browser fixture)
    "historical.mjs": r"""import assert from 'node:assert/strict';
const ROOM_IDS=['bridge','workshop','review','airlock','archive','dock','engine'];

export async function historicalGeometryChecks(b){
  const failures=[];
  for(const[width,height]of [[400,700],[800,600],[1440,900]])for(const reduced of [false,true]){
    const name=width+(reduced?'-reduced':''),page=await b.open(width,height,{reduced,at:'19:52:00',speed:1,context:'historical-geometry'});
    try{
      const geometry=await b.evaluate(page.s,`(()=>{const chips=[...document.querySelectorAll('#labels .chip-room')].map(e=>{const r=e.getBoundingClientRect();return{id:__stationTest.roomId(e),text:e.textContent,aria:e.getAttribute('aria-label'),visible:__stationTest.visible(e),left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height}}),overlaps=[];for(let i=0;i<chips.length;i++)for(let j=i+1;j<chips.length;j++){const a=chips[i],b=chips[j],width=Math.min(a.right,b.right)-Math.max(a.left,b.left),height=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);if(width>0&&height>0)overlaps.push({a:a.id,b:b.id,width,height})}return{clock:__stationTest.state().clock,chips,overlaps}})()`);
      const oversized=geometry.chips.filter(x=>x.width>215.01||x.height>57.01),invisible=geometry.chips.filter(x=>!x.visible||x.width<=0||x.height<=0);
      const outOfBounds=geometry.chips.filter(x=>x.left<0||x.right>width||x.top<0||x.bottom>height);
      b.record({kind:'historical-chip-geometry',name,result:geometry.overlaps.length||oversized.length||invisible.length||outOfBounds.length?'FAIL':'PASS',...geometry,oversized,invisible,outOfBounds,summary:{width,reduced,at:'19:52:00',overlaps:geometry.overlaps.length,oversized:oversized.length,invisible:invisible.length,outOfBounds:outOfBounds.length}});
      assert.equal(geometry.clock,Date.parse('2026-10-08T19:52:00-07:00'));
      assert.deepEqual(geometry.chips.map(x=>x.id).sort(),[...ROOM_IDS].sort());
      assert.equal(geometry.overlaps.length,0,'Historical chip overlap: '+JSON.stringify(geometry));
      assert.equal(oversized.length,0,'Historical chip size budget changed: '+JSON.stringify(geometry));
      assert.equal(invisible.length,0,'Historical chip visibility changed: '+JSON.stringify(geometry));
      assert.equal(outOfBounds.length,0,'Historical chips escaped the viewport: '+JSON.stringify(geometry));
    }catch(error){failures.push({name,error:error.stack});await b.capture(page.s,'historical/'+name+'-failure');b.record({kind:'historical-geometry-failure',name,result:'FAIL',failure:error.stack})}finally{await b.close(page)}
  }
  assert.equal(failures.length,0,JSON.stringify(failures));
}
""",  # noqa: E501 (embedded browser fixture)
    "choreography.mjs": r"""import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {pause} from './lib.mjs';

const BUILDER='3f9e21aa-7b02-4c7e-9d1f-2e6a0b5fc0d1';
const DEPARTING='0199c2e4-6a1b-7d3e-8f2a-b7a1c3d5e6f0';
const distance=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const emission=m=>(.2126*m.color[0]+.7152*m.color[1]+.0722*m.color[2])*m.intensity;
function rayBox(origin,target,box){let near=-Infinity,far=Infinity;for(let i=0;i<3;i++){const d=target[i]-origin[i];if(Math.abs(d)<1e-12){if(origin[i]<box.min[i]||origin[i]>box.max[i])return null;continue}const a=(box.min[i]-origin[i])/d,b=(box.max[i]-origin[i])/d;near=Math.max(near,Math.min(a,b));far=Math.min(far,Math.max(a,b));if(near>far)return null}const hit=near>=0?near:far;return hit>=0&&hit<=1?hit*distance(origin,target):null}
const progressOn=(p,a,b)=>{const dx=b[0]-a[0],dz=b[2]-a[2],length=dx*dx+dz*dz;if(length<1e-12)return{u:0,error:Math.hypot(p[0]-a[0],p[2]-a[2])};const u=((p[0]-a[0])*dx+(p[2]-a[2])*dz)/length;return{u,error:Math.hypot(p[0]-a[0]-u*dx,p[2]-a[2]-u*dz)}};

async function sample(b,page,milliseconds,{crewId=null,props=false,completeRoute=null}={}){
  return b.evaluate(page.s,`new Promise((resolve,reject)=>{
    const frames=[],start=performance.now();let routeDeadline=null;
    __stationTest.controls.setPaused(false);
    function read(t){try{const x=__stationTest.observe(),c=x.diagnostics?.choreography;if(!c)throw Error('Missing real choreography diagnostics');const crew=${JSON.stringify(crewId)}?c.crew.find(p=>p.id===${JSON.stringify(crewId)})||null:null;if(routeDeadline===null&&${JSON.stringify(completeRoute)}&&crew?.routeDirection===${JSON.stringify(completeRoute)})routeDeadline=t-start+(crew.route.length-1)*c.legDuration-(c.motionClock-crew.routeStartedAt)+500;frames.push({elapsed:t-start,clock:x.clock,motionClock:c.motionClock,hydrated:x.diagnostics.hydrated,crew,departures:c.departures,props:${props}?c.props:null,rooms:${props}?x.rooms:null});if(t-start>=${milliseconds}||(routeDeadline!==null&&t-start>=routeDeadline)){__stationTest.controls.setPaused(true);resolve(frames)}else requestAnimationFrame(read)}catch(error){__stationTest.controls.setPaused(true);reject(error)}}requestAnimationFrame(read)
  })`);
}

function verifyRoute(frames,id,direction,{partial=false}={}){
  const live=frames.filter(f=>f.crew?.routeDirection===direction),first=live[0]?.crew;
  assert(first&&first.id===id,'No real '+direction+' trajectory was observed');
  const route=first.route;assert(route.length>=(partial?2:4),'Expected a route through multiple room boundaries');
  const required=direction==='entry'?['dock','concourse',first.room+'-door',first.room+'-post']:[first.room+'-post',first.room+'-door','concourse','dock'];
  const names=route.map(x=>x.name),indices=required.map(name=>names.indexOf(name));
  if(!partial)assert(indices.every(i=>i>=0)&&indices.every((n,i)=>i===0||n>indices[i-1]),'Route did not traverse dock, concourse, door and seat in order: '+names);
  for(let i=1;i<route.length;i++)assert(distance(route[i-1].position,route[i].position)<=3.00001,'Route leg exceeds the 3-world-unit walking limit');
  const observed=[];
  for(let index=0;index<route.length-1;index++){
    const samples=live.filter(f=>f.crew.activeLeg?.index===index);assert(samples.length>=3,'No painted movement evidence for route leg '+index);
    const a=route[index].position,z=route[index+1].position,points=samples.map(f=>progressOn(f.crew.position,a,z));
    assert(points.every(p=>p.error<1e-5&&p.u>=-1e-5&&p.u<=1.00001),'Crew left the actual horizontal segment '+index);
    assert(samples.every(f=>f.crew.position[1]>=Math.min(a[1],z[1])-.001&&f.crew.position[1]<=Math.max(a[1],z[1])+.04),'Crew feet escaped the floor-bob envelope');
    assert(points.at(-1).u-points[0].u>.5,'Actual position did not advance across leg '+index);
    assert(points.every((p,i)=>!i||p.u+1e-5>=points[i-1].u),'Actual route position reversed within a leg');
    observed.push({index,from:route[index].name,to:route[index+1].name,frames:samples.length,first:points[0].u,last:points.at(-1).u,maxSegmentError:Math.max(...points.map(p=>p.error))});
  }
  const legOrder=live.map(f=>f.crew.activeLeg?.index).filter((x,i,a)=>i===0||x!==a[i-1]);assert.deepEqual(legOrder,route.slice(1).map((_,i)=>i),'Observed painted route leg order changed');
  if(direction==='entry'){
    const settled=frames.find(f=>f.crew?.settled&&f.crew.routeDirection===null&&f.elapsed>live[0].elapsed);assert(settled,'Crew did not settle at the post');assert(distance(settled.crew.position,route.at(-1).position)<1e-6);assert.deepEqual(settled.crew.position,settled.crew.settledSeat);assert(!first.hydratedAtAttach,'A newly observed ledger arrival was marked historical');
  }else{
    if(!partial)assert(frames.some(f=>f.crew?.settled&&f.elapsed<live[0].elapsed),'Exit did not start from an occupied post');
    const departure=frames.flatMap(f=>f.departures).find(d=>d.id===id&&d.reason==='departed');assert(departure,'No actual departure/removal was observed');assert(distance(departure.position,route.at(-1).position)<1e-6);assert.equal(frames.at(-1).crew,null,'Departed crew remained in the scene');
  }
  return{route,observedLegs:observed,observedFrames:frames.length,movingFrames:live.length};
}

function sourceMatches(frame){
  assert(frame.props?.length===7,'Expected actual scene prop readings for all seven rooms');
  for(const p of frame.props){
    const room=frame.rooms.find(r=>r.id===p.room);assert(room&&p.source,'Missing original chip/source snapshot for '+p.room);
    assert.equal(p.source.state,room.state,'Scene props and original chip state disagree for '+p.room);
    assert(p.source.snapshotAt<=frame.clock&&frame.clock-p.source.snapshotAt<350,'Scene prop source snapshot is stale');
    const expected={working:Number(p.room==='workshop'&&p.source.rows.some(x=>x.word==='working')),transient:Number(p.room==='review'&&p.source.rows.some(x=>x.word==='transient')),refused:Number(p.room==='airlock'&&room.state.startsWith('refused ·')),open:Number(p.room==='archive'&&p.source.dispatch?.speaker==='kgme.sync'&&p.source.dispatch?.kind==='outcome')};
    assert.deepEqual(p.target,expected,'Scene targets do not encode the current room facts');
    if(p.room==='engine'){assert(p.actual.engine.length>0,'Engine material evidence is absent');assert(p.actual.engine.every(m=>m.intensity===0));assert.equal(p.actual.roomLight,0)}
  }
}

export async function choreographyChecks(b){
  const failures=[];
  async function check(name,body){try{await body()}catch(error){failures.push({name,error:error.stack});b.record({kind:'choreography-failure',name,result:'FAIL',failure:error.stack})}}
  await check('first-hydration',async()=>{
    const page=await b.open(1440,900,{at:'19:45:00',speed:1,context:'crew-hydration'});
    try{
      const first=await b.evaluate(page.s,'__stationTest.firstHydration()');assert(first?.diagnostics.hydrated&&first.diagnostics.choreography,'First completed hydration frame was not captured');
      const crew=first.diagnostics.choreography.crew,active=first.runStates.filter(r=>!r.fixture&&!r.closed),closed=first.runStates.filter(r=>!r.fixture&&r.closed);
      assert(active.length>=4&&closed.length>0,'Hydration fixture did not exercise active and closed runs');
      for(const run of active){const person=crew.find(p=>p.id===run.id);assert(person?.settled&&person.hydratedAtAttach,'Historical run walked on attachment: '+run.id);assert.equal(person.activeLeg,null);assert.deepEqual(person.route,[]);assert.deepEqual(person.position,person.settledSeat)}
      for(const run of closed)assert(!crew.some(p=>p.id===run.id),'Historical closed run remained in the scene: '+run.id);
      b.record({kind:'crew-hydration',name:'first-completed-frame',result:'PASS',observedFrames:1,first,summary:{activeRuns:active.length,closedRuns:closed.length,observedFrames:1}});
    }finally{await b.close(page)}
  });
  for(const{name,kind,id,at,direction}of [{name:'builder-to-workshop',kind:'crew-entrance',id:BUILDER,at:'19:41:29',direction:'entry'},{name:'dock-run-to-exit',kind:'crew-exit',id:DEPARTING,at:'19:50:30',direction:'exit'}])await check(name,async()=>{
    const page=await b.open(1440,900,{at,speed:1,context:kind});
    try{const frames=await sample(b,page,20000,{crewId:id,completeRoute:direction}),evidence=verifyRoute(frames,id,direction);b.record({kind,name,result:'PASS',id,at,...evidence,frames,summary:{observedFrames:evidence.observedFrames,movingFrames:evidence.movingFrames,legs:evidence.observedLegs.length,seconds:frames.at(-1).elapsed/1000}})}finally{await b.close(page)}
  });
  await check('sync-turns-back-mid-arrival',async()=>{
    const id='01M4F8PZ2QD0V7H2N0S4T9XK2QD',page=await b.open(1440,900,{at:'19:42:40',speed:1,context:'crew-reversal'});
    try{
      const frames=await sample(b,page,20000,{crewId:id,completeRoute:'exit'}),entering=frames.filter(f=>f.crew?.routeDirection==='entry'),leaving=frames.filter(f=>f.crew?.routeDirection==='exit');assert(entering.length>=3&&leaving.length>=3,'The sync ledger did not produce an observed arrival and reversal');
      assert(!frames.some(f=>f.crew?.settled),'The short-lived sync incorrectly visited its unvisited seat');
      const entryRoute=entering[0].crew.route,exitRoute=leaving[0].crew.route;assert.equal(exitRoute[0].name,'turnaround');assert.equal(exitRoute.at(-1).name,'dock');
      const reversedIndices=exitRoute.slice(1).map(p=>entryRoute.findIndex(x=>x.name===p.name&&distance(x.position,p.position)<1e-5));assert(reversedIndices.every(i=>i>=0));assert(reversedIndices.every((n,i)=>!i||n===reversedIndices[i-1]-1));assert.equal(reversedIndices.at(-1),0);
      assert(reversedIndices[0]<=Math.max(...entering.map(f=>f.crew.activeLeg.index))+1,'Exit teleported to an unvisited inbound waypoint');
      const evidence=verifyRoute(frames,id,'exit',{partial:true});b.record({kind:'crew-reversal',name:'short-lived-sync',result:'PASS',...evidence,entryRoute,exitRoute,reversedIndices,frames,summary:{observedFrames:frames.length,inboundFrames:entering.length,outboundFrames:leaving.length,seconds:frames.at(-1).elapsed/1000}});
    }finally{await b.close(page)}
  });
  await check('review-follow-solid-occlusion',async()=>{
    const page=await b.open(1440,900,{at:'19:45:00',speed:1,context:'crew-occlusion'});
    try{
      const before=await b.evaluate(page.s,'__stationTest.observe().rooms');await b.key(page.s,'3');await pause(600);
      const observed=await b.evaluate(page.s,`({state:__stationTest.observe(),dom:[...document.querySelectorAll('.crew[data-crew-id]')].map(e=>({id:e.dataset.crewId,room:e.dataset.room,display:getComputedStyle(e).display,visibility:getComputedStyle(e).visibility,visible:__stationTest.visible(e)}))})`),c=observed.state.diagnostics.choreography;
      const blockers=c.crew.filter(p=>p.room!=='review'&&p.sightline?.blocked),own=c.crew.filter(p=>p.room==='review');
      const raw={kind:'crew-occlusion-evidence',name:'review-follow',result:'OBSERVED',observedFrames:1,before,...observed,summary:{blockedOtherRoomCrew:blockers.length,followedRoomCrew:own.length}};b.record(raw);await b.capture(page.s,'choreography/review-follow');
      assert(blockers.length>0,'The Review follow did not exercise another bay behind solid geometry');assert(own.length>0,'No crew was present in the followed room');
      for(const person of blockers){const dom=observed.dom.find(x=>x.id===person.id);assert(dom&&!dom.visible&&dom.display==='none'&&dom.visibility==='hidden','Occluded crew still paints: '+person.id);assert(!person.paintVisible);const hit=rayBox(person.sightline.origin,person.sightline.target,person.sightline.blocker);assert(hit!==null&&hit<person.sightline.distance-.005,'Reported wall did not cross the camera-to-crew segment');assert(Math.abs(hit-person.sightline.blockerDistance)<1e-5)}
      assert(own.some(p=>p.paintVisible&&observed.dom.find(x=>x.id===p.id)?.visible),'The followed room lost all its crew');
      assert.deepEqual(observed.state.rooms,before,'Following changed the original room facts');await b.key(page.s,'Escape');await pause(600);assert.deepEqual(await b.evaluate(page.s,'__stationTest.observe().rooms'),before,'Returning changed the original room facts');b.record({kind:'crew-occlusion',name:'review-follow',result:'PASS',observedFrames:1,evidence:raw.name,summary:raw.summary});
    }finally{await b.close(page)}
  });
  await check('props-from-the-chip-snapshot',async()=>{
    const states=[];let observedFrames=0;
    for(const[at,duration]of [['19:40:00',0],['19:45:00',0],['19:42:01',4200],['19:42:40',4500]]){
      const page=await b.open(1440,900,{at,speed:1,context:'scene-props'});
      try{
        let frames;if(duration)frames=await sample(b,page,duration,{props:true});else{await pause(300);const x=await b.evaluate(page.s,'__stationTest.observe()');frames=[{clock:x.clock,props:x.diagnostics.choreography.props,rooms:x.rooms}]}
        states.push({at,frames});observedFrames+=frames.length;
      }finally{await b.close(page)}
    }
    const evidencePath=path.join(b.out,'choreography/scene-props-frames.json');fs.mkdirSync(path.dirname(evidencePath),{recursive:true});fs.writeFileSync(evidencePath,JSON.stringify({observedFrames,states},null,2)+'\n');b.record({kind:'scene-props-evidence',name:'raw-before-assertions',result:'OBSERVED',file:path.relative(b.out,evidencePath),observedFrames,summary:{observedFrames}});
    for(const state of states)state.frames.forEach(sourceMatches);
    const prop=(state,room)=>state.frames[0].props.find(p=>p.room===room),idle=prop(states[0],'workshop'),working=prop(states[1],'workshop'),review=prop(states[1],'review');
    assert.equal(idle.target.working,0);assert.equal(working.target.working,1);assert(idle.actual.bench.length&&working.actual.bench.length,'Workshop bench material is not observable');
    assert(working.actual.bench.some((m,i)=>emission(m)>emission(idle.actual.bench[i])),'Working state did not increase actual linear emissive luminance');
    assert.equal(review.target.transient,1);assert(review.actual.lectern.some(m=>emission(m)>0),'Transient state did not paint the real lectern');
    const refusal=states[2].frames.map(f=>f.props.find(p=>p.room==='airlock')),flashing=refusal.filter(p=>p.target.refused===1);
    assert(refusal[0].target.refused===0&&flashing.length>3&&refusal.at(-1).target.refused===0,'The real refusal event and expiry were not observed');
    assert(flashing.every(p=>p.actual.door.length>0),'Airlock door material evidence is absent');
    const pulse=flashing.map(p=>emission(p.actual.door[0]));assert(Math.max(...pulse)-Math.min(...pulse)>.05,'The actual door did not pulse on the refusal');
    const archive=states[3].frames.map(f=>f.props.find(p=>p.room==='archive'));assert.equal(archive[0].target.open,0);assert.equal(archive.at(-1).target.open,1);assert(archive.at(-1).actual.hingeY-archive[0].actual.hingeY>.5,'The actual archive hinge did not open on the sync outcome');
    b.record({kind:'scene-props',name:'same-snapshot-and-real-materials',result:'PASS',observedFrames,file:path.relative(b.out,evidencePath),emission:{idle:idle.actual.bench.map(emission),working:working.actual.bench.map(emission),transient:review.actual.lectern.map(emission),refusalMin:Math.min(...pulse),refusalMax:Math.max(...pulse)},summary:{observedFrames,rooms:7,refusalFrames:flashing.length,archiveAngleDelta:archive.at(-1).actual.hingeY-archive[0].actual.hingeY}});
  });
  assert.equal(failures.length,0,JSON.stringify(failures));
}
""",  # noqa: E501 (embedded browser fixture)
    "contrast.mjs": r"""import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {png as decodePNG,contrast as pixelContrast} from './png.mjs';
import {pause} from './lib.mjs';
import {screenViewport,screenScrollPositions,scrollScreen,requireScreenCoverage} from './screen-coverage.mjs';
import {compactContrastChecks} from './compact-contrast.mjs';
const measure=fs.readFileSync(new URL('./glyph-measure.js',import.meta.url),'utf8');
export async function contrastChecks(b,{screensRequired=false,baselineOnly=false,contrastProbe=false,contrastPhoneProbe=false}={}){
 const out=path.join(b.out,'contrast');fs.mkdirSync(out,{recursive:true});
 const manifest=b.manifest,evaluate=b.evaluate,raf=b.raf;
 const capture=(s,file)=>b.capture(s,'contrast/'+file.replace(/\.png$/,''));
 async function record(s,name,family='base'){
  await evaluate(s,'window.__freeze=true');await raf(s);console.log('START '+name);await capture(s,name+'-visual.png');const data=await evaluate(s,'__glyphCollect()');const shots={};for(const mode of ['background','foreground','white']){await evaluate(s,'__glyphMode('+JSON.stringify(mode)+')');await raf(s);await capture(s,name+'-'+mode+'.png');shots[mode]=decodePNG(fs.readFileSync(out+'/'+name+'-'+mode+'.png'));}
  await evaluate(s,'__glyphRestore()');const W=shots.white.w,H=shots.white.h,dpr=data.dpr;
  const opaque=new Uint8Array(W*H),core=new Uint8Array(W*H);for(let y=0;y<H;y++)for(let x=0;x<W;x++){const c=shots.white.pixel(x,y);opaque[y*W+x]=c[0]>=254&&c[1]>=254&&c[2]>=254?1:0;}for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){let valid=true;for(let dy=-1;dy<=1&&valid;dy++)for(let dx=-1;dx<=1;dx++)if(!opaque[(y+dy)*W+x+dx]){valid=false;break}core[y*W+x]=valid?1:0;}
  for(const n of data.nodes){const hits=new Map(n.hitRows);let min=Infinity,worst,points=0;for(const b of n.boxes)for(let y=Math.max(1,Math.ceil((b.top+1)*dpr));y<Math.min(H-1,Math.floor((b.bottom-1)*dpr));y++)for(let x=Math.max(1,Math.ceil((b.left+1)*dpr));x<Math.min(W-1,Math.floor((b.right-1)*dpr));x++){
   const spans=hits.get(Math.floor(y/dpr));if(!spans?.some(([lo,hi])=>x/dpr>=lo&&x/dpr<hi))continue;
   let valid=!!core[y*W+x];if(n.alpha<.999999){valid=true;for(let dy=-1;dy<=1&&valid;dy++)for(let dx=-1;dx<=1&&valid;dx++){const w=shots.white.pixel(x+dx,y+dy),b=shots.background.pixel(x+dx,y+dy);for(let c=0;c<3;c++)if((w[c]-b[c])/(255-b[c])<n.alpha-.01){valid=false;break}}}
   if(!valid)continue;const bkg=shots.background.pixel(x,y),fg=shots.foreground.pixel(x,y),ratio=pixelContrast(fg,bkg);points++;if(ratio<min){min=ratio;worst={x:x/dpr,y:y/dpr,foreground:fg,background:bkg,white:shots.white.pixel(x,y)}}
  }n.min=Number.isFinite(min)?min:null;n.points=points;n.worst=worst;n.ownedCells=n.hitRows.reduce((sum,[,spans])=>sum+spans.reduce((s,[a,b])=>s+b-a,0),0);n.method="1px stroke, 3x3 opaque core";}
  const thin=data.nodes.filter(n=>!n.disabled&&!n.points&&n.ownedCells>0);
  if(thin.length){const extra={};for(const mode of ['foreground','white']){await evaluate(s,'__glyphTargets('+JSON.stringify(thin.map(n=>n.id))+','+JSON.stringify(mode)+')');await raf(s);await capture(s,name+'-thin-'+mode+'.png');extra[mode]=decodePNG(fs.readFileSync(out+'/'+name+'-thin-'+mode+'.png'));}
   for(const n of thin){const hits=new Map(n.hitRows);let min=Infinity,worst,points=0;
    for(const b of n.boxes)for(let y=Math.max(1,Math.ceil((b.top+1)*dpr));y<Math.min(H-1,Math.floor((b.bottom-1)*dpr));y++)for(let x=Math.max(1,Math.ceil((b.left+1)*dpr));x<Math.min(W-1,Math.floor((b.right-1)*dpr));x++){
     if(!hits.get(Math.floor(y/dpr))?.some(([lo,hi])=>x/dpr>=lo&&x/dpr<hi))continue;let valid=true;
     for(let dy=-1;dy<=1&&valid;dy++)for(let dx=-1;dx<=1&&valid;dx++){const w=extra.white.pixel(x+dx,y+dy),b=shots.background.pixel(x+dx,y+dy);for(let c=0;c<3;c++)if(n.alpha>=.999999?w[c]<254:(w[c]-b[c])/(255-b[c])<n.alpha-.01){valid=false;break}}
     if(!valid)continue;const fg=extra.foreground.pixel(x,y),bg=shots.background.pixel(x,y),r=pixelContrast(fg,bg);points++;if(r<min){min=r;worst={x:x/dpr,y:y/dpr,foreground:fg,background:bg,white:extra.white.pixel(x,y)}}
    }n.min=Number.isFinite(min)?min:null;n.points=points;n.worst=worst;n.method='Targeted 2px stroke, same 3x3 opaque core';
   }
  }
  for(const n of thin.filter(n=>!n.points)){const check=await evaluate(s,'__glyphSwatch('+n.id+')');assert(!check.changed.length,'Dense fallback moved original ranges: '+n.text);await raf(s);const file=name+'-dense-'+n.id+'.png';await capture(s,file);const fgShot=decodePNG(fs.readFileSync(out+'/'+file));const whiteCheck=await evaluate(s,"__glyphSwatchMode('white')");assert(!whiteCheck.changed.length,'Dense white fallback moved original ranges: '+n.text);await raf(s);const whiteFile=name+'-dense-'+n.id+'-white.png';await capture(s,whiteFile);const whiteShot=decodePNG(fs.readFileSync(out+'/'+whiteFile));let min=Infinity,worst,points=0,changedPixels=0;const hits=new Map(n.hitRows);
   for(const b of n.boxes)for(let y=Math.max(1,Math.ceil(b.top*dpr));y<Math.min(H-1,Math.floor(b.bottom*dpr));y++)for(let x=Math.max(1,Math.ceil(b.left*dpr));x<Math.min(W-1,Math.floor(b.right*dpr));x++){
    const white=whiteShot.pixel(x,y),bg=shots.background.pixel(x,y);if(white.some((v,i)=>v!==bg[i]))changedPixels++;
    if(white.every((v,i)=>v===bg[i])||!hits.get(Math.floor(y/dpr))?.some(([lo,hi])=>x/dpr>=lo&&x/dpr<hi))continue;let valid=true;
    for(let dy=-1;dy<=1&&valid;dy++)for(let dx=-1;dx<=1&&valid;dx++){const w=whiteShot.pixel(x+dx,y+dy),bkg=shots.background.pixel(x+dx,y+dy);for(let c=0;c<3;c++)if(n.alpha>=.999999?w[c]<254:(w[c]-bkg[c])/(255-bkg[c])<n.alpha-.01){valid=false;break}}
    if(!valid)continue;const fg=fgShot.pixel(x,y),r=pixelContrast(fg,bg);points++;if(r<min){min=r;worst={x:x/dpr,y:y/dpr,foreground:fg,background:bg,white}}
   }n.min=Number.isFinite(min)?min:null;n.points=points;n.worst=worst;n.method='Paired dense swatch, 3x3 opaque white core, original node identity, all ranges invariant';n.denseWhiteChangedPixels=changedPixels;n.rangeChanges=check.changed;n.whiteRangeChanges=whiteCheck.changed;
   if(!points){
    const originalCheck=await evaluate(s,"__glyphSwatchMode('glyph-white')");assert(!originalCheck.changed.length,'Original white glyph proof moved ranges: '+n.text);await raf(s);const originalFile=name+'-original-white-'+n.id+'.png';await capture(s,originalFile);const originalShot=decodePNG(fs.readFileSync(out+'/'+originalFile));const visited=new Set();let originalChanged=0;
    for(const box of n.boxes)for(let y=Math.max(0,Math.floor(box.top*dpr));y<Math.min(H,Math.ceil(box.bottom*dpr));y++)for(let x=Math.max(0,Math.floor(box.left*dpr));x<Math.min(W,Math.ceil(box.right*dpr));x++){
     const index=y*W+x;if(visited.has(index))continue;visited.add(index);const w=originalShot.pixel(x,y),bg=shots.background.pixel(x,y);if(w.some((v,i)=>v!==bg[i]))originalChanged++;
    }
    n.originalPaintProof={method:'Per-original-node unstroked white glyph versus the same text-free background across every original Range device pixel',file:originalFile,background:name+'-background.png',sampledPixels:visited.size,changedPixels:originalChanged,rangeChanges:originalCheck.changed};
    if(visited.size>0&&originalChanged===0){n.provenUnpainted=true;n.exclusionReason='Original glyph paints zero pixels; a surviving Range or dense rectangle is not visible text';}
   }
   await evaluate(s,'__glyphUnswatch();__glyphRestore()');
  }
  await evaluate(s,'__glyphRestore()');for(const n of data.nodes)delete n.hitRows;
  const live=data.nodes.filter(n=>!n.disabled),measured=live.filter(n=>n.points);
  const row={kind:'contrast',caseFamily:family,name,measured:measured.length,excludedUnpainted:live.filter(n=>!n.points&&(!n.ownedCells||n.provenUnpainted)).map(n=>({text:n.text,key:n.semanticKey,boxes:n.boxes,...(n.provenUnpainted?{reason:n.exclusionReason,proof:n.originalPaintProof}:{})})),unmeasured:live.filter(n=>!n.points&&n.ownedCells>0&&!n.provenUnpainted).map(n=>({text:n.text,key:n.semanticKey,boxes:n.boxes,alpha:n.alpha,proof:n.originalPaintProof})),failed:measured.filter(n=>n.min<4.5).length,min:Math.min(...measured.map(n=>n.min)),disabled:data.nodes.filter(n=>n.disabled).length};
  row.screenCoverage=Object.fromEntries([...new Set(data.inventory.map(n=>n.screenRoom).filter(Boolean))].map(room=>[room,{expected:data.inventory.filter(n=>n.screenRoom===room&&!n.disabled).map(n=>({key:n.semanticKey,text:n.text,run:n.screenRun,hidden:n.hidden})),measured:measured.filter(n=>n.screenRoom===room).map(n=>n.semanticKey)}]));
  fs.writeFileSync(out+'/'+name+'-text.json',JSON.stringify(data,null,2));row.screenNodes=measured.filter(n=>n.screen).length;row.result=row.failed||row.unmeasured.length||row.min<4.5?'FAIL':'PASS';row.summary={case:name,nodes:row.measured,screenNodes:row.screenNodes,min:row.min,failed:row.failed,unmeasured:row.unmeasured.length};b.record(row);return row;
 }

 if(contrastProbe||contrastPhoneProbe){
  const plan=contrastPhoneProbe?[[400,700,null,'probe-400-pane',false],[400,700,null,'probe-400-reduced-pane',true]]:[[1440,900,null,'probe-1440-deck',false],[800,600,null,'probe-800-deck',false],[1440,900,'workshop','probe-1440-workshop',false]];
  for(const [width,height,room,name,reduced] of plan){
   const page=await b.open(width,height,{reduced,at:'19:52:00',speed:1,dpr:2,context:'contrast-probe'});
   try{
    await evaluate(page.s,"document.head.insertAdjacentHTML('beforeend','<style>*,*::before,*::after{animation:none!important;transition:none!important}</style>')");await evaluate(page.s,measure);
    if(room||contrastPhoneProbe){await b.key(page.s,room?'2':'a');await pause(550);await raf(page.s)}
    const row=await record(page.s,name,'probe');
    if(room)requireScreenCoverage(b,{name,room,viewport:await screenViewport(b,page,room),observations:[row]});
   }finally{await b.close(page)}
  }
  const rows=manifest.checks.filter(c=>c.kind==='contrast');assert.equal(rows.length,plan.length);assert(rows.every(c=>c.failed===0&&c.unmeasured.length===0&&c.min>=4.5),JSON.stringify(rows.filter(c=>c.result!=='PASS')));return;
 }
 const variant=baselineOnly?'baseline':'candidate';
 for(const[width,height]of [[1440,900],[400,700]])for(const reduced of [false,true]){
   const page=await b.open(width,height,{variant,reduced,at:'19:52:00',speed:1,dpr:2,context:'contrast'});
   try{
     await evaluate(page.s,"document.head.insertAdjacentHTML('beforeend','<style>*,*::before,*::after{animation:none!important;transition:none!important}</style>')");await evaluate(page.s,measure);
     for(const[name,key]of [['deck',null],['pane','a'],['calm','c'],['calm-pane','a']]){
       await evaluate(page.s,'window.__freeze=false');
       if(name==='calm')await b.key(page.s,'Escape');
       if(key)await b.key(page.s,key);await pause(550);await raf(page.s);
       await record(page.s,'base-'+width+(reduced?'-reduced':'')+'-'+name,'base');
     }
   }finally{await b.close(page)}
 }
 if(screensRequired&&!baselineOnly)await compactContrastChecks(b,{record,measure});
 if(screensRequired&&!baselineOnly)for(const reduced of [false,true]){
   const page=await b.open(1440,900,{reduced,at:'19:52:00',speed:1,dpr:2,context:'screen-contrast'});
   try{
     await evaluate(page.s,"document.head.insertAdjacentHTML('beforeend','<style>*,*::before,*::after{animation:none!important;transition:none!important}</style>')");await evaluate(page.s,measure);
     for(let room=1;room<=7;room++){
       await evaluate(page.s,'window.__freeze=false');await b.key(page.s,String(room));await pause(550);await raf(page.s);
       const id=['bridge','workshop','review','airlock','archive','dock','engine'][room-1],name='screen-'+room+(reduced?'-reduced':'');
       await scrollScreen(b,page,id,0);const viewport=await screenViewport(b,page,id),observations=[];
       observations.push(await record(page.s,name,'screen'));
       assert(observations[0].screenCoverage[id]?.measured.length>0,'The followed screen did not paint any measurable text');
       const positions=screenScrollPositions(viewport);
       for(let i=1;i<positions.length;i++){const position=await scrollScreen(b,page,id,positions[i]),row=await record(page.s,name+'-scroll-'+i,'screen-scroll');row.scroll=position;observations.push(row)}
       requireScreenCoverage(b,{name,room:id,viewport,observations});await scrollScreen(b,page,id,0);
     }
   }finally{await b.close(page)}
 }
 const rows=manifest.checks.filter(c=>c.kind==='contrast');
 assert.equal(rows.filter(c=>c.caseFamily==='base').length,16);
 if(screensRequired&&!baselineOnly)assert.equal(rows.filter(c=>c.caseFamily==='screen').length,14);
 if(screensRequired&&!baselineOnly)assert.equal(rows.filter(c=>c.caseFamily==='compact').length,4);
 if(screensRequired&&!baselineOnly)assert.equal(manifest.checks.filter(c=>c.kind==='screen-text-coverage'&&c.result==='PASS').length,14);
 assert(rows.every(c=>c.failed===0&&c.unmeasured.length===0&&c.min>=4.5),JSON.stringify(rows.filter(c=>c.result!=='PASS')));
}
""",  # noqa: E501 (embedded browser fixture)
    "compact-contrast.mjs": r"""import assert from 'node:assert/strict';
import {pause} from './lib.mjs';

export async function compactContrastChecks(b,{record,measure}){
  for(const reduced of [false,true]){
    const page=await b.open(800,600,{reduced,at:'19:52:00',speed:1,dpr:2,context:'compact-contrast'});
    try{
      await b.evaluate(page.s,"document.head.insertAdjacentHTML('beforeend','<style>*,*::before,*::after{animation:none!important;transition:none!important}</style>')");await b.evaluate(page.s,measure);
      await record(page.s,'compact-800'+(reduced?'-reduced':'')+'-deck','compact');
      await b.evaluate(page.s,'window.__freeze=false');await b.key(page.s,'2');await pause(550);await b.raf(page.s);
      const row=await record(page.s,'compact-800'+(reduced?'-reduced':'')+'-workshop','compact');
      assert(row.screenCoverage.workshop?.measured.length>0,'The compact Workshop screen did not paint any measurable text');
    }finally{await b.close(page)}
  }
}
""",  # noqa: E501 (embedded browser fixture)
    "screen-coverage.mjs": r"""import assert from 'node:assert/strict';

export async function screenViewport(b,page,room){
  const value=await b.evaluate(page.s,String.raw`(()=>{const screen=[...document.querySelectorAll('[data-station-screen],.logic-screen')].find(e=>(e.dataset.room||e.dataset.stationScreen)===${JSON.stringify(room)}&&__stationTest.visible(e));if(!screen)return null;const rows=screen.querySelector('[data-station-rows],.console-rows');if(!rows)return null;const r=rows.getBoundingClientRect();return{room:${JSON.stringify(room)},visible:__stationTest.visible(rows),scrollTop:rows.scrollTop,scrollHeight:rows.scrollHeight,clientHeight:rows.clientHeight,overflowY:getComputedStyle(rows).overflowY,rect:{left:r.left,top:r.top,right:r.right,bottom:r.bottom},rows:[...rows.children].map(e=>({run:e.dataset.run||null,text:e.textContent.replace(/\s+/g,' ').trim()}))}})()`);
  assert(value?.visible,'No actual visible row viewport for '+room);return value;
}

export function screenScrollPositions(view){
  const maximum=Math.max(0,view.scrollHeight-view.clientHeight),step=Math.max(1,Math.floor(view.clientHeight*.75)),positions=[0];
  for(let top=step;top<maximum;top+=step)positions.push(top);
  if(maximum)positions.push(maximum);return positions;
}

export async function scrollScreen(b,page,room,top){
  const result=await b.evaluate(page.s,`(()=>{const screen=[...document.querySelectorAll('[data-station-screen],.logic-screen')].find(e=>(e.dataset.room||e.dataset.stationScreen)===${JSON.stringify(room)}&&__stationTest.visible(e));const rows=screen?.querySelector('[data-station-rows],.console-rows');if(!rows)throw Error('Missing screen rows');rows.scrollTop=${JSON.stringify(top)};return{top:rows.scrollTop,maximum:rows.scrollHeight-rows.clientHeight}})()`);
  await b.raf(page.s);assert(Math.abs(result.top-Math.min(top,Math.max(0,result.maximum)))<=1,'Screen rows could not reach the requested scroll position');return result;
}

export function requireScreenCoverage(b,{name,room,viewport,observations}){
  const expected=new Map(),measured=new Set();
  for(const row of observations){const coverage=row.screenCoverage?.[room];assert(coverage,'Missing per-room glyph inventory for '+room);for(const node of coverage.expected)expected.set(node.key,node);for(const key of coverage.measured)measured.add(key)}
  const missing=[...expected.values()].filter(n=>!measured.has(n.key));
  const row={kind:'screen-text-coverage',name,result:missing.length?'FAIL':'PASS',room,viewport,cases:observations.map(x=>x.name),expected:[...expected.values()],measured:[...measured],missing,summary:{room,scrollCases:observations.length-1,expectedTextNodes:expected.size,measuredTextNodes:measured.size,missing:missing.length}};
  b.record(row);assert(expected.size>0,'Screen had no original non-hidden text nodes');assert.equal(missing.length,0,'Screen text escaped all real scroll observations: '+JSON.stringify(missing));return row;
}
""",  # noqa: E501 (embedded browser fixture)
    "screen-interactions.mjs": r"""import assert from 'node:assert/strict';
import {pause} from './lib.mjs';

const builder='3f9e21aa-7b02-4c7e-9d1f-2e6a0b5fc0d1';
const distance=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const read=(b,page)=>b.evaluate(page.s,`({state:__stationTest.state(),screens:__stationTest.screens(),pane:__stationTest.paneRows(),lives:[...document.querySelectorAll('.logic-screen[data-room="review"] .life')].map(e=>e.textContent)})`);
const screen=(reading,id)=>{const value=reading.state.diagnostics?.logic?.screens.find(s=>s.id===id);assert(value,'Missing actual screen diagnostics for '+id);return value};
const settled=s=>{assert(!s.moving,'A screen retained unfinished travel');assert(distance(s.position,s.targetPosition)<1e-6);assert(Math.abs(s.scale-s.targetScale)<1e-8)};
const parity=(reading,id)=>{const actual=reading.screens.find(s=>s.room===id);assert(actual,'Missing actual screen DOM for '+id);assert.deepEqual(actual.rows,reading.pane,'The screen and actual pane rows differ for '+id);return actual.rows};

export async function screenInteractionChecks(b){
  const failures=[];
  async function check(name,body){try{await body()}catch(error){failures.push({name,error:error.stack});b.record({kind:'screen-interaction-failure',name,result:'FAIL',failure:error.stack})}}

  await check('calm-interrupts-travel',async()=>{
    const page=await b.open(1440,900,{context:'screen-interaction-calm',at:'19:45:00',speed:1});
    try{
      await b.key(page.s,'2');const travelling=await read(b,page);assert(screen(travelling,'workshop').moving,'The fixture failed to interrupt an actual screen travel');
      await b.key(page.s,'c');await b.key(page.s,'3');await pause(700);const calm=await read(b,page);assert(calm.state.calm&&calm.screens.every(s=>!s.visible));
      await b.key(page.s,'c');const returned=await read(b,page);const evidence={kind:'screen-interaction-evidence',name:'calm-interrupts-travel',result:'OBSERVED',travelling,calm,returned};b.record(evidence);
      assert(!returned.state.calm&&returned.state.following==='review');settled(screen(returned,'review'));assert(distance(returned.state.target,returned.state.wantTarget)<1e-6);assert.equal(returned.state.zoom,returned.state.wantZoom);parity(returned,'review');
      b.record({kind:'screen-interaction',name:evidence.name,result:'PASS',summary:{interruptedRoom:'workshop',returnedRoom:'review',settledOnReturn:true}});
    }finally{await b.close(page)}
  });

  await check('resize-live-event-escape',async()=>{
    const page=await b.open(1440,900,{context:'screen-interaction-resize',at:'19:41:29',speed:1});
    try{
      await b.key(page.s,'2');await pause(600);const before=await read(b,page);assert.equal(parity(before,'workshop').filter(x=>x.run).length,1);
      await b.key(page.s,'a');await pause(500);assert((await read(b,page)).state.paneOpen);await b.resize(page,400,700);
      const phone=await read(b,page);assert.equal(phone.screens.length,0);
      const event=await b.evaluate(page.s,`new Promise((resolve,reject)=>{const start=performance.now();let running=false;function tick(t){try{const x=__stationTest.observe();if(t-start>5000)throw Error('New builder event was not observed');if(!running){const phase=t-x.wordRenderAt;if(phase>=110&&phase<220){running=true;__stationTest.controls.setPaused(false)}}else if(x.diagnostics.choreography.crew.some(p=>p.id===${JSON.stringify(builder)})){__stationTest.controls.setPaused(true);resolve({clock:x.clock,wordRenderAt:x.wordRenderAt,wordAge:t-x.wordRenderAt,logicSourceClock:x.diagnostics.logic.sourceClock,rows:__stationTest.paneRows()});return}requestAnimationFrame(tick)}catch(error){__stationTest.controls.setPaused(true);reject(error)}}requestAnimationFrame(tick)})`);
      assert(event.logicSourceClock<event.clock,'The race fixture did not observe the event before the ordinary word refresh');
      await b.resize(page,1440,900,{frames:1});const resized=await read(b,page);b.record({kind:'screen-interaction-evidence',name:'resize-live-event-escape',result:'OBSERVED',before,phone,event,resized});
      assert.equal(resized.state.diagnostics.logic.sourceClock,resized.state.clock,'Resize kept a stale screen snapshot');assert.equal(parity(resized,'workshop').filter(x=>x.run).length,2);
      await b.key(page.s,'Escape');const escaped=await read(b,page);assert(!escaped.state.paneOpen&&!escaped.state.following);assert.equal(escaped.state.diagnostics.logic.sourceClock,escaped.state.clock);assert.equal(escaped.screens.find(s=>s.room==='workshop').rows.filter(x=>x.run).length,2);
      await b.key(page.s,'2');await pause(600);const reopened=await read(b,page);assert.equal(parity(reopened,'workshop').filter(x=>x.run).length,2);
      b.record({kind:'screen-interaction',name:'resize-live-event-escape',result:'PASS',escaped,reopened,summary:{rowsBefore:1,rowsAfter:2,wordAgeAtEvent:event.wordAge,returnedProfile:resized.state.diagnostics.profile}});
    }finally{await b.close(page)}
  });

  await check('word-change-keeps-stable-bounds',async()=>{
    const page=await b.open(1440,900,{context:'screen-interaction-word',at:'19:43:02',speed:1});
    try{
      await b.key(page.s,'3');await pause(650);const before=await read(b,page),base=screen(before,'review');settled(base);
      const frames=await b.evaluate(page.s,`new Promise((resolve,reject)=>{const start=performance.now(),frames=[];__stationTest.controls.setPaused(false);function tick(t){try{const state=__stationTest.state(),view=state.diagnostics.logic.screens.find(s=>s.id==='review');frames.push({elapsed:t-start,clock:state.clock,view,lives:[...document.querySelectorAll('.logic-screen[data-room="review"] .life')].map(e=>e.textContent),pane:__stationTest.paneRows(),rows:__stationTest.screens().find(s=>s.room==='review').rows});if(t-start>=3200){__stationTest.controls.setPaused(true);resolve(frames)}else requestAnimationFrame(tick)}catch(error){__stationTest.controls.setPaused(true);reject(error)}}requestAnimationFrame(tick)})`);
      b.record({kind:'screen-interaction-evidence',name:'word-change-keeps-stable-bounds',result:'OBSERVED',before,frames});
      const changed=frames.filter(f=>JSON.stringify(f.lives)!==JSON.stringify(before.lives));assert(changed.length>0,'The real Review lifecycle word did not change');
      const sameBounds=changed.filter(f=>f.view.width===base.width&&f.view.height===base.height);assert(sameBounds.length>0,'No lifecycle change retained the actual screen bounds');
      for(const f of sameBounds){assert.equal(f.view.travelCount,base.travelCount,'A word-only change restarted screen travel');settled(f.view);assert.deepEqual(f.rows,f.pane)}
      b.record({kind:'screen-interaction',name:'word-change-keeps-stable-bounds',result:'PASS',summary:{observedFrames:frames.length,changedWordFrames:changed.length,stableBoundsFrames:sameBounds.length,travelCount:base.travelCount}});
    }finally{await b.close(page)}
  });

  await check('reduced-off-follow-travels',async()=>{
    const page=await b.open(1440,900,{reduced:true,context:'screen-interaction-motion',at:'19:45:00',speed:1});
    try{
      const before=await read(b,page);settled(screen(before,'workshop'));await b.motion(page,false);await b.key(page.s,'2');const travelling=await read(b,page);b.record({kind:'screen-interaction-evidence',name:'reduced-off-follow-travels',result:'OBSERVED',before,travelling});
      assert(!travelling.state.reduced);assert(screen(travelling,'workshop').moving,'Turning reduced motion off left the first follow snapping');assert(distance(travelling.state.target,travelling.state.wantTarget)>.001,'The camera did not have an observed travel interval');
      await pause(600);const after=await read(b,page);settled(screen(after,'workshop'));parity(after,'workshop');b.record({kind:'screen-interaction',name:'reduced-off-follow-travels',result:'PASS',after,summary:{reducedBefore:true,reducedAfter:false,observedTravel:true}});
    }finally{await b.close(page)}
  });

  await check('deck-return-preserves-default-mounts',async()=>{
    const page=await b.open(1440,900,{context:'screen-interaction-deck-return',at:'19:45:00',speed:1});
    try{
      const gaps=()=>b.evaluate(page.s,`[...document.querySelectorAll('.logic-screen')].filter(e=>['engine','dock'].includes(e.dataset.room)).map(e=>{const r=e.getBoundingClientRect(),chip=[...document.querySelectorAll('#labels .chip-room')].find(c=>__stationTest.roomId(c)===e.dataset.room).getBoundingClientRect();return{id:e.dataset.room,top:r.top,bottom:r.bottom,chipBottom:chip.bottom,gap:r.top-chip.bottom}})`);
      const before=await read(b,page),beforeGaps=await gaps();await b.capture(page.s,'screen-interactions/deck-return-before');await b.key(page.s,'2');await pause(650);await b.key(page.s,'Escape');await pause(650);
      const after=await read(b,page),afterGaps=await gaps();b.record({kind:'screen-interaction-evidence',name:'deck-return-preserves-default-mounts',result:'OBSERVED',before,beforeGaps,after,afterGaps});await b.capture(page.s,'screen-interactions/deck-return-after');
      assert.equal(after.screens.length,7);assert(after.screens.every(s=>s.visible),'A screen stayed hidden after returning to the whole deck');
      for(const id of ['engine','dock']){const a=screen(before,id),z=screen(after,id);settled(z);assert(distance(a.position,z.position)<1e-6,'Default '+id+' mount drifted after a room visit');assert(Math.abs(a.scale-z.scale)<1e-8);assert(afterGaps.find(g=>g.id===id).gap>=8,'Default '+id+' screen lost its 8px sign gap')}
      b.record({kind:'screen-interaction',name:'deck-return-preserves-default-mounts',result:'PASS',summary:{visibleScreens:7,gaps:afterGaps.map(x=>({room:x.id,pixels:x.gap}))}});
    }finally{await b.close(page)}
  });
  assert.equal(failures.length,0,JSON.stringify(failures));
}
""",  # noqa: E501 (embedded browser fixture)
    "glyph-measure.js": r"""window.__glyphCollect=()=>{
 const nodes=[],inventory=[],counts=new Map(),refs=[];const normal=t=>t.replace(/\s+/g,' ').trim();
 const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
 while(n=walker.nextNode()){
  const e=n.parentElement;if(!n.textContent.trim()||e.closest('script,style,svg,noscript'))continue;
  const cs=getComputedStyle(e);let a=e,alpha=1,hidden=false;const surfaces=[],anc=[];
  while(a&&a!==document.body){const s=getComputedStyle(a);alpha*=Number(s.opacity);if(s.display==='none'||s.visibility==='hidden'||s.contentVisibility==='hidden')hidden=true;
   const classes=[...a.classList].filter(x=>!['on','focus','active','selected','show','calm','tr-focus'].includes(x)).sort();anc.unshift(a.tagName.toLowerCase()+(a.id?'#'+a.id:'')+(classes.length?'.'+classes.join('.'):''));
   if(s.backgroundColor!=='rgba(0, 0, 0, 0)'||s.backgroundImage!=='none'||s.opacity!=='1'||s.filter!=='none')surfaces.push({tag:a.tagName.toLowerCase(),id:a.id,cls:a.className,color:s.backgroundColor,image:s.backgroundImage,opacity:s.opacity,filter:s.filter});a=a.parentElement;}
  const basis=normal(n.textContent)+'|'+anc.join('>'),occurrence=counts.get(basis)||0;counts.set(basis,occurrence+1);
  const range=document.createRange();range.selectNode(n);const boxes=[...range.getClientRects()].filter(r=>r.width>0&&r.height>0).map(r=>({left:r.left,top:r.top,right:r.right,bottom:r.bottom}));
  hidden ||= alpha===0||!!e.closest('.vh,.sr-only')||cs.clipPath==='inset(50%)'||cs.clip!=='auto';
  const screen=e.closest('[data-station-screen],.logic-screen');
  const item={id:refs.length,screen:!!screen,screenRoom:screen?.dataset.room||screen?.dataset.stationScreen||null,screenRun:screen?e.closest('[data-run]')?.dataset.run||null:null,text:n.textContent,semanticKey:basis+'|'+occurrence,ancestry:anc,occurrence,cls:e.className,color:cs.color,fontSize:cs.fontSize,lineHeight:cs.lineHeight,tracking:cs.letterSpacing,alpha,hidden,disabled:!!e.closest(':disabled,[aria-disabled="true"]'),boxes,surfaces};
  refs.push({n,e});inventory.push(item);if(!hidden&&boxes.some(b=>b.right>0&&b.left<innerWidth&&b.bottom>0&&b.top<innerHeight)){nodes.push(item);e.dataset.glyphNode=item.id;}
 }
 window.__glyphRefs=refs;
 document.querySelector('#glyph-pointer')?.remove();const ps=document.createElement('style');ps.id='glyph-pointer';ps.textContent='[data-glyph-node]{pointer-events:auto!important}';document.head.append(ps);
 for(const node of nodes){const e=refs[node.id].e,nodeRows=[];for(const b of node.boxes){let first,last;for(let y=Math.max(0,Math.floor(b.top));y<Math.min(innerHeight,Math.ceil(b.bottom));y++){const spans=[];first=null;last=null;for(let x=Math.max(0,Math.floor(b.left));x<Math.min(innerWidth,Math.ceil(b.right));x++){const hit=document.elementFromPoint(x+.5,y+.5);if(hit===e){if(first===null)first=x;last=x}else if(first!==null){spans.push([first,last+1]);first=null;}}if(first!==null)spans.push([first,last+1]);if(spans.length)nodeRows.push([y,spans]);}}node.hitRows=nodeRows;}
 return{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,nodes,inventory,scrollX,scrollY};
};
window.__glyphMode=mode=>{document.querySelector('#glyph-paint')?.remove();const s=document.createElement('style');s.id='glyph-paint';s.textContent='*{text-shadow:none!important;-webkit-text-fill-color:'+(mode==='background'?'transparent':mode==='white'?'#fff':'currentColor')+'!important;-webkit-text-stroke:'+(mode==='background'?'0 transparent':mode==='white'?'1px #fff':'1px currentColor')+'!important}';document.head.append(s);};
window.__glyphRestore=()=>{document.querySelector('#glyph-paint')?.remove();document.querySelector('#glyph-pointer')?.remove();document.querySelectorAll('[data-glyph-node]').forEach(e=>delete e.dataset.glyphNode);};
window.__glyphTargets=(ids,mode)=>{document.querySelectorAll('[data-glyph-target]').forEach(e=>delete e.dataset.glyphTarget);for(const id of ids)__glyphRefs[id].e.dataset.glyphTarget='';document.querySelector('#glyph-paint')?.remove();const s=document.createElement('style');s.id='glyph-paint';const ink=mode==='white'?'#fff':'currentColor';s.textContent='*{text-shadow:none!important;-webkit-text-fill-color:transparent!important;-webkit-text-stroke:0 transparent!important}[data-glyph-target]{-webkit-text-fill-color:'+ink+'!important;-webkit-text-stroke:2px '+ink+'!important}';document.head.append(s);};
window.__glyphSwatch=id=>{__glyphMode('background');const {n}=__glyphRefs[id],range=e=>{const r=document.createRange();r.selectNode(e);return[...r.getClientRects()].map(b=>({left:b.left,top:b.top,right:b.right,bottom:b.bottom}))};const before=__glyphRefs.map(x=>range(x.n));const span=document.createElement('span');window.__glyphSwatchColor=getComputedStyle(n.parentElement).color;span.style.cssText='all:unset!important;background-color:'+window.__glyphSwatchColor+'!important';n.parentNode.replaceChild(span,n);span.appendChild(n);window.__glyphSwatchSpan=span;window.__glyphSwatchRanges=()=>__glyphRefs.map((x,i)=>({id:i,before:before[i],after:range(x.n)})).filter(x=>JSON.stringify(x.before)!==JSON.stringify(x.after));return {changed:window.__glyphSwatchRanges()};};
window.__glyphSwatchMode=mode=>{const span=window.__glyphSwatchSpan,glyph=mode==='glyph-white';span.style.setProperty('background-color',glyph?'transparent':mode==='white'?'#fff':window.__glyphSwatchColor,'important');span.style.setProperty('-webkit-text-fill-color',glyph?'#fff':'transparent','important');span.style.setProperty('-webkit-text-stroke','0 transparent','important');return {changed:window.__glyphSwatchRanges()};};
window.__glyphUnswatch=()=>{const s=window.__glyphSwatchSpan;if(s){s.replaceWith(...s.childNodes);window.__glyphSwatchSpan=null}};
""",  # noqa: E501 (embedded browser fixture)
    "png.mjs": r"""import zlib from 'node:zlib';
export function png(buf){let i=8,w,h,type,parts=[];while(i<buf.length){const n=buf.readUInt32BE(i),t=buf.toString('ascii',i+4,i+8),data=buf.subarray(i+8,i+8+n);if(t==='IHDR'){w=data.readUInt32BE(0);h=data.readUInt32BE(4);if(data[8]!==8)throw Error('PNG depth');type=data[9];}if(t==='IDAT')parts.push(data);i+=n+12;}const c=type===2?3:type===6?4:0;if(!c)throw Error('PNG colour '+type);const src=zlib.inflateSync(Buffer.concat(parts)),stride=w*c,dst=Buffer.alloc(w*h*c);let p=0;const paeth=(a,b,c)=>{const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c);return pa<=pb&&pa<=pc?a:pb<=pc?b:c;};for(let y=0;y<h;y++){const f=src[p++];for(let x=0;x<stride;x++){const a=x>=c?dst[y*stride+x-c]:0,b=y?dst[(y-1)*stride+x]:0,d=y&&x>=c?dst[(y-1)*stride+x-c]:0;dst[y*stride+x]=(src[p++]+(f===0?0:f===1?a:f===2?b:f===3?Math.floor((a+b)/2):paeth(a,b,d)))&255;}}return {w,h,data:dst,pixel:(x,y)=>[...dst.subarray((y*w+x)*c,(y*w+x)*c+3)]};}
export function contrast(a,b){const l=rgb=>rgb.map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0);return (Math.max(l(a),l(b))+.05)/(Math.min(l(a),l(b))+.05);}
""",  # noqa: E501 (embedded browser fixture)
}


@pytest.fixture(scope="module")
def observed_station(tmp_path_factory):
    node = shutil.which("node")
    chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    package = REPOSITORY / "logs/scratch/vendor/package/package.json"
    assert node, "The station gate requires the existing Node executable"
    assert chrome.is_file(), "The station gate requires installed Chrome with Metal"
    assert package.is_file(), "The station gate requires the existing local Three 0.182.0"
    assert json.loads(package.read_text())["version"] == "0.182.0"
    root = tmp_path_factory.mktemp("station-native")
    for name, source in MODULES.items():
        (root / name).write_text(source)
    baseline = subprocess.run(
        ["git", "show", f"{BASELINE_REVISION}:docs/design/cockpit-v0/station/index.html"],
        cwd=REPOSITORY,
        capture_output=True,
        check=False,
        timeout=20,
    )
    assert baseline.returncode == 0, baseline.stderr.decode()
    assert hashlib.sha256(baseline.stdout).hexdigest() == BASELINE_SHA256
    baseline_file = root / "baseline-9c360af.html"
    baseline_file.write_bytes(baseline.stdout)
    artifacts = root / "evidence"
    command = [
        node,
        str(root / "run.mjs"),
        "--label",
        "pytest-station",
        "--source",
        str(REPOSITORY / "docs/design/cockpit-v0/station/index.html"),
        "--baseline",
        str(baseline_file),
        "--out",
        str(artifacts),
        "--checks",
        "performance,behavior,historical,choreography,screens,contrast",
        "--screens-required",
    ]
    try:
        run = subprocess.run(
            command,
            cwd=REPOSITORY,
            capture_output=True,
            text=True,
            timeout=900,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        pytest.fail(f"Station observation exceeded 900 seconds; evidence: {artifacts}; {error}")
    (root / "stdout.txt").write_text(run.stdout)
    (root / "stderr.txt").write_text(run.stderr)
    manifest_file = artifacts / "manifest.json"
    assert manifest_file.is_file(), f"Station harness did not start: {run.stderr}\n{run.stdout}"
    manifest = json.loads(manifest_file.read_text())
    manifest["pytest_evidence"] = str(manifest_file)
    manifest["pytest_exit_code"] = run.returncode
    return manifest


def checks(manifest, kind, count):
    rows = [row for row in manifest["checks"] if row["kind"] == kind]
    assert len(rows) == count, (kind, manifest["pytest_evidence"], manifest.get("failures"))
    return rows


def test_station_gpu_budget_is_observed_with_real_metal_queries(observed_station):
    rows = checks(observed_station, "performance", 3)
    for row in rows:
        assert row["renderer"]["webgl2"] and row["renderer"]["gpuTimer"]
        assert "Metal" in row["renderer"]["renderer"]
        assert row["duration"] == 30000 and row["elapsed"] >= 30000
        assert row["invalidGpuQueries"] == row["pendingGpuQueries"] == 0
        assert row["gpu"]["count"] == len(row["cpuSamples"]) >= 300
        assert abs(row["clockEnd"] - row["clockStart"] - row["elapsed"] * 2) < 250
        assert row["networkDuringSample"] == []
    budget = checks(observed_station, "performance-budget", 1)[0]
    assert budget["result"] == "PASS", budget
    assert budget["summary"]["desktopMean"] <= 10
    assert budget["summary"]["desktopP95"] <= 12
    assert budget["summary"]["phoneMean"] <= budget["summary"]["baselinePhoneMean"]
    assert budget["summary"]["phoneP95"] <= budget["summary"]["baselinePhoneP95"]


@pytest.mark.parametrize("kind", ["chip-geometry", "historical-chip-geometry"])
def test_station_actual_chips_keep_their_packing_at_both_snapshots(observed_station, kind):
    for row in checks(observed_station, kind, 6):
        assert len(row["chips"]) == 7
        assert row["result"] == "PASS" and row["overlaps"] == [], row
        assert row["outOfBounds"] == []
        assert all(0 < chip["width"] <= 215.01 for chip in row["chips"])
        assert all(0 < chip["height"] <= 57.01 for chip in row["chips"])


def test_station_keyboard_reaches_all_54_original_stops(observed_station):
    assert checks(observed_station, "focus-total", 1)[0]["focusStops"] == 54
    for row in checks(observed_station, "focus-inventory", 6):
        assert row["result"] == "PASS" and len(row["inventory"]) == 9, row
        assert sorted(stop["id"] for stop in row["inventory"]) == row["expected"]
    for row in checks(observed_station, "focus", 6):
        assert len(row["stops"]) == 9
        for stop in row["stops"]:
            assert stop["ring"] == ["2px", "solid", "rgb(57, 208, 255)", "-2px"]
            assert stop["inViewport"] and stop["hit"] and not stop["underHud"]
    for row in checks(observed_station, "keyboard-and-screens", 6):
        assert row["result"] == "PASS" and len(row["parity"]) == 7
        for case in row["parity"]:
            if row["summary"]["width"] == 400:
                assert case["hiddenOnPhone"]
            else:
                assert case["parity"] and case["rowsOnly"]


def test_station_calm_matches_the_settled_baseline_exactly(observed_station):
    for row in checks(observed_station, "calm", 6):
        assert row["rooms"] == 7 and row["overflow"] == 0
        assert row["summary"]["renderCallsDuringCalm"] == 0
    for row in checks(observed_station, "calm-baseline-pixels", 6):
        assert row["changedPixels"] == 0, row
        assert row["candidateWords"] == row["baselineWords"]


def test_station_reduced_stage_remains_pixel_identical_for_four_seconds(observed_station):
    for row in checks(observed_station, "reduced-motion", 6):
        assert row["seconds"] == 4 and row["changedPixels"] == 0, row
        before, after = row["beforeState"], row["afterState"]
        assert before["reduced"] and before["paused"]
        assert before["clock"] == after["clock"]
        assert before["camera"] == after["camera"]
        assert before["diagnostics"]["motionClock"] == after["diagnostics"]["motionClock"]
        assert before["diagnostics"]["choreography"] == after["diagnostics"]["choreography"]
        assert before["diagnostics"]["logic"] == after["diagnostics"]["logic"]


def test_station_composited_text_contrast_covers_base_and_screen_states(observed_station):
    rows = [row for row in observed_station["checks"] if row["kind"] == "contrast"]
    assert sum(row["caseFamily"] == "base" for row in rows) == 16
    assert sum(row["caseFamily"] == "screen" for row in rows) == 14
    assert sum(row["caseFamily"] == "compact" for row in rows) == 4
    assert all(row["caseFamily"] in {"base", "screen", "screen-scroll", "compact"} for row in rows)
    for row in rows:
        assert row["measured"] > 0 and row["min"] >= 4.5, row
        assert row["failed"] == 0 and row["unmeasured"] == []
        if row["caseFamily"] in {"screen", "screen-scroll"}:
            assert row["screenNodes"] > 0
    for row in checks(observed_station, "screen-text-coverage", 14):
        assert row["result"] == "PASS" and row["missing"] == [], row
        assert len(row["expected"]) > 0


def test_station_crew_routes_and_hydration_are_observed(observed_station):
    for kind, count in [
        ("crew-entrance", 1),
        ("crew-exit", 1),
        ("crew-reversal", 1),
        ("crew-hydration", 1),
        ("crew-occlusion", 1),
    ]:
        for row in checks(observed_station, kind, count):
            assert row["result"] == "PASS", row
            assert row["observedFrames"] > 0


def test_station_scene_props_follow_the_same_chip_snapshot(observed_station):
    for row in checks(observed_station, "scene-props", 1):
        assert row["result"] == "PASS", row
        assert row["observedFrames"] > 0


def test_station_screen_lifecycle_paths_use_fresh_rows_and_real_travel(observed_station):
    for row in checks(observed_station, "screen-interaction", 5):
        assert row["result"] == "PASS", row


def test_station_session_has_no_runtime_or_resource_errors(observed_station):
    assert observed_station["sourceUnchanged"]
    assert observed_station["errors"] == []
    assert observed_station["network"]["externalRequests"] == 0
    assert observed_station["result"] == "PASS", observed_station.get("failures")
    assert observed_station["pytest_exit_code"] == 0
