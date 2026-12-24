"""Validate the real runtime, including 225,343-player return, a 46% failure,
identity-safe read-only recovery and no destructive resend. No full save clone."""
from pathlib import Path
import json,sys,subprocess,hashlib
from optimize_sync_recovery_18416 import RUNTIME,WORKER,RELEASE,MARK,VERSION,REQUIRED,patch_worker_error
from fix_repeated_dismissal_18371 import RPC
from optimize_career_sync_load_18382 import SYNC_HELPER

def cut(s,start,end):
    a=s.index(start);b=s.index(end,a+len(start));return s[a:b]

def decoder(s):
    a=s.index('/* FUTBR_CAREER_SYNC_LOW_ALLOC_18382')
    b=s.index('const v53Base={render,renderWelcome,act,persist,guardManage,loadLocal,helpPage,vacationPage,commitDay,downloadFile};',a)
    return s[a:b]

def preflight_decoder():
    return SYNC_HELPER.replace('const v18382SyncMetrics=', 'const v18416SyncDecoder=new TextDecoder();\nconst v18382SyncMetrics=',1).replace('const packed=JSON.parse(new TextDecoder().decode(bytes));','const packed=JSON.parse(v18416SyncDecoder.decode(bytes));',1).replace('for(const row of packed){\n   const player=v18191uUnpackPlayer(row);','for(let i=0;i<packed.length;i++){\n   const row=packed[i];packed[i]=null;\n   const player=v18191uUnpackPlayer(row);',1)

# Archived production error-handler shape after 18.371 ownership and
# 18.373 job-search guards. Exercise the actual patch, not only its helpers.
WORKER_ERROR_FIXTURE=r"""w.onerror=event=>{clearTimeout(workerBootWatchdog);try{URL.revokeObjectURL(url);}catch(e){}if(v53Worker!==w){v18371RetireWorkerRequests(w);return;}v53WorkerFailed=true;const error=Error(event.message||'O processo de simulação foi interrompido.');v18371RetireWorkerRequests(w,error);reject(error);const finish=v53Sim.finished,active=v53Sim.active||v53Sim.starting;v53Sim.active=false;v53Sim.starting=false;v53Sim.finished=null;v53PatchQueue.length=0;vacationLoop=false;w.terminate();v53Worker=null;v53WorkerReady=null;if(active&&v18373JobMemory.partial){finish?.reject(error);return;}if(active){v53Creating=true;v53RecoverAfterFailure().finally(()=>{v53Creating=false;finish?.reject(error);render();});}};"""

def verify_worker_error_hook(handler):
    js=MOCK+'\n'+RPC+'\n'+RUNTIME+r"""
let workerBootWatchdog=0,url='blob:test',bootRejects=0,legacyRecoveries=0;
const URL={revokeObjectURL(){}},v18373JobMemory={partial:false};
const v53RecoverAfterFailure=()=>{legacyRecoveries++;return Promise.resolve()};
const reject=()=>bootRejects++;
function install(w){
"""+handler+r"""
}
let retiredRejects=0,currentRejects=0;
const current=v18371TrackWorker({terminate(){terminated++}}),retired=v18371TrackWorker({terminate(){terminated++}});
v53Worker=current;install(current);install(retired);
v53RPC.set('retired',{worker:retired,reject(){retiredRejects++}});
v250CreateStreams.set('retired',{});
v53RPC.set('current',{worker:current,reject(){currentRejects++}});
v250CreateStreams.set('current',{});
v18416Transfer.active=true;
retired.onerror({message:'late error'});
assert.equal(retiredRejects,1);assert.equal(currentRejects,0);assert(!v250CreateStreams.has('retired'));
assert(v250CreateStreams.has('current'));assert.equal(v53Worker,current);assert(v18416Transfer.active);
current.onerror({message:'simulated OOM'});
assert.equal(currentRejects,1);assert.equal(v53RPC.size,0);assert.equal(v250CreateStreams.size,0);
assert.equal(terminated,1);assert.equal(bootRejects,1);assert.equal(legacyRecoveries,0);assert(v18416Transfer.required);
const ordinary=v18371TrackWorker({terminate(){terminated++}});
v53Worker=ordinary;v53Sim.active=true;v53Sim.starting=false;install(ordinary);
ordinary.onerror({message:'ordinary error'});
assert.equal(bootRejects,2);assert.equal(legacyRecoveries,1);assert.equal(terminated,2);
console.log('Worker ownership / failure handler: OK');
"""
    p=subprocess.run(['node','-'],input=js,capture_output=True,text=True,encoding='utf8',timeout=30)
    if p.returncode:raise RuntimeError(p.stderr)
    print(p.stdout.strip(),flush=True)

