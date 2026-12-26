"""Use an atomic, bounded local checkpoint instead of cloning return graphs.
The existing GFC_SHARDED_171 readers, save format, and application lifecycle
remain authoritative. A complete current checkpoint is installed only after
the simulation Worker has stopped and been terminated.
"""
from pathlib import Path
import hashlib,json,sys
VERSION='18.417.0'
MARK='FUTBR_DISK_FIRST_RETURN_18417'
WORKER=r"""
/* FUTBR_DISK_FIRST_RETURN_18417: the final Worker-to-UI handoff is metadata
   only. Large object collections are saved as bounded path chunks. */
let v18417ReturnSession=null,v18417CommittedPoint=null;
const v18417Own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
const v18417Point=s=>({v1903CareerId:String(s?.v1903CareerId||''),userCoachId:String(s?.userCoachId||''),futbrSaveId:String(s?.futbrSaveId||''),user:String(s?.user||''),userEmployed:!!s?.userEmployed,year:Number(s?.year),day:Number(s?.day),national:String(s?.v640National?.userTeam||'')});
function v18417SamePoint(a,b,exact=true){
 return !!a.v1903CareerId&&!!a.userCoachId&&a.v1903CareerId===b.v1903CareerId&&a.userCoachId===b.userCoachId&&a.futbrSaveId===b.futbrSaveId&&(!exact||['user','userEmployed','year','day','national'].every(k=>a[k]===b[k]));
}
// Conservative cost, short-circuiting before allocating JSON or a key list
// for a large map. Preserve complete leaves, sparse arrays and empty objects.
const v18417Limit=384*1024;
const v18417Plain=v=>!!v&&typeof v==='object'&&(Array.isArray(v)||Object.prototype.toString.call(v)==='[object Object]');
function v18417Cost(v,limit=v18417Limit,depth=0){
 if(v===null||typeof v==='undefined')return 16;
 if(typeof v==='string')return v.length*6+16;
 if(typeof v!=='object')return 32;
 if(!v18417Plain(v)||depth>32)return limit+1;
 let n=32;
 for(const k in v)if(v18417Own(v,k)){
  n+=k.length*6+24+v18417Cost(v[k],Math.max(0,limit-n),depth+1);
  if(n>limit)return n;
 }
 return n;
}
// Canonical player partition: use exactly the same boundaries in the worker
// and UI writer, even when a player's large fields make the byte cap win.
function v18417PlayerBatchFull(rows,cost,n,year){
 return rows.length>0&&(cost+n>2*1024*1024||rows.length>=(Number(year)>=2029?512:768));
}
function* v18417Rows(v,path){
 const n=v18417Cost(v,v18417Limit/2);
 if(!v18417Plain(v)||n<=v18417Limit/2||path.length>=8){yield [path,v,'v'];return;}
 yield [path,Array.isArray(v)?v.length:null,Array.isArray(v)?'a':'o'];
 for(const k in v)if(v18417Own(v,k))yield* v18417Rows(v[k],[...path,k]);
}
async function v18417WriteCheckpoint(s,point,notify=()=>{}){
 const start=performance.now(),local=await database(),old=await read(STORE);
 let oldPrevious=await read(STORE+':previous');
 if(oldPrevious)oldPrevious={format:oldPrevious.format,collections:oldPrevious.collections};
 if(old?.format!==V171_FORMAT||!v18417SamePoint(point,v18417Point(old.root),false)||
    Number(old.year)>point.year||Number(old.year)===point.year&&Number(old.day)>point.day)
  throw Error('O save local não pertence ao ponto atual da carreira.');
 if(!local)old.root=null; // native commit keeps the prior manifest in SQLite, not in the IPC payload
 const rev=Math.max(Number(old.revision)||0,Number(diskRevision)||0)+1,
  token='disk-return-'+point.year+'-'+point.day+'-'+rev+'-'+Date.now(),root={},collections={};
 const known=new Set(V171_SHARDS),keys=[];
 let rootCost=0,readRows=0,written=0,reused=0,maxBatch=0,lastBeat=0;
 for(const k in s)if(v18417Own(s,k)){
  const v=s[k],cost=v18417Cost(v,65536);
  if(v18417Plain(v)&&(known.has(k)||cost>65536||rootCost+cost>128*1024)){
   keys.push(k);
   // Old save selectors/identity guards read this scalar without hydration.
   if(k==='v640National')root[k]={userTeam:v.userTeam||null};
  }else{Object.defineProperty(root,k,{value:v,enumerable:true,writable:true,configurable:true});rootCost+=cost;}
 }
 if(!shards.every(key=>keys.includes(key)))throw Error('Coleções essenciais ausentes antes de salvar.');
 for(let ki=0;ki<keys.length;ki++){
  const key=keys[ki],v=s[key],players=key==='players',isArray=Array.isArray(v),
   nested=players?null:key==='v555CareerArchive'?'year-path-v1':'tree-path-v1',
   archiveHash=players?v18373PlayerHashFormat:'sha256-json-v1',
   prior=old.collections?.[key],compatible=prior?.archiveHash===archiveHash&&prior.nested===nested||
      prior?.archiveHash===archiveHash&&players&&!prior.nested;
  const spec={isArray,length:isArray?v.length:0,keys:[],hashes:[],archiveHash,
   ...(players?{encoding:v18191wPlayerFormat}:{nested})};
  let rows=[],cost=0,index=0;
  const flush=async()=>{
   if(!rows.length)return;
   const raw=rows,bytes=cost;rows=[];cost=0;const at=index++;
   const packed=players?v18373PreparePackedPlayers(raw):null;
   const hash=players?await v18373PackedPlayerHash(packed):await v18343Fingerprint(raw);
   const canReuse=!!hash&&compatible&&prior.hashes?.[at]===hash&&prior.keys?.[at]&&(!players||prior.encoding===v18191wPlayerFormat);
   spec.hashes.push(hash);maxBatch=Math.max(maxBatch,bytes);
   if(canReuse){spec.keys.push(prior.keys[at]);reused++;}
   else{
    const storageKey=v171ShardKey(token,key,at),payload=players?await v18191wEncodePlayerChunk(raw,packed):raw;
    // Exactly one bounded chunk per host-storage request: no object-graph
    // batches or complete-world postMessage calls during the handoff.
    await v18181RawWriteMany([{key:storageKey,value:payload}]);spec.keys.push(storageKey);written++;
   }
   readRows+=raw.length;
   const now=performance.now();
   if(now-lastBeat>=180){lastBeat=now;notify(Math.min(48,Math.floor(48*ki/keys.length)),{written,reused});}
   if(index%8===0)await new Promise(r=>setTimeout(r,0));
  };
  for(const id in v)if(v18417Own(v,id)){
   if(players){
    // Avoid one Promise/microtask per player except at real flush boundaries.
    const row=[id,v[id]],n=v18417Cost(row);
    if(v18417PlayerBatchFull(rows,cost,n,point.year))await flush();
    rows.push(row);cost+=n;
   }else for(const row of v18417Rows(v[id],[id])){
    const n=v18417Cost(row);
    if(rows.length&&(cost+n>v18417Limit||rows.length>=768))await flush();
    rows.push(row);cost+=n;
   }
  }
  await flush();collections[key]=spec;notify(Math.min(48,Math.floor(48*(ki+1)/keys.length)),{written,reused});
 }
 if(!v18417SamePoint(point,v18417Point(s)))throw Error('A carreira mudou durante a gravação.');
 const at=Date.now(),meta={at,year:point.year,day:point.day,revision:rev,format:V171_FORMAT},
  manifest={...meta,version:1,token,root,collections};
 // The old current remains available until all chunks and the new
 // manifest are atomically published; a failed write never promotes it.
 if(local)await v18181RawWriteMany([{key:STORE+':previous',value:old},{key:STORE,value:manifest},{key:STORE+':meta',value:meta}]);
 else await hostRequest('commit',{snapshot:manifest,meta});
 diskRevision=rev;checkpoint=null;
 const keep=new Set();
 for(const m of [manifest,old])for(const spec of Object.values(m.collections||{}))for(const k of spec.keys||[])keep.add(k);
 try{await v171DropManifest(oldPrevious,keep);}catch(e){}
 return {...meta,token,bytes:0,ms:Math.round(performance.now()-start),storage:'checkpoint local 18.417',written,reused,readRows,maxBatch};
}
async function v18417DiskReturn(){
 if(!world)return;
 if(v18417ReturnSession===session)throw Error('Já existe um retorno local para esta operação.');
 v18417ReturnSession=session;
 if(v150ManualSavePromise)await v150ManualSavePromise;
 const point=v18417Point(world),syncSeq=++v18117SyncSeq;
 self.postMessage({kind:'vac-sync-disk-start',session,syncSeq,point,year:point.year,day:point.day});
 await v18117WaitSyncAck(syncSeq);
 baseline=null;checkpoint=null;
 v126TeamSig=v126RosterSig=v126CoachSig=v126CompSig=v126AllSig=v126CompetitionSig=null;v131TeamIndex=null;
 try{National.release?.();}catch(e){}
 const receipt=await v18417WriteCheckpoint(world,point,(pct,counts)=>self.postMessage({kind:'vac-sync-disk-progress',session,pct,...counts}));
 v18417CommittedPoint={session,day:point.day,year:point.year};
 v18373ReleaseWorkerGraph();
 // Never send root, players, match lists or historical records.
 self.postMessage({kind:'vac-sync-disk-ready',session,point,receipt});
}
"""
# Exactly the same cost function, cap and year limit in both lexical scopes.
PLAYER_PARTITION=WORKER[WORKER.index('const v18417Limit='):WORKER.index('function* v18417Rows(')]
PLAYER_PARTITION="const v18417Own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);\n"+PLAYER_PARTITION
UI=r"""
/* 18.417: ownership passes Worker -> durable checkpoint -> UI. */
let v18417Disk=null;
const v18417DiskStats={completed:0,failures:0,lastMs:0,written:0,reused:0,readRows:0,maxBatch:0,workerReleasedBeforeRead:false};
function v18417Paint(pct){
 v18416Heartbeat();
 const el=document.getElementById('v18119-season-sync')?.querySelector('.v18119-sync-dialog p');
 const text=Math.max(0,Math.min(99,Math.floor(pct)))+'%';if(el&&el.textContent!==text)el.textContent=text;
}
function v18417UIpoint(s){
 return {v1903CareerId:String(s?.v1903CareerId||''),userCoachId:String(s?.userCoachId||''),futbrSaveId:String(s?.futbrSaveId||''),user:String(s?.user||''),userEmployed:!!s?.userEmployed,year:Number(s?.year),day:Number(s?.day),national:String(s?.v640National?.userTeam||'')};
}
function v18417Matches(a,b,exact=true){
 return !!a?.v1903CareerId&&!!a?.userCoachId&&a.v1903CareerId===b?.v1903CareerId&&a.userCoachId===b?.userCoachId&&a.futbrSaveId===b?.futbrSaveId&&(!exact||['user','userEmployed','year','day','national'].every(k=>a[k]===b[k]));
}
async function v18417Begin(m){
 const old=state,ctx={session:m.session,point:m.point,worker:v53Worker,started:performance.now(),receipt:null,loading:false};
 try{
  v18416BeginStream({...m,root:m.point,collections:v18416Required});
  v18417Disk=ctx;
  v53Sim.patching=true;v53Sim.syncing=true;v53Sim.progress='Sincronizando a carreira';
  v18119BeginSeasonTransfer();v18360SyncStart();
  if(v52SavePromise)await v52SavePromise;
  if(!v18416Transfer.active||v18417Disk!==ctx||state!==old||v52SavePromise||v53Worker!==ctx.worker)
   throw Error('A posse da carreira mudou antes do retorno.');
  try{if(old)v547SeasonIndexCache.delete(old);}catch(e){}
  try{v555CoachCache={state:null,key:'',html:''};}catch(e){}
  try{v555ShellState=null;v260ShellLockedState=null;}catch(e){}
  try{v555MarketWarmJob=null;v555MarketWarmListJob=null;v555MarketWarmScheduled=false;}catch(e){}
  try{if(v555DecorFrame){cancelAnimationFrame(v555DecorFrame);v555DecorFrame=0;}}catch(e){}
  v18310ReleaseOldVacationState();
  // Unlike the legacy stream, no archive or override is retained from the
  // UI mirror: all definitive values come from the committed Worker world.
  if(old)for(const key in old)if(Object.prototype.hasOwnProperty.call(old,key)&&old[key]&&typeof old[key]==='object')old[key]=null;
  state=null;saved=null;v125VacIncoming=null;v52PendingState=null;v52MarketIndex=null;v81RankCacheHold=null;
  try{v5RenderedView=null;}catch(e){}
  v18417Paint(0);
  ctx.worker.postMessage({op:'vac-sync-ack',seq:Number(m.syncSeq)||0});
 }catch(e){v18417DiskStats.failures++;if(v18416Transfer.active)v18416AbortTransfer(e);else if(v18417Disk===ctx)v18417Disk=null;}
}
function v18417Ready(m){
 const ctx=v18417Disk,r=m.receipt;
 if(!v18416Transfer.active||!ctx||ctx.session!==m.session||!v18417Matches(ctx.point,m.point)||!r?.token||
    !Number.isSafeInteger(r.revision)||r.year!==ctx.point.year||r.day!==ctx.point.day)
  throw Error('Checkpoint de retorno inválido.');
 ctx.receipt=r;v18417Paint(50);
}
async function v18417Install(finished){
 const ctx=v18417Disk;
 if(!ctx||!ctx.receipt||!v18416Transfer.active||ctx.loading||finished.session!==ctx.session||
    Number(finished.year)!==ctx.point.year||Number(finished.day)!==ctx.point.day){
  v18417DiskStats.failures++;v18416AbortTransfer(Error(finished.error||'O motor encerrou sem concluir o checkpoint.'));return;
 }
 ctx.loading=true;
 try{
  if(v53Worker!==ctx.worker)throw Error('O motor mudou durante o retorno.');
  // No second world is hydrated until the first simulation Worker is gone.
  v53Worker=null;v53WorkerReady=null;
  ctx.worker.terminate();ctx.worker=null;v18417DiskStats.workerReleasedBeforeRead=true;
  const r=ctx.receipt,raw=await v52ReadRaw(STORE);
  if(raw?.format!=='GFC_SHARDED_171'||raw.token!==r.token||raw.revision!==r.revision||
     Number(raw.year)!==ctx.point.year||Number(raw.day)!==ctx.point.day||
     !v18417Matches(ctx.point,v18417UIpoint(raw.root))||
     !v18416Required.every(k=>Array.isArray(raw.collections?.[k]?.keys)))
   throw Error('O checkpoint gravado não corresponde ao retorno confirmado.');
  const progress=p=>v18417Paint(50+49*((p.collection-1)+p.done/Math.max(1,p.total))/Math.max(1,p.collections));
  progress.check=()=>{if(v18417Disk!==ctx||!v18416Transfer.active)throw Error('Retorno local cancelado.');};
  const restored=await window.GestorFC.v171.hydrateManifest(raw,progress);
  if(v18417Disk!==ctx||!v18416Transfer.active)return;
  if(!v18417Matches(ctx.point,v18417UIpoint(restored))||!restored.players||!Array.isArray(restored.teams)||!restored.teams.length||
     !Array.isArray(restored.schedule)||!restored.schedule.length)throw Error('O checkpoint não foi reconstruído integralmente.');
  v18417DiskStats.completed++;v18417DiskStats.lastMs=Math.round(performance.now()-ctx.started);
  for(const k of ['written','reused','readRows','maxBatch'])v18417DiskStats[k]=r[k]||0;
  v18417Disk=null;v18416FinishStream();
  // Re-enter the original terminal application/dismissal/loan/offer paths,
  // only now that a fully installed durable world exists. The old vacation
  // checkpoint overlay is disabled because the active manifest is already exact.
  v125VacIncoming=restored;
  v53PatchQueue.unshift({kind:'vac-sync-end',session:finished.session,day:finished.day,year:finished.year,checkpoint:false,disk18417:r},
    {...finished,rankPending:false,checkpointPending18373:false});
  v53DrainPatches();
 }catch(e){v18417DiskStats.failures++;v18417Disk=null;v18416AbortTransfer(e);}
}
window.GestorFC.diskReturn18417={status:()=>({...v18417DiskStats,active:!!v18417Disk&&v18416Transfer.active}),payload:'metadata only'};
"""

