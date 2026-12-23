"""Regression: late-season vacation safety stop, stale save, and genuinely pending group fixtures."""
from pathlib import Path
import sys,json,hashlib,tempfile,subprocess
FLAGS=('staleCounterRecovered','deduplicatedLedger','playedScoresPreserved','pendingGamesRescheduled','noDuplicateKnockout','freshGroupCounts','saveResumeAt140','conflictingScoreRejected','annualRecovered','realVacationAdvance','authoritativeManualSync')
LOGIC=r"""
const A=require('node:assert/strict');
const E=require('./engine.cjs');
const teams=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive&&['bol','chi'].includes(t.country)&&t.division===1);
const fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
function make(year=2026){
 const s={year,seed:18411,teams:teams.map(t=>({...t,stats:fresh()})),schedule:Array.from({length:56},(_,i)=>({type:'league',round:i+1,fixtures:[]})),cupProgress:{},cupDraws:{},cupWinners:{chi:teams.find(t=>t.country==='chi').id},cupRunners:{},competitionStats:{},coaches:{},user:teams[0].id,news:[],day:0};
 E._create(s);E._install(s,s.v18407South);
 return s;
}
function through(s,ct,drop=false){
 const at=s.schedule.findIndex(d=>d.v18407Plans?.some(p=>p.country===ct&&p.period==='cup'));
 s.schedule[at].v18407Plans=s.schedule[at].v18407Plans.filter(p=>p.country===ct);
 const M=s.v18407South[ct],P=M.periods.cup,fixtures=s.schedule.slice(0,at).flatMap(d=>d.fixtures).filter(f=>f.country===ct&&f.v18407SC?.phase==='group');
 for(const [i,f] of fixtures.entries()){
  if(drop&&i===fixtures.length-1)continue;
  f.result={home:i%4,away:i%3,cards:[{red:i%2,yellow:1},{red:0,yellow:2}]};
  E._record(s,f,null);
 }
 s.day=at;
 return {at,M,P,fixtures};
}
function snapshot(fs){return JSON.stringify(fs.filter(f=>f.result).map(f=>[f.id,f.result]));}
const s=make(),{at,M,P,fixtures}=through(s,'bol');
A.equal(P.played,64);const original=JSON.stringify(P.standings),scores=snapshot(fixtures);
P.played=24;P.games=P.games.slice(0,24);P.standings[M.ids[0]].pts=999;P.games.push({...P.games[0]});
s.schedule.splice(0,0,...Array.from({length:139-at},()=>({type:'national',fixtures:[]})));
s.day=139;const loaded=JSON.parse(JSON.stringify(s));const B=loaded.v18407South.bol;
E._prepare(loaded);E._prepare(loaded);
A.equal(B.periods.cup.played,64);A.equal(JSON.stringify(B.periods.cup.standings),original);
A.equal(B.periods.cup.games.length,64);A.equal(snapshot(loaded.schedule.flatMap(d=>d.fixtures).filter(f=>f.country==='bol'&&f.v18407SC?.phase==='group')),scores);
A.equal(loaded.schedule[139].fixtures.filter(f=>f.country==='bol'&&f.v18407SC?.phase==='qf').length,4);
A.equal(loaded.v18411LastAudit.day,139);A(B.ids.every(id=>B.periods.cup.standings[id].p===8));
const pending=make(2027),d=through(pending,'bol',true),before=snapshot(d.fixtures),target=d.fixtures.at(-1);
A.equal(d.P.played,63);const length=pending.schedule.length,originalStage=pending.schedule[d.at];
E._prepare(pending);
A.equal(pending.schedule.length,length+1);A.equal(pending.schedule[d.at].fixtures.length,1);A.equal(pending.schedule[d.at].fixtures[0].id,target.id);
A.equal(pending.schedule[d.at+1],originalStage);A.equal(pending.schedule.flatMap(x=>x.fixtures).filter(f=>f.id===target.id).length,1);
A.equal(snapshot(d.fixtures),before);A.equal(d.P.played,63);
target.result={home:2,away:1,cards:[{red:0,yellow:2},{red:0,yellow:1}]};E._record(pending,target,null);pending.day++;
const restored=JSON.parse(JSON.stringify(pending));E._prepare(restored);E._prepare(restored);
A.equal(restored.v18407South.bol.periods.cup.played,64);A.equal(restored.schedule[d.at+1].fixtures.filter(f=>f.country==='bol'&&f.v18407SC?.phase==='qf').length,4);
A.equal(restored.v18411CalendarRepairs[0].remove.length,1);
const c=make(),C=through(c,'chi');A.equal(C.P.played,48);C.P.played=49;C.P.games.push({...C.P.games[0]});E._prepare(c);A.equal(C.P.played,48);A.equal(C.P.games.length,48);A(C.M.ids.every(id=>C.P.standings[id].p===6));
const conflict=make(),q=through(conflict,'bol');q.P.games[0].h+=10;A.throws(()=>E._prepare(conflict),/conflitante/);
const missing=make(),w=through(missing,'bol');const f=w.fixtures[0],r={...f.result};delete f.result;E._prepare(missing);A.equal(f.result.home,r.home);A.equal(f.result.away,r.away);A(f.result.v18411RestoredScore);
const annual=make(),Y=annual.v18407South.bol.periods.annual;
for(const f of annual.schedule.flatMap(d=>d.fixtures).filter(f=>f.country==='bol'&&f.v18407SC?.phase==='regular')){f.result={home:1,away:0};E._record(annual,f,null);}
A.equal(Y.played,240);Y.played=200;annual.v18407South.bol.champion=null;E._annual(annual,annual.v18407South.bol);A.equal(Y.played,240);A(annual.v18407South.bol.champion);
console.log(JSON.stringify({staleCounterRecovered:true,deduplicatedLedger:true,playedScoresPreserved:true,pendingGamesRescheduled:true,noDuplicateKnockout:true,freshGroupCounts:true,saveResumeAt140:true,conflictingScoreRejected:true,annualRecovered:true}));
"""
VACATION=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
(async()=>{
 const club=E.WorldCatalog.clubs.find(t=>t.country==='bol'&&t.division===1&&!t.v18397Inactive).id;
 const s=E.createCareer({club,manager:'Regressao 18411',seed:18411,rosterData:{}}),M=s.v18407South.bol,P=M.periods.cup;
 const ko=s.schedule.find(d=>d.v18407Plans?.some(p=>p.country==='bol'&&p.period==='cup'));
 A(ko);const fs=s.schedule.flatMap(d=>d.fixtures).filter(f=>f.country==='bol'&&f.v18407SC?.phase==='group');
 A.equal(fs.length,64);
 // Use the actual match engine for the final group fixture. Earlier fixtures have
 // persisted scores, but the independent counter/ledger emulate a stale UI save.
 for(const f of fs.slice(0,-1)){f.result={home:1,away:0,cards:[{yellow:1,red:0},{yellow:2,red:0}]};E._record(s,f,null);}
 P.played=10;P.games=P.games.slice(0,10);
 const last=fs.at(-1);
 const dates=Array.from({length:138},(_,i)=>({type:'national',round:i,fixtures:[]}));
 dates[0].fixtures=fs.slice(0,-1);
 const plan=ko.v18407Plans.find(p=>p.country==='bol'&&p.period==='cup');
 // Keep only the relevant fixtures/plans for this focused async integration
 // test; all teams/players still use the original engine.
 s.schedule=[...dates,{type:'league',round:37,fixtures:[last],prepared:true},{type:'league',round:38,fixtures:[],v18407Plans:[plan]}, {type:'league',round:39,fixtures:[]}];
 s.day=138;s.lastDay=137;s.vacation={active:true,paused:false,remaining:4,completed:0,delegateTransfers:false};
 s.v158FastManualEngine=true;await E.advanceDayAsync(s);
 A.equal(s.day,139);A(last.result);A.equal(P.played,64);A.equal(s.schedule[139].fixtures.filter(f=>f.country==='bol'&&f.v18407SC?.phase==='qf').length,4);
 const firstScores=JSON.stringify(P.games);await E.advanceDayAsync(s);
 A.equal(s.day,140);A.equal(JSON.stringify(P.games),firstScores);A(Object.values(P.ties).every(t=>t.results.length===1));
 console.log(JSON.stringify({realVacationAdvance:true}));
})().catch(e=>{console.error(e.stack);process.exitCode=1});
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 assert source.count('FUTBR_GROUP_PROGRESS_18411')==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 catalog=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('return {v18395Record,','return {_create:v18407Create,_install:v18407Install,_record:v18407Record,_prepare:v18407Prepare,_annual:v18411AuditAnnual,v18395Record,',1)
 report={}
 with tempfile.TemporaryDirectory() as tmp:
  d=Path(tmp);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(catalog,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;',encoding='utf8')
  for name,code in [('logic',LOGIC),('vacation',VACATION)]:
   (d/'test.cjs').write_text(code,encoding='utf8')
   r=subprocess.run(['node','--max-old-space-size=4096',str(d/'test.cjs')],capture_output=True,text=True,timeout=300,encoding='utf8')
   if r.returncode:raise RuntimeError(name+': '+r.stderr[-5000:]+'\n'+r.stdout[-1500:])
   row=json.loads(r.stdout.strip().splitlines()[-1]);print(name,json.dumps(row),flush=True);report.update(row)
 assert "if(world[key]&&relevant.some(f=>f?.[meta])){root[key]=world[key];root[key+'Live']=null;}" in source
 assert "state.schedule.splice(patch.at,0,...patch.stages);" in source
 report['authoritativeManualSync']=True
 assert all(report.get(x) is True for x in FLAGS)
 report.update(ok=True,version='18.411.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'group-progress-18411-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
