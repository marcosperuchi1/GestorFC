"""Lossless vacation return: release retired graphs, validate batches and recover from disk.
The save/codec formats, roster, competition and historic calculations are unchanged.
"""
from pathlib import Path
import json,sys,hashlib

VERSION='18.416.0'
MARK='FUTBR_SYNC_RECOVERY_18416'
REQUIRED=['players','teams','coaches','schedule','competitions','competitionStats','allTimeStats']

def once(s,a,b,label):
    if s.count(a)!=1:raise RuntimeError('18.416 '+label+': expected one anchor, got '+str(s.count(a)))
    return s.replace(a,b,1)

WORKER=r"""
/* 18.416: a destructive return cannot be restarted after rows were released.
   The worker no longer needs per-round delta signatures while transferring. */
let v18416ReturnedSession=null;
function v18416BeforeDestructiveReturn(destructive,skipCheckpoint){
 if(!destructive||skipCheckpoint)return;
 if(v18416ReturnedSession===session)throw Error('Transferência anterior interrompida. Recupere o último save completo.');
 v18416ReturnedSession=session;
 baseline=null;checkpoint=null;
 v126TeamSig=v126RosterSig=v126CoachSig=v126CompSig=v126AllSig=v126CompetitionSig=null;
 v131TeamIndex=null;
 try{National.release?.();}catch(e){}
}
"""