def once(s,a,b,label):
 if s.count(a)!=1:raise RuntimeError('18.417 '+label+': expected 1, got '+str(s.count(a)))
 return s.replace(a,b,1)

def align_ui_player_writer(runtime):
 # Apply only to this version's UI sharded writer. History and all non-player
 # codecs retain their existing semantics. No digest or checkpoint test is
 # bypassed: the writer still hashes every current chunk before reuse.
 runtime=once(runtime,' async function writeCollection(token,key,value,previous,check){',
    PLAYER_PARTITION+'\n async function writeCollection(token,key,value,previous,check){','UI canonical batch helper')
 runtime=once(runtime,'const keys=[],hashes=[];let rows=[],index=0;',
    'const keys=[],hashes=[];let rows=[],index=0,playerCost18417=0;','UI bounded byte counter')
 runtime=once(runtime,'const raw=rows;rows=[];const at=index++',
    'const raw=rows;rows=[];playerCost18417=0;const at=index++','UI reset batch byte counter')
 runtime=once(runtime,'const push=async row=>{rows.push(row);if(rows.length>=limit)await flush();};',
    '''const push=async row=>{
   if(key==='players'){
    const n=v18417Cost(row);
    if(v18417PlayerBatchFull(rows,playerCost18417,n,state?.year))await flush();
    rows.push(row);playerCost18417+=n;
   }else{rows.push(row);if(rows.length>=limit)await flush();}
  };''','UI exact worker boundaries')
 return runtime

