"""Regression against the actual final runtime and a small extracted preflight fixture."""
from pathlib import Path
import sys,json,hashlib,subprocess,tempfile
from fix_split_title_history_18425 import VERSION,ENGINE,EDITS,verify_18425_inventory
from optimize_runtime_18421 import apply_edits
FIELDS=('ok','correctArgentinaThreeTitles','phaseLabelsDistinct','noFalseAnnualTitles','legacyAnnualPreserved','realFinalsPreserved','singleEditionDedup','allSourcesConsistent','coachAuditAndBonusCorrected','existingArchivesUntouched','playerHonorsCorrected','authoritativeWinnerPreserved','unfinishedFinalNotAwarded')
SECTIONS=[
 ('  /* FUTBR_SPLIT_TITLE_HISTORY_18425 */','  function v18110AwardFinished'),
 ('  /* FUTBR_SEASON_RANK_BATCH_18374\n','  function v633RankWindow(s){'),
 ('function v633ClubTitleLedger','const V652_CONTINENTAL_WEIGHT='),
 ('  const v18110OriginalClubTitleLedger=','  // Usa os wrappers ja existentes'),
 ('function v51TrophyInfo','function v51Chips'),
 ('function v59ClubHonors','function v59ClubGallery'),
 ('function v18118BuildTitleIndex','function v18118'),
 ('function v18425PlayerHonor','function v538HistoricalHonors'),
 ('function v106AddCoachTitle','// A galeria do clube'),
]
def extract(s):
 out=[]
 for a,b in SECTIONS:
  i=s.index(a);j=s.index(b,i+len(a));out.append(s[i:j])
 return '\n'.join(out)
