"""Reconcile saved competition scores before knockout seeding; repair explicit unplayed fixtures."""
from pathlib import Path
import json,sys,hashlib

ENGINE=r"""
  /* FUTBR_GROUP_PROGRESS_18411 */
  const v18411Pair=(h,a)=>JSON.stringify([h,a]);
  const v18411Score=(h,a)=>Number.isInteger(h)&&h>=0&&Number.isInteger(a)&&a>=0;
  function v18411AuditPeriod(s,M,k){
   const P=M.periods[k],phase=k==='cup'?'group':'regular',expected=k==='annual'?240:M.country==='bol'?64:48;
   const ids=new Set(M.ids),ledger=new Map(),refs=new Map(),ordered=[];
   const pair=(h,a)=>{if(!ids.has(h)||!ids.has(a)||h===a)throw Error(M.country+': clube inválido na '+phase);return v18411Pair(h,a);};
   for(const g of P.games||[]){
    const key=pair(g.home,g.away);
    if(!v18411Score(g.h,g.a))throw Error(M.country+': placar inválido no histórico');
    const old=ledger.get(key);if(old&&(old.home!==g.h||old.away!==g.a))throw Error(M.country+': placares conflitantes no histórico');
    ledger.set(key,{home:g.h,away:g.a});
   }
   for(const [day,d] of s.schedule.entries())for(const f of d.fixtures||[]){
    if(f.country!==M.country||f.v18407SC?.period!==k||f.v18407SC?.phase!==phase)continue;
    const key=pair(f.home,f.away);if(refs.has(key))throw Error(M.country+': jogo duplicado no calendário');
    if(f.result&&!v18411Score(f.result.home,f.result.away))throw Error(M.country+': placar inválido no calendário');
    const row={key,f,day};refs.set(key,row);ordered.push(row);
   }
   // The original fixtures and the persisted score ledger are independent sources.
   // Never substitute a league score for a cup score, or invent a played score.
   const keys=new Set([...refs.keys(),...ledger.keys()]);
   const perClub=Object.fromEntries(M.ids.map(id=>[id,0]));
   for(const key of keys){const [h,a]=JSON.parse(key);perClub[h]++;perClub[a]++;}
   if(keys.size!==expected||M.ids.some(id=>perClub[id]!==expected*2/M.ids.length))
    throw Error(M.country+': calendário de '+(k==='cup'?'grupos':'liga')+' inconsistente ('+keys.size+'/'+expected+' partidas identificadas)');
   for(const [key,r] of ledger){
    const f=refs.get(key)?.f;if(f?.result&&(f.result.home!==r.home||f.result.away!==r.away))throw Error(M.country+': placar conflitante entre calendário e histórico');
   }
   const verified=new Map(),pending=[];
   for(const row of ordered){
    const {f,key,day}=row,r=f.result||ledger.get(key);
    if(!r){
     if(f.v18407Recorded)throw Error(M.country+': partida contabilizada sem placar recuperável');
     pending.push(row);continue;
    }
    if(!f.result){
     // Recover only a score already stored by the engine. No match is replayed.
     f.result={...r,winner:r.home>r.away?f.home:r.away>r.home?f.away:null,v18411RestoredScore:true};
    }
    verified.set(key,{f,r:f.result});f.v18407Recorded=true;
   }
   // The ledger can also retain a score even if an old schedule lost that row.
   for(const [key,r] of ledger)if(!verified.has(key)){const [home,away]=JSON.parse(key);verified.set(key,{f:{home,away},r});}
   const rebuilt=v18407Period(M.ids);let allCards=true;
   for(const {f,r} of verified.values()){
    v18405Stats(rebuilt,f,r);
    v18407Fair(rebuilt,f,r,null);
    if(!Array.isArray(r.cards)||r.cards.length!==2||r.cards.some(c=>!Number.isFinite(c?.red)||!Number.isFinite(c?.yellow)))allCards=false;
    else for(const [i,id] of [f.home,f.away].entries()){
     rebuilt.red[id]=(rebuilt.red[id]||0)+r.cards[i].red;rebuilt.yellow[id]=(rebuilt.yellow[id]||0)+r.cards[i].yellow;
    }
   }
   const mismatch=P.played!==rebuilt.played||JSON.stringify(P.standings)!==JSON.stringify(rebuilt.standings)||JSON.stringify(P.games)!==JSON.stringify(rebuilt.games);
   if(mismatch){
    P.played=rebuilt.played;P.standings=rebuilt.standings;P.games=rebuilt.games;P.awayGoals=rebuilt.awayGoals;
    if(allCards){P.red=rebuilt.red;P.yellow=rebuilt.yellow;}
    const key=k==='annual'?'league:'+M.country+':1':M.country==='bol'?'cup:bol':'league:chi:1:leaguecup';
    const full=s.competitionStats?.[key],goals=b=>Object.values(b||{}).reduce((n,row)=>n+(Number(row.goals)||0),0);
    // The official competition bucket is safe to copy only if it has the same
    // total as the verified games (before a knockout or title match).
    const expectedGoals=[...verified.values()].reduce((n,{r})=>n+r.home+r.away,0);
    if(full&&goals(full)===expectedGoals&&goals(P.scorerStats)!==expectedGoals)P.scorerStats=copy(full);
    s.v18411LastAudit={year:s.year,day:s.day,country:M.country,period:k,verified:P.played,expected};
   }
   return {pending,expected,played:rebuilt.played};
  }
  function v18411RecoverGroups(s,d){
   const pending=[];
   // Validate every affected cup before creating any knockout ties, including
   // when Bolivia and Chile share a domestic date.
   for(const p of d.v18407Plans||[]){
    if(p.period!=='cup'||!v18407Active(s,p.country))continue;
    const M=s.v18407South[p.country],P=M.periods.cup;
    // Reconcile once at the first knockout, or on any inconsistent later save.
    const expected=p.country==='bol'?64:48;
    if(P.v18411Verified&&P.played===expected&&P.games?.length===expected)continue;
    const check=v18411AuditPeriod(s,M,'cup');
    if(!check.pending.length){P.v18411Verified=true;continue;}
    if(Object.values(P.ties||{}).some(t=>t.results?.length))throw Error(p.country+': há jogo de grupos pendente após mata-mata disputado');
    pending.push(...check.pending);
   }
   if(!pending.length)return false;
   if(s.live)throw Error('Finalize ou encerre a partida em andamento antes de recuperar o calendário');
   // Move explicit, still-unplayed fixtures. One recovery date per round;
   // leave all other competitions, scores and the original knockout date intact.
   const grouped=new Map(),seen=new Set();
   for(const {f} of pending){
    if(seen.has(f.id))continue;seen.add(f.id);
    const round=Number(f.v18407SC.round)||1,fs=grouped.get(round)||[];fs.push(f);grouped.set(round,fs);
   }
   const days=[...grouped.entries()].sort((a,b)=>a[0]-b[0]).map(([round,fixtures],i)=>{
    if(new Set(fixtures.flatMap(f=>[f.home,f.away])).size!==fixtures.length*2)throw Error('Recuperação: clubes repetidos na mesma jornada');
    return {type:'league',round:d.round,label:'Copa · jogos de grupos pendentes (rodada '+round+')',calendarDate:d.calendarDate,prepared:true,v18411Recovery:s.year+':'+s.day+':'+i,fixtures};
   });
   // Any partially prepared but unplayed knockout is rebuilt from the corrected groups.
   for(const p of d.v18407Plans||[])if(p.period==='cup'){
    const P=s.v18407South?.[p.country]?.periods?.cup;
    if(!P||Object.values(P.ties||{}).some(t=>t.results?.length))continue;
    for(const key of Object.keys(P.ties||{}))delete P.ties[key];
    for(const f of d.fixtures)if(f.country===p.country&&f.v18407SC?.period==='cup'&&f.v18407SC?.phase!=='group'&&!f.result)seen.add(f.id);
   }
   const row={year:s.year,at:s.day,remove:[...seen],stages:copy(days)};
   for(const stage of s.schedule)stage.fixtures=(stage.fixtures||[]).filter(f=>!seen.has(f.id));
   s.schedule=[...s.schedule.slice(0,s.day),...days,...s.schedule.slice(s.day)];
   s.v18411CalendarRepairs=[...(s.v18411CalendarRepairs||[]).filter(p=>Number(p.year)===Number(s.year)),row];
   return true;
  }
  function v18411AuditAnnual(s,M){
   const Y=M.periods.annual;if(Y.played===240&&M.champion)return;
   const check=v18411AuditPeriod(s,M,'annual');
   if(check.pending.length)throw Error(M.country+': liga ainda tem '+check.pending.length+' jogos pendentes');
   if(!M.champion&&Y.champion){M.champion=Y.champion;M.runner=Y.runner;M.finalOrder??=v18407Rank(M,'annual');}
   if(!M.champion){
    const order=v18407Rank(M,'annual');
    if(M.country==='bol'||Y.standings[order[0]].pts!==Y.standings[order[1]].pts){M.finalOrder=order;v18407Title(s,M,'annual',order[0],order[1]);}
   }
  }
"""
SYNC=r"""
  // Manual / next-match advances return only live deltas, not the full world.
  // Preserve the authoritative models on those paths instead of persisting
  // a stale model beside the newly completed match results.
  if(!waitAck){
   const relevant=[...(rawStage?.fixtures||[]),...(world.schedule?.[world.day]?.fixtures||[])];
   for(const [key,meta] of [['v18401Arg','v18401AR'],['v18402Ven','v18402VEN'],['v18404Col','v18404COL'],['v18405RP','v18405RP'],['v18406Andes','v18406AN'],['v18407South','v18407SC'],['v18408North','v18408NC'],['v18410Europe','v18410Playoff']])
    if(world[key]&&relevant.some(f=>f?.[meta])){root[key]=world[key];root[key+'Live']=null;}
   if(world.v18322Champions)root.v18322Champions=world.v18322Champions;
   if(world.cupRunners)root.cupRunners=world.cupRunners;
   if(world.v18411LastAudit)root.v18411LastAudit=world.v18411LastAudit;
  }
  if(world.v18411CalendarRepairs?.some(p=>Number(p.year)===Number(world.year)))root.v18411CalendarRepairs=world.v18411CalendarRepairs.filter(p=>Number(p.year)===Number(world.year));
"""
UI=r"""
     // Calendar repairs insert only explicit pending matches. A compact live
     // delta has to mirror the insertion before applying its stage index.
     for(const patch of m.root?.v18411CalendarRepairs||[]){
      if(Number(patch.year)!==Number(state.year)||state.schedule?.some(d=>d.v18411Recovery===patch.stages[0]?.v18411Recovery))continue;
      const remove=new Set(patch.remove);
      for(const d of state.schedule||[])d.fixtures=(d.fixtures||[]).filter(f=>!remove.has(f.id));
      state.schedule.splice(patch.at,0,...patch.stages);
     }
"""
def rep(s,a,b):
 if s.count(a)!=1:raise RuntimeError(f'Expected unique anchor ({s.count(a)}): {a[:150]}')
 return s.replace(a,b,1)