def patch(s):
 for mark in ('FUTBR_SYNC_RECOVERY_18416','FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','FUTBR_PLAYER_CHECKPOINT_REUSE_18373','FUTBR_JOBWAIT_SINGLE_OWNER_18373'):
  if mark not in s:raise RuntimeError('Missing '+mark)
 if MARK in s:raise RuntimeError('Already installed')
 anchor='async function streamVacationWorld125(destructive=true,skipCheckpoint=false){'
 s=once(s,anchor,WORKER+'\n'+anchor+'\n if(destructive||skipCheckpoint)return v18417DiskReturn();','disk return dispatch')
 a=s.index('async function simulate(message){',s.index(anchor)); b=s.index(' const v124SkipFalse=',a)
 p=s[a:b]
 p=once(p,'finalDay=world?.day??finalDay;finalYear=world?.year??finalYear;',
   'finalDay=world?.day??finalDay;finalYear=world?.year??finalYear;\n   if(v18417CommittedPoint?.session===session){finalDay=v18417CommittedPoint.day;finalYear=v18417CommittedPoint.year;message.state=null;}','actual final point after graph release')
 s=s[:a]+p+s[b:]
 a=s.index('/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN');b=s.index('/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */',a)
 s=s[:a]+align_ui_player_writer(s[a:b])+s[b:]
 s=once(s,'function v18119BeginSeasonTransfer(){',UI+'\nfunction v18119BeginSeasonTransfer(){','UI disk handoff')
 a=s.rindex('v53DrainPatches=function(){');b=s.index('async function v722CatchUpAfterFocus(){',a)
 d=s[a:b]
 d=once(d,"if(m.kind==='vac-sync-start'){", """if(m.kind==='vac-sync-disk-start'){void v18417Begin(m);continue;}
   if(m.kind==='vac-sync-disk-progress'){if(v18416Transfer.active&&v18417Disk?.session===m.session)v18417Paint(m.pct);continue;}
   if(m.kind==='vac-sync-disk-ready'){v18417Ready(m);continue;}
   if(m.kind==='vac-sync-start'){""",'metadata messages on existing queue')
 d=once(d,"if(m.kind==='finished'){","if(m.kind==='finished'){\n    if(v18417Disk?.session===m.session&&v18416Transfer.active){void v18417Install(m);continue;}",'install before original finished')
 d=once(d,"if(state){v18119CompleteSeasonTransfer();v18416FinishStream();}","if(state){if(m.disk18417){v93VacCheckpointValid=false;v52SaveDirty=false;v53Saved(m.disk18417);try{window.GestorFC?.v170?._afterWorkerSave?.(m.disk18417);}catch(e){}}v18119CompleteSeasonTransfer();v18416FinishStream();}",'reuse terminal sync and save receipt')
 s=s[:a]+d+s[b:]
 a=s.index(' async function hydrateManifest(manifest,progress=null){');b=s.index(' async function loadDirect(progress=null,allowOwner=false){',a)
 load=s[a:b]
 load=once(load,'for(let i=0;i<keys.length;i+=stride){','for(let i=0;i<keys.length;i+=stride){\n    progress?.check?.();','cancel before reading a group')
 load=once(load,'for(let j=0;j<stored.length;j++){','for(let j=0;j<stored.length;j++){\n     progress?.check?.();','cancel before applying each chunk')
 s=s[:a]+load+s[b:]
 return s

def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=patch(p.read_text(encoding='utf8'));p.write_text(s,encoding='utf8')
 report={'ok':True,'version':VERSION,'metadataOnlyReturn':True,'workerTerminatedBeforeHydration':True,'currentCheckpointAtomic':True,'unchangedShardReader':True,'sharedPlayerPartition':True,'sourceSha256':hashlib.sha256(s.encode()).hexdigest()}
 (root/'disk-first-return-18417-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
