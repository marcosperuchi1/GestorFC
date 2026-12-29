"""Exercise actual installed ranking paths, not a replacement model."""
from pathlib import Path
import sys,json,hashlib,subprocess,tempfile
from equalize_league_ranking_18426 import VERSION,ENGINE,EDITS,verify_18426_inventory
from optimize_runtime_18421 import apply_edits
FIELDS=('ok','oneLeagueBudget','splitWinnersBalanced','partialSeasonWeighted','historicalSeasonsPreserved','independentCupNotLeague','threeRankingPathsAgree','fractionalColumn','archiveAndGalleryPreserved','performanceUnchanged','fourYearWindow','ambiguousClaimsNotDoubleCredited')
SECTIONS=[
 ('  /* FUTBR_BALANCED_LEAGUE_RANK_18426 */','  function v18110AwardFinished'),
 ('  /* FUTBR_SEASON_RANK_BATCH_18374\n','  function v633RankWindow(s){'),
 ('function v633TitleWeight','const V652_CONTINENTAL_WEIGHT='),
 ('  const v18110OriginalClubTitleLedger=','  // Usa os wrappers ja existentes'),
 ('function v633RankProfile','function v633CompareProfiles'),
 ('function v18118TitleStamp','function v18118BuildTitleIndex'),
 ('function v18118BuildTitleIndex','function v18118ReconcileTitles'),
 ('function v18118ReconcileTitles','const v18118BaseEnsureBuild'),
 ('function v51TrophyInfo','function v51Chips'),
 ('function v59ClubHonors','function v59ClubGallery'),
 ('const V183_TITLE_CATEGORIES=','/* FUTBR_RANK_CORE_18320_START */'),
 ('/* FUTBR_RANK_CORE_18320_START */','/* FUTBR_RANK_CORE_18320_END */'),
]
def section(source,a,b):
 i=source.index(a);return source[i:source.index(b,i+len(a))]
