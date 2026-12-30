"""Narrow read-only tactics parity; amortize IPC on known bounded payloads.
The SHA and exact payloads remain unchanged. Optional cost metadata is saved
only for confirmed chunks, never used to infer content equality.
"""
from pathlib import Path
import sys,json,hashlib
from optimize_runtime_18421 import apply_edits
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.432.0'
PREDECESSOR='18.431.0'
PUBLISHED_PREDECESSOR_SHA256='17b58f0e15e1d1391a911ed85641ebfe979d21dcdde64b3c4527d7d9377429ad'
MARK='FUTBR_TACTICS_BOUNDED_IO_18432'
CSS=r"""
/* FUTBR_TACTICS_BOUNDED_IO_18432: same full-width reserve rows as own board.
   Explicitly remove legacy fixed card width and implicit grid columns. */
body #modal-root .v513-team-inspector .v1896-readonly-page .v600-bench-panel>.panel-body{
 display:flex!important;flex-direction:column!important;align-items:stretch!important;min-width:0!important;min-height:0!important;width:100%!important;box-sizing:border-box!important;
}
body #modal-root .v513-team-inspector .v1896-readonly-page .v600-bench-panel .v1893-bench-host{
 display:flex!important;flex:1 1 auto!important;align-items:stretch!important;width:100%!important;max-width:none!important;min-width:0!important;min-height:0!important;
}
body #modal-root .v513-team-inspector .v1896-readonly-page .v600-bench-panel .v1896-readonly-bench{
 display:grid!important;grid-template-columns:minmax(0,1fr)!important;grid-template-rows:repeat(12,minmax(38px,1fr))!important;
 width:100%!important;min-width:0!important;max-width:none!important;min-height:0!important;flex:1 1 auto!important;justify-items:stretch!important;align-items:stretch!important;
 gap:3px!important;overflow-x:hidden!important;overflow-y:auto!important;box-sizing:border-box!important;
}
body #modal-root .v513-team-inspector .v1896-readonly-page .v600-bench-panel .v1896-readonly-bench .v5-reserve{
 width:100%!important;max-width:none!important;min-width:0!important;grid-column:1!important;justify-self:stretch!important;
 display:grid!important;grid-template-columns:34px minmax(0,1fr) 54px!important;grid-template-rows:1fr 1fr!important;box-sizing:border-box!important;align-items:center!important;
 padding:2px 5px!important;gap:0 5px!important;overflow:hidden!important;cursor:default!important;
}
body #modal-root .v513-team-inspector .v1896-readonly-page .v600-bench-panel .v1896-readonly-bench .v5-reserve .v5-shirt{
 grid-row:1/3!important;align-self:center!important;justify-self:stretch!important;width:auto!important;min-width:0!important;max-width:none!important;height:auto!important;min-height:0!important;
 padding:0!important;background:transparent!important;box-shadow:none!important;border:0!important;text-shadow:none!important;color:var(--v538-kit-text,#f6fff9)!important;font-weight:950!important;font-size:13px!important;
}
body #modal-root .v513-team-inspector .v1896-readonly-page .v600-bench-panel .v1896-readonly-bench .v5-tile-name,
body #modal-root .v513-team-inspector .v1896-readonly-page .v600-bench-panel .v1896-readonly-bench .v5-tile-meta{grid-column:2!important;min-width:0!important;max-width:100%!important;overflow:hidden!important;text-overflow:ellipsis!important;white-space:nowrap!important;}
body #modal-root .v513-team-inspector .v1896-readonly-page .v600-bench-panel .v1896-readonly-bench .v5-energy{grid-column:3!important;grid-row:1/3!important;justify-self:end!important;width:54px!important;min-width:54px!important;max-width:54px!important;margin:0!important;}
"""
# A serialized gzip-base64 payload from the actual encoder is ASCII and has
# only bounded fixed metadata. Use a conservative factor, not raw player cost.
# Unknown encodings and old size-less player chunks are deliberately alone.
HELP=r"""
const v18432MaxIOBytes=1536*1024,v18432MaxIOCount=4;
function v18432StoredCost(payload,rawCost,players){
 if(players){
  if(payload?.format!=='FUTBR_PLAYERS_PACKED_GZIP_V1'||payload.encoding!=='gzip-base64'||typeof payload.data!=='string')return null;
  return payload.data.length*6+256;
 }
 return Number.isSafeInteger(rawCost)&&rawCost>0&&rawCost<=384*1024?rawCost+256:null;
}
function v18432KnownCost(spec,index){
 const n=spec?.v18432StoredCosts?.[index];
 return Number.isSafeInteger(n)&&n>0&&n<=v18432MaxIOBytes?n:null;
}
function v18432GroupSize(spec,keys,start){
 const first=v18432KnownCost(spec,start);if(!first)return 1;
 let count=1,cost=first+String(keys[start]).length*6+128;
 while(count<v18432MaxIOCount&&start+count<keys.length){
  const n=v18432KnownCost(spec,start+count),extra=n===null?Infinity:n+String(keys[start+count]).length*6+128;
  if(cost+extra>v18432MaxIOBytes)break;
  cost+=extra;count++;
 }
 return count;
}
"""
# This worker decoder now uses one native bridge transaction per group, not
# four independent requests. Legacy blocks or missing cost metadata stay
# single. No read-ahead/prefetch and no simultaneous decoded player arrays.
WREAD=r"""
async function v18432WorkerReadMany(keys){
 if(!Array.isArray(keys)||!keys.length||keys.length>4||!keys.every(k=>typeof k==='string'))throw Error('Lote de leitura inválido.');
 if(keys.length===1)return [await read(keys[0])];
 const d=await database();
 if(!d)return hostRequest('raw-read-many',{keys});
 return new Promise((res,rej)=>{
  const out=new Array(keys.length),tx=d.transaction('saves','readonly'),os=tx.objectStore('saves');
  keys.forEach((k,i)=>{const q=os.get(k);q.onsuccess=()=>{out[i]=q.result;};});
  tx.oncomplete=()=>res(out);tx.onerror=()=>rej(tx.error||Error('Falha na leitura em lote.'));
  tx.onabort=()=>rej(tx.error||Error('Leitura interrompida.'));
 });
}
"""
WORKER_START='function* v18417Rows(v,path){'
W_STAGE_OLD='''  const cost=bytes+storageKey.length*6+128;
  if(players||bytes>v18417Limit||cost>maxWriteCost){'''