MOCK=r"""
const assert=require('node:assert/strict');
const {performance}=require('node:perf_hooks');
const FORMAT='GFC_SHARDED_171',STORE='active-career';
let state=null,saved=null,v125VacIncoming=null,v52PendingState=null,v52MarketIndex=null,v52SavePromise=null,v52SaveDirty=false,v93VacCheckpointValid=true,saveOK=true,view='vacation';
let v53Worker=null,v53WorkerReady=null,v53WorkerFailed=false,v53PatchQueue=[],v53PatchScheduled=false,v131PendingVacationAck=0,v143PostRankPending=false;
let vacationLoop=true,v52Processing=true,v53Creating=false,v18369VacationReturn=null,v81RankCacheHold=null,v53PlayerIndex=null;
let v53Sim={finished:null,active:true,starting:false,syncing:true,patching:true,session:1};
const v53RPC=new Map(),v250CreateStreams=new Map();
const btn={disabled:false,textContent:''};
let overlay=false,failed='',notices=[],renders=0,terminated=0,rejects=0,cacheClears=0,readKeys=[],hydrations=0;
const document={getElementById:id=>id==='v18119-recover-save'?btn:null};
const v18119SeasonTransfer={viewAtStart:'vacation'};
const v18119BeginSeasonTransfer=()=>{overlay=true;};
const v18119FailSeasonTransfer=err=>{failed=err;overlay=true;btn.disabled=false};
const v18119CompleteSeasonTransfer=()=>{overlay=false;};
const render=()=>renders++,toast=msg=>notices.push(msg);
const storage=new Map();
const v52ReadRaw=async key=>{readKeys.push(key);return storage.get(key)};
const window={GestorFC:{v168:{purge:()=>cacheClears++},v170:{release:()=>{}},v171:{hydrateManifest:async (raw,progress)=>{
 hydrations++;if(raw.corrupt)throw Error('Bloco ausente');
 progress?.({collection:1,collections:7,done:1,total:1});
 return structuredClone(raw.full);
}}}};
function v168DropStateCaches(s){cacheClears++}
const E={invalidateMarket(){}};
const v18191uUnpackPlayer=r=>({id:r[0],name:r[1],clubId:r[2],attributes:r[3],stats:r[4],career:r[5],star:r[6]});
const v18310VacationRows=m=>m.rows||[];
const v18373ApplyTreeRow=(dst,row)=>{dst[row[0]]=row[1]};
let session=1,baseline={full:true},checkpoint={full:true},v126TeamSig=new Map(),v126RosterSig=new Map(),v126CoachSig=new Map(),v126CompSig=new Map(),v126AllSig=new Map(),v126CompetitionSig=new Map(),v131TeamIndex=new Map(),releasedNational=0;
const National={release:()=>releasedNational++};
"""
CHECKS=r"""
const root={v1903CareerId:'career-A',userCoachId:'coach-A',futbrSaveId:'save-A',user:'club-A',year:2027,day:80,vacation:{active:false}};
const keys=['players','teams','coaches','schedule','competitions','competitionStats','allTimeStats'];
const total=225343,step=768;
const packed=i=>['p'+i,'Jogador '+i,'club'+i%999,{pace:i%99,shooting:i%90},{goals:i%28,apps:i%38},[{year:2026,club:'prior',apps:18}],i%393===0];
const start=()=>{state={...root,day:60,players:{old:{id:'old'}},teams:[{id:'old'}],coaches:{old:{name:'old'}},schedule:[{}],competitions:{A:{}},competitionStats:{y:{}},allTimeStats:{y:{}},v538CareerArchive:{2026:{p:{goals:9}}},v555CareerArchive:{2026:{q:{goals:12}}},scorerArchive:[{goals:7}]};saved=state;v53Sim.active=true;v53Sim.finished={reject:()=>rejects++};v53Worker={terminate:()=>terminated++};v53WorkerReady=Promise.resolve(v53Worker);v18416BeginStream({root,session:1,year:2027,day:80,syncSeq:1,collections:keys});};
function releaseOld(){
 const retired=state,archive=state.v538CareerArchive,scorers=state.scorerArchive,oldStats=state.v555CareerArchive;
 v18310ReleaseOldVacationState();assert.equal(Object.keys(retired.players).length,0);
 assert.equal(retired.teams.length,0);assert.equal(retired.schedule.length,0);
 assert.equal(Object.keys(retired.competitionStats).length,0);assert.equal(Object.keys(retired.v538CareerArchive).length,0);
 assert.equal(archive[2026].p.goals,9);assert.equal(oldStats[2026].q.goals,12);assert.equal(scorers[0].goals,7);
 state=null;saved=null;v125VacIncoming={...root,v538CareerArchive:archive,v555CareerArchive:oldStats,scorerArchive:scorers};
}
let seq=1,done=0;
function playerBatch(n,corrupt=false){
 const end=Math.min(total,done+n),rows=[];
 for(let i=done;i<end;i++)rows.push(packed(i));
 const m={session:1,key:'players',format:'player-packed-buffer-v1',bytes:new TextEncoder().encode(JSON.stringify(rows)).buffer,done:end+(corrupt?1:0),syncSeq:++seq};
 const count=v18382ApplyVacationRows(v125VacIncoming.players,m);
 assert.equal(m.bytes,null);
 v18416Applied(m,count);done=end;
}
function startPlayers(){v18416CollectionStart({session:1,key:'players',total});v125VacIncoming.players={};seq=1;done=0}
function finishOther(key,value,isArray=false){
 v18416CollectionStart({session:1,key,total:isArray?value.length:0});
 const dst=isArray?[]:{};
 const rows=Object.entries(value);
 const m={session:1,key,rows,done:rows.length,syncSeq:++seq};
 if(rows.length)v18416Applied(m,v18382ApplyVacationRows(dst,m));
 v125VacIncoming[key]=dst;
 v18416CollectionEnd({session:1,key,done:rows.length});
}
async function main(){
 // Same canonical codec and actual 18.416 helper as the production source.
 start();releaseOld();startPlayers();const t=performance.now();
 while(done<total)playerBatch(step);
 v18416CollectionEnd({session:1,key:'players',done});
 finishOther('teams',[{id:'club-A',balance:16379}],true);
 finishOther('coaches',{'coach-A':{name:'Treinador',career:[{club:'x',year:2026}]}});
 finishOther('schedule',[{fixtures:[{home:'club-A',away:'club-B',result:{home:2,away:0}}]}],true);
 finishOther('competitions',{arg:{champion:'River'}});
 finishOther('competitionStats',{2027:{p105:{goals:16,apps:22}}});
 finishOther('allTimeStats',{p105:{goals:40,apps:92}});
 v18416CheckEnd({session:1,year:2027,day:80});
 const full=v125VacIncoming;
 assert.equal(Object.keys(full.players).length,total);
 for(let i=0;i<total;i+=997)assert.deepEqual(full.players['p'+i],v18191uUnpackPlayer(packed(i)));
 assert.equal(full.v538CareerArchive[2026].p.goals,9);
 assert.equal(full.v555CareerArchive[2026].q.goals,12);
 assert.equal(full.scorerArchive[0].goals,7);
 assert.equal(full.competitionStats[2027].p105.goals,16);
 assert.equal(full.allTimeStats.p105.apps,92);
 v18416FinishStream();assert(!v18416Transfer.active&&!v18416Transfer.timer);
 const syncMs=Math.round(performance.now()-t);
 // Release the full synthetic fixture (no second full world in this test).
 v125VacIncoming=null;
 // A destructive retry has already released rows, so no further write/stream.
 v18416BeforeDestructiveReturn(true,false);assert.equal(baseline,null);assert.equal(v126RosterSig,null);assert.equal(checkpoint,null);
 assert.throws(()=>v18416BeforeDestructiveReturn(true,false),/interrompida/);
 session++;v18416BeforeDestructiveReturn(false,true);assert.equal(releasedNational,1);
 v18416BeforeDestructiveReturn(true,false);assert.equal(releasedNational,2);
 // Reproduce the user's 46% progress. Inject an inconsistent batch, reject
 // that transfer and verify no partial world or worker stays resident.
 start();releaseOld();startPlayers();
 while(done/total<.46)playerBatch(step);
 const failurePct=Math.round(done/total*100);assert.equal(failurePct,46);
 assert.throws(()=>playerBatch(step,true),/Lote duplicado/);
 v53PatchQueue.push({kind:'finished'});v53PatchScheduled=true;
 assert(v18416AbortTransfer(Error('Falha simulada em 46%')));
 assert(v18416Transfer.required&&overlay&&failed.includes('preservado'));
 assert.equal(state,null);assert.equal(saved,null);assert.equal(v125VacIncoming,null);
 assert.equal(v53Worker,null);assert.equal(v53PatchQueue.length,0);assert(!v53PatchScheduled);
 assert.equal(terminated,1);assert.equal(rejects,1);assert(v53Sim.syncing&&v53Sim.patching);
 // Recover from committed sharded data; the fixture is intentionally small
 // so only the recovered graph is resident during fallback tests.
 const small={...root,day:75,players:{p1:{id:'p1',career:[{club:'x',goals:5}]}},
 teams:[{id:'club-A',balance:888}],coaches:{'coach-A':{}},schedule:[{fixtures:[{}]}],
 competitions:{},competitionStats:{p1:{goals:7}},allTimeStats:{p1:{goals:29}},v538CareerArchive:{2026:{p1:7}}};
 const manifest=(w,corrupt=false)=>({format:FORMAT,year:w.year,day:w.day,root:{...root,day:w.day,v1903CareerId:w.v1903CareerId},collections:Object.fromEntries(keys.map(k=>[k,{keys:['chunk:'+k]}])),full:w,corrupt});
 storage.set(STORE,manifest(small));await v18416RecoverTransfer();
 assert(!overlay&&!v18416Transfer.required&&!v53Sim.syncing);
 assert.deepEqual(state.players.p1.career,[{club:'x',goals:5}]);assert.equal(state.allTimeStats.p1.goals,29);
 assert.equal(readKeys.length,1);assert.equal(renders,1);assert(notices[0].includes('jornada 75'));
 assert.equal(saveOK,true);
 // Missing latest shard: only a same-career previous manifest is accepted.
 const previous={...small,day:74};storage.set(STORE,manifest(small,true));storage.set(STORE+':previous',manifest(previous));
 const id=v18416Identity(root);const recovered=await v18416ReadRecovery(id,window.GestorFC.v171.hydrateManifest,v52ReadRaw);
 assert(recovered.previous);assert.equal(recovered.restored.day,74);
 storage.set(STORE+':previous',manifest({...previous,v1903CareerId:'other-career'}));
 await assert.rejects(v18416ReadRecovery(id,window.GestorFC.v171.hydrateManifest,v52ReadRaw),/outra carreira/);
 // A stalled receiver with zero new batches gets a recoverable screen.
 start();v18416Transfer.last=Date.now()-91000;v18416ClearWatchdog();v18416Watchdog();
 assert(v18416Transfer.required&&overlay&&!v18416Transfer.active);
 assert.equal(v53Worker,null);assert.equal(state,null);
 console.log(JSON.stringify({ok:true,players:total,simulatedFailurePercent:failurePct,syncMs,retiredGraphs:v18416Transfer.retiredGraphs,
   allFieldsAndHistoryPreserved:true,watchdogRecovered:true,lastSaveUntouched:true,previousSameCareerOnly:true,destructiveRetryBlocked:true,
   noWorkerCloneOnRecovery:true,invalidBatchRejected:true,completeStreamVerified:true,partialStateDiscarded:true}));
}
main().catch(e=>{console.error(e);process.exitCode=1});
"""

