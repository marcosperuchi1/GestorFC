"""Exact authorized 18.431 patch, no format migration or full-state cloning."""
from pathlib import Path
import sys,json,hashlib
from optimize_runtime_18421 import apply_edits
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.431.0'
PREDECESSOR='18.430.0'
PUBLISHED_PREDECESSOR_SHA256='4285bd07312378029f0d85bec5fea2aa9e1a11220c4ea9389e3d29a1d44a1992'
MARK='FUTBR_MATCH_CENTER_FAST_SAVES_18431'
# Use the current fixture's metadata. The stage may combine several unrelated
# national cups and cannot be a competition name.
TITLE=r"""
/* FUTBR_MATCH_CENTER_FAST_SAVES_18431 */
function v18431MatchTitle(s,m){
 const d=s?.schedule?.[s.day];
 if(!m)return 'Partida';
 const national=!!m.v1888National,fixtures=national?d?.nationalFixtures:d?.fixtures;
 const fid=national?(m.v1888FixtureId||m.fixtureId):m.fixtureId;
 const f=fixtures?.find(row=>row.id===fid);
 const join=(name,phase,leg)=>[name,phase,leg].filter(Boolean).join(' · ');
 const leg=Number(f?.legs)>1?(Number(f.leg)===2?'Volta':'Ida'):'';
 if(national){
  const key=f?.competition||m.competition||'friendly';
  if(f)return v737NationalCompetitionLabel(s.v640National,f,d);
  return v641NationalCompetitionName(s,key);
 }
 const key=f?.competition||m.competition;
 const country=f?.country||(m.comp==='cup'||m.comp==='league'?E.team(s,m.home)?.country:'');
 if(key&&s.competitions?.[key]?.name){
  const phase=f?.phase?v196PhaseName(f.phase):'';
  return join(s.competitions[key].name,phase,leg);
 }
 if(f?.v661Brazil){
  const label=s.competitions?.[key]?.name||v538CompName('cup:'+country);
  return join(label,f.v661Phase?v196PhaseName(f.v661Phase):'',leg);
 }
 if(m.comp==='cup'||d?.type==='cup'){
  const name=v538CompName('cup:'+country);
  const raw=country==='bra'?(f?.braRound??d?.braRound??d?.round):(d?.otherCupRound??d?.round);
  let phase='';
  if(raw!=null&&Number.isInteger(Number(raw))&&Number(raw)>=0){
   const n=(d?.fixtures||[]).filter(x=>x.country===country&&Number(x.leg||1)===Number(f?.leg||1)).length;
   phase=v216CupRoundTitle(country,Number(raw),n);
  }else if(f?.final)phase='Final';
  return join(name,phase,leg);
 }
 // Split-season league tags live on the fixture, not on the global day.
 const split=f?.v18401AR;
 if(split){
  const period=split.period==='apertura'?'Apertura':split.period==='clausura'?'Clausura':String(split.period||'');
  const phase=split.phase==='regular'&&split.round?'Rodada '+split.round:
   split.phase&&split.phase!=='regular'?v196PhaseName(split.phase):'';
  return join(v538CompName('league:arg:1')+(period?' · '+period:''),phase,leg);
 }
 if(key){
  return join(v538CompName(key),f?.phase?v196PhaseName(f.phase):'',leg);
 }
 if(m.comp==='league'||d?.type==='league'){
  const division=f?.division||E.team(s,m.home)?.division||1;
  return join(v538CompName('league:'+country+':'+division),d?.round?'Rodada '+d.round:'','');
 }
 return f?.competitionName||'Partida';
}
"""
HEADER_OLD='''function v4UI_showMatch(){'''
HEADER_NEW=TITLE+'\n'+HEADER_OLD
SCORE_OLD="function v513ScoreClass(m,sideIndex){if(!m||!m.minute||m.sides[0].goals===m.sides[1].goals)return '';return m.sides[sideIndex].goals>m.sides[1-sideIndex].goals?'v513-leading':'v513-trailing';}"
SCORE_NEW="function v513ScoreClass(m,sideIndex){return 'v18431-score-neutral';}"
PATCH_OLD="""v517PatchRoundBoard=function(board=document.querySelector('#v513-round-board')){if(!state?.live)return;const own=document.querySelector('#v523-own-wrap');if(own)own.innerHTML=v523OwnSummaryHTML();const by=new Map(v517MatchList().map(m=>[String(m.fixtureId),m]));if(!board)return;for(const row of board.querySelectorAll('[data-v517-fixture]')){const m=by.get(row.dataset.v517Fixture);if(!m)continue;const score=row.querySelectorAll('[data-v517-score]');for(let i=0;i<2;i++)if(score[i]){score[i].textContent=m.sides[i].goals;score[i].className=v513ScoreClass(m,i);}const st=row.querySelector('[data-v517-status]');if(st)st.textContent=v513Status(m);const ev=row.querySelector('[data-v523-event]');if(ev)ev.innerHTML=v523EventHTML(m);}};"""
PATCH_NEW=r"""
// Only replace an event/summary node if its displayed content changed.
// Weak keys expire when the match center is rebuilt or closed.
const v18431MatchPaintCache=new WeakMap();
function v18431MatchHTML(el,html){
 if(el&&v18431MatchPaintCache.get(el)!==html){el.innerHTML=html;v18431MatchPaintCache.set(el,html);}
}
function v18431MatchText(el,value){
 if(el&&el.textContent!==String(value))el.textContent=String(value);
}
v517PatchRoundBoard=function(board=document.querySelector('#v513-round-board')){
 if(!state?.live)return;
 const own=document.querySelector('#v523-own-wrap');
 if(own)v18431MatchHTML(own,v523OwnSummaryHTML());
 if(!board)return;
 const by=new Map(v517MatchList().map(m=>[String(m.fixtureId),m]));
 for(const row of board.querySelectorAll('[data-v517-fixture]')){
  const m=by.get(row.dataset.v517Fixture);if(!m)continue;
  const scores=row.querySelectorAll('[data-v517-score]');
  for(let i=0;i<2;i++)if(scores[i]){
   v18431MatchText(scores[i],m.sides[i].goals);
   const cls=v513ScoreClass(m,i);if(scores[i].className!==cls)scores[i].className=cls;
  }
  v18431MatchText(row.querySelector('[data-v517-status]'),v513Status(m));
  const event=row.querySelector('[data-v523-event]');if(event)v18431MatchHTML(event,v523EventHTML(m));
 }
};
"""
# Strongly scoped to the actual center (not the tactics/inspection modal).
CSS=r"""
/* FUTBR_MATCH_CENTER_DESIGN_18431 */
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal){
 --v18431-bg:#101921;--v18431-panel:#17242f;--v18431-panel2:#1c2b37;
 --v18431-border:#364652;--v18431-text:#f3f6f9;--v18431-muted:#b6c3ce;
 color:var(--v18431-text)!important;background:var(--v18431-bg)!important;
 border:1px solid var(--v18431-border)!important;border-radius:12px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-header{
 background:#141f29!important;border-bottom:1px solid var(--v18431-border)!important;
 padding:10px 18px!important;gap:12px!important;min-height:50px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-header h2{
 font-size:clamp(13px,1.1vw,19px)!important;letter-spacing:.015em!important;
 font-weight:750!important;text-transform:none!important;color:var(--v18431-text)!important;
 line-height:1.25!important;white-space:normal!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-header .weather-label{
 color:var(--v18431-muted)!important;font-size:12px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-scoreboard{
 background:linear-gradient(115deg,#172633,#22313e 50%,#172633)!important;
 padding:20px 22px 17px!important;gap:18px!important;grid-template-columns:minmax(0,1fr) 150px minmax(0,1fr)!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-scoreboard .club-match{
 min-width:0!important;gap:12px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-scoreboard .club-match small{
 color:var(--v18431-muted)!important;font-size:10px!important;letter-spacing:.1em!important;margin-top:6px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-scoreboard .shield.large{
 width:46px!important;height:52px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) :is(.v514-score-club,.v513-score-team-btn){
 background:#111c25!important;color:var(--v18431-text)!important;font-weight:750!important;
 font-size:clamp(12px,1.05vw,18px)!important;box-shadow:none!important;text-shadow:none!important;
 border:1px solid var(--v18431-border)!important;border-bottom:3px solid var(--v514-club-a,#8396a6)!important;
 border-radius:9px!important;max-width:320px!important;min-width:0!important;padding:10px 14px!important;
 white-space:normal!important;overflow-wrap:anywhere!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) #match-score{
 color:var(--v18431-text)!important;font-size:clamp(31px,3.4vw,56px)!important;font-weight:800!important;
 font-variant-numeric:tabular-nums;letter-spacing:.02em!important;line-height:1.12!important;white-space:nowrap!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) #match-clock{
 color:#d7e1ea!important;font-size:11px!important;font-weight:700!important;letter-spacing:.1em!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) #match-status-note{
 color:#acbfcc!important;font-size:10px!important;min-height:13px;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-progress{background:#24333f!important;}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) #match-progress{background:#a1bfd6!important;}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal).v513-center-mode .v523-match-hub{
 padding:14px 18px 12px!important;gap:12px!important;min-height:0!important;overflow:hidden!important;
 grid-template-rows:auto minmax(0,1fr)!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal).v513-center-mode :is(.v523-own-summary,.v523-round-board){
 background:var(--v18431-panel)!important;border:1px solid var(--v18431-border)!important;border-radius:12px!important;
 min-width:0!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) :is(.v523-own-head,.v523-round-head){
 padding:12px 14px!important;background:transparent!important;border-bottom:1px solid var(--v18431-border)!important;
 min-height:42px!important;gap:8px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) :is(.v523-own-head,.v523-round-head) h3{
 font-size:14px!important;color:var(--v18431-text)!important;font-weight:750!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) :is(.v523-own-head,.v523-round-head)>span{
 font-size:11px!important;color:var(--v18431-muted)!important;text-align:right;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-own-body{
 padding:12px!important;display:grid!important;grid-template-columns:minmax(0,1fr) minmax(0,.85fr)!important;gap:12px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-stat-strip{
 grid-template-columns:repeat(6,minmax(0,1fr))!important;gap:6px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-stat{
 min-height:56px!important;padding:8px 4px!important;border:1px solid #354653!important;background:#121e28!important;border-radius:8px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-stat b{
 color:#f3f6f9!important;font-size:clamp(11px,1vw,17px)!important;font-variant-numeric:tabular-nums;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-stat small{
 color:var(--v18431-muted)!important;font-size:9px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-round-board{
 display:flex!important;flex-direction:column!important;min-height:0!important;overflow:hidden!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-round-list{
 flex:1 1 auto!important;min-height:0!important;max-height:none!important;overflow:auto!important;
 padding:8px 12px 12px!important;scrollbar-width:thin;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-game-row{
 display:grid!important;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr)!important;align-items:center!important;
 gap:12px!important;margin:0 0 6px!important;padding:9px 10px!important;background:#121e28!important;
 border:1px solid #2c3d49!important;border-radius:9px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-fixture{
 display:grid!important;grid-template-columns:minmax(0,1fr) 78px minmax(0,1fr)!important;gap:7px!important;min-width:0!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-fixture .v513-game-team{
 background:#1e2b36!important;color:#f3f6f9!important;border:1px solid #394a57!important;
 border-left:3px solid var(--v514-club-a,#758897)!important;border-radius:7px!important;
 min-height:40px!important;padding:7px 9px!important;box-shadow:none!important;text-shadow:none!important;
 font-size:clamp(10px,.87vw,14px)!important;font-weight:700!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-fixture .v513-game-team.away{
 border-left:1px solid #394a57!important;border-right:3px solid var(--v514-club-a,#758897)!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-fixture .v513-game-team span{
 color:#f3f6f9!important;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v513-game-score{
 color:#f3f6f9!important;background:#0d1720!important;border:1px solid #354653!important;border-radius:8px!important;
 font-size:clamp(14px,1.15vw,20px)!important;font-weight:800!important;padding:6px 4px!important;white-space:nowrap!important;
 font-variant-numeric:tabular-nums;line-height:1.1!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v513-game-score :is([data-v517-score],.v513-leading,.v513-trailing,.v18431-score-neutral){
 color:#f3f6f9!important;text-shadow:none!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v513-game-score small{
 color:#b6c3ce!important;font-size:9px!important;font-weight:600!important;margin-top:3px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-event{
 min-height:43px!important;padding:8px 10px!important;border-radius:7px!important;background:#1a2933!important;
 font-size:11px!important;min-width:0!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-event .detail{
 color:#dce5ed!important;white-space:normal!important;overflow-wrap:anywhere!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-event .minute{color:#b6c3ce!important;}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-footer{
 background:#141f29!important;border-top:1px solid var(--v18431-border)!important;padding:10px 18px!important;gap:8px!important;
}
body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-footer .btn{
 min-height:38px!important;border-radius:8px!important;font-size:12px!important;
}
@media(max-width:1080px){
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-own-body{grid-template-columns:1fr!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-game-row{grid-template-columns:1fr!important;gap:7px!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-event{min-height:34px!important;}
}
@media(max-width:640px){
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-header{padding:8px!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-scoreboard{padding:10px 7px!important;grid-template-columns:minmax(0,1fr) 92px minmax(0,1fr)!important;gap:6px!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-scoreboard .club-match{gap:5px!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .match-scoreboard .shield.large{width:28px!important;height:32px!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal).v513-center-mode .v523-match-hub{padding:6px!important;gap:7px!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-stat-strip{grid-template-columns:repeat(3,minmax(0,1fr))!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) :is(.v523-own-head,.v523-round-head)>span{display:none!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-fixture{grid-template-columns:minmax(0,1fr) 54px minmax(0,1fr)!important;}
 body.v54-match-open #modal-root :is(.v54-match-modal,.match-modal) .v523-round-list{padding:5px!important;}
}
"""
# One canonical non-player writer shared in shape with the already-published
# Worker. No stale/dirty guess: recompute every hash; only write changes.
ALIGN=r"""
 /* FUTBR_CANONICAL_UI_CHECKPOINT_18431 */
 function* v18431Rows(v,path){
  const n=v18417Cost(v,v18417Limit/2);
  if(!v18417Plain(v)||n<=v18417Limit/2||path.length>=8){yield [path,v,'v'];return;}
  yield [path,Array.isArray(v)?v.length:null,Array.isArray(v)?'a':'o'];
  for(const k in v)if(v18417Own(v,k))yield* v18431Rows(v[k],[...path,k]);
 }
 function v18431Partition(current,previous){
  const root={},keys=[];let rootCost=0;
  for(const k in current)if(own(current,k)){
   const v=current[k],cost=v18417Cost(v,65536);
   const prior=previous?.collections?.[k];
   const path=prior?.nested==='tree-path-v1'||prior?.nested==='year-path-v1';
   if(v18417Plain(v)&&(SHARD_SET.has(k)||path||cost>65536||rootCost+cost>128*1024)){
    keys.push(k);
    if(k==='v640National')root[k]={userTeam:v.userTeam||null};
   }else{Object.defineProperty(root,k,{value:v,writable:true,enumerable:true,configurable:true});rootCost+=cost;}
  }
  return {root,keys};
 }
 async function v18431WriteAligned(token,key,value,previous,check){
  const nested=key==='v555CareerArchive'?'year-path-v1':'tree-path-v1',isArray=Array.isArray(value);
  const compatible=previous?.archiveHash==='sha256-json-v1'&&previous.nested===nested&&!!previous.isArray===isArray;
  const spec={isArray,length:isArray?value.length:0,keys:[],hashes:[],archiveHash:'sha256-json-v1',nested};
  let rows=[],cost=0,index=0,queue=[],queuedCost=0;
  const maxWriteCost=1536*1024,maxWriteCount=4;
  const drain=async()=>{
   if(!queue.length)return;
   const batch=queue;queue=[];queuedCost=0;
   check();await writeMany(batch);check();await yieldUI();
  };
  const stage=async(entry,bytes)=>{
   const n=bytes+entry.key.length*6+128;
   if(bytes>v18417Limit||n>maxWriteCost){await drain();check();await writeMany([entry]);check();await yieldUI();return;}
   if(queue.length&&(queue.length>=maxWriteCount||queuedCost+n>maxWriteCost))await drain();
   queue.push(entry);queuedCost+=n;
   if(queue.length>=maxWriteCount)await drain();
  };
  const flush=async()=>{
   if(!rows.length)return;
   check();const raw=rows,bytes=cost;rows=[];cost=0;
   const at=index++,hash=await fingerprint(raw);spec.hashes.push(hash);
   stats.maxRowsPerChunk=Math.max(stats.maxRowsPerChunk,raw.length);
   if(hash&&compatible&&previous.hashes?.[at]===hash&&previous.keys?.[at]){
    spec.keys.push(previous.keys[at]);stats.chunksReused++;
   }else{
    const storageKey=KEY+':v171:'+token+':'+key+':'+at;
    await stage({key:storageKey,value:raw},bytes);spec.keys.push(storageKey);stats.chunksWritten++;
   }
   if(index%8===0){check();await yieldUI();}
  };
  for(const id in value)if(v18417Own(value,id))for(const row of v18431Rows(value[id],[id])){
   const n=v18417Cost(row);
   if(rows.length&&(cost+n>v18417Limit||rows.length>=768))await flush();
   rows.push(row);cost+=n;
  }
  await flush();await drain();check();return spec;
 }
"""
ROOT_OLD="""  const root={},collections={};
  for(const key in current)if(own(current,key)&&!SHARD_SET.has(key))root[key]=current[key];
  try{
   for(const key of SHARDS){
    if(!own(current,key))continue;const value=current[key];
    // Preserve null and scalar values too; do not silently omit unknown data.
    if(value===null||typeof value!=='object'){root[key]=value;continue;}
    collections[key]=await writeCollection(token,key,value,old?.format===FORMAT?old.collections?.[key]:null,check);
   }"""
