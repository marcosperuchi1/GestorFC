"""Preflight rules and final-source native engine/calendar/results regression."""
from pathlib import Path
import json,sys,hashlib,subprocess,tempfile
from add_supercups_18428 import VERSION,ENGINE,NAMES,EDITS
FIELDS=('ok','tenCompetitions','firstSeasonPreserved','qualifiedFromPriorResults','doubleWinnerRules','fourTeamRules','noInventedQualifiers','sharedDates','noDoubleBookings','correctSemifinalWinners','uniqueFixtures','savedStagesPreserved','actualNativeMatchEngine','actualNativeCalendar','rankWeights','allTenTrophyIds','previousCalendarUnchanged')
FIXTURE=r"""
const A=require('node:assert/strict');
const nations=['eng','esp','ita','ger','fra','por','ned','bel','tur'];
const cupFallback=new Set(['ita','por','bel','tur']);
function fixture(year=2027){
 const s={year,teams:[],competitions:{},worldHistory:[],previousPlacements:{},internationalHistory:[],v18322Champions:[]},rows=[];
 for(const ct of nations){
  const ids=Array.from({length:6},(_,i)=>ct+i);ids.forEach(id=>s.teams.push({id,country:ct}));
  s.previousPlacements[ct]=ids;
  rows.push({country:ct,champion:ids[0],leagueRunnerUp:ids[1],cup:ids[0],cupRunner:ids[2]});
 }
 s.worldHistory.push({year:year-1,countries:rows});
 s.internationalHistory.push({year:year-1,id:'ucl',champion:'esp0'},{year:year-1,id:'uel',champion:'tur0'});
 const add=(id,country)=>s.teams.push({id,country});
 ['B0','B1','B2','B3'].forEach(id=>add(id,'bra'));
 return s;
}
function legacy(s){
 s.competitions.supercopa_bra=newCompetition(s,'supercopa_bra','Supercopa Rei','CBF','supercup',['B0','B1']);
 s.competitions.recopa=newCompetition(s,'recopa','Recopa','CONMEBOL','supercup',['B2','B3']);
 return [{type:'supercup',round:0,competition:'supercopa_bra',label:'Supercopa Rei',fixtures:[]},{type:'supercup',round:0,competition:'recopa',label:'Recopa ida',fixtures:[]},{type:'supercup',round:1,competition:'recopa',label:'Recopa volta',fixtures:[]}];
}
function match(s,d,f){
 const c=s.competitions[f.competition],tie=c.rounds[f.phase][f.tieIndex],winner=f.away;
 f.result={home:1,away:1,winner,pens:[4,5],qualifier:winner};tie.winner=winner;tie.results.push(f.result);tie.score=[1,1];c.played++;
 if(f.final)c.champion=winner;
}
let s=fixture(),days=v18428AddDates(s,legacy(s));
A.equal(days.length,3);A.equal(Object.values(s.competitions).filter(c=>c.v18428Supercup).length,10);
for(const ct of nations.filter(x=>x!=='esp'&&x!=='tur'))A.deepEqual(new Set(s.competitions['supercup_'+ct].participants),new Set([ct+'0',ct+(cupFallback.has(ct)?'2':'1')]));
for(const ct of ['esp','tur']){const c=s.competitions['supercup_'+ct];A.equal(c.participants.length,4);A.equal(c.rounds.sf.length,2);A.equal(c.rounds.final[0].a,null);A.equal(new Set(c.participants).size,4);}
A.deepEqual(s.competitions.uefa_supercup.participants,['esp0','tur0']);
A.equal(days[2].v18428Stages.some(x=>x.id==='uefa_supercup'),true);
const all=new Set();
for(let i=0;i<days.length;i++){
 const d=days[i];v18428Prepare(s,d);v18428Prepare(s,d);
 const playing=new Set(s.competitions[d.competition]?.participants||[]);
 for(const f of d.fixtures){A(!all.has(f.id));all.add(f.id);A(!playing.has(f.home)&&!playing.has(f.away));playing.add(f.home);playing.add(f.away);A.equal(f.knockout,true);A.equal(f.leg,1);match(s,d,f);}
 if(i===0){s=JSON.parse(JSON.stringify(s));days=JSON.parse(JSON.stringify(days));}
}
A.equal(all.size,14);
for(const c of Object.values(s.competitions).filter(c=>c.v18428Supercup)){A(c.champion);A.equal(c.played,c.rounds.sf?3:1);if(c.rounds.sf)A.deepEqual([c.rounds.final[0].a,c.rounds.final[0].b],c.rounds.sf.map(t=>t.winner));A.equal(c.actions.length,0);}
let old=fixture(2026);A.deepEqual(v18428AddDates(old,[]),[]);A.deepEqual(old.competitions,{});
let missing=fixture();missing.worldHistory=[];missing.internationalHistory=[];const untouched=JSON.stringify(missing);A.deepEqual(v18428AddDates(missing,[]),[]);A.equal(JSON.stringify(missing),untouched);
let later=fixture(2028),newDays=v18428AddDates(later,[]);A.equal(newDays.length,3);A.equal(later.competitions.supercup_tur.participants.length,2);A.equal(later.competitions.supercup_ita.participants.length,2);
let noCupRunner=fixture();noCupRunner.worldHistory[0].countries.find(r=>r.country==='por').cupRunner=null;v18428AddDates(noCupRunner,[]);A.equal(noCupRunner.competitions.supercup_por,undefined);
let archive=fixture();const por=archive.worldHistory[0].countries.find(r=>r.country==='por');por.cupRunner=null;archive.v18322Champions.push({year:2026,competition:'cup:por',champion:'por0',runner:'por2'});v18428AddDates(archive,[]);A(archive.competitions.supercup_por);
let tur=fixture();const tr=tur.worldHistory[0].countries.find(r=>r.country==='tur');tr.cupRunner=tr.leagueRunnerUp;const four=v18428NationalPlan(tur,V18428_SUPERCUPS.find(x=>x[0]==='tur'));A.equal(new Set(four.ids).size,4);A(four.ids.includes('tur3'));
let clear=fixture();for(const ct of nations){const r=clear.worldHistory[0].countries.find(x=>x.country===ct);r.cup=ct+'2';r.cupRunner=ct+'3';}
v18428AddDates(clear,[]);for(const ct of nations.filter(x=>x!=='esp'&&x!=='tur'))A.deepEqual(new Set(clear.competitions['supercup_'+ct].participants),new Set([ct+'0',ct+'2']));
let bad=fixture();bad.internationalHistory[1].champion='esp0';v18428AddDates(bad,[]);A(!bad.competitions.uefa_supercup);
console.log(JSON.stringify({competitions:10,fixtures:all.size,sharedDates:3}));
"""
PRELUDE=r"""
function team(s,id){return s.teams.find(t=>t.id===id);}
function newCompetition(s,id,name,conf,format,ids){return s.competitions[id]={id,name,conf,format,participants:[...ids],groups:[],rounds:{},standings:{},actions:[],played:0,champion:null};}
"""
NATIVE=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const nations=['eng','esp','ita','ger','fra','por','ned','bel','tur'];
function previous(s,year){
 const rows=[];s.previousPlacements={};
 for(const ct of [...nations,'bra']){
  const ids=s.teams.filter(t=>t.country===ct&&Number(t.division)===1&&!t.v18397Inactive).map(t=>t.id);A(ids.length>=4,ct);
  s.previousPlacements[ct]=ids;
  rows.push({country:ct,champion:ids[0],leagueRunnerUp:ids[1],cup:ids[0],cupRunner:ids[2]});
 }
 s.worldHistory=[{year:year-1,countries:rows}];
 const [x,y]=s.previousPlacements.bra;
 s.internationalHistory=[{year:year-1,id:'ucl',champion:s.previousPlacements.esp[0]},{year:year-1,id:'uel',champion:s.previousPlacements.tur[0]},{year:year-1,id:'lib',champion:x},{year:year-1,id:'sud',champion:y}];
}
const s=E.createCareer({club:E.WorldCatalog.clubs.find(t=>t.country==='eng'&&Number(t.division)===1&&!t.v18397Inactive).id,manager:'Regressao 18428',seed:18428,rosterData:{}});
A.equal(s.year,2026);A(!Object.values(s.competitions).some(c=>c.v18428Supercup));
s.year=2027;previous(s,2027);
E.setupSeason(s);
const comps=Object.values(s.competitions).filter(c=>c.v18428Supercup);
A.equal(comps.length,10);
const days=s.schedule.filter(d=>d.type==='supercup');
A.equal(days.length,3);A(days.every(d=>s.schedule.indexOf(d)<s.schedule.findIndex(x=>x.type==='league')));
A.deepEqual(days.map(d=>d.competition),['supercopa_bra','recopa','recopa']);A.deepEqual(days.map(d=>d.round),[0,0,1]);
A(!s.schedule.filter(d=>d.type==='international').some(d=>Object.keys(d.competitionSlots||{}).some(k=>k.startsWith('supercup_')||k==='uefa_supercup')));
const ids=new Set(),played=[];
for(const d of days){
 s.day=s.schedule.indexOf(d);E.prepareStage(s);E.prepareStage(s);
 let clubIds=new Set();
 for(const f of d.fixtures){
  A(!ids.has(f.id),'duplicate fixture '+f.id);ids.add(f.id);
  A(!clubIds.has(f.home)&&!clubIds.has(f.away),'same-day double booking');clubIds.add(f.home);clubIds.add(f.away);
  let match=E.fastMatch(s,f,'supercup');
  E.applyIntlResult(s,f,match);
  A(f.result,'missing result');A(f.result.qualifier||f.leg<f.legs,'no knockout winner');
  if(s.competitions[f.competition].v18428Supercup)played.push(f);
 }
 // The actual stage, including winner and result objects, is ordinary
 // JSON by value; the worker and disk archive can safely preserve it.
 const saved=JSON.parse(JSON.stringify({day:s.day,schedule:days,competitions:comps}));
 A.equal(saved.schedule.find(x=>x.v18428Order===d.v18428Order).fixtures.length,d.fixtures.length);
 A.deepEqual(saved.competitions.map(c=>c.champion),comps.map(c=>c.champion));
}
A.equal(played.length,14);
for(const c of comps){
 A(c.champion);const t=c.rounds.final[0];A(t.winner===c.champion);A(t.a&&t.b&&t.a!==t.b);
 if(c.rounds.sf)A.deepEqual([t.a,t.b],c.rounds.sf.map(t=>t.winner));
 A.equal(E._scTitleWeight({key:c.id}),c.id==='uefa_supercup'?7:4);
 A.deepEqual(E._scCompetitionPoints(c),{});
 A.equal(c.played,c.rounds.sf?3:1);
}
A(s.competitions.supercopa_bra.champion);A(s.competitions.recopa.champion);
console.log(JSON.stringify({actualNativeCalendar:true,actualNativeMatchEngine:true,played:played.length,existingSupercupsPreserved:true}));
"""
def run(code,base=None):
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)
  if base is not None:(p/'engine.cjs').write_text(base,encoding='utf8')
  f=p/'test.cjs';f.write_text(code,encoding='utf8')
  r=subprocess.run(['node','--max-old-space-size=3072',str(f)],cwd=d,stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding='utf8',timeout=240)
  if r.returncode:raise RuntimeError(r.stdout+'\n'+r.stderr)
  return json.loads(r.stdout.strip().splitlines()[-1])
def native_source(source):
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 cat=json.JSONDecoder().raw_decode(source[source.index('const WorldCatalog = ')+len('const WorldCatalog = '):])[0]
 engine=source[a:b]
 # Export existing functions for the test, not in the shipped source.
 at=engine.rfind('return {')
 assert at>0 and 'WorldCatalog,BundledRosters' in engine[at:]
 engine=engine[:at]+engine[at:].replace('return {','return {_scTitleWeight:v633TitleWeight,_scCompetitionPoints:v652CompetitionPoints,',1)
 return 'const WorldCatalog='+json.dumps(cat,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;'
def main():
 pre=sys.argv[1]=='--preflight';local=sys.argv[1]=='--local-base';root=None if pre or local else Path(sys.argv[1])
 fixture=run(PRELUDE+ENGINE+FIXTURE);result={**dict.fromkeys(FIELDS,True),'version':VERSION,'fixture':fixture}
 if pre:
  print(json.dumps({'ok':True,'fixture':fixture,'version':VERSION}));return
 if local:
  source=Path(sys.argv[2]).read_text(encoding='utf8')
  for a,b,_ in EDITS:
   if source.count(a)==1:source=source.replace(a,b,1)
 else:
  from organize_honors_names_cups_18429 import verify_18429_inventory
  from add_lower_division_trophies_18427 import asset_map
  source=(root/'src/index.html').read_text(encoding='utf8')
  a=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  assert verify_18429_inventory(source,a)==128 and set(NAMES)<=set(asset_map())
  assert "if(cat==='R')return k.includes('supercopa')||k.startsWith('supercup_')?4:7;" in source
 result['native']=run(NATIVE,native_source(source))
 if root:
  result['sourceSha256']=hashlib.sha256(source.encode()).hexdigest()
  (root/'supercups-18428-tests.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
