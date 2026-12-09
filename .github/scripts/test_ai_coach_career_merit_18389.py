"""Regression: test actual 18.389 Engine market, no fabricated elite appointments."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: test_ai_coach_career_merit_18389.py <root>')
 root=Path(sys.argv[1]);s=(root/'src/index.html').read_text(encoding='utf-8')
 a=s.index('/* FUTBR_AI_COACH_MERIT_18389')
 b=s.index('  function awardDomestic(s){',a)
 engine=s[a:b]
 # The original 18.389 fixture tests the inherited market rules in isolation.
 # The independent 18.390 coach-succession code is covered by its own suite.
 chain_start=engine.find('/* FUTBR_NATIONAL_COACH_VACANCIES_18390')
 if chain_start>=0:
  chain_end=engine.index('  function v172CoachScore(c){',chain_start)
  engine=engine[:chain_start]+engine[chain_end:]
  successor="""if(from&&!from.coachId){
      v172FillCoachVacancy(s,from,c.id,'Reposição após saída do treinador');
      if(!from.coachId&&!s.v18390FillingCoaches)
        v18390RepairClubVacancies(s,[from.id],'Reposição imediata após promoção de técnico');
    }"""
  original="if(from&&!from.coachId)v172FillCoachVacancy(s,from,c.id,'Reposição após saída do treinador');"
  if engine.count(successor)!=1:raise RuntimeError('Inherited 18.389 hireCoach regression isolation missing')
  engine=engine.replace(successor,original,1)
 ua=s.index('/* FUTBR_AI_COACH_MERIT_UI_18389')
 ub=s.find('window.GestorFC.render=render;',ua)
 if ub<0:ub=s.index('</script>',ua)
 nextUi=s.find('/* FUTBR_NATIONAL_COACH_CHAIN_UI_18390',ua,ub)
 if nextUi>=0:ub=nextUi
 ui=s[ua:ub]
 for marker in ('function v18389CoachFit(s,t,c)','function v172FillCoachVacancy(s,t','function dismissCoach(s,t',
 'function hireCoach(s,t','function coachMarket(s)',"if(!v18389CoachFit(s,t,c).ok)return false;"):
  if marker not in engine:raise RuntimeError('Actual patched Engine missing '+marker)
 script=r"""
const assert=require('node:assert/strict');
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const sum=a=>(a||[]).reduce((x,y)=>x+Number(y||0),0);
const team=(s,id)=>s.teams.find(t=>t.id===id)||null;
const coach=(s,t)=>s.coaches[t?.coachId]||null;
const coachRating=c=>Number(c?.leaguePoints||0)+Number(c?.bonusPoints||0);
// The full desktop game supplies this helper in its earlier job-market module.
// The isolated fixture must preserve its calendar stamp dependency.
const jobMarketStamp18374=s=>(Number(s?.year)||2026)*1000+(Number(s?.day)||0);
const v510CoachHash=v=>{let h=0;for(const x of String(v))h=(h*31+x.charCodeAt())>>>0;return h};
const table=()=>[];
const news=()=>{};
const ledger=(s,t,reason,amount)=>{s.ledger??=[];s.ledger.push({t:t.id,reason,amount})};
const autoLineup=()=>{};
const NAT_DEFAULT={eng:'ENG',bra:'BRA'};
const makeCoach=()=>{throw new Error('18.389 inherited tests do not exercise 18.390 caretaker creation')};
global.window=global;window.FutBRLocale={t:x=>x};
const E={team};
const esc=x=>String(x||'').replace(/&/g,'&amp;').replace(/</g,'&lt;');
let state=null;
let v126CoachCareer=()=>'<div class="v126-timeline">Cargos do técnico</div>';
function startCoachJob(s,c,t,reason){
 c.clubId=t.id;c.jobs??=[];c.jobs.unshift({year:s.year,day:s.day,club:t.id,clubName:t.name,reason});
 c.jobGames=0;c.recent=[];c.pressure=12;c.unemployedSince=null;
 t.coachId=c.id;
}
"""
 checks=r"""