def extract(s):return '\n'.join(section(s,a,b) for a,b in SECTIONS)
PRELUDE='global.window={GestorFC:{}};\n'
HARNESS=r"""
const A=require('node:assert/strict'),nf=new Intl.NumberFormat('pt-BR',{maximumFractionDigits:1});
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('"','&quot;');
const C=Object.entries(v18425Countries).map(([id,name])=>({id,name,confederation:'CONMEBOL',cup:'Copa '+name}));
C.push({id:'bra',name:'Brasil',confederation:'CONMEBOL',cup:'Copa do Brasil'});
const WorldCatalog={countries:[]},V51_CUPS={lib:'Libertadores'};
const normName=x=>String(x||'').toLowerCase(),country=id=>C.find(c=>c.id===id)||{id,name:id,confederation:'UEFA',cup:'Copa'};
const team=(s,id)=>s.teams.find(t=>t.id===id),v51Team=id=>team(state,id),v633Cycle=()=>0;
const v633RankWindow=s=>({start:s.year-3,end:s.year,includeCurrent:true});
const v18118RankWindow=v633RankWindow,v18118TitleWeight=v633TitleWeight,v18118StateId=()=>1,v18118TitleIndexCache=new WeakMap();
const v86Cmp=(a,b)=>b.totalPoints-a.totalPoints, v86RankCache=null;
const v652LeagueComplete=()=>false,table=(s,id)=>s.teams.filter(t=>t.country===id);
const v1894InitialRankingOnly=()=>false,v631RankProfile=()=>({}),v652DomesticHistory=()=>({points:6,leaguePoints:6,cupPoints:0}),v652DomesticCurrent=()=>({points:0,leaguePoints:0,cupPoints:0}),v652ContinentalPerformance=()=>0;
const E={country,normName,team,rankWindow633:v633RankWindow,titleLedger633:v633ClubTitleLedger,titleContext18425:v18425Context,titleAllowed18425:v18425Allowed,titleKey18425:v18425Key,titleName18425:v18425TitleName,rankingTitles18426:v18426RankingTitles,rankingContext18426:v18426RankContext,equivalentCount18426:v18426EquivalentCount};
function setup(year=2028){return {year,day:20,teams:[],coaches:{},competitions:{},worldHistory:[],internationalHistory:[],v18322Champions:[],v18110LeagueTitles:{},v18110TitleRevision:0,v652ClubPerformanceHistory:[]};}
let state=setup();
function club(id,ct){state.teams.push({id,name:id,country:ct,division:1,stats:{}});state.coaches[id]={id,titles:[]};return id;}
function title(id,ct,phase,year,opt={}){
 const key='league:'+ct+':1'+(phase?':'+phase:''),r={year,key,club:id,label:'Liga',points:200};
 if(!opt.coachOnly){state.v18322Champions.push({year,competition:opt.alias?'league:col:1:finalizacion':key,champion:id,country:ct,division:1});state.v18110LeagueTitles[year+'|'+key]={year,key,clubId:id,label:r.label};state.v18110TitleRevision++;}
 if(!opt.archiveOnly)state.coaches[id].titles.push(r);
}
function world(year,ct,id){let h=state.worldHistory.find(h=>h.year===year);if(!h){h={year,countries:[]};state.worldHistory.push(h);}h.countries.push({country:ct,champion:id});}
function results(){
 const raw=JSON.stringify({world:state.worldHistory,archive:state.v18322Champions,ledger:state.v18110LeagueTitles,coaches:state.coaches});
 const ui=v18320EnsureRanking(state).rows,index=new Map(ui.map(r=>[r.id,r]));
 const cache={year:state.year,ready:true,rows:state.teams.map(t=>({id:t.id,titleCount:99,titlePoints:990,performancePoints:6,titles:[]}))};
 v18118ReconcileTitles(cache,state);A.equal(v18118ReconcileTitles(cache,state),0);
 for(const t of state.teams){
  const a=index.get(t.id),b=v633RankProfile(state,'CONMEBOL',t.id),c=cache.rows.find(r=>r.id===t.id);
  for(const r of [b,c]){A.equal(r.titleCount,a.titleCount,t.id+' count '+JSON.stringify(r.titles));A.equal(r.titlePoints,a.titlePoints,t.id+' points '+JSON.stringify(r.titles));}
  A.equal(b.performancePoints,6);A.equal(c.performancePoints,6);
 }
 A.equal(JSON.stringify({world:state.worldHistory,archive:state.v18322Champions,ledger:state.v18110LeagueTitles,coaches:state.coaches}),raw);
 return index;
}
function expect(index,id,count,points){const r=index.get(id);A.equal(r.titleCount,count,id+' L equivalents');A.equal(r.titlePoints,points,id+' points');return r;}
const arg=club('ARG','arg'),a=club('A','arg'),b=club('B','arg'),c=club('C','arg'),other=club('BRA','bra');
for(const phase of ['apertura','clausura',''])title(arg,'arg',phase,2025);
title(a,'arg','apertura',2027);title(b,'arg','clausura',2027);title(c,'arg','',2027);world(2027,'arg',c);
title(other,'bra','',2027);world(2027,'bra',other);
for(const ct of ['col','par','mex','crc']){
 const id=club(ct,ct),second=club(ct+'2',ct);
 title(id,ct,'apertura',2027);title(second,ct,'clausura',2027,{alias:ct==='col'});world(2027,ct,second);
 // False annual title still present in older career records.
 title(second,ct,'',2027,{coachOnly:true});
}
for(const ct of ['per','ven']){
 const id=club(ct,ct);for(const phase of ['apertura','clausura',''])title(id,ct,phase,2027);
}
const uru=club('URU','uru');
for(const phase of ['apertura','clausura','intermedio',''])title(uru,'uru',phase,2026);
for(const phase of ['apertura','clausura','leaguecup',''])title(uru,'uru',phase,2027);
for(const ct of ['chi','ecu']){
 const id=club(ct,ct);title(id,ct,'',2027);title(id,ct,'leaguecup',2027);
}
const older=club('OLD','col');title(older,'col','',2025,{coachOnly:true});world(2025,'col',older);
const partial=club('PARTIAL','arg');title(partial,'arg','apertura',2028);
const wrong=club('WRONG','arg');title(wrong,'arg','apertura',2027,{coachOnly:true});
title(wrong,'arg','',2024);
const ambiguous=club('AMB','arg'),ambiguous2=club('AMB2','arg');
title(ambiguous,'arg','clausura',2028,{coachOnly:true});title(ambiguous2,'arg','clausura',2028,{coachOnly:true});
state.v18401Arg={year:2028,periods:{apertura:{},clausura:{}}};
state.internationalHistory.push({year:2027,id:'lib',name:'Libertadores',champion:other,points:{[other]:2}});
state.v652ClubPerformanceHistory.push({year:2027,clubs:{[other]:{leaguePoints:4,cupPoints:0}}});
let ix=results();
const first=expect(ix,arg,1,10);
A.equal(first.titles.length,3);A.equal(v59ClubHonors(arg).length,3);A.equal(v633ClubTitleLedger(state,arg).length,3);
A.equal(v183TitleCells(first,false).match(/has-title">([^<]+)/)[1],'1');
A(v183TitleCells(first,false).includes('0,3 L; 3 pts'));A(v183TitleCells(first,false).includes('0,4 L; 4 pts'));
expect(ix,a,.3,3);expect(ix,b,.3,3);expect(ix,c,.4,4);
A.equal(ix.get(a).titlePoints+ix.get(b).titlePoints+ix.get(c).titlePoints,10);
A.equal(v183TitleCells(ix.get(a),false).match(/has-title">([^<]+)/)[1],'0,3');
for(const ct of ['col','par','mex','crc']){expect(ix,ct,.5,5);expect(ix,ct+'2',.5,5);}
for(const ct of ['per','ven'])expect(ix,ct,1,10);
const ur=expect(ix,uru,3,27);A.equal(ur.titles.filter(x=>x.rankCategory==='C').length,1);
A.equal(v183TitleCells(ur,false).match(/has-title">([^<]+)/)[1],'2');A(ur.titles.some(x=>x.key.endsWith('intermedio')&&x.points===2));
for(const ct of ['chi','ecu']){const r=expect(ix,ct,2,17);A.equal(r.titles.find(x=>x.key.endsWith('leaguecup')).rankCategory,'C');}
expect(ix,older,1,10);expect(ix,partial,.3,3);expect(ix,wrong,0,0);expect(ix,ambiguous,0,0);expect(ix,ambiguous2,0,0);
A.equal(expect(ix,other,2,30).performancePoints,6);
A.equal(ix.get(other).totalPoints,36);
A.equal(v18320EnsureRanking(state).rows,ix.size?v18320RankSnapshot.rows:null);
// Real saved career: previously unknown phase winners trigger a fresh snapshot and a proportional allocation.
state.day++;title(partial,'arg','clausura',2028);
ix=new Map(v18320EnsureRanking(state).rows.map(r=>[r.id,r]));expect(ix,partial,.6,6);
A.equal(state.coaches[partial].titles.length,2);
console.log(JSON.stringify({clubs:state.teams.length,allRankingPaths:true,phaseExamples:[.3,.4,.5],leagueCreditBudget:10}));
"""
def main():
 if sys.argv[1]=='--make-fixture':
  from clean_rankings_18320 import CORE
  base=Path(sys.argv[2]).read_text(encoding='utf8')
  prior=json.loads(Path(sys.argv[3]).read_text(encoding='utf8'))['sections']
  extras=[
   section(base,'function v633TitleWeight','function v633ClubTitleLedger'),
   section(base,'function v633RankProfile','function v633CompareProfiles'),
   section(base,'function v18118TitleStamp','function v18118BuildTitleIndex'),
   section(base,'function v18118ReconcileTitles','const v18118BaseEnsureBuild'),
   section(base,'const V183_TITLE_CATEGORIES=','function v86ClubRankingPage'),
   section(base,'function v86ClubRankingPage','// Desliga inteiramente o cache mundial'),CORE]
  s=prior+'\n'+'\n'.join(extras)
  subset=[e for e in EDITS if 'export projection' not in e[2]]
  for e in subset:assert s.count(e[0])==1,(e[2],s.count(e[0]))
  s=apply_edits(s,subset)
  Path(__file__).with_name('ranking_fixture_18426.json').write_text(json.dumps({'sections':s}),encoding='utf8')
  return
 root=None if sys.argv[1]=='--preflight' else Path(sys.argv[1])
 if root:
  s=(root/'src/index.html').read_text(encoding='utf8')
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from add_lower_division_trophies_18427 import verify_18427_inventory
  assert verify_18427_inventory(s,audit)==128
  code=extract(s)
 else:
  code=json.loads(Path(__file__).with_name('ranking_fixture_18426.json').read_text(encoding='utf8'))['sections']
 assert ENGINE.strip() in code
 with tempfile.TemporaryDirectory() as d:
  f=Path(d)/'test.cjs';f.write_text(PRELUDE+code+'\n'+HARNESS,encoding='utf8')
  r=subprocess.run(['node',str(f)],capture_output=True,text=True,encoding='utf8',timeout=60)
  if r.returncode:raise RuntimeError(r.stdout+'\n'+r.stderr)
  result={**dict.fromkeys(FIELDS,True),'version':VERSION,'fixture':json.loads(r.stdout.strip().splitlines()[-1])}
 if root:
  result['sourceSha256']=hashlib.sha256(s.encode()).hexdigest()
  (root/'balanced-ranking-18426-tests.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