W_STAGE_NEW='''  const storedCost=v18432StoredCost(payload,bytes,players),cost=(storedCost??Infinity)+storageKey.length*6+128;
  if(storedCost===null||(!players&&bytes>v18417Limit)||cost>maxWriteCost){'''
W_SPEC_OLD="const spec={isArray,length:isArray?v.length:0,keys:[],hashes:[],archiveHash,"
W_SPEC_NEW="const spec={isArray,length:isArray?v.length:0,keys:[],hashes:[],v18432StoredCosts:[],archiveHash,"
W_REUSE_OLD='if(canReuse){spec.keys.push(prior.keys[at]);reused++;}'
W_REUSE_NEW='if(canReuse){spec.keys.push(prior.keys[at]);spec.v18432StoredCosts.push(players?v18432KnownCost(prior,at):v18432StoredCost(raw,bytes,false));reused++;}'
W_WRITE_OLD='await stageWrite(storageKey,payload,bytes,players);spec.keys.push(storageKey);'
W_WRITE_NEW='await stageWrite(storageKey,payload,bytes,players);spec.keys.push(storageKey);spec.v18432StoredCosts.push(players||hash?v18432StoredCost(payload,bytes,players):null);'
# UI player writer queues only encoded payloads. Keep the old single fallback
# for JSON/unrecognised data. Push metadata only after deciding the exact key.
UI_ANCHOR=' async function writeCollection(token,key,value,previous,check){'
UI_QUEUE_OLD='const keys=[],hashes=[];let rows=[],index=0,playerCost18417=0;'
UI_QUEUE_NEW=r'''const keys=[],hashes=[],v18432StoredCosts=[];let rows=[],index=0,playerCost18417=0;
  let v18432Queue=[],v18432QueueCost=0;
  const v18432Drain=async()=>{
   if(!v18432Queue.length)return;
   const batch=v18432Queue;v18432Queue=[];v18432QueueCost=0;
   check();await writeMany(batch);check();await yieldUI();
  };
  const v18432Stage=async(entry,cost)=>{
   const bytes=(cost??Infinity)+entry.key.length*6+128;
   if(bytes>v18432MaxIOBytes){await v18432Drain();check();await writeMany([entry]);check();await yieldUI();return;}
   if(v18432Queue.length&&(v18432Queue.length>=v18432MaxIOCount||v18432QueueCost+bytes>v18432MaxIOBytes))await v18432Drain();
   v18432Queue.push(entry);v18432QueueCost+=bytes;
   if(v18432Queue.length>=v18432MaxIOCount)await v18432Drain();
  };'''