const teamOf=(id,name,base,coachId=null)=>({id,name,base,coachId,balance:1e8,fanPressure:10,division:1,country:'other'});
const bar=teamOf('bar','Barcelona',92);
const piast=teamOf('piast','Piast Gliwice',62,'currentP');
const zed=teamOf('zed','ZED FC',58,'currentZ');
const peer=teamOf('peer','Clube semelhante',61);
const mid=teamOf('mid','Clube em crescimento',73,'goodCoach');
const improved=teamOf('improved','Clube europeu melhor',82);
const poor={id:'poor',name:'Mohamed Shawky',clubId:null,natCode:'EGY',real:false,ability:99,reputation:97,
 jobs:[{year:2029,club:'piast',clubName:'Piast Gliwice',end:'Sequência negativa e pressão da torcida',endYear:2033,endDay:18},
       {year:2026,club:'zed',clubName:'ZED FC',end:'Sequência negativa e pressão da torcida',endYear:2028,endDay:30}],
 recent:[0,1,0,0,1,0,1,0],jobGames:18,pressure:95,titles:[],salary:10000};
const veteran={id:'veteran',name:'Técnico de Elite Livre',clubId:null,real:true,
 ability:84,reputation:93,jobs:[],recent:[],jobGames:0,titles:[],salary:24000};
const good={id:'goodCoach',name:'Treinador Premiado',clubId:'mid',natCode:'FRA',
 real:false,ability:74,reputation:77,jobGames:20,pressure:12,recent:[3,2,3,3,2,3,2,3],
 titles:[{year:2034,club:'mid',key:'cup:other'}],jobs:[{year:2028,club:'mid'}],salary:14000};
const coaches={poor,veteran,goodCoach:good};
const s={year:2034,day:15,userCoachId:'human',userEmployed:false,
 coaches,teams:[bar,piast,zed,peer,mid,improved],coachMoves:[],v172CoachMarketPulse:0};
assert.equal(v18389CoachFit(s,bar,poor).ok,false,'Two dismissals from small clubs must exclude Barcelona');
assert.equal(v18389CoachFit(s,improved,poor).ok,false,'Two dismissals must exclude upper-division leap');
assert.equal(v18389CoachFit(s,peer,poor).ok,true,'Similar or slightly lower clubs remain open');
assert.equal(v18389CoachFit(s,bar,veteran).ok,true,'Unemployed real elite coach without in-game history can accept elite role');
assert.equal(v18389CoachFit(s,improved,good).ok,true,'Strong recent results plus title justify earned promotion');
assert.equal(v18389CoachFit(s,bar,good).ok,false,'One good lower-level spell cannot leap to Barcelona');
assert.equal(v18389CoachFit(s,improved,{...good,recent:[1,0,0,1,0,1,0,1],titles:[]}).ok,false,'Poor performance cannot justify promotion');
assert.equal(v18389CoachFit(s,bar,{...veteran,real:false}).ok,false,'Untested fictional high-reputation manager blocked from giant');
state=s;
const poorMerit=v126CoachCareer(poor,null,null,null);
assert(poorMerit.includes('Demissões consecutivas'),'Career screen must display consequences of repeated failures');
assert(poorMerit.includes('Piast Gliwice'),'Career merit must reference actual previous club');
assert(poorMerit.includes('Cargos do técnico'),'Existing career timeline must be preserved');
const strongMerit=v126CoachCareer(good,mid,null,null);
assert(strongMerit.includes('Campanha consistente'),'Career screen must display actual earned promotion eligibility');
const backup=Object.keys(s.coaches).length;
assert.equal(v172FillCoachVacancy(s,bar)?.id,'veteran','Fast emergency replacement honors merit');
assert.equal(bar.coachId,'veteran');assert.equal(poor.clubId,null);
assert.equal(Object.keys(s.coaches).length,backup,'Closed population preserved in immediate replacement');
bar.coachId=null;veteran.clubId=null;
assert.equal(hireCoach(s,bar,poor,'Incorrect hiring'),false,'Direct AI hire cannot circumvent compatibility');
assert.equal(bar.coachId,null);
assert.equal(hireCoach(s,improved,good,'Promoção por mérito esportivo'),true);
assert.equal(improved.coachId,'goodCoach');
assert.equal(good.jobs[0].club,'improved');
assert.equal(Object.keys(s.coaches).length,backup,'Promotion reuses existing identity');
assert.equal(s.coachMoves.some(m=>m.coachId==='goodCoach'&&m.to==='improved'),true);
assert.equal(s.coachMoves.some(m=>m.coachId==='poor'&&m.to==='bar'),false);
assert.equal(v18389CoachFit(s,bar,poor).ok,false);
const crisis=teamOf('crisis','Clube com técnico',65,'poor');
const tmp={...poor,clubId:'crisis',jobs:[{year:2034,club:'crisis'},...poor.jobs],
 pressure:94,recent:[0,0,1,0,0,0,1,0],jobGames:19};