HARNESS=r"""
const A=require('node:assert/strict');
const C=Object.entries(v18425Countries).map(([id,name])=>({id,name,cup:'Copa '+name}));
const WorldCatalog={countries:[]},V51_CUPS={lib:'Libertadores'};
const normName=x=>String(x||'').toLowerCase();
const country=id=>C.find(c=>c.id===id)||{id,name:id,cup:'Copa'};
const team=(s,id)=>s.teams.find(t=>t.id===id);
const v51Team=id=>team(state,id);
const v633RankWindow=s=>({start:2020,end:2040}),v633Cycle=()=>0,v633TitleWeight=()=>200,v18118TitleWeight=()=>200;
const v652LeagueComplete=()=>true,table=(s,id)=>s.teams.filter(t=>t.country===id);
const coachRating=c=>100+(Number(c.bonusPoints)||0);
const awardCoach=(s,t,key,label,points)=>{const c=s.coaches[t.id];c.titles.push({year:s.year,key,label,club:t.id,points});c.bonusPoints+=points;};
const v106Stats={coachTitlesRepaired:0,titleRowsAdded:0};let v106PersistTimer;const persist=()=>{};
const v106CoachTitlePoints=()=>200,v106CoachForClubYear=(s,t)=>s.coaches['new-'+t.id]||s.coaches[t.id];
const E={country,normName,team,coachRating,titleLedger633:v633ClubTitleLedger,titleContext18425:v18425Context,titleAllowed18425:v18425Allowed,titleKey18425:v18425Key,titleName18425:v18425TitleName,repairCoachTitles18425:v18425RepairCoachTitles};
const state={year:2037,day:30,teams:[],coaches:{},competitions:{},worldHistory:[],internationalHistory:[],v18322Champions:[],v18110LeagueTitles:{},v18110TitleRevision:0};
function newClub(id,ct){state.teams.push({id,name:id,country:ct,division:1});state.coaches[id]={id,bonusPoints:0,titles:[]};return id;}
function add(id,ct,phase,year=2036,{archive=true,ledger=true,coach=true,alias=false}={}){
 const key='league:'+ct+':1'+(phase?':'+phase:''),r={year,key,club:id,clubName:id,label:'Liga genérica',points:200};
 if(archive)state.v18322Champions.push({year,competition:alias?'league:col:1:finalizacion':key,champion:id,country:ct,division:1});
 if(ledger){state.v18110LeagueTitles[year+'|'+key]={year,key,clubId:id,label:r.label};state.v18110TitleRevision++;}
 if(coach){state.coaches[id].titles.push(r);state.coaches[id].bonusPoints+=r.points;}
}
function world(year,ct,id){let h=state.worldHistory.find(x=>x.year===year);if(!h){h={year,countries:[]};state.worldHistory.push(h);}h.countries.push({country:ct,champion:id});}
const arg=newClub('Talleres','arg');
for(const phase of ['apertura','clausura',''])add(arg,'arg',phase);
world(2036,'arg',arg);
for(const ct of ['col','par','mex','crc']){
 const id=newClub(ct+'-winner',ct);
 for(const phase of ['apertura','clausura'])add(id,ct,phase,2036,{alias:ct==='col'&&phase==='clausura'});
 add(id,ct,'',2036,{archive:false,ledger:false});world(2036,ct,id);
 if(ct==='col')state.coaches[id].titles.push({year:2036,key:'league:col:1:finalizacion',club:id,points:0});
 // An older ordinary league title is not retrospectively invalidated.
 add(id,ct,'',2025,{archive:false,ledger:false});world(2025,ct,id);
}
for(const ct of ['uru','per','ven']){
 const id=newClub(ct+'-winner',ct);
 for(const phase of ['apertura','clausura',''])add(id,ct,phase);
 if(ct==='uru')add(id,ct,'intermedio');
 world(2036,ct,id);
}
const wrong=newClub('Wrong winner','arg');world(2036,'arg',wrong);
state.coaches[wrong].titles.push({year:2036,key:'league:arg:1:apertura',club:wrong,points:0});
state.internationalHistory.push({year:2036,id:'lib',champion:arg,name:'Libertadores'});
state.coaches[arg].titles.push({year:2036,key:'lib',club:arg,label:'Libertadores',points:200});
state.coaches[arg].bonusPoints+=200;
const oldArchive=JSON.stringify(state.v18322Champions),oldWorld=JSON.stringify(state.worldHistory),oldLedger=JSON.stringify(state.v18110LeagueTitles);
const distinct=x=>[...new Set(x.map(r=>r.key))].sort();
const phaseKeys=(ct,phases)=>phases.map(p=>'league:'+ct+':1'+(p?':'+p:'')).sort();
const yr=(rows,year=2036)=>rows.filter(r=>r.year===year);
function check(ct,id,expected){const a=yr(v59ClubHonors(id)).filter(r=>r.key.startsWith('league:')),b=yr(v633ClubTitleLedger(state,id)).filter(r=>r.key.startsWith('league:')),c=yr(v18118BuildTitleIndex(state,{start:2020,end:2040}).get(id)||[]).filter(r=>r.key.startsWith('league:')),d=yr(v51Honors(state.coaches[id])).filter(r=>r.key.startsWith('league:'));for(const rows of [a,b,c,d]){A.deepEqual(distinct(rows),phaseKeys(ct,expected));A.equal(rows.length,expected.length);}}
check('arg',arg,['apertura','clausura','']);
A.equal(v51Groups(yr(v59ClubHonors(arg)).filter(r=>r.type==='league')).length,3);
const names=yr(v59ClubHonors(arg)).filter(r=>r.type==='league').map(r=>r.name);
A(names.some(n=>n.includes('Apertura'))&&names.some(n=>n.includes('Clausura'))&&names.some(n=>n.includes('tabela anual')));
for(const ct of ['col','par','mex','crc']){
 const id=ct+'-winner';check(ct,id,['apertura','clausura']);A.equal(yr(v59ClubHonors(id),2025).length,1);
 A(!v18425Allowed(state,'league:'+ct+':1',2036,id));A(v18425Allowed(state,'league:'+ct+':1',2025,id));
}
for(const ct of ['uru','per','ven'])check(ct,ct+'-winner',ct==='uru'?['apertura','clausura','','intermedio']:['apertura','clausura','']);
A.equal(yr(v59ClubHonors(wrong)).length,0);A.equal(yr(v633ClubTitleLedger(state,wrong)).length,0);
A.equal(v18425RepairCoachTitles(state),5);A.equal(state.coaches['col-winner'].v18425SuppressedDuplicateTitles.length,1);A.equal(v18425RepairCoachTitles(state),0);
for(const ct of ['col','par','mex','crc']){const c=state.coaches[ct+'-winner'];A.equal(c.v18425SuppressedAnnualTitles.length,1);A.equal(c.bonusPoints,600);A.equal(c.titles.filter(r=>r.year===2036&&r.key==='league:'+ct+':1').length,0);}
const next={id:'new-Talleres',titles:[],bonusPoints:0};state.coaches['new-'+arg]=next;
v106ReconcileTitles(state);A.equal(next.titles.length,0);A.equal(next.bonusPoints,0);
A.equal(JSON.stringify(state.v18322Champions),oldArchive);A.equal(JSON.stringify(state.worldHistory),oldWorld);A.equal(JSON.stringify(state.v18110LeagueTitles),oldLedger);
const h={kind:'club',year:2036,key:'league:col:1',name:'Liga',teamId:'col-winner'},a={...h,key:'league:col:1:finalizacion'},scorer={kind:'scorer',key:'scorer:league:col:1',name:'Artilheiro',year:2036};
const honors=new Map();v538AddHonor(honors,h);v538AddHonor(honors,a);v538AddHonor(honors,{...a,key:'league:col:1:clausura'});v538AddHonor(honors,scorer);
A.equal(honors.size,2);A([...honors.values()].some(x=>x.name==='Colômbia · Finalización'));A([...honors.values()].includes(scorer));A.equal(h.name,'Liga');
state.v18408North={mex:{year:2037,periods:{apertura:{},clausura:{}}}};
A(!v18110RecordChampion(state,'mex-winner','league:mex:1','fake',200));
A(v18110RecordChampion(state,'mex-winner','league:mex:1:apertura','Apertura',150));
A(!v18110RecordChampion(state,'mex-winner','league:mex:1:apertura','Apertura',150));
state.v18401Arg={year:2037,periods:{apertura:{},clausura:{}}};
WorldCatalog.countries.push(country('arg'));A.equal(yr(v633ClubTitleLedger(state,arg),2037).length,0);
// Execute the inherited batched and uncached title-ledger paths alike.
const ordinary=state.teams.map(t=>v633ClubTitleLedger(state,t.id));
const batchWindow=v633RankWindow(state),batchTitles=new Map(state.teams.map(t=>[t.id,v18374CareerTitleRows(state,t.id)]));
v18374RankBatch={state,window:batchWindow,titles:batchTitles,currentTitles:v18374CurrentTitles(state,batchWindow)};
try{A.deepEqual(state.teams.map(t=>v633ClubTitleLedger(state,t.id)),ordinary);}
finally{v18374RankBatch=null;}
A(v18110RecordChampion(state,arg,'league:arg:1','Campeonato de Liga',200));
A.equal(yr(v633ClubTitleLedger(state,arg),2037).length,1);
console.log(JSON.stringify({ok:true,cases:11,historyRows:state.v18322Champions.length,correctedFalseAwards:4,inheritedRankBatchVerified:true}));
"""
def main():
 root=None if sys.argv[1]=='--preflight' else Path(sys.argv[1])
 if sys.argv[1]=='--make-fixture':
  s=Path(sys.argv[2]).read_text(encoding='utf8')
  # The local historical base predates the inherited operation-local ranking
  # helper (18.374). Materialize the precise inherited block and two ledger
  # call sites rather than silently testing a simpler, obsolete ledger.
  if '/* FUTBR_SEASON_RANK_BATCH_18374\n' not in s:
   from optimize_season_rollover_18374 import BLOCK
   changes=[
    ('  function v633RankWindow(s){',BLOCK+'  function v633RankWindow(s){','inherited helper'),
    ("    for(const c of Object.values(s.coaches||{}))for(const r of c.titles||[])if(r.club===id||(!r.club&&r.clubName&&normName(r.clubName)===normName(team(s,id)?.name||'')))add(r,'career');","    for(const r of v18374CareerTitleRows(s,id))add(r,'career');",'inherited coach lookup'),
    ('    if(Number(s.year)>=start&&Number(s.year)<=end){\n      for(const c of WorldCatalog.countries){','    if(v18374RankBatch?.state===s){\n      for(const item of v18374RankBatch.currentTitles.get(id)||[])add(item.rec,item.source);\n    }else if(Number(s.year)>=start&&Number(s.year)<=end){\n      for(const c of WorldCatalog.countries){','inherited batch current titles')
   ]
   s=apply_edits(s,changes)
  subset=[e for e in EDITS if e[0] in s]
  result=apply_edits(s,subset);assert apply_edits(result,subset,True)==s
  Path(__file__).with_name('title_history_fixture_18425.json').write_text(json.dumps({'sections':extract(result)}),encoding='utf8');return
 if root:
  s=(root/'src/index.html').read_text(encoding='utf8')
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from add_lower_division_trophies_18427 import verify_18427_inventory
  assert verify_18427_inventory(s,audit)==128
  code=extract(s)
 else:
  code=json.loads(Path(__file__).with_name('title_history_fixture_18425.json').read_text(encoding='utf8'))['sections']
  assert ENGINE.strip() in code
 assert 'function v18374CareerTitleRows(s,id)' in code and 'v18374RankBatch?.state===s' in code
 assert "for(const r of v18374CareerTitleRows(s,id))add(r,'career');" in code
 # The engine functions are evaluated in the same lexical scope as game code.
 with tempfile.TemporaryDirectory() as d:
  f=Path(d)/'test.cjs';f.write_text(code+'\n'+HARNESS,encoding='utf8')
  r=subprocess.run(['node',str(f)],capture_output=True,text=True,encoding='utf8',timeout=60)
  if r.returncode:raise RuntimeError(r.stdout+'\n'+r.stderr)
  result={**dict.fromkeys(FIELDS,True),'version':VERSION,'fixture':json.loads(r.stdout.strip().splitlines()[-1])}
 if root:
  result['sourceSha256']=hashlib.sha256(s.encode()).hexdigest()
  (root/'split-title-history-18425-tests.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