ROOT_NEW="""  const {root,keys}=v18431Partition(current,old?.format===FORMAT?old:null),collections={};
  try{
   for(const key of keys){
    check();const value=current[key],prior=old?.format===FORMAT?old.collections?.[key]:null;
    collections[key]=key==='players'?await writeCollection(token,key,value,prior,check):
      await v18431WriteAligned(token,key,value,prior,check);
   }"""
# Put JSON text through only once for each changed packed-player block. Keep
# exact SHA-256 of the same checked representation, same encoding and format.
FP_OLD='async function fingerprint(rows){'
FP_NEW='async function fingerprint(rows,captured18431=null){'
FP_INPUT_OLD='let input=fingerprintInput(text);text=null;'
FP_INPUT_NEW='if(captured18431)captured18431.text=text;let input=fingerprintInput(text);text=null;'
HASH_OLD="const at=index++,packed=key==='players'?raw.map(([id,p])=>v18191uPackPlayer(p,id)):null,hash=await fingerprint(packed||raw);hashes.push(hash);"
HASH_NEW="const at=index++,packed=key==='players'?raw.map(([id,p])=>v18191uPackPlayer(p,id)):null,prepared18431=packed?{}:null,hash=await fingerprint(packed||raw,prepared18431);hashes.push(hash);"
ENCODE_OLD='async function v18191uEncodePlayerChunk(rows,prepared18421=null){const packed=prepared18421||rows.map(([id,p])=>v18191uPackPlayer(p,id)),text=JSON.stringify(packed);'
ENCODE_NEW='async function v18191uEncodePlayerChunk(rows,prepared18421=null,serialized18431=null){const packed=prepared18421||rows.map(([id,p])=>v18191uPackPlayer(p,id)),text=serialized18431??JSON.stringify(packed);'
def edits():
 return [
  (HEADER_OLD,HEADER_NEW,'exact fixture competition helper'),
  ('${esc(state.schedule[state.day].label)}','${esc(v18431MatchTitle(state,m))}','fixture title on scoreboard'),
  (SCORE_OLD,SCORE_NEW,'neutral live score colors'),
  (PATCH_OLD,PATCH_NEW,'incremental match DOM changes'),
  ('<style id="futbr-player-honors-grouped-18384">','<style id="futbr-player-honors-grouped-18384">\n'+CSS,'modern centered match dashboard'),
  (' async function saveSharded(current){',ALIGN+'\n async function saveSharded(current){','canonical bounded writer'),
  (ROOT_OLD,ROOT_NEW,'canonical UI collection partitions'),
  (FP_OLD,FP_NEW,'optional validated text capture'),
  (FP_INPUT_OLD,FP_INPUT_NEW,'reuse same checked serialized text'),
  (HASH_OLD,HASH_NEW,'serialize each player shard once'),
  ("const payload=key==='players'?await v18191uEncodePlayerChunk(raw,packed):raw;","const payload=key==='players'?await v18191uEncodePlayerChunk(raw,packed,prepared18431?.text):raw;",'use serialized player chunk'),
  (ENCODE_OLD,ENCODE_NEW,'preserve codec while avoiding second serialization')]