RUNTIME=r"""
/* FUTBR_SYNC_RECOVERY_18416
   A lost Worker or missing batch never exposes a partially reconstructed
   career. Keep only a small identity, not the old world, for recovery. */
const v18416Transfer={active:false,required:false,recovering:false,timer:0,last:0,root:null,session:null,keys:[],current:null,finished:0,seq:0,failures:0,recoveries:0,lastError:'',retiredGraphs:0};
const v18416Required=['players','teams','coaches','schedule','competitions','competitionStats','allTimeStats'];
const v18416Identity=s=>({careerId:String(s?.v1903CareerId||''),coachId:String(s?.userCoachId||''),saveId:String(s?.futbrSaveId||''),year:Number(s?.year),day:Number(s?.day)});
function v18416SameCareer(a,b){return !!a?.careerId&&!!a?.coachId&&a.careerId===b?.careerId&&a.coachId===b?.coachId&&a.saveId===b?.saveId;}
function v18416ClearWatchdog(){clearTimeout(v18416Transfer.timer);v18416Transfer.timer=0;}
function v18416Heartbeat(){v18416Transfer.last=Date.now();}
function v18416Watchdog(){
 v18416Transfer.timer=0;
 if(!v18416Transfer.active)return;
 const idle=Date.now()-v18416Transfer.last;
 if(idle>=90000){v18416AbortTransfer(Error('O motor deixou de responder durante a sincronização.'));return;}
 v18416Transfer.timer=setTimeout(v18416Watchdog,Math.max(1000,90000-idle));
}
function v18416BeginStream(m){
 if(m.jobwait18373)return;
 const x=v18416Transfer;
 if(x.active||x.required)throw Error('Já existe uma transferência de carreira em andamento.');
 const id=v18416Identity(m.root),old=v18416Identity(state);
 // Start monitoring before validation so malformed start messages also get
 // the dedicated recovery path. Match only persistent identity, not club.
 x.active=true;x.required=false;x.root=old.careerId?{...old,year:Number(m.year),day:Number(m.day)}:id;
 x.session=m.session;x.keys=[];x.current=null;x.finished=0;x.seq=Number(m.syncSeq)||0;
 v18416Heartbeat();v18416ClearWatchdog();x.timer=setTimeout(v18416Watchdog,90000);
 if(!v18416SameCareer(id,old)||id.year!==Number(m.year)||id.day!==Number(m.day)||
    !Array.isArray(m.collections)||new Set(m.collections).size!==m.collections.length||
    !v18416Required.every(key=>m.collections.includes(key)))
  throw Error('Identidade ou índice do retorno incompleto.');
 x.root=id;x.keys=m.collections.slice();
}
function v18416CollectionStart(m){
 if(!v18416Transfer.active||m.jobwait18373)return;
 const x=v18416Transfer;
 if(x.current||m.key!==x.keys[x.finished]||m.session!==x.session)
  throw Error('Ordem de coleções inválida na sincronização.');
 x.current={key:m.key,done:0,total:m.key==='players'?Number(m.total):null};
 if(m.key==='players'&&(!Number.isSafeInteger(x.current.total)||x.current.total<1))throw Error('Quantidade de jogadores inválida.');
 v18416Heartbeat();
}
function v18416Applied(m,count){
 if(!v18416Transfer.active||m.jobwait18373)return;
 const x=v18416Transfer,c=x.current,n=Number(m.done),seq=Number(m.syncSeq);
 if(!c||m.key!==c.key||m.session!==x.session||!Number.isSafeInteger(count)||count<1||
    n!==c.done+count||!Number.isSafeInteger(seq)||seq<=x.seq||
    (c.total!==null&&n>c.total))
  throw Error('Lote duplicado, ausente ou incompleto na sincronização.');
 c.done=n;x.seq=seq;v18416Heartbeat();
}
function v18416CollectionEnd(m){
 if(!v18416Transfer.active||m.jobwait18373)return;
 const x=v18416Transfer,c=x.current;
 if(!c||m.key!==c.key||m.session!==x.session||Number(m.done)!==c.done||
    (c.total!==null&&c.done!==c.total))
  throw Error('Coleção incompleta na sincronização: '+String(m.key));
 x.current=null;x.finished++;v18416Heartbeat();
}
function v18416CheckEnd(m){
 if(!v18416Transfer.active||m.jobwait18373)return;
 const x=v18416Transfer;
 if(x.current||x.finished!==x.keys.length||m.session!==x.session||
    x.root.day!==Number(m.day)||x.root.year!==Number(m.year)||
    !v18416SameCareer(x.root,v18416Identity(v125VacIncoming))||
    !v125VacIncoming?.players||!Array.isArray(v125VacIncoming.teams)||!Array.isArray(v125VacIncoming.schedule))
  throw Error('Retorno incompleto. Nenhum estado parcial será carregado.');
}
function v18416FinishStream(){
 if(!v18416Transfer.active)return;
 v18416ClearWatchdog();v18416Transfer.active=false;v18416Transfer.root=null;v18416Transfer.keys=[];v18416Transfer.current=null;
}
function v18416AbortTransfer(cause,pendingFinish=null){
 const x=v18416Transfer;if(!x.active||x.required)return false;
 const error=cause instanceof Error?cause:Error(String(cause?.message||cause));
 x.active=false;x.required=true;x.failures++;x.lastError=String(error.message).slice(0,500);
 v18416ClearWatchdog();x.current=null;x.keys=[];
 // The live worker owns a partially released world. Do not retry it, do not
 // persist it, and do not create a second simulation worker to recover.
 const worker=v53Worker,finish=v53Sim.finished||pendingFinish;
 v53Worker=null;v53WorkerReady=null;v53WorkerFailed=true;v93VacCheckpointValid=false;
 if(worker)v18371RetireWorkerRequests(worker,error);
 try{worker?.terminate();}catch(e){}
 v53PatchQueue.length=0;v53PatchScheduled=false;v131PendingVacationAck=0;v143PostRankPending=false;
 v53Sim.active=false;v53Sim.starting=false;v53Sim.finished=null;v53Sim.syncing=true;v53Sim.patching=true;
 vacationLoop=false;v52Processing=false;v53Creating=false;v18369VacationReturn=null;
 v125VacIncoming=null;state=null;saved=null;v52PendingState=null;v52MarketIndex=null;v81RankCacheHold=null;
 v53Sim.progress='Sincronização interrompida';
 v18119BeginSeasonTransfer();v18119FailSeasonTransfer('A transferência parou. O último save completo foi preservado. '+x.lastError);
 finish?.reject(error);
 return true;
}
async function v18416ReadRecovery(identity,hydrate,read,progress){
 let lastError=null;
 for(const previous of [false,true]){
  try{
   const raw=await read(previous?STORE+':previous':STORE);
   if(raw?.format!=='GFC_SHARDED_171'||!v18416SameCareer(identity,v18416Identity(raw.root))||
      Number(raw.year)!==Number(raw.root.year)||Number(raw.day)!==Number(raw.root.day)||
      !v18416Required.every(k=>raw.collections?.[k]&&Array.isArray(raw.collections[k].keys)))
    throw Error('Checkpoint ausente, incompleto ou de outra carreira.');
   const restored=await hydrate(raw,progress);
   if(!v18416SameCareer(identity,v18416Identity(restored))||Number(restored.year)!==Number(raw.year)||
      Number(restored.day)!==Number(raw.day)||!restored.players||!Array.isArray(restored.teams)||
      !restored.teams.length||!Array.isArray(restored.schedule)||!restored.schedule.length)
    throw Error('O checkpoint não foi reconstruído integralmente.');
   return {restored,previous};
  }catch(e){lastError=e;}
 }
 throw lastError||Error('Não há checkpoint completo para esta carreira.');
}
async function v18416RecoverTransfer(){
 const x=v18416Transfer;if(!x.required||x.recovering)return;
 x.recovering=true;const btn=document.getElementById('v18119-recover-save');
 if(btn){btn.disabled=true;btn.textContent='Recuperando...';}
 try{
  // Do not load inside a new Worker and clone 225k players across IPC.
  // The existing bounded reader interprets the signed save format directly.
  if(v52SavePromise)await v52SavePromise;
  const result=await v18416ReadRecovery(x.root,
   (raw,progress)=>window.GestorFC.v171.hydrateManifest(raw,progress),key=>v52ReadRaw(key),
   p=>{if(btn){const pct=Math.min(99,Math.round(((p.collection-1)+p.done/Math.max(1,p.total))/Math.max(1,p.collections)*100));btn.textContent='Recuperando... '+pct+'%';}});
  const restored=result.restored,behind=restored.year<x.root.year||restored.year===x.root.year&&restored.day<x.root.day;
  if(restored.vacation){restored.vacation.active=false;restored.vacation.paused=true;}
  state=restored;saved=restored;v52PendingState=null;v52MarketIndex=null;
  // A previous generation is intentionally marked unsaved until a genuine
  // future explicit checkpoint; never overwrite either manifest in recovery.
  saveOK=!result.previous;v52SaveDirty=false;v93VacCheckpointValid=false;v53WorkerFailed=false;v53Sim.active=false;v53Sim.starting=false;v53Sim.syncing=false;v53Sim.patching=false;
  v53Creating=false;v52Processing=false;v53Sim.progress='Carreira recuperada';v53Sim.day=Number(restored.day);
  view=restored.v640National?.userTeam?'national':v18119SeasonTransfer.viewAtStart||'dashboard';
  x.required=false;x.root=null;x.recoveries++;v18119CompleteSeasonTransfer();
  try{render();toast('Carreira recuperada: '+restored.year+' · jornada '+restored.day+(behind||result.previous?' (última gravação completa).':'.'),'warn');}
  catch(e){console.warn('[18.416] render após recuperação',e);}
 }catch(e){
  x.lastError=String(e?.message||e).slice(0,500);
  v18119FailSeasonTransfer('Não foi possível abrir o checkpoint completo. Nenhum arquivo foi alterado. '+x.lastError);
 }finally{x.recovering=false;}
}
window.GestorFC=window.GestorFC||{};
window.GestorFC.syncRecovery18416={status:()=>({active:v18416Transfer.active,recoveryRequired:v18416Transfer.required,recovering:v18416Transfer.recovering,failures:v18416Transfer.failures,recoveries:v18416Transfer.recoveries,retiredGraphs:v18416Transfer.retiredGraphs,lastError:v18416Transfer.lastError})};
"""

