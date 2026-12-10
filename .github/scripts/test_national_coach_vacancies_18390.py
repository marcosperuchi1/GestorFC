"""18.390: test actual market source plus the new club vacancy cascading."""
from pathlib import Path
import json,subprocess,tempfile,sys,hashlib

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: test_national_coach_vacancies_18390.py <prepared-root>')
 root=Path(sys.argv[1]);source=(root/'src/index.html').read_text(encoding='utf-8')
 a=source.index('/* FUTBR_AI_COACH_MERIT_18389')
 b=source.index('  function awardDomestic(s)',a)
 engine=source[a:b]
 if engine.count('function v18390RepairClubVacancies(')!=1:raise RuntimeError('18.390 repair engine not integrated')
 for m in ("if(from&&!from.coachId){","v18390RepairClubVacancies(s,[from.id]"):
  if m not in source:raise RuntimeError('18.390 critical coach path missing: '+m)
 # This legacy regression runs at two stages: directly after installing
 # 18.390 (before 18.391 exists), and after 18.391 in the signed-release
 # workflow. Verify the exact export appropriate to each installed version.
 legacy_export="v18390RepairClubVacancies,awardDomestic"
 new_export="v18390RepairClubVacancies,v18391CanonicalCoachNat,v18391UniquePlayerName,awardDomestic"
 expected=new_export if 'FUTBR_COACH_NATIONALITY_PLAYER_NAMES_18391' in source else legacy_export
 if expected not in source:
  raise RuntimeError('18.390 coach export mismatch for installed stage: '+expected)
 fixture=r"""
const assert=require('node:assert/strict');
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const sum=a=>(a||[]).reduce((x,y)=>x+Number(y||0),0);
const team=(s,id)=>(s.teams||[]).find(t=>t.id===id)||null;
const coach=(s,t)=>s.coaches[t?.coachId]||null;
const coachRating=c=>Number(c?.leaguePoints||0)+Number(c?.bonusPoints||0);
const v510CoachHash=v=>{let h=0;for(const x of String(v))h=(h*31+x.charCodeAt())>>>0;return h};
const NAT_DEFAULT={eng:'ENG',bra:'BRA'};
const table=()=>[];
const news=()=>{};
const ledger=(s,t,reason,amount)=>{s.ledger??=[];s.ledger.push({t:t.id,reason,amount})};
const autoLineup=()=>{};
const jobMarketStamp18374=s=>(Number(s?.year)||2026)*1000+(Number(s?.day)||0);
function startCoachJob(s,c,t,reason){
 c.clubId=t.id;c.jobs??=[];c.jobs.unshift({year:s.year,day:s.day,club:t.id,clubName:t.name,reason});
 c.jobGames=0;c.recent=[];c.pressure=12;c.unemployedSince=null;
 t.coachId=c.id;
}
function makeCoach(s,name,natCode,real,source,base){
 const id='v18390interim'+(++s.nextCoachId),c={id,name,natCode,real,source,reputation:Math.min(70,base),
 ability:Math.min(70,base),clubId:null,jobGames:0,recent:[],jobs:[],titles:[],salary:6500};
 s.coaches[id]=c;return c;
}
"""
 checks=r"""
const C=(id,name,base,coachId=null)=>({id,name,short:name,country:'eng',base,coachId,balance:5e7,division:1,tactics:{},fanPressure:10});
const P=(id,name,base,clubId=null,extra={})=>({id,name,natCode:'ENG',clubId,reputation:base,ability:base,
 real:true,pressure:20,jobGames:25,recent:[3,3,2,3,2,3,3,2,3,2],salary:10000, jobs:clubId?[{year:2030,club:clubId,clubName:clubId}]:[],
 titles:[],...extra});
const results=[];
function valid(s){
 const employed=s.teams.filter(t=>t.coachId).map(t=>String(t.coachId));
 assert.equal(new Set(employed).size,employed.length,'One coach may only command one club');
 for(const t of s.teams){
  assert(t.coachId,'Missing manager: '+t.id);
  assert.equal(s.coaches[t.coachId]?.clubId,t.id,'Coach registry and club must agree');
 }
}
{
 const s={year:2035,day:18,nextCoachId:0,userCoachId:'user',coaches:{},
  teams:[C('eng','Giant',90),C('mid','Strong midclub',75,'midC')],coachMoves:[]};
 const good=P('good','Elite veteran',88,null,{jobs:[],real:true});
 const bad=P('bad','Repeat dismissed',96,null,{real:false,jobs:[
  {club:'lower',clubName:'Lower',end:'Sequência negativa e pressão da torcida',endYear:2033},
  {club:'z',clubName:'Z',end:'Sequência negativa e pressão da torcida',endYear:2030}
 ]});
 const mid=P('midC','Experienced midclub',75,'mid');
 s.coaches={good,bad,midC:mid};
 const out=v18390RepairClubVacancies(s,['eng']);
 assert.equal(out.remaining,0);assert.equal(s.teams[0].coachId,'good');
 assert.equal(s.coaches.bad.clubId,null,'Failed career not eligible for elite');
 valid(s);results.push('compatible unemployed manager hired');
}
{
 const s={year:2035,day:22,nextCoachId:0,userCoachId:'user',coaches:{},
  teams:[C('higher','High-level club',80),C('lower','Successful lower club',69,'success'),C('mid','Mid club',65,'used')],coachMoves:[]};
 const successful=P('success','Winner in lower league',70,'lower',{jobGames:26,
  recent:[3,3,3,2,3,2,3,3],titles:[{club:'lower',year:2035,key:'cup:example'}],pressure:14});
 const free=P('free','Free mid-level manager',63,null,{real:false,jobs:[{club:'old',clubName:'Old',end:'Contrato encerrado normalmente',endYear:2034}]});
 const used=P('used','Club manager',65,'mid');
 s.coaches={success:successful,free,used};
 const out=v18390RepairClubVacancies(s,['higher']);
 assert.equal(s.teams[0].coachId,'success','A proven manager should be promoted');
 assert(['free','used'].includes(s.teams[1].coachId),'Origin must be staffed immediately by free coach or another earned promotion');
 assert(s.teams[2].coachId,'Second origin club must also be repaired if its manager is promoted');
 assert.equal(s.coaches.success.jobs[0].club,'higher');
 assert(out.promoted>=1,'At least one promotion is justified by results');
 assert.equal(out.remaining,0);
 assert(['lower','mid'].includes(s.coaches.free.clubId),'Available coach must join one of the newly vacant clubs');
 valid(s);results.push('merit promotion cascades to origin club');
}
{
 // No other free managers or promotable success means local caretaker,
 // not fictitious long-term Barcelona blockbuster career.
 const s={year:2035,day:22,nextCoachId:0,userCoachId:'human',coaches:{},
  teams:[C('elite','Elite club',92),C('low','Low club',60,'incumbent')],coachMoves:[]};
 s.coaches.incumbent=P('incumbent','Incumbent',61,'low',{recent:[0,0,1,0,0,1],jobGames:8,pressure:91,titles:[]});
 s.coaches.human=P('human','Human manager',90,null,{jobs:[]});
 const audit=v18390RepairClubVacancies(s,['elite']);
 assert.equal(audit.caretakers,1);
 assert(s.teams[0].coachId.startsWith('v18390interim'));
 assert.equal(s.coaches[s.teams[0].coachId].v18390Caretaker,true);
 assert.equal(s.coaches.human.clubId,null);
 assert.equal(v18390RepairClubVacancies(s,['elite']).filled,0,'Second call must not create another coach');
 valid(s);results.push('last resort caretaker bounded and never the user');
}
{
 // A previously saved career may have several vacated clubs. Repairs all at
 // once, but keeps a closed market while a compatible free coach exists.
 const s={year:2035,day:10,nextCoachId:0,userCoachId:'human',coaches:{},
  teams:[C('a','First vacant club',73),C('b','Second vacant club',63),C('c','Employed',54,'busy')],coachMoves:[]};
 s.coaches.busy=P('busy','Busy',55,'c',{recent:[0,0,1,0],jobGames:5,pressure:80});
 s.coaches.free1=P('free1','Qualified free',72,null,{real:true,jobs:[]});
 s.coaches.free2=P('free2','Second qualified free',62,null,{real:true,jobs:[]});
 const out=v18390RepairClubVacancies(s);
 assert.equal(out.remaining,0);assert.equal(out.caretakers,0);
 assert.equal(out.filled,2);
 valid(s);results.push('previous career multiple vacancies recovered');
}
console.log(JSON.stringify({ok:true,version:'18.390.0',testCases:results,
 nationalHireVacancyRepairedImmediately:true,noOneManagerTwoClubs:true,
 meritPromotionChain:true,repeatedDismissalNoElite:true,
 fallbackLocalCaretakerOnlyWhenNecessary:true,oldCareerRepaired:true,
 userCoachProtected:true,noRepeatedHiring:true}));
"""
 with tempfile.TemporaryDirectory() as td:
  path=Path(td)/'test-ai-club-chain.cjs'
  path.write_text(fixture+'\n'+engine+'\n'+checks,encoding='utf-8')
  result=subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=50)
  if result.returncode:raise RuntimeError('18.390 coach cascade test failed: '+result.stderr[-5000:])
  report=json.loads(result.stdout.splitlines()[-1])
 report['sourceSha256']=hashlib.sha256(source.encode()).hexdigest()
 (root/'national-coach-vacancies-18390-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