def patch(s,reverse=False):return apply_edits(s,edits(),reverse)
def set_version(s,reverse=False):
 for a,b in [("const EDITION='18.430.0';","const EDITION='18.431.0';"),("window.GestorFC.version='18.430.0';window.GestorFC.visualVersion='18.430.0';","window.GestorFC.version='18.431.0';window.GestorFC.visualVersion='18.431.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'desktop version')],reverse)
 return s
def restore_predecessor_18431(s):return set_version(patch(s,True),True)
def verify_18431_inventory(source,audit):
 from fix_sale_inbox_infra_18430 import verify_18430_inventory
 assert source.count(MARK)==1
 previous=restore_predecessor_18431(source)
 assert hashlib.sha256(previous.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published 18.430'
 count=verify_18430_inventory(previous,audit);again=patch(previous)
 if "const EDITION='18.431.0';" in source:again=set_version(again)
 assert again==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode()).hexdigest()==PUBLISHED_PREDECESSOR_SHA256
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18431_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'fixtureSpecificCompetition':True,'neutralScoreColors':True,'modernResponsiveCenter':True,'incrementalMatchPaint':True,'canonicalUIWorkerPaths':True,'boundedNativeWrites':True,'fullContentHashes':True,'saveFormatUnchanged':True,'serializedPlayerChunkOnce':True,'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'match-center-fast-saves-18431-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