def run(runtime,worker,release,helper):
    script=MOCK+'\n'+RPC+'\n'+runtime+'\n'+worker+'\n'+release+'\n'+helper+'\n'+CHECKS
    p=subprocess.run(['node','--max-old-space-size=1024','-'],input=script,capture_output=True,text=True,encoding='utf8',timeout=120)
    if p.returncode:raise RuntimeError(p.stderr[-6000:]+'\n'+p.stdout[-2000:])
    out=json.loads(p.stdout.strip().splitlines()[-1]);print(json.dumps(out,ensure_ascii=False),flush=True);return out

def main():
    if '--preflight' in sys.argv:
        verify_worker_error_hook(patch_worker_error(WORKER_ERROR_FIXTURE))
        run(RUNTIME,WORKER,RELEASE,preflight_decoder());return
    root=Path(sys.argv[1]);s=(root/'src/index.html').read_text(encoding='utf8')
    assert s.count(MARK)==1
    runtime=cut(s,'/* FUTBR_SYNC_RECOVERY_18416','function v18119BeginSeasonTransfer(){')
    worker=cut(s,'/* 18.416: a destructive return','async function streamVacationWorld125(')
    a=s.index('function v18310ReleaseOldVacationState(){');b=s.index('\n}',a)+2
    d=cut(s[s.rindex('v53DrainPatches=function(){'):],'v53DrainPatches=function(){','async function v722CatchUpAfterFocus(){')
    assert 'v18416BeforeDestructiveReturn(destructive,skipCheckpoint);' in s
    assert 'v18416AbortTransfer(error,pendingFinish);return;' in s and 'v18416AbortTransfer(error);reject(error);return;' in s
    assert 'v18416BeginStream(m);' in d and 'v18416CollectionStart(m);' in d and 'v18416CollectionEnd(m);' in d
    a1=d.index('v18416Applied(m,applied);');b1=d.index("v53Worker?.postMessage({op:'vac-sync-ack'",a1)
    assert b1>a1
    assert d.index('v18416CheckEnd(m);')<d.index('state=v125VacIncoming')
    assert 'v18416FinishStream();' in d and 'v18416AbortTransfer(Error(m.error' in d
    assert 'if(v18416Transfer.required)return v18416RecoverTransfer();' in s
    h=s.index('w.onerror=event=>{');hend=s.index('};',h)+2
    verify_worker_error_hook(s[h:hend])
    result=run(runtime,worker,s[a:b],decoder(s))
    result.update(version=VERSION,sourceSha256=hashlib.sha256(s.encode()).hexdigest())
    (root/'sync-recovery-18416-tests.json').write_text(json.dumps(result,indent=2),encoding='utf8')
if __name__=='__main__':main()