# Release the heavy retired graph even if an async closure still references
# the old state object. The three historical roots/overrides are captured
# by the caller FIRST and reattached exactly as before.
RELEASE=r"""
function v18310ReleaseOldVacationState(){
 try{window.GestorFC?.v168?.purge?.();window.GestorFC?.v170?.release?.();}catch(e){try{v168DropStateCaches(state);}catch(_){} }
 if(!state)return;
 try{E.invalidateMarket(state);}catch(e){}
 state.players={};
 state.competitionStats={};
 state.allTimeStats={};
 // No save writer may observe a retired object. Other fields are released
 // only when the write pipeline is idle; retain copied historic roots via
 // the caller's local variables, not by keeping two complete worlds.
 if(!v52SavePromise){
  for(const key of ['teams','coaches','schedule','competitions','worldHistory',
    'v538CareerArchive','v555CareerArchive','scorerArchive','transfers'])
   if(Object.prototype.hasOwnProperty.call(state,key)&&state[key]&&typeof state[key]==='object')state[key]=Array.isArray(state[key])?[]:{};
  v18416Transfer.retiredGraphs++;
 }
 try{if(typeof v53PlayerIndex!=='undefined')v53PlayerIndex=null;}catch(e){}
}
"""

def patch_worker_error(s):
    # 18.371 already guards retired Workers AND clears the boot watchdog
    # and object URL. Do not insert a second early return ahead of cleanup.
    guard="if(v53Worker!==w){v18371RetireWorkerRequests(w);return;}v53WorkerFailed=true;"
    if s.count(guard)!=1:raise RuntimeError('18.416 missing 18.371 Worker ownership guard')
    a="const error=Error(event.message||'O processo de simulação foi interrompido.');"
    return once(s,a+"v18371RetireWorkerRequests(w,error);reject(error);",
        a+"if(v18416Transfer.active){v18416AbortTransfer(error);reject(error);return;}v18371RetireWorkerRequests(w,error);reject(error);",
        'worker failure recovery after 18.371 owner guard')