def apply(s):
 s=rep(s,'  function v18407Prepare(s){',ENGINE+'\n  function v18407Prepare(s){')
 s=rep(s,'   const d=s.schedule?.[s.day];if(!d?.v18407Plans||d.v18407Prepared)return;','   const d=s.schedule?.[s.day];if(!d?.v18407Plans||d.v18407Prepared)return;\n   if(v18411RecoverGroups(s,d))return;')
 s=rep(s,"     const expected=M.country==='bol'?64:48;if(P.played!==expected)throw Error(M.country+': fase de grupos incompleta');","     const expected=M.country==='bol'?64:48;if(P.played!==expected)throw Error(M.country+': fase de grupos inconsistente ('+P.played+'/'+expected+')');")
 s=rep(s,"   d.fixtures.push(v18407Fixture(M,{...p,tie:key},{home,away,leg:p.leg,legs:p.legs,neutral,knockout:p.leg===p.legs,aggregate:p.leg===2?[t.score[ix],t.score[1-ix]]:[0,0]},i));", """   const next=v18407Fixture(M,{...p,tie:key},{home,away,leg:p.leg,legs:p.legs,neutral,knockout:p.leg===p.legs,aggregate:p.leg===2?[t.score[ix],t.score[1-ix]]:[0,0]},i);
   const existing=d.fixtures.find(f=>f.id===next.id);
   if(existing){if(existing.home!==home||existing.away!==away)throw Error(M.country+': chave alterada '+key);return;}
   d.fixtures.push(next);""")
 s=rep(s,"     if(Y.played!==240)throw Error('Chile: liga incompleta');","     v18411AuditAnnual(s,M);")
 s=rep(s,"     if(!M.champion)throw Error('Bolívia: liga incompleta');","     v18411AuditAnnual(s,M);if(!M.champion)throw Error('Bolívia: liga incompleta');")
 s=rep(s,'  if(world.v18408North&&(rawStage?.fixtures||[]).some(f=>f?.v18408NC))root.v18408NorthLive=E.v18408Snapshot(world);','  if(world.v18408North&&(rawStage?.fixtures||[]).some(f=>f?.v18408NC))root.v18408NorthLive=E.v18408Snapshot(world);\n'+SYNC)
 s=rep(s,"   if(m.kind==='vac-live'){\n    if(state){\n     Object.assign(state,m.root||{});","   if(m.kind==='vac-live'){\n    if(state){\n"+UI+"     Object.assign(state,m.root||{});")
 return s
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html'
 s=p.read_text(encoding='utf8');s=apply(s);p.write_text(s,encoding='utf8')
 (root/'group-progress-18411-install.json').write_text(json.dumps(dict(ok=True,version='18.411.0',sourceSha256=hashlib.sha256(s.encode()).hexdigest(),preservesPlayedScores=True,explicitPendingOnly=True,authoritativeManualSync=True)),encoding='utf8')
if __name__=='__main__':main()
