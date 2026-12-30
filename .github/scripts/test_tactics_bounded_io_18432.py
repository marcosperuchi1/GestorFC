"""Test actual compressed writes, exact hashes, native bridge and legacy reads."""
import sys,json,hashlib
from pathlib import Path
from tactics_bounded_io_18432 import *
import test_match_center_fast_saves_18431 as prev
from disk_first_return_18417 import WORKER
from improve_runtime_18423 import worker_patch
from fix_save_memory_runtime_18373 import ARCHIVE_CODEC
FIELDS=('ok','fullWidthBench','sameCardColumns','readOnlyPreserved','allReserveCardsReachable','compressedWriteGroups','storedBytesBounded','exactHashReuse','workerReadGroups','noConcurrentBatches','legacyReadCompatible','oversizeAlone','missingShardRejected','atomicFailureRecovery','completeCareerRoundTrip','nativeBridgeValidated')
# Previous reader is modeled for local preflight; in final validation extract
# the actual source functions before and after the edit.
DECODER=r"""
async function v171DecodeManifest(x){
 const s={...(x.root||{})};
 for(const [key,spec] of Object.entries(x.collections||{})){
  const dst=spec?.isArray?new Array(Number(spec.length)||0):{},keys=spec?.keys||[];
  for(let i=0;i<keys.length;i++){
    const chunks=[await read(keys[i])];
    for(let rows of chunks||[]){
     if(rows==null)throw Error('Bloco do save ausente: '+key);
     if(key==='players'&&rows?.format===v18191wPlayerFormat)rows=await v18191wDecodePlayerChunk(rows);
     for(const entry of rows||[]){
      if(spec?.nested==='year-path-v1'||spec?.nested==='tree-path-v1'){v18373ApplyArchivePath(dst,entry);continue;}
      if(spec?.nested==='year-id-v1'){v18352ApplyArchivedRow(dst,entry);continue;}
      Object.defineProperty(dst,String(entry[0]),{value:entry[1],writable:true,enumerable:true,configurable:true});
     }
    }
    if(i+1<keys.length)await new Promise(r=>setTimeout(r,0));
  }
  s[key]=dst;
 }
 return s;
}
"""
# Test actual host bridge against a mock native Tauri storage API.
BRIDGE_STUB=r"""
async function v53HostStorage(m){
 if(window.FutBRDesktop?.available&&window.FutBRDesktop?.directStorage){
  """+HOST_OLD+r"""
 }
 const d=await openDB();
 """+HOST_WEB_OLD+r"""
 throw Error('Unknown request');
}
"""
TEST=r"""
(async()=>{
 const original=fixture(),point=nextWorker.point(original);
 const initial={format:FORMAT,token:'initial',revision:1,year:original.year,day:original.day-1,root:{...point,day:original.day-1},collections:{}};
 disk.set(KEY,initial);resetCounters();await oldWorker.save(original,point);const oldManifest=await read(KEY),oldWrites=requests,oldPlayerWrites=playerRequests;
 disk=new Map([[KEY,initial]]);resetCounters();await nextWorker.save(original,point);
 const manifest=await read(KEY),newWrites=requests,newPlayerWrites=playerRequests,baseline=new Map(disk);
 A(newWrites<oldWrites);A(newPlayerWrites<oldPlayerWrites);A(maxActive===1);
 A.equal(Object.keys(manifest.collections).length,Object.keys(oldManifest.collections).length);
 for(const k of Object.keys(manifest.collections)){
  A.deepEqual(manifest.collections[k].hashes,oldManifest.collections[k].hashes);
  A(manifest.collections[k].keys.length===manifest.collections[k].v18432StoredCosts.length);
 }
 // Native batched reads materially reduce requests, keeping the same exact
 // snapshot, including arbitrary roots, historical stats and sparse arrays.
 resetCounters();const restored=await nextWorker.load(manifest),nativeReadRequests=readRequests;A.deepEqual(restored,original);
 const legacy=structuredClone(manifest);for(const spec of Object.values(legacy.collections))delete spec.v18432StoredCosts;
 resetCounters();const restoredLegacy=await nextWorker.load(legacy),legacyReadRequests=readRequests;
 A.deepEqual(restoredLegacy,original);A(nativeReadRequests<legacyReadRequests);A(readGroupMax>1||legacyReadRequests>nativeReadRequests);
 A.deepEqual(await nextUI.hydrate(manifest),original);
 // Full change to player data, same starting checkpoint: compare UI
 // request counts at unchanged compression, hashing and shard boundaries.
 for(const p of Object.values(restored.players))p.wage=(p.wage||0)+100;
 disk=new Map(baseline);state=restored;resetCounters();await oldUI.save(restored);const oldUiRequests=playerRequests;
 disk=new Map(baseline);state=restored;resetCounters();await nextUI.save(restored);const newUiRequests=playerRequests,changed=await read(KEY);
 A(newUiRequests<oldUiRequests);A.deepEqual(await nextWorker.load(changed),restored);
 A.deepEqual(await nextUI.hydrate(manifest),original);
 // Re-check exact data even if only one player changes. Failed writes must
 // leave the current manifest and previous complete checkpoint untouched.
 resetCounters();await nextUI.save(restored);A.equal(playerRequests,0);
 const safe=await read(KEY);restored.players.p1.wage++;fail=true;
 await A.rejects(nextUI.save(restored),/injected transaction/);fail=false;A.deepEqual(await read(KEY),safe);
 A.notEqual((await nextUI.hydrate(safe)).players.p1.wage,restored.players.p1.wage);
 const broken=structuredClone(manifest);broken.collections.players.keys[0]='missing';
 await A.rejects(nextWorker.load(broken),/ausente/);
 const {size,cost}=nextWorker;
 A.equal(size({v18432StoredCosts:[null,20,20]},['a','b','c'],0),1);
 A.equal(size({v18432StoredCosts:[1536*1024,20]},['a','b'],0),1);
 A.equal(size({v18432StoredCosts:[100,100,100,100,100]},['a','b','c','d','e'],0),4);
 A.equal(cost({format:'FUTBR_PLAYERS_PACKED_GZIP_V1',encoding:'json',data:'x'},100,true),null);
 A.equal(cost({},384*1024+1,false),null);
 A.equal(cost({format:'FUTBR_PLAYERS_PACKED_GZIP_V1',encoding:'gzip-base64',data:'x'.repeat(300000)},1,true)>1536*1024,true);
 // Native batching must actually exercise native readMany, not IndexedDB.
 const keys=safe.collections.players.keys.slice(0,4),expected=keys.map(k=>clone(disk.get(k)));
 A.equal(keys.length,4);A(keys.every(k=>disk.has(k)),'Bridge test must use live shards');
 const beforeNative=readRequests;
 const result=await v53HostStorage({operation:'raw-read-many',keys});
 A.deepEqual(result,expected);A.equal(readRequests-beforeNative,1);
 A.equal(browserTransactions,0,'Native storage incorrectly routed to browser');
 await A.rejects(v53HostStorage({operation:'raw-read-many',keys:Array(5).fill('bad')}),/inválido/);
 // Older native implementations can lack readMany: still read ordered keys.
 const native=window.FutBRDesktop;
 window.FutBRDesktop={available:true,directStorage:true,read};
 A.deepEqual(await v53HostStorage({operation:'raw-read-many',keys}),expected);
 A.equal(browserTransactions,0);
 // Separately exercise the browser transaction and verify one transaction,
 // ordered values, missing-key behavior, and rejection on a failed read.
 window.FutBRDesktop={available:false,directStorage:false};
 A.deepEqual(await v53HostStorage({operation:'raw-read-many',keys}),expected);
 A.equal(browserTransactions,1);
 const withMissing=await v53HostStorage({operation:'raw-read-many',keys:[keys[0],'__missing__',keys[1]]});
 A.deepEqual(withMissing,[expected[0],undefined,expected[1]]);
 browserReadFailure=true;
 await A.rejects(v53HostStorage({operation:'raw-read-many',keys}),/injected browser read/);
 browserReadFailure=false;
 window.FutBRDesktop=native;
 console.log(JSON.stringify({compressedWriteGroups:true,storedBytesBounded:true,exactHashReuse:true,workerReadGroups:true,noConcurrentBatches:true,legacyReadCompatible:true,oversizeAlone:true,missingShardRejected:true,atomicFailureRecovery:true,completeCareerRoundTrip:true,nativeBridgeValidated:true,browserBridgeValidated:true,legacyNativeFallbackValidated:true,players:Object.keys(original.players).length,workerWritesBefore:oldWrites,workerWritesAfter:newWrites,playerWriteRequestsBefore:oldPlayerWrites,playerWriteRequestsAfter:newPlayerWrites,uiPlayerWriteRequestsBefore:oldUiRequests,uiPlayerWriteRequestsAfter:newUiRequests,workerReadsBefore:legacyReadRequests,workerReadsAfter:nativeReadRequests}));
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
def storage_test(source=None):
 if source:
  previous=restore_predecessor_18432(source)
  ow=prev.slice_code(previous,'/* FUTBR_DISK_FIRST_RETURN_18417:','async function streamVacationWorld125(')
  nw=prev.slice_code(source,'/* FUTBR_DISK_FIRST_RETURN_18417:','async function streamVacationWorld125(')
  oc=prev.slice_code(previous,'async function v171DecodeManifest(x){','async function decode(x){')
  nc=prev.slice_code(source,'async function v171DecodeManifest(x){','async function decode(x){')
  ou=prev.slice_code(previous,'/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */')
  nu=prev.slice_code(source,'/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */')
  wcodec=prev.codec_from_source(source,'v18191w');ucodec=prev.codec_from_source(source,'v18191u')
  loader=prev.slice_code(source,' async function hydrateManifest(manifest,progress=null){',' async function loadDirect(progress=null,allowOwner=false){')
  bridge=prev.slice_code(source,'async function v53HostStorage(m){','async function v53RecoverAfterFailure(){')
 else:
  ow=worker_patch(WORKER);nw=apply_edits(ow,worker_edits());oc=DECODER;nc=apply_edits(oc,decode_edits())
  ou=apply_edits(prev.writer_patch(prev.preflight_ui()),prev.edits()[5:11])
  nu=apply_edits(ou,ui_edits());wcodec=prev.player_codec('v18191w')
  a,b=prev.unpacker_patch('v18191u');ucodec=prev.player_codec('v18191u').replace(prev.OLD_ENCODE,prev.NEW_ENCODE).replace(a,b)
  ucodec=apply_edits(ucodec,[prev.edits()[-1]])
  loader=prev.LOAD;bridge=apply_edits(BRIDGE_STUB,[(HOST_OLD,HOST_NEW,'bridge'),(HOST_WEB_OLD,HOST_WEB_NEW,'web bridge')])
 # New worker groups still satisfy the same native bound, and no raw player
 # graph is transferred in a grouped request. Validate serialized payload.
 stub=prev.STORAGE_STUB.replace('if(entries.some(e=>e.key.includes(\':players:\'))){A(entries.length===1);playerRequests++;}',"""if(entries.some(e=>e.key.includes(':players:'))){playerRequests++;if(entries.length>1)A(entries.every(e=>e.value.format==='FUTBR_PLAYERS_PACKED_GZIP_V1'&&e.value.encoding==='gzip-base64'));}if(entries.length>1)A(Buffer.byteLength(JSON.stringify(entries))<=1536*1024);""")
 assert stub!=prev.STORAGE_STUB
 stub=stub.replace('const v18181RawWriteMany=writeMany,read=async k=>disk.has(k)?clone(disk.get(k)):null,readRaw=read,readMany=async keys=>{A(keys.length<=4);return Promise.all(keys.map(read))};',"""let readRequests=0,readGroupMax=0;const v18181RawWriteMany=writeMany,read=async k=>{readRequests++;return disk.has(k)?clone(disk.get(k)):null},readRaw=read,readMany=async keys=>{A(keys.length<=4);readRequests++;readGroupMax=Math.max(readGroupMax,keys.length);return keys.map(k=>disk.has(k)?clone(disk.get(k)):null)};""")
 stub=stub.replace("const hostRequest=async(op,{snapshot,meta})=>commitData(snapshot,await read(STORE),meta,()=>{});","const hostRequest=async(op,{snapshot,meta,keys})=>op==='raw-read-many'?v53HostStorage({operation:op,keys}):commitData(snapshot,await read(STORE),meta,()=>{});")
 stub=stub.replace('requests=rowsWritten=maxBatch=maxActive=playerRequests=0;','requests=rowsWritten=maxBatch=maxActive=playerRequests=readRequests=readGroupMax=0;')
 stub+=r"""
