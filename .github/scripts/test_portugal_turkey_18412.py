"""Final-source regression for the 2026/27 Portuguese and Turkish formats."""
from pathlib import Path
import hashlib,json,sys,subprocess,tempfile
from test_europe_standings_18410 import UI_FLAGS
FLAGS=('portugal18x18','turkey18x20','portugueseReserveExcluded','portuguesePlayoffHomeAway','portuguesePromotionAndRetention','turkishTopFivePlayoff','turkishHigherSeedSecondLeg','turkishNeutralFinal','turkishFourRelegations','sameCalendarBudget','packRoundTrip','oldModelPreserved','actualPromotionMatches','ordinaryTableUnaffected',*UI_FLAGS)
LOGIC=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
const catalog=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive);
const make=year=>({year,seed:412,teams:catalog.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:catalog.find(t=>t.country==='por'&&t.division===2).id,userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[],previousPlacements:null,competitionStats:{},cupWinners:{},cupRunners:{},news:[]});
for(const year of [2026,2027]){
 const s=make(year);E.setupSeason(s);const P=s.v18410Europe.links['por:1'],T=s.v18410Europe.links['tur:1'];A(P&&T);A(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10);const length=s.schedule.length;
 const cal=s.v18410Europe.calendar,base=s.schedule.slice(0,length-cal.added),legacyLinks=Object.values(s.v18410Europe.links).filter(m=>!m.v18413Extra&&!['por','tur'].includes(m.ct));
 const oldClubs=new Set(s.teams.filter(t=>legacyLinks.some(m=>t.country===m.ct&&[m.upper,m.lower].includes(Number(t.division)))).map(t=>t.id));
 let last=-1;for(const [i,d] of base.entries())if(d.type==='league'&&d.fixtures.some(f=>oldClubs.has(f.home)||oldClubs.has(f.away)))last=i;
 const reuse=base.slice(last+1).filter(d=>d.type==='league'&&!d.v100CompletionRepair).length;
 A.equal(cal.added,5-Math.min(5,reuse),'new leagues must not add dates to previous calendar');
 const teams=(ct,d)=>s.teams.filter(t=>t.country===ct&&t.division===d);
 for(const [ct,d,n] of [['por',1,18],['por',2,18],['tur',1,18],['tur',2,20]]){
  const rows=teams(ct,d),games=s.schedule.flatMap(x=>x.fixtures).filter(f=>f.country===ct&&f.division===d);A.equal(rows.length,n);A.equal(games.length,n*(n-1));A.equal(new Set(games.map(f=>f.home+'>'+f.away)).size,games.length);
  rows.forEach((t,i)=>{t.stats={...fresh(),p:2*(n-1),pts:60-i,w:10,gf:60-i,ga:i};if(ct==='por'&&d===2&&/ B$/i.test(t.name))t.stats.pts=100+i;});
 }
 // Seed actual table ordering; the reserve sides all lead the Portuguese table.
 E._euSeed(s,P);E._euSeed(s,T);
 const pB=teams('por',2).filter(t=>/ B$/i.test(t.name));A(pB.length>=2);A(pB.every(t=>!P.lowerOrder.includes(t.id)));
 const originalPortugal=E.table(s,'por',2);A(originalPortugal.slice(0,pB.length).every(t=>/ B$/i.test(t.name)));
 const ptHome=P.upperOrder.at(-3),ptChallenger=P.lowerOrder[2],turThird=T.lowerOrder[2],turSeventh=T.lowerOrder[6],turSixth=T.lowerOrder[5];
 const days=s.schedule.filter(d=>d.v18410Slot!=null);A.equal(days.length,5);
 const ph=[],th=[];
 for(const d of days){
  s.day=s.schedule.indexOf(d);E._euPrep(s);E._euPrep(s);
  for(const f of d.fixtures.filter(f=>f.v18410Playoff)){
   A(!d.fixtures.some(g=>g!==f&&[g.home,g.away].some(id=>id===f.home||id===f.away)));
   const x=f.v18410Playoff,M=s.v18410Europe.links[x.link],t=M.ties[x.key];let winner=t.a;
   if(M===P){ph.push(f);winner=year===2026?ptChallenger:ptHome;}
   if(M===T){
    th.push(f);winner=x.key==='elim0'?turSeventh:x.key==='elim1'?turSixth:turSeventh;
   }
   f.result={home:f.home===winner?1:0,away:f.away===winner?1:0,winner};E._euRecord(s,f,null);E._euRecord(s,f,null);
  }
 }
 A.equal(ph.length,2);A.equal(ph[0].home,ptChallenger);A.equal(ph[1].home,ptHome);A.equal(ph[1].knockout,true);
 A.equal(th.length,5);A.deepEqual([th[0].home,th[0].away],[T.lowerOrder[3],turSeventh]);A.deepEqual([th[1].home,th[1].away],[T.lowerOrder[4],turSixth]);
 A.deepEqual([th[2].home,th[2].away],[turSeventh,turSixth]);A.deepEqual([th[3].home,th[3].away],[turSixth,turSeventh]);
 A.equal(th[4].neutral,true);A.equal(th[4].legs,1);A.equal(th[4].knockout,true);A.deepEqual([th[4].home,th[4].away],[turThird,turSeventh]);
 const get=(ct,up=1,lo=2)=>E._euLink(s,ct,{upper:up,lower:lo,up:[],down:[]});
 const x=get('por'),y=get('tur');A.equal(x.up.length,year===2026?3:2);A.equal(x.up.length,x.down.length);A.deepEqual(x.up.slice(0,2),P.lowerOrder.slice(0,2));A(x.up.every(id=>!pB.some(t=>t.id===id)));A.equal(x.up.includes(ptChallenger),year===2026);A.equal(x.down.includes(ptHome),year===2026);
 A.deepEqual(y.up,[...T.lowerOrder.slice(0,2),turSeventh]);A.deepEqual([...y.down].sort(),T.upperOrder.slice(-3).sort());
 const lower=get('tur',2,3);A.equal(lower.up.length,4);A.deepEqual(lower.down,T.lowerOrder.slice(-4));
 A.deepEqual(JSON.parse(E.pack(s)).data.v18410Europe,s.v18410Europe);A.equal(s.schedule.length,length);
}
const legacy={year:2026,v18410Europe:{year:2026,links:{}}},link={upper:1,lower:2,up:['a'],down:['b']};A.equal(E._euLink(legacy,'por',link),link);A.equal(E._euLink(legacy,'tur',link),link);
console.log(JSON.stringify({portugal18x18:true,turkey18x20:true,portugueseReserveExcluded:true,portuguesePlayoffHomeAway:true,portuguesePromotionAndRetention:true,turkishTopFivePlayoff:true,turkishHigherSeedSecondLeg:true,turkishNeutralFinal:true,turkishFourRelegations:true,sameCalendarBudget:true,packRoundTrip:true,oldModelPreserved:true}));
"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const club=E.WorldCatalog.clubs.find(t=>t.country==='tur'&&t.division===2&&!t.v18397Inactive).id;
const s=E.createCareer({club,manager:'Regressao 18412',seed:18412,rosterData:{}});
for(const [ct,key,legs] of [['por','barrage',2],['tur','final',1]]){
 const M=s.v18410Europe.links[ct+':1'],u=E.table(s,ct,1),l=E.table(s,ct,2).filter(t=>ct!=='por'||!/ B$/i.test(t.name));
 const a=ct==='por'?u.at(-3).id:l[2].id,b=ct==='por'?l[2].id:l[6].id;
 const prior=[a,b].map(id=>JSON.stringify(E.team(s,id).stats));
 for(let leg=1;leg<=legs;leg++){
  const d=s.schedule.find(x=>x.v18410Slot===leg+2);s.day=s.schedule.indexOf(d);
  E._euTie(s,M,d,[key,a,b,leg,legs,false,ct==='tur']);const f=d.fixtures.at(-1);
  const m=E.fastMatch(s,f,'league'),r=E.applyIntlResult(s,f,m);
  A(f.result);A.deepEqual([a,b].map(id=>JSON.stringify(E.team(s,id).stats)),prior);
  if(leg===legs){A([a,b].includes(M.winner));A.equal(r.qualifier,M.winner);}
 }
}
console.log(JSON.stringify({actualPromotionMatches:true,ordinaryTableUnaffected:true}));
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8');digest=hashlib.sha256(source.encode()).hexdigest()
 assert source.count('FUTBR_PORTUGAL_TURKEY_18412')==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 cat=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('return {v18395Record,','return {_euSeed:v18410Seed,_euPrep:v18410Prepare,_euRecord:v18410Record,_euTie:v18410MakeTie,_euLink:v18410ResolveLink,v18395Record,',1)
 report={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(cat,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;',encoding='utf8')
  for name,code in [('logic',LOGIC),('match',MATCH)]:
   (d/'test.cjs').write_text(code,encoding='utf8');r=subprocess.run(['node','--max-old-space-size=4096',str(d/'test.cjs')],capture_output=True,text=True,timeout=300,encoding='utf8')
   if r.returncode:raise RuntimeError(name+': '+r.stderr[-5000:]+'\n'+r.stdout[-1500:])
   row=json.loads(r.stdout.strip().splitlines()[-1]);report.update(row);print(name,json.dumps(row),flush=True)
 ui=json.loads((root/'europe-standings-18410-tests.json').read_text(encoding='utf8'))
 assert ui['sourceSha256']==digest and all(ui.get(k) is True for k in UI_FLAGS)
 report.update({k:True for k in UI_FLAGS});assert all(report.get(k) is True for k in FLAGS)
 report.update(ok=True,version='18.412.0',sourceSha256=digest)
 (root/'portugal-turkey-18412-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