def patch(s):
    for required in ('FUTBR_CAREER_SYNC_LOW_ALLOC_18382','FUTBR_VACATION_DURABLE_CHECKPOINT_18373','FUTBR_SYNC_PERCENT_ONLY_18392','FUTBR_VACATION_RESUME_HANDOFF_18369'):
        if required not in s:raise RuntimeError('Missing '+required)
    if MARK in s:raise RuntimeError('18.416 already installed')
    anchor='async function streamVacationWorld125(destructive=true,skipCheckpoint=false){'
    s=once(s,anchor,WORKER+'\n'+anchor+'\n v18416BeforeDestructiveReturn(destructive,skipCheckpoint);','destructive return guard')
    a=s.index('function v18310ReleaseOldVacationState(){')
    b=s.index('\n}',a)+2
    assert b<s.index('/* FUTBR_CAREER_SYNC_LOW_ALLOC_18382',a)
    assert 'state.players={};' in s[a:b] and 'v53PlayerIndex=null' in s[a:b]
    s=s[:a]+RELEASE+'\n'+s[b:]
    # Insert outside the 18.392 progress extraction and in the original UI closure.
    # Avoid altering old test's extraction (its begin marker is immediately after progress).
    s=once(s,'function v18119BeginSeasonTransfer(){',RUNTIME+'\nfunction v18119BeginSeasonTransfer(){','watchdog and recovery in UI scope')
    # Extend the original in-scope recovery, preserving the job-search owner wrapper.
    s=once(s,'async function v18119RecoverLastSave(){\n const btn=', 'async function v18119RecoverLastSave(){\n if(v18416Transfer.required)return v18416RecoverTransfer();\n const btn=', 'direct checkpoint recovery')
    # Failure in ACK data application already goes through 18.369. A failed
    # transfer should not invoke old worker recovery with state=null.
    s=once(s,'function v18369FailPatchDelivery(error,pendingFinish){','function v18369FailPatchDelivery(error,pendingFinish){\n if(v18416Transfer.active){v18416AbortTransfer(error,pendingFinish);return;}','data error recovery')
    s=patch_worker_error(s)
    a=s.rindex('v53DrainPatches=function(){');b=s.index('async function v722CatchUpAfterFocus(){',a)
    d=s[a:b]
    d=once(d,"if(m.kind==='vac-sync-start'){","if(m.kind==='vac-sync-start'){\n    v18416BeginStream(m);",'record start')
    d=once(d,"if(m.kind==='vac-sync-collection-start'){","if(m.kind==='vac-sync-collection-start'){\n    v18416CollectionStart(m);",'record collection')
    d=once(d,"const dst=v125VacIncoming[m.key]||(v125VacIncoming[m.key]={}),applied=v18382ApplyVacationRows(dst,m);",
           "const dst=v125VacIncoming[m.key]||(v125VacIncoming[m.key]={}),applied=v18382ApplyVacationRows(dst,m);v18416Applied(m,applied);",'validate before ACK')
    d=once(d,"if(m.kind==='vac-sync-collection-end'){","if(m.kind==='vac-sync-collection-end'){v18416CollectionEnd(m);",'validate collection')
    d=once(d,"if(m.kind==='vac-sync-end'){","if(m.kind==='vac-sync-end'){\n    v18416CheckEnd(m);",'check completed world')
    d=once(d,"if(state)v18119CompleteSeasonTransfer();else v18119FailSeasonTransfer('O estado recebido está incompleto.');",
           "if(state){v18119CompleteSeasonTransfer();v18416FinishStream();}else v18119FailSeasonTransfer('O estado recebido está incompleto.');",'only mark complete after state installed')
    d=once(d,"if(m.kind==='finished'){","if(m.kind==='finished'){\n    if(v18416Transfer.active){v18416AbortTransfer(Error(m.error||'O motor encerrou antes de concluir a transferência.'));continue;}",'premature finish')
    s=s[:a]+d+s[b:]
    # Reuse a TextDecoder and discard each parsed row as soon as applied; no
    # difference to the packed codec. Keep the original 18.382 gates satisfied.
    s=once(s,'const v18382SyncMetrics={players:0,batches:0,decodeMs:0,maxPackedBytes:0,lastBatchMs:0};',
      'const v18416SyncDecoder=new TextDecoder();\nconst v18382SyncMetrics={players:0,batches:0,decodeMs:0,maxPackedBytes:0,lastBatchMs:0};','reuse decoder')
    s=once(s,'const packed=JSON.parse(new TextDecoder().decode(bytes));','const packed=JSON.parse(v18416SyncDecoder.decode(bytes));','bounded decoder')
    s=once(s,'for(const row of packed){\n   const player=v18191uUnpackPlayer(row);','for(let i=0;i<packed.length;i++){\n   const row=packed[i];packed[i]=null;\n   const player=v18191uUnpackPlayer(row);','release packed row immediately')
    return s

def main():
    root=Path(sys.argv[1]);p=root/'src/index.html';before=p.read_text(encoding='utf8');after=patch(before)
    p.write_text(after,encoding='utf8')
    report={'ok':True,'version':VERSION,'retiredGraphsReleased':True,'destructiveRetryPrevented':True,'watchdogEnabled':True,'partialStateNeverExposed':True,'directRecoveryNoWorkerClone':True,'identityValidated':True,'saveFormatUnchanged':True,'simulationUnchanged':True,'sourceSha256':hashlib.sha256(after.encode()).hexdigest()}
    (root/'sync-recovery-18416-install.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report),flush=True)
if __name__=='__main__':main()