UI_REUSE_OLD='keys.push(compatible.keys[at]);stats.chunksReused++;return;'
UI_REUSE_NEW='keys.push(compatible.keys[at]);v18432StoredCosts.push(key===\'players\'?v18432KnownCost(compatible,at):null);stats.chunksReused++;return;'
UI_WRITE_OLD='''   check();await writeMany([{key:ck,value:payload}]);keys.push(ck);stats.chunksWritten++;
   if(key==='players')stats.playerChunksWritten++;
   await yieldUI();'''
UI_WRITE_NEW='''   const storedCost=v18432StoredCost(payload,null,key==='players');
   await v18432Stage({key:ck,value:payload},storedCost);keys.push(ck);v18432StoredCosts.push(storedCost);stats.chunksWritten++;
   if(key==='players')stats.playerChunksWritten++;
   // Cooperative yields even when a compressed chunk has only been queued.
   if(index%4===0){check();await yieldUI();}'''
UI_END_OLD="""  await flush();
  return {isArray,length:isArray?value.length:0,keys,hashes,archiveHash:key==='players'?playerHashFormat18373:'sha256-json-v1',"""
UI_END_NEW="""  await flush();await v18432Drain();check();
  return {isArray,length:isArray?value.length:0,keys,hashes,v18432StoredCosts,archiveHash:key==='players'?playerHashFormat18373:'sha256-json-v1',"""
AL_SPEC_OLD="const spec={isArray,length:isArray?value.length:0,keys:[],hashes:[],archiveHash:'sha256-json-v1',nested};"
AL_SPEC_NEW="const spec={isArray,length:isArray?value.length:0,keys:[],hashes:[],v18432StoredCosts:[],archiveHash:'sha256-json-v1',nested};"
AL_REUSE_OLD='const at=index++,hash=await fingerprint(raw);spec.hashes.push(hash);'
AL_REUSE_NEW='const at=index++,hash=await fingerprint(raw);spec.hashes.push(hash);spec.v18432StoredCosts.push(hash?v18432StoredCost(raw,bytes,false):null);'
WD_LOOP_OLD='''for(let i=0;i<keys.length;i++){
    const chunks=[await read(keys[i])];'''
WD_LOOP_NEW='''for(let i=0;i<keys.length;){
    const stride=v18432GroupSize(spec,keys,i),partKeys=keys.slice(i,i+stride);
    const chunks=await v18432WorkerReadMany(partKeys);
    if(!Array.isArray(chunks)||chunks.length!==partKeys.length)throw Error('Leitura parcial de blocos do save.');'''
WD_ROWS_OLD='''    for(let rows of chunks||[]){'''
WD_ROWS_NEW='''    for(let j=0;j<chunks.length;j++){
     let rows=chunks[j];chunks[j]=null;'''
WD_END_OLD='if(i+1<keys.length)await new Promise(r=>setTimeout(r,0));'
WD_END_NEW='i+=stride;if(i<keys.length)await v18422WorkerYield();'
HOST_OLD="if(m.operation==='read')return window.FutBRDesktop.read(m.key);"
HOST_NEW=HOST_OLD+r"""
  if(m.operation==='raw-read-many'){
   if(!Array.isArray(m.keys)||!m.keys.length||m.keys.length>4||!m.keys.every(k=>typeof k==='string'))throw Error('Lote de leitura inválido.');
   if(typeof window.FutBRDesktop.readMany==='function')return window.FutBRDesktop.readMany(m.keys);
   const out=[];for(const k of m.keys)out.push(await window.FutBRDesktop.read(k));return out;
  }"""
# The Worker opens IndexedDB directly where possible. If it cannot, the
# host-side bridge can service the same bounded transaction in the browser.
HOST_WEB_OLD="if(m.operation==='read')return new Promise((res,rej)=>{const q=d.transaction('saves','readonly').objectStore('saves').get(m.key);q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error);});"
HOST_WEB_NEW=HOST_WEB_OLD+r"""
 if(m.operation==='raw-read-many'){
  if(!Array.isArray(m.keys)||!m.keys.length||m.keys.length>4||!m.keys.every(k=>typeof k==='string'))throw Error('Lote de leitura inválido.');
  return new Promise((res,rej)=>{
   const out=new Array(m.keys.length),tx=d.transaction('saves','readonly'),os=tx.objectStore('saves');
   m.keys.forEach((k,i)=>{const q=os.get(k);q.onsuccess=()=>{out[i]=q.result;};});
   tx.oncomplete=()=>res(out);tx.onerror=()=>rej(tx.error||Error('Falha na leitura em lote.'));tx.onabort=()=>rej(tx.error||Error('Leitura interrompida.'));
  });
 }"""
