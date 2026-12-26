"""Exercise the actual packed checkpoint codec and both storage writers.

The long-career benchmark requires no player writes on clean/metadata-only
exit. Reproduce the divergent chunk boundaries with dense records that reach
the byte cap before the row cap, then test current content, not dirty flags.
"""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile
from disk_first_return_18417 import WORKER,align_ui_player_writer
from fix_player_checkpoint_reuse_18373 import WORKER as HASH_WORKER,patch_unpackers
from fix_save_memory_runtime_18373 import UI_RUNTIME
from optimize_player_storage import helper

HARNESS=r"""
const assert=require('node:assert/strict'),crypto=require('node:crypto');
if(!globalThis.crypto)globalThis.crypto=crypto.webcrypto;
const STORE='test',KEY=STORE,V171_FORMAT='GFC_SHARDED_171',shards=['players','teams','coaches','schedule','competitions','competitionStats','allTimeStats'],V171_SHARDS=shards;
const disk=new Map(),clone=v=>structuredClone(v),put=(k,v)=>disk.set(k,clone(v));
let diskRevision=0,checkpoint=null,workerWrites=0,uiWrites=0,maxRows=0;
const read=async key=>disk.has(key)?clone(disk.get(key)):null;
const database=async()=>({});
const v171ShardKey=(token,key,i)=>KEY+':v171:'+token+':'+key+':'+i;
async function v18181RawWriteMany(entries){for(const e of entries){put(e.key,e.value);if(e.key.includes(':players:'))workerWrites++;}}
async function v171DropManifest(){}
async function v18343Fingerprint(rows){return crypto.createHash('sha256').update(JSON.stringify(rows)).digest('hex')}
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
let state=null;
const stats={fingerprintBufferAllocations:0,fingerprintAllocatedBytes:0,fingerprintRetainedBytes:0,maxFingerprintBufferBytes:0,fingerprintFallbacks:0,fingerprintCalls:0,fingerprintInputBytes:0,maxEncodedChunkBytes:0,maxRowsPerChunk:0,chunksReused:0,chunksWritten:0,playerChunksWritten:0};
async function writeMany(entries){for(const e of entries){put(e.key,e.value);if(e.key.includes(':players:'))uiWrites++;}}
const yieldUI=()=>Promise.resolve();
// Full packed data, including known fields, nested extra fields, UTF-8 and
// property ordering after unpack. Byte cost triggers several short chunks.
const fixture=year=>{
 const s={v1903CareerId:'dense',userCoachId:'coach',futbrSaveId:'save',user:'a',userEmployed:true,year,day:17,v640National:{userTeam:null},players:{},teams:[{id:'a'}],coaches:{},schedule:[],competitions:{},competitionStats:{},allTimeStats:{}};
 for(let i=0;i<3203;i++){
  const id='p'+i,skills={};for(let k=0;k<30;k++)skills['skill'+k]=50+(i+k)%50;
  s.players[id]={id,clubId:'t'+i%17,name:'João Gonçalves '+i,pos:'MC',age:20+i%15,skills,ageEstimated:false,real:true,starYears:[2026,2027],potential:80,wage:1000+i,fitness:99,morale:75,contract:2030,natCode:'BRA',secondaryPositions:['ME','MD'],archetype:'Técnico',profile:{bio:'Histórico de carreira e formação | '.repeat(20),i},customHistory:[{year:2028,club:'Clube '+i%17,apps:35,goals:3}]};
 }
 return s;
};
async function reloadPlayers(spec){
 const out={};
 for(const ck of spec.keys){const item=await read(ck);assert(item.format===v18191uPlayerFormat);maxRows=Math.max(maxRows,item.count);for(const [id,p] of await v18191uDecodePlayerChunk(item))out[id]=p;}
 return out;
}
(async()=>{
 const results=[];
 for(const year of [2028,2029,2035]){
  disk.clear();workerWrites=uiWrites=0;state=fixture(year);
  const point=v18417Point(state),old={format:V171_FORMAT,version:1,token:'initial',year,day:16,revision:1,root:{...point,day:16},collections:{}};
  put(STORE,old);
  await v18417WriteCheckpoint(state,point);const current=await read(STORE),spec=current.collections.players;
  const rowLimit=year>=2029?512:768;
  assert(spec.keys.length>Math.ceil(Object.keys(state.players).length/rowLimit),'Fixture must exercise the byte cap rather than only row limit');
  assert(spec.hashes.every(h=>typeof h==='string'&&h.length===64));
  const original=state.players,restored=await reloadPlayers(spec);assert.deepEqual(restored,original);
  state.players=restored;
  const ui=await writeCollection('ui', 'players',restored,spec,()=>{});
  assert.equal(uiWrites,0,'No unchanged player shard may be rewritten on a metadata-only UI save');
  assert.deepEqual(ui.keys,spec.keys);assert.deepEqual(ui.hashes,spec.hashes);
  // Changed player content must still be persisted and the original previous
  // checkpoint must remain recoverable; no shortcut based on metadata.
  // Change a number to another number with the same cost, so no other chunk
  // boundaries change and exactly one content hash should change.
  restored.p1300.wage+=1;
  const changed=await writeCollection('changed','players',restored,ui,()=>{});
  assert.equal(uiWrites,1);assert.equal(changed.keys.filter((k,i)=>k!==ui.keys[i]).length,1);
  assert.deepEqual(await reloadPlayers(changed),restored);
  assert.deepEqual(await reloadPlayers(spec),original);
  put(STORE,{...current,token:'ui-changed',collections:{...current.collections,players:changed}});
  const before=workerWrites;
  await v18417WriteCheckpoint(state,point);
  assert.equal(workerWrites,before,'Worker must also reuse the UI packed chunks');
  const roundTrip=(await read(STORE)).collections.players;
  assert.deepEqual(roundTrip.keys,changed.keys);assert.deepEqual(roundTrip.hashes,changed.hashes);
  results.push({year,players:Object.keys(restored).length,chunks:spec.keys.length,unchangedUiWrites:0,changedUiWrites:1,unchangedWorkerWrites:0});
 }
 console.log(JSON.stringify({ok:true,version:'18.417.0',realCodec:true,byteAndRowBoundsAligned:true,completeDataPreserved:true,unchangedDiskToUiWrites:0,unchangedUiToDiskWrites:0,changedShardPersisted:true,previousCheckpointPreserved:true,results,maxRows}));
})().catch(e=>{console.error(e);process.exitCode=1});
"""