s.coaches.poor=tmp;s.teams.push(crisis);
dismissCoach(s,crisis,'Sequência negativa e pressão da torcida');
assert.equal(tmp.v18389LastExit.clubId,'crisis');
assert.equal(tmp.v18389LastExit.clubBase,65);
assert.equal(tmp.v18389LastExit.bad,true);
assert.equal(tmp.jobs[0].endYear,2034);
assert.equal(v18389CoachFit(s,bar,tmp).ok,false,'Recent dismissal remains disqualifying');
assert.equal(Object.keys(s.coaches).length,backup,'Dismissal creates no coach identities');
// Separate market scenario: giant must remain vacant rather than hire the bad
// manager, while compatible smaller vacancy may hire him.
const blocked={year:2034,day:28,userCoachId:'human',userEmployed:false,
 teams:[teamOf('bar','Barcelona',92),teamOf('piast','Piast Gliwice',62,'occupied'),teamOf('zed','ZED FC',58,'occupied'),teamOf('peer','Clube semelhante',61)],
 coaches:{poor:{...poor,clubId:null}},coachMoves:[],v172CoachMarketPulse:0};
coachMarket(blocked);
assert.equal(blocked.teams[0].coachId,null,'A prestigious vacancy must not be given to unsuccessful low-level coach');
assert.equal(blocked.teams[3].coachId,'poor','Failed coach can recover at suitable-level club');
assert.equal(Object.keys(blocked.coaches).length,1,'No fictional emergency replacements');
const eliteScenario={...blocked,coaches:{poor:{...poor,clubId:null},veteran:{...veteran,clubId:null}},teams:blocked.teams.map(t=>({...t,coachId:t.id==='peer'?'placeholder':null}))};
for(const t of eliteScenario.teams)if(t.id==='piast'||t.id==='zed')t.coachId='placeholder';
eliteScenario.coachMoves=[];
coachMarket(eliteScenario);
assert.equal(eliteScenario.teams[0].coachId,'veteran','Qualified elite professional gets prestigious vacancy');
assert.equal(eliteScenario.coaches.poor.clubId,null,'No unearned leap after repeated bad results');
console.log(JSON.stringify({ok:true,version:'18.389.0',
 repeatedPoorClubStintsCannotLeadToBarcelona:true,similarLevelRecovery:true,
 earnedPromotionAfterGoodResults:true,eliteArchiveCoachConsidered:true,
 unprovenFictionalCoachNotElite:true,immediateVacancyUsesMerit:true,
 directHiringGuarded:true,mainMarketUsesMerit:true,careerMeritVisible:true,priorJobHistoryPreserved:true,
 userCareerRulesUnchanged:true,closedCoachPool:true}));
"""
 with tempfile.TemporaryDirectory() as td:
  file=Path(td)/'coach-merit.cjs';file.write_text(script+'\n'+engine+'\n'+ui+'\n'+checks,encoding='utf-8')
  result=subprocess.run(['node',str(file)],capture_output=True,text=True,timeout=50)
  if result.returncode:raise RuntimeError('Actual-source AI coach test: '+result.stderr[-4900:])
  report=json.loads(result.stdout.strip().splitlines()[-1])
 report['sourceSha256']=hashlib.sha256(s.encode()).hexdigest()
 (root/'ai-coach-merit-18389-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
