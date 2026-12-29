"""Full-source calendar, real match, save, and Chromium regression for the Andean formats."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,sys,shutil,mimetypes
from urllib.parse import urlsplit,unquote

CALENDAR=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive),fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
const fixture=(year,previous)=>({year,seed:406,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:active.find(t=>t.country==='per'&&t.division===1).id,userCoachId:'test',schedule:[],worldHistory:previous?[{year:2026,countries:Object.entries(previous).map(([country,p])=>({country,cup:p.order[5],cupRunner:p.order[6]}))}]:[],internationalHistory:year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[],v18406Previous:previous,cupWinners:{},cupRunners:{},news:[]});
let previous;
for(const year of [2026,2027]){
 const s=fixture(year,previous);E.setupSeason(s);A(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10);A.equal(E._repair(s,true).missing,0);
 A(!E._pending(s).some(f=>['per','ecu'].includes(f.country)&&f.division===1));
 const {ecu:Q,per:P}=s.v18406Andes;A(Q&&P);A.equal(P.ids.length,18);A.equal(Q.ids.length,16);
 const reg=s.schedule.flatMap(d=>d.fixtures).filter(f=>f.v18406AN&&f.v18406AN.phase==='regular');
 A.equal(reg.length,546);
 const per=k=>reg.filter(f=>f.country==='per'&&f.v18406AN.period===k).map(f=>[f.v18406AN.round,f.home,f.away]);
 A.deepEqual(per('apertura').map(([r,h,a])=>[r,a,h]),per('clausura'));
 const ecu=reg.filter(f=>f.country==='ecu');A.deepEqual(ecu.slice(0,120).map(f=>[f.home,f.away]),ecu.slice(120).map(f=>[f.away,f.home]));
 if(year===2027){
  const lib=s.competitions.lib,entries=[...lib.directGroup,...lib.libPhase2Base,...lib.libPhase1];
  A.equal(entries.length,47);A.equal(new Set(entries).size,47);
  for(const [ct,p] of Object.entries(previous)){A.equal(entries.filter(id=>E.team(s,id).country===ct).length,4);A(lib.directGroup.includes(p.order[0]));A(lib.directGroup.includes(p.order[1]));A(lib.libPhase2Base.includes(p.order[2]));A(lib.libPhase1.includes(p.order[ct==='per'?3:5]));}
 }
 const seen=new Set();
 for(const [day,d] of s.schedule.entries()){
  s.day=day;E._andPrep(s);E._andPrep(s);
  const fs=d.fixtures.filter(f=>f.v18406AN);A.equal(new Set(fs.flatMap(f=>[f.home,f.away])).size,fs.length*2);
  for(const f of fs){
   A(!seen.has(f.id));seen.add(f.id);const x=f.v18406AN,M=s.v18406Andes[f.country];
   let h=0,a=0;
   if(x.phase==='regular'){const best=M.ids[year===2027&&x.period==='clausura'?1:0];h=f.home===best?2:0;a=f.away===best?2:0;}
   else if(!x.drawSeed){h=x.leg===1?3:1;}
   f.result={home:h,away:a,winner:h>=a?f.home:f.away};E._andRecord(s,f,null);E._andRecord(s,f,null);
  }
 }
 A(P.champion&&P.runner&&Q.champion&&Q.runner);
 A.equal(P.periods.apertura.played,153);A.equal(P.periods.clausura.played,153);A.equal(P.periods.annual.played,306);A(P.ids.every(i=>P.periods.annual.standings[i].p===34));
 A.equal(Q.periods.annual.played,240);A(Q.ids.every(i=>Q.periods.annual.standings[i].p===30));
 if(year===2026){
  A.equal(P.champion,P.periods.apertura.champion);A.equal(P.champion,P.periods.clausura.champion);A.equal(P.bracket.pairs.length,1);
  A.deepEqual(Q.groups.map(g=>g.length),[6,4,6]);A.equal(Q.groupStats.played,72);A(Q.groups[0].every(id=>Q.groupStats.standings[id].p===40));A(Q.groups[1].every(id=>Q.groupStats.standings[id].p===36));
 }else{
  A.equal(Q.groupStats.played,12);A.equal(Q.groups[0].length,4);A.equal(Object.keys(Q.periods.annual.ties).length,11);A.equal(Object.keys(Q.periods.cup.ties).length,7);A(Q.periods.cup.champion);A.equal(Q.champion,Q.bracket.seeds[0]);
 }
 previous=Object.fromEntries([[P.country,P],[Q.country,Q]].map(([ct,M])=>{A.equal(new Set(M.finalOrder).size,M.ids.length);A.equal(M.finalOrder[0],M.champion);A.equal(M.finalOrder[1],M.runner);return [ct,{year,order:M.finalOrder}]}));
 A.equal(s.v18322Champions.filter(x=>['per','ecu'].includes(x.country)).length,year===2026?4:5);
 A.deepEqual(JSON.parse(E.pack(s)).data.v18406Andes,s.v18406Andes);A(!('groupCalendar' in E.v18406Snapshot(s).ecu));A(!('scorerStats' in E.v18406Snapshot(s).per.periods.annual));
 A.deepEqual(E._andDown(s,'ecu').slice(-2),Q.finalOrder.slice(-2));
 if(year===2026){const old={year,day:3,teams:s.teams.filter(t=>t.country==='per'&&t.division===1),schedule:E.roundRobin(P.ids,true).map((gs,i)=>({round:i+1,type:'league',fixtures:gs.map((f,j)=>({...f,id:'legacy-'+i+'-'+j,country:'per',division:1,result:null}))}))};const snap=JSON.stringify(old.schedule);A.equal(E._repair(old,true).missing,0);A.equal(JSON.stringify(old.schedule),snap);A.equal(E._pending(old).length,306);}
}
function seed(a,b){const ids=Array.from({length:18},(_,i)=>'c'+i);const M={country:'per',ids,periods:{annual:{order:ids,played:306,standings:{},games:[]},apertura:{champion:ids[a]},clausura:{champion:ids[b]}}};E._andSeeds(M);return M.bracket;}
A.deepEqual(seed(2,3).pairs,[['c0','c3'],['c1','c2']]);A.equal(seed(1,3).bye,'c1');A.deepEqual(seed(9,10).final,['c0','c1']);A.equal(seed(3,9).bye,'c0');
console.log(JSON.stringify({calendar2026:true,calendar2027:true,peru34Rounds:true,peruTitleSeedCases:true,peruDirectChampion:true,ecuador2026ThreeGroups:true,ecuador2027Repechage:true,ecuador2027LeagueCup:true,seededDrawAdvancement:true,continentalSlots:true,championsArchived:true,legacySchedulePreserved:true,packedModel:true,workerSnapshotCompact:true,groupRelegationOrder:true}));
"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const club=E.WorldCatalog.clubs.find(t=>t.country==='per'&&t.division===1&&!t.v18397Inactive).id;
const s=E.createCareer({club,manager:'Regressao 18406',seed:18406,rosterData:{}}),M=s.v18406Andes.per,P=M.periods.apertura,Y=M.periods.annual;
const f=s.schedule.flatMap(d=>d.fixtures).find(f=>f.country==='per'&&f.v18406AN?.period==='apertura'&&f.home===s.user);
s.day=s.schedule.findIndex(d=>d.fixtures.includes(f));E.prepareStage(s);
const h=E.team(s,f.home),a=E.team(s,f.away),sum=b=>Object.values(b||{}).reduce((n,r)=>n+r.goals,0);
const r=E.applyIntlResult(s,f,E.fastMatch(s,f,'league'));let total=r.home+r.away;
A.equal(P.played,1);A.equal(Y.played,1);A.equal(h.stats.p,1);A.equal(sum(P.scorerStats),total);
const prior=[JSON.stringify(h.stats),JSON.stringify(a.stats)];M.bracket={pairs:[],final:[h.id,a.id]};
for(const [i,d] of s.schedule.filter(d=>d.v18406Plans?.some(p=>p.country==='per'&&p.phase==='final')).entries()){
 s.day=s.schedule.indexOf(d);
 // Isolate the live Peru tie, rather than prepare unplayed groups elsewhere.
 d.v18406Plans=d.v18406Plans.filter(p=>p.country==='per');E._andPrep(s);
 const g=d.fixtures.find(f=>f.country==='per'&&f.v18406AN?.phase==='final');A(g&&g.leg===i+1);
 const mat=E.fastMatch(s,g,'league');A.deepEqual(mat.aggregate,g.aggregate);const result=E.applyIntlResult(s,g,mat);total+=result.home+result.away;
 A.equal(JSON.stringify(h.stats),prior[0]);A.equal(JSON.stringify(a.stats),prior[1]);if(i===1)A.equal(result.qualifier,M.champion);
}
A(M.champion);A.equal(Y.ties.final0.results.length,2);A.equal(sum(Y.scorerStats),total);A.equal(sum(s.competitionStats['league:per:1']),total);A.equal(Y.standings[h.id].p,1);
A.equal(E.auditLeagueRecord1893(s,h.id).changed,false);
console.log(JSON.stringify({realMatchEngine:true,aggregateWinner:true,scorersNotDuplicated:true,annualPointsPreserved:true,actualAuditStable:true}));
"""
UI=r"""
window.__andes406={
 setup(ct,year=2026){
  if(!state?.v18406Andes||state.year!==year){
   state={year,seed:406,teams:WorldCatalog.clubs.filter(t=>!t.v18397Inactive).map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:WorldCatalog.clubs.find(t=>t.country==='per'&&t.division===1).id,userCoachId:'test',userEmployed:true,schedule:[],worldHistory:[],internationalHistory:year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[],cupWinners:{},cupRunners:{},news:[]};E.setupSeason(state);
  }
  compCountry=ct;compDivision=1;v18402Views[ct].period='auto';v18402Views[ct].phase='regular';
  let host=document.getElementById('andes406-test');if(!host){host=document.createElement('div');host.id='andes406-test';host.style.cssText='position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#281516;z-index:2147483647;';document.body.classList.add('v54-competitions-view');document.body.appendChild(host);}
  render=()=>{host.innerHTML='<div class="v54-competitions-screen" style="flex:1;min-height:0"><div class="v54-competition-shell" style="flex:1;min-height:0">'+v54LeagueTable()+'</div></div>';v197EmbedCompetitionTabsDOM(host);v247DecorateCompetitionStandings(host);};render();
 },
 groups(){const M=state.v18406Andes.ecu;M.groups=M.year===2026?[M.ids.slice(0,6),M.ids.slice(6,10),M.ids.slice(10)]:[M.ids.slice(12)];M.groupStats={standings:structuredClone(M.periods.annual.standings),games:[]};render();}
};
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 for mark in ('FUTBR_ANDEAN_LEAGUES_18406','FUTBR_ANDEAN_LEAGUES_UI_18406'):assert source.count(mark)==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 catalog=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('return {v18395Record,','return {_andPrep:v18406Prepare,_andRecord:v18406Record,_andSeeds:v18406PerSeeds,_andDown:v18406Down,_repair:v100CoreEnsureLeagueSchedule,_pending:v100CorePendingLeagueFixtures,v18395Record,',1)
 report={}
 with tempfile.TemporaryDirectory() as tmp:
  d=Path(tmp);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(catalog,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;',encoding='utf8')
  for name,code in [('calendar',CALENDAR),('match',MATCH)]:
   (d/'test.cjs').write_text(code,encoding='utf8');r=subprocess.run(['node','--max-old-space-size=4096',str(d/'test.cjs')],capture_output=True,text=True,timeout=240,encoding='utf8')
   if r.returncode:raise RuntimeError(name+': '+r.stderr[-5000:]+'\n'+r.stdout[-1800:])
   row=json.loads(r.stdout.strip().splitlines()[-1]);report.update(row);print(name,json.dumps(row),flush=True)
 from playwright.sync_api import sync_playwright
 a=source.index('let state=null,saved=null');b=source.index('</script>',a);at=source.rfind('})();',a,b);html=source[:at]+UI+'\n'+source[at:]
 with sync_playwright() as pw:
  exe=None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('chromium-browser')
  browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage','--no-sandbox'],**({'executable_path':exe} if exe else {}))
  page=browser.new_page(viewport={'width':1640,'height':990});page.set_default_timeout(90000)
  def route(req):
   u=urlsplit(req.request.url)
   if u.hostname=='localhost' and req.request.resource_type=='document':req.fulfill(status=200,content_type='text/html; charset=utf-8',body=html);return
   if u.hostname=='localhost' and unquote(u.path).startswith('/assets/'):
    asset=(root/'src'/unquote(u.path).lstrip('/')).resolve()
    if asset.is_relative_to((root/'src/assets').resolve()) and asset.is_file():req.fulfill(path=str(asset),content_type=mimetypes.guess_type(asset)[0] or 'application/octet-stream');return
   req.abort()
  page.route('**/*',route);errors=[];page.on('pageerror',lambda e:errors.append(str(e)[:500]))
  try:
   page.goto('http://localhost:8406/',wait_until='domcontentloaded',timeout=180000);page.evaluate("()=>window.__andes406.setup('per')")
   host=page.locator('#andes406-test')
   assert host.locator('tbody tr').count()==18 and '17 jogos por clube' in host.inner_text()
   host.locator('[data-v18406-period="clausura"]').click();assert 'Clausura' in host.inner_text()
   host.locator('[data-v18406-period="annual"]').click();assert '34 jogos por clube' in host.inner_text()
   host.locator('[data-v18402-phase="playoffs"]').click();assert host.locator('.v222-tie').count()==3 and host.locator('.v222-score-head.two').count()==3
   host.locator('[data-v18402-phase="results"]').click();assert host.locator('.v196-comp-result').count()==9
   host.locator('[data-v18402-result-step="1"]').click();assert 'Rodada 2' in host.inner_text()
   page.evaluate("()=>window.__andes406.setup('ecu')")
   assert host.locator('tbody tr').count()==16 and '30 jogos na 1ª fase' in host.inner_text()
   host.locator('[data-v18402-phase="playoffs"]').click();page.evaluate('()=>window.__andes406.groups()')
   assert host.locator('tbody tr').count()==16 and host.locator('.v629-mls-conf').count()==3
   assert 'Hexagonal do título' in host.inner_text()
   page.evaluate("()=>window.__andes406.setup('ecu',2027)")
   host.locator('[data-v18402-phase="playoffs"]').click();page.evaluate('()=>window.__andes406.groups()')
   assert host.locator('.v222-tie').count()==11 and host.locator('tbody tr').count()==4
   host.locator('[data-v18406-period="cup"]').click();assert host.locator('.v222-tie').count()==7 and 'Copa da Liga' in host.inner_text()
   report.update(sharedCupCards=True,independentTournaments=True,ecuadorGroupsUI=True,annualTableUI=True,resultsNavigation=True)
  except Exception:
   print('BROWSER_ERRORS',errors[-12:],flush=True);raise
  finally:browser.close()
 report.update(ok=True,version='18.406.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'andean-leagues-18406-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