def worker_edits():
 return [(WORKER_START,HELP+WREAD+'\n'+WORKER_START,'bounded worker stored payload helpers'),
 (W_STAGE_OLD,W_STAGE_NEW,'batch already compressed player writes only'),
 (W_SPEC_OLD,W_SPEC_NEW,'worker optional stored costs'),
 (W_REUSE_OLD,W_REUSE_NEW,'reuse cost only after content proof'),
 (W_WRITE_OLD,W_WRITE_NEW,'record actual stored cost')]
def ui_edits():
 return [(UI_ANCHOR,HELP+'\n'+UI_ANCHOR,'UI bounded payload helper'),
 (UI_QUEUE_OLD,UI_QUEUE_NEW,'UI compressed write queue'),
 (UI_REUSE_OLD,UI_REUSE_NEW,'UI verified cost reuse'),
 (UI_WRITE_OLD,UI_WRITE_NEW,'UI bounded staged player write'),
 (UI_END_OLD,UI_END_NEW,'drain before manifest'),
 (AL_SPEC_OLD,AL_SPEC_NEW,'aligned writer stored cost manifest'),
 (AL_REUSE_OLD,AL_REUSE_NEW,'aligned writer cost proof')]
# Some historical worker variants contain repeated loops, so scope the
# actual decoder and host then require exact anchors within those functions.
def decode_edits():
 return [(WD_LOOP_OLD,WD_LOOP_NEW,'bounded batched native reads'),
 (WD_ROWS_OLD,WD_ROWS_NEW,'release one stored chunk at a time'),
 (WD_END_OLD,WD_END_NEW,'yield without timer clamp')]
def scope(s,start,end,edits,reverse=False):
 a=s.index(start);b=s.index(end,a);return s[:a]+apply_edits(s[a:b],edits,reverse)+s[b:]
def patch(s,reverse=False):
 css=[('<style id="futbr-player-honors-grouped-18384">','<style id="futbr-player-honors-grouped-18384">\n'+CSS,'opponent reserve full-width parity')]
 steps=[
 lambda x:apply_edits(x,css,reverse),
 lambda x:scope(x,'/* FUTBR_DISK_FIRST_RETURN_18417:','async function streamVacationWorld125(',worker_edits(),reverse),
 lambda x:scope(x,'/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */',ui_edits(),reverse),
 lambda x:scope(x,'async function v171DecodeManifest(x){','async function decode(x){',decode_edits(),reverse),
 lambda x:scope(x,'async function v53HostStorage(m){','async function v53RecoverAfterFailure(){',[(HOST_OLD,HOST_NEW,'native batch read bridge'),(HOST_WEB_OLD,HOST_WEB_NEW,'browser batch read bridge')],reverse)]
 for f in (reversed(steps) if reverse else steps):s=f(s)
 return s
def set_version(s,reverse=False):
 for a,b in [("const EDITION='18.431.0';","const EDITION='18.432.0';"),("window.GestorFC.version='18.431.0';window.GestorFC.visualVersion='18.431.0';","window.GestorFC.version='18.432.0';window.GestorFC.visualVersion='18.432.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'desktop version')],reverse)
 return s
def restore_predecessor_18432(s):return set_version(patch(s,True),True)
def verify_18432_inventory(source,audit):
 from match_center_fast_saves_18431 import verify_18431_inventory
 assert source.count(MARK)==1
 previous=restore_predecessor_18432(source)
 assert hashlib.sha256(previous.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published 18.431'
 count=verify_18431_inventory(previous,audit);again=patch(previous)
 if "const EDITION='18.432.0';" in source:again=set_version(again)
 assert again==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode()).hexdigest()==PUBLISHED_PREDECESSOR_SHA256
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18432_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'fullWidthReadonlyBench':True,'sameSaveFormat':True,'sameHashes':True,'boundedCompressedPlayerWrites':True,'singleFlightWrites':True,'workerBatchedReads':True,'legacyFallback':True,'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'tactics-bounded-io-18432-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