// Match the real desktop bridge capability flags. The preflight's simplified
// guard must not hide a missing directStorage flag in the assembled test.
const window={FutBRDesktop:{available:true,directStorage:true,readMany,read}};
let browserTransactions=0,browserReadFailure=false;
async function openDB(){
 A(!window.FutBRDesktop?.available&&!window.FutBRDesktop?.directStorage,'Native storage unexpectedly entered IndexedDB');
 return {transaction:(store,mode)=>{
  A.equal(store,'saves');A.equal(mode,'readonly');browserTransactions++;
  const tx={objectStore(name){
   A.equal(name,'saves');
   return {get(key){
    const q={};queueMicrotask(()=>{q.result=disk.has(key)?clone(disk.get(key)):undefined;q.onsuccess?.();});return q;
   }};
  }};
  setImmediate(()=>{if(browserReadFailure){tx.error=Error('injected browser read');tx.onerror?.();}else tx.oncomplete?.();});
  return tx;
 }};
}
const v18352ApplyArchivedRow=(d,e)=>{if(e[1]===null)d[e[0]]=e[2];else (d[e[0]]??={})[e[1]]=e[2];};
"""
 # Avoid duplicate actual lexical Worker yield helper.
 if 'const v18422WorkerYield=' in ow:stub=stub.replace(',v18422WorkerYield=yieldUI','')
 def worker(name,w,c,new):
  return 'const '+name+'=(()=>{\n'+ARCHIVE_CODEC+'\n'+w+'\n'+c+'\nreturn {save:v18417WriteCheckpoint,load:v171DecodeManifest,point:v18417Point'+(',size:v18432GroupSize,cost:v18432StoredCost' if new else '')+'};})();\n'
 code=stub+'\n'+wcodec+'\n'+bridge+'\n'+worker('oldWorker',ow,oc,False)+worker('nextWorker',nw,nc,True)+prev.storage_factory('oldUI',ou,ucodec,loader,ARCHIVE_CODEC)+prev.storage_factory('nextUI',nu,ucodec,loader,ARCHIVE_CODEC)+TEST
 return prev.run(code)
def browser_test():
 from playwright.sync_api import sync_playwright
 # Deliberately instantiate legacy fixed-width styling after the new rule,
 # as dynamic game styles are inserted after DOM construction.
 legacy="""
 *{box-sizing:border-box}body{margin:0;background:#101d30;color:#fff}
 .v513-team-inspector{width:100%;height:100vh;padding:12px}.v1896-readonly-page{height:100%;display:flex;flex-direction:column}.v1893-grid{flex:1;min-height:0;display:grid;grid-template-columns:2.5fr 1fr 1.25fr;gap:8px}.panel{border:1px solid #53627b;min-height:0;min-width:0;display:flex;flex-direction:column}.panel-head{height:35px;padding:10px}.panel-body{flex:1;min-height:0;padding:6px;overflow:hidden}.v1893-bench-host{height:100%}.v1896-readonly-bench{height:100%;display:grid;grid-template-rows:repeat(12,minmax(0,1fr));gap:3px}.v5-reserve{width:238px!important;max-width:238px!important;display:grid;grid-template-columns:34px 1fr 54px;border:1px solid #9bbde2;border-radius:6px;background:#a5c5de;--v538-kit-text:#111827;color:var(--v538-kit-text)}.v5-tile-name{font-weight:bold;font-size:12px}.v5-tile-meta{font-size:10px}.v5-shirt{background:#00294d}.v5-energy{display:block;height:12px;background:#76bf51;border-radius:9px;font-size:10px;text-align:center}.v5-reserve.used{opacity:.55}
 @media(max-width:900px){.v1893-grid{grid-template-columns:1fr 260px}.v600-controls-panel{grid-column:1/-1}.v600-pitch-panel{min-height:200px}.v1893-grid{min-height:650px}.v513-team-inspector{overflow-y:auto}}
 """
 def html(n):
  row=lambda i:'<div class="v5-reserve v538-kit-card'+(' used' if i==1 else '')+'"><span class="v5-shirt">85</span><span class="v5-tile-name">Jogador Nome Completo '+str(i)+'</span><span class="v5-tile-meta">LAT</span><span class="v5-energy">79%</span></div>'
  return '<style>'+CSS+'</style><style>'+legacy+'</style><div id="modal-root"><div class="v513-team-inspector" data-team="aston"><div class="v1896-readonly-page"><h2>Táticas · Aston Villa <small>Somente leitura</small> <button data-action="v1897-resume-match">Retomar partida</button></h2><div class="v1893-grid"><section class="panel v600-pitch-panel">Equipe em campo</section><section class="panel v600-bench-panel"><div class="panel-head">Banco de jogo '+str(n)+' / 12</div><div class="panel-body"><div class="v1893-bench-host"><div class="v600-bench-list v1893-live-list v1896-readonly-bench">'+''.join(row(i) for i in range(n))+'</div></div></div></section><section class="panel v600-controls-panel">Estatísticas</section></div></div></div></div>'
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  page=browser.new_page()
  for w,h in [(1920,1080),(1366,768),(1024,640),(760,680)]:
   for n in (7,12):
    page.set_viewport_size({'width':w,'height':h});page.set_content(html(n))
    report=page.evaluate("""()=>{const list=document.querySelector('.v1896-readonly-bench'),cards=[...list.querySelectorAll('.v5-reserve')];return {fullWidthBench:cards.every(c=>Math.abs(c.getBoundingClientRect().width-list.clientWidth)<3),sameCardColumns:cards.every(c=>getComputedStyle(c).gridTemplateColumns.split(' ').length===3&&getComputedStyle(c.querySelector('.v5-shirt')).backgroundColor==='rgba(0, 0, 0, 0)'),readOnlyPreserved:cards.every(c=>!c.hasAttribute('draggable')&&!c.hasAttribute('data-v5-player'))&&!!document.querySelector('[data-action="v1897-resume-match"]'),allReserveCardsReachable:cards.length===Number(document.querySelector('.panel-head').textContent.match(/\\d+/)[0])&&list.scrollWidth<=list.clientWidth+2&&list.scrollHeight>=cards.at(-1).offsetHeight};}""")
    assert all(report.values()),(w,h,n,report)
  browser.close()
 return report
def main():
 pre=sys.argv[1] in ('--preflight','--logic-only');root=None if pre else Path(sys.argv[1]);source=None
 if root:
  source=(root/'src/index.html').read_text(encoding='utf8')
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from fast_career_io_18435 import verify_18435_inventory,restore_predecessor_18435
  assert verify_18435_inventory(source,audit)==128
  final_source=source;source=restore_predecessor_18435(source)
  from premium_welcome_18434 import verify_18434_inventory,restore_predecessor_18434
  assert verify_18434_inventory(source,audit)==128
  source=restore_predecessor_18434(source)
  from history_scroll_fast_codec_18433 import verify_18433_inventory,restore_predecessor_18433
  assert verify_18433_inventory(source,audit)==128
  source=restore_predecessor_18433(source)
  assert verify_18432_inventory(source,audit)==128
 report={'ok':True,'version':VERSION,**storage_test(source)}
 if sys.argv[1]=='--logic-only':print(json.dumps(report));return
 report.update(browser_test());assert all(report.get(k) is True for k in FIELDS),report
 if root:
  report['sourceSha256']=hashlib.sha256(final_source.encode()).hexdigest()
  (root/'tactics-bounded-io-18432-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