def slice_code(s, start,end):
 a=s.index(start);return s[a:s.index(end,a)]

def player_codec(prefix):
 # The checked-in original helper plus the actual 18.373 unpacker/encoder
 # changes. Final-source mode extracts the same functions from shipped HTML.
 from fix_player_checkpoint_reuse_18373 import legacy_unpacker,fast_unpacker
 h=helper(prefix).replace(legacy_unpacker(prefix),fast_unpacker(prefix))
 if prefix=='v18191w':
  h=h.replace('async function v18191wEncodePlayerChunk(rows){const packed=rows.map(([id,p])=>v18191wPackPlayer(p,id)),text=JSON.stringify(packed);',
   'async function v18191wEncodePlayerChunk(rows,prepared18373=null){const packed=prepared18373?.packed||rows.map(([id,p])=>v18191wPackPlayer(p,id)),text=prepared18373?.text??JSON.stringify(packed);')
 return h

def preflight_ui():
 # Reproduce the existing canonical writer exactly; change only the
 # compatibility/hash anchors applied by fix_player_checkpoint_reuse_18373.
 r=UI_RUNTIME
 r=r.replace(' async function writeCollection(token,key,value,previous,check){'," const playerHashFormat18373='sha256-player-packed-json-v1';\n async function writeCollection(token,key,value,previous,check){",1)
 r=r.replace("(key!=='players'||previous.encoding===v18191uPlayerFormat)?previous:null;","(key!=='players'||previous.encoding===v18191uPlayerFormat&&previous.archiveHash===playerHashFormat18373)?previous:null;",1)
 r=r.replace('const at=index++,hash=await fingerprint(raw);hashes.push(hash);',"const at=index++,hash=await fingerprint(key==='players'?raw.map(([id,p])=>v18191uPackPlayer(p,id)):raw);hashes.push(hash);",1)
 r=r.replace("return {isArray,length:isArray?value.length:0,keys,hashes,archiveHash:'sha256-json-v1',","return {isArray,length:isArray?value.length:0,keys,hashes,archiveHash:key==='players'?playerHashFormat18373:'sha256-json-v1',",1)
 return align_ui_player_writer(r)

def codec_from_source(s,prefix):
 # Each helper ends with the decoder on a single line. The unpacker is
 # multiline after the 18.373 shape correction; preserve it in full.
 a=s.index('const '+prefix+'PlayerFields=')
 b=s.index('\n',s.index('async function '+prefix+'DecodePlayerChunk(',a))
 return s[a:b]

def main():
 pre=sys.argv[1]=='--preflight'
 root=None if pre else Path(sys.argv[1])
 if pre:
  worker,hash_worker,wcodec,ucodec,runtime=WORKER,HASH_WORKER,player_codec('v18191w'),player_codec('v18191u'),preflight_ui()
 else:
  s=(root/'src/index.html').read_text(encoding='utf8')
  worker=slice_code(s,'/* FUTBR_DISK_FIRST_RETURN_18417:','async function streamVacationWorld125(')
  hash_worker=slice_code(s,'/* FUTBR_PLAYER_CHECKPOINT_REUSE_18373_WORKER','const v18343HistoricalKeys=new Set([')
  wcodec,ucodec=codec_from_source(s,'v18191w'),codec_from_source(s,'v18191u')
  runtime=slice_code(s,'/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */')
 fp=slice_code(runtime,' const FINGERPRINT_RETAIN_BYTES=',' function applyLegacyArchive(')
 writer=slice_code(runtime,' const playerHashFormat18373=', ' async function saveSharded(')
 # Worker and UI legitimately use separate scopes for the shared helpers.
 code=wcodec+'\n'+ucodec+'\n'+hash_worker+'\n'+worker+'\nconst writeCollection=(()=>{\n'+fp+'\n'+writer+'\nreturn writeCollection;})();\n'+HARNESS
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'test.cjs';p.write_text(code,encoding='utf8')
  result=subprocess.run(['node','--max-old-space-size=768',str(p)],capture_output=True,text=True,timeout=180)
  if result.returncode:raise RuntimeError(result.stderr[-5000:])
  report=json.loads(result.stdout.strip().splitlines()[-1])
 if root:report['sourceSha256']=hashlib.sha256(s.encode()).hexdigest()
 print(json.dumps(report),flush=True)
 if root:(root/'disk-player-reuse-18417-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':main()
