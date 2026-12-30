"""Bounded, lossless checkpoint round trip and failed-chunk regression."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile
from disk_first_return_18417 import WORKER,UI
from fix_save_memory_runtime_18373 import ARCHIVE_CODEC
from optimize_career_sync_load_18382 import LOAD
HARNESS=r"""
const assert=require('node:assert/strict'),fs=require('node:fs'),v8=require('node:v8'),zlib=require('node:zlib'),crypto=require('node:crypto'),os=require('node:os'),path=require('node:path');
const STORE='career',V171_FORMAT='GFC_SHARDED_171',FORMAT=V171_FORMAT,shards=['players','teams','coaches','schedule','competitions','competitionStats','allTimeStats'],V171_SHARDS=[...shards,'v555CareerArchive','crestOverrides'],v18373PlayerHashFormat='sha256-player-packed-json-v1',v18191wPlayerFormat='packed',v18191uPlayerFormat='packed';
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'diskreturn18417-'));
let diskRevision=0,checkpoint=null,failAfter=-1,writes=0,maxPayload=0,commits=0,storageIsLocal=false;
const filename=k=>path.join(dir,crypto.createHash('sha1').update(k).digest('hex'));
const put=(k,v)=>fs.writeFileSync(filename(k),v8.serialize(v)),read=async k=>fs.existsSync(filename(k))?v8.deserialize(fs.readFileSync(filename(k))):null;
async function readMany(keys){assert(keys.length<=4);return Promise.all(keys.map(read));}
async function database(){return storageIsLocal?{}:null}
async function hostRequest(op,{snapshot,meta}){assert.equal(op,'commit');assert(snapshot.root.v1903CareerId==='career1');assert(v8.serialize(snapshot).length<1024*1024);commits++;put(STORE+':previous',await read(STORE));put(STORE,snapshot);put(STORE+':meta',meta)}
async function v18181RawWriteMany(entries){
 if(entries[0]?.key===STORE+':previous'){assert(storageIsLocal&&entries.length===3);for(const e of entries)put(e.key,e.value);commits++;return;}
 assert(entries.length>=1&&entries.length<=4);
 if(entries.length>1){
  assert(entries.every(e=>!e.key.includes(':players:')));
  assert(Buffer.byteLength(JSON.stringify(entries))<=1536*1024,'overlarge grouped payload');
 }
 if(failAfter>=0&&writes>=failAfter)throw Error('injected I/O failure');
 for(const e of entries){const n=v8.serialize(e.value).length;maxPayload=Math.max(maxPayload,n);assert(n<1024*1024,'overlarge payload '+n);put(e.key,e.value);writes++;}

}
function v171ShardKey(token,key,i){return token+':'+key+':'+i}
async function v171DropManifest(){}
function v18373PreparePackedPlayers(rows){return {packed:rows,text:JSON.stringify(rows)}}
async function v18343Fingerprint(rows){return crypto.createHash('sha256').update(JSON.stringify(rows)).digest('hex')}
async function v18373PackedPlayerHash(p){return crypto.createHash('sha256').update(p.text).digest('hex')}
async function v18191wEncodePlayerChunk(raw,p){return {format:'packed',data:zlib.gzipSync(v8.serialize(p.packed)).toString('base64')}}
async function v18191uDecodePlayerChunk(o,apply=null){const rows=v8.deserialize(zlib.gunzipSync(Buffer.from(o.data,'base64')));if(apply){for(const [id,p] of rows)apply(p);return null;}return rows;}
const yieldUI=()=>Promise.resolve();
function applyLegacyArchive(){throw Error('Unexpected legacy archive')}
let session=1,world=null,baseline={},v150ManualSavePromise=null,v18117SyncSeq=0,v126TeamSig,v126RosterSig,v126CoachSig,v126CompSig,v126AllSig,v126CompetitionSig,v131TeamIndex;
let acked=false,graphReleased=false,messages=[];
const National={release(){}},self={postMessage(m){assert(v8.serialize(m).length<8192);assert(!m.root&&!m.rows&&!m.players);messages.push(m)}};
async function v18117WaitSyncAck(seq){assert.equal(seq,1);acked=true}
function v18373ReleaseWorkerGraph(){assert(acked);world=null;graphReleased=true}
function fixture(){
 const s={v1903CareerId:'career1',userCoachId:'coach1',futbrSaveId:'save1',year:2029,day:140,user:'a',userEmployed:true,players:{},teams:[{id:'a',roster:['p1']}],coaches:{coach1:{id:'coach1'}},schedule:[{type:'cup',fixtures:[]}],competitions:{b:{name:'league'}},competitionStats:{league:{}},allTimeStats:{},v555CareerArchive:{2026:{p:{},n:['a','b']},2027:{p:{x:'10,2'},n:[]},2028:{p:{y:'30,5'},n:[]}},v622TransferOffers:[{id:'o1',fee:1234567}],v18395Loans:{p1:{id:'p1',ownerId:'a'}},crestOverrides:{a:'x'},v640National:{userTeam:null,history:[{winner:'b'}]},custom:{flags:[null,,3],big:{}}};
 for(let i=0;i<225343;i++){const id='p'+i;s.players[id]={id,name:'Jogador '+i,age:20+i%10,skills:{att:i%99,def:60},honors538:[{year:2026,key:'liga'}]};if(i<30000){s.competitionStats.league[id]={goals:i%22,apps:20,clubs:{a:'Clube A'},history:'a'.repeat(80)};s.v555CareerArchive[2026].p[id]='9,2,22,1800';s.custom.big[id]={v:i};}}
 return s;
}
(async()=>{
 try{
  let s=fixture(),point=v18417Point(s);
  const old={format:FORMAT,version:1,token:'original',year:2028,day:130,revision:7,root:{...point,year:2028,day:130},collections:{}};
  put(STORE,old);put(STORE+':previous',{...old,token:'older'});
  failAfter=3;await assert.rejects(v18417WriteCheckpoint(s,point),/injected I\/O/);assert.deepEqual(await read(STORE),old);assert.equal(commits,0);
  failAfter=-1;world=s;await v18417DiskReturn();assert(acked&&graphReleased&&world===null);assert.equal(messages[0].kind,'vac-sync-disk-start');assert.equal(messages.at(-1).kind,'vac-sync-disk-ready');assert.equal(commits,1);
  const manifest=await read(STORE);assert.equal(manifest.token,messages.at(-1).receipt.token);assert.deepEqual(await read(STORE+':previous'),old);
  const restored=await hydrateManifest(manifest);assert.deepEqual(restored,s);assert.equal(Object.keys(restored.players).length,225343);
  assert(v8.serialize(s.competitionStats).length>1024*1024);
  // The browser's manifest transaction uses the identical chunk format.
  storageIsLocal=true;s.day++;point=v18417Point(s);const next=await v18417WriteCheckpoint(s,point);
  assert(next.reused>0);assert.equal((await read(STORE)).day,s.day);assert.equal((await read(STORE+':previous')).token,manifest.token);
  console.log(JSON.stringify({ok:true,version:'18.417.0',players:225343,allFieldsAndHistoryPreserved:true,metadataOnlyReturn:true,boundedWrites:true,atomicPreviousCheckpoint:true,actualArchiveDecoder:true,previousSavePreservedOnIoFailure:true,hashReuse:true,workerGraphReleased:true,maxPayloadBytes:maxPayload,messages:messages.length}));
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1})
"""
def main():
 pre=sys.argv[1]=='--preflight'
 root=None if pre else Path(sys.argv[1])
 worker,decoder,loader=WORKER,ARCHIVE_CODEC,LOAD
 if not pre:
  source=(root/'src/index.html').read_text(encoding='utf8')
  a=source.index('/* FUTBR_DISK_FIRST_RETURN_18417:');b=source.index('async function streamVacationWorld125(',a)
  worker=source[a:b]
  assert 'ctx.worker.terminate();ctx.worker=null;' in source
  assert source.index('ctx.worker.terminate();ctx.worker=null;')<source.index('const restored=await window.GestorFC.v171.hydrateManifest(raw,progress);',source.index('async function v18417Install('))
  a=source.index(' async function hydrateManifest(manifest,progress=null){');b=source.index(' async function loadDirect(progress=null,allowOwner=false){',a)
  loader=source[a:b]
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'test.cjs';p.write_text(worker+'\n'+decoder+'\n'+loader+'\n'+HARNESS,encoding='utf8')
  r=subprocess.run(['node','--max-old-space-size=1024',str(p)],text=True,capture_output=True,timeout=240)
  if r.returncode:raise RuntimeError(r.stderr[-7000:])
  report=json.loads(r.stdout.strip().splitlines()[-1])
 if root:report['sourceSha256']=hashlib.sha256(source.encode()).hexdigest()
 print(json.dumps(report),flush=True)
 if root:(root/'disk-first-return-18417-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':main()

