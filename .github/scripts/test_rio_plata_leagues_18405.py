"""Exercise both leagues on the actual final game source, including Chromium navigation."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,sys,shutil,mimetypes
from urllib.parse import urlsplit,unquote

CALENDAR=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive),fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
function fixture(year,internationalHistory=[]){return {year,seed:405,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:'x_uru_0',userCoachId:'test',schedule:[],worldHistory:[],internationalHistory,cupWinners:{},cupRunners:{},news:[]};}
let prior=null;
for(const year of [2026,2027]){
 const s=fixture(year,year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[]);
 if(prior){s.v18405Previous=prior;s.worldHistory=[{year:2026,countries:Object.entries(prior).map(([country,p])=>({country,cup:p.order.at(-1),cupRunner:p.order.at(-2)}))}];}
 E.setupSeason(s);A(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10);A.equal(E._repair(s,true).missing,0);
 A(!E._pending(s).some(f=>['uru','par'].includes(f.country)&&f.division===1));
 const {uru:U,par:P}=s.v18405RP;A(U&&P);A.equal(U.ids.length,16);A.equal(P.ids.length,12);
 const before=s.schedule.flatMap(d=>d.fixtures).filter(f=>f.v18405RP);
 A.equal(before.length,504);A(!before.some(f=>f.v18405RP.period==='short'));
 for(const M of [U,P]){
  const by=k=>before.filter(f=>f.country===M.country&&f.v18405RP.period===k).map(f=>[f.v18405RP.round,f.home,f.away]);
  A.deepEqual(by('apertura').map(([r,h,a])=>[r,a,h]),by('clausura'));
 }
 if(year===2027){
  A.deepEqual(U.groups[0],[0,3,4,7,8,11,12,15].map(i=>prior.uru.order[i]));
  const lib=s.competitions.lib,entries=[...lib.directGroup,...lib.libPhase2Base,...lib.libPhase1];
  A.equal(entries.length,47);A.equal(new Set(entries).size,47);
  for(const [ct,p] of Object.entries(prior)){A.equal(entries.filter(id=>E.team(s,id).country===ct).length,4);for(const id of new Set(p.champions))A(lib.directGroup.includes(id));A(lib.libPhase1.includes(p.order.at(-1)));}
 }
 const seen=new Set(),results=[];
 for(const [day,d] of s.schedule.entries()){
  s.day=day;E._rpPrep(s);E._rpPrep(s);
  const fs=d.fixtures.filter(f=>f.v18405RP),ids=fs.flatMap(f=>[f.home,f.away]);A.equal(new Set(ids).size,ids.length);
  for(const f of fs){A(!seen.has(f.id));seen.add(f.id);const x=f.v18405RP,M=s.v18405RP[f.country];
   // 2026 all regular draws exercise every title tie. 2027 strong club wins every regular match and can win without an absolute final.
   let h=0,a=0;if(x.phase==='regular'&&year===2027){h=f.home===M.ids[0]?2:0;a=f.away===M.ids[0]?2:0;}
   if(x.phase!=='regular'){h=x.leg===1?3:1;a=0;}
   f.result={home:h,away:a,winner:h>=a?f.home:f.away};
   E._rpRecord(s,f,null);E._rpRecord(s,f,null);results.push(f);
   if(x.period==='annual'&&x.phase==='final'&&x.leg===2){const t=M.periods.annual.ties.final;A.deepEqual(t.score,[1,3]);A.equal(t.winner,t.b);}
  }
 }
 prior={};
 for(const [ct,M] of Object.entries(s.v18405RP)){
  const a=M.periods.apertura,c=M.periods.clausura,y=M.periods.annual;A(a.champion&&a.runner&&c.champion&&c.runner);
  A.equal(a.played,ct==='uru'?120:132);A.equal(c.played,a.played);A.equal(y.played,ct==='uru'?296:264);A(M.ids.every(id=>y.standings[id].p===(ct==='uru'?37:44)));
  if(ct==='uru'){
   A(M.champion&&M.runner&&M.periods.short.champion);A.deepEqual(M.groups.map(g=>g.length),[8,8]);A(M.ids.every(id=>M.periods.short.standings[id].p===7));
   if(year===2026){A.deepEqual(M.groups[0],[0,2,4,6,8,10,12,14].map(i=>a.order[i]));A(a.ties.tie&&c.ties.tie&&y.ties.tie);}
   else{A.equal(M.champion,a.champion);A.equal(M.champion,c.champion);A(!y.ties.final);}
  }else{A(!M.champion);A(!s.v18110LeagueTitles[s.year+'|league:par:1']);}
  prior[ct]={year,order:E._rpRankPeriod(M,'annual'),champions:ct==='uru'?[M.champion,M.runner]:[a.champion,c.champion],promoteOrder:[]};
  const [best,worst]=[prior[ct].order[0],prior[ct].order.at(-1)];
  y.standings[best].pts=0;y.standings[worst].pts=10;
  s.v18405History??={};s.v18405History[ct]=[{year:year-1,records:{[best]:{p:44,pts:132}}}];
  A(E._rpDown(s,ct).indexOf(best)<E._rpDown(s,ct).indexOf(worst));
 }
 A.equal(s.v18322Champions.filter(x=>['uru','par'].includes(x.country)).length,6);
 A(s.v18322Champions.some(x=>x.competition==='league:uru:1:'+(year===2026?'intermedio':'leaguecup')));
 A.deepEqual(JSON.parse(E.pack(s)).data.v18405RP,s.v18405RP);
 A(!('scorerStats' in E.v18405Snapshot(s).uru.periods.apertura));A(!('groupCalendar' in E.v18405Snapshot(s).uru));
 if(year===2026){const old={year,day:3,teams:s.teams.filter(t=>t.country==='par'&&t.division===1),schedule:E.roundRobin(P.ids,true).map((gs,i)=>({round:i+1,type:'league',fixtures:gs.map((f,j)=>({...f,id:'legacy-'+i+'-'+j,country:'par',division:1,result:null}))}))};const snap=JSON.stringify(old.schedule);A.equal(E._repair(old,true).missing,0);A.equal(JSON.stringify(old.schedule),snap);A.equal(E._pending(old).length,132);}
}
A.deepEqual(E._rpRank(['a','b'],{a:{pts:3,gf:9,ga:0},b:{pts:3,gf:1,ga:9}},[{home:'b',away:'a',h:1,a:0}],'par'),['b','a']);
console.log(JSON.stringify({calendar2026:true,calendar2027:true,paraguay44Rounds:true,uruguay37RegularRounds:true,homeAwayReversed:true,groups2026:true,groups2027:true,titleTieBreak:true,directTitle:true,continentalSlots:true,sixTitlesArchived:true,noFakeAnnualTitle:true,rollingRelegation:true,legacySchedulePreserved:true,packedModel:true,workerSnapshotCompact:true,headToHead:true}));
"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const s=E.createCareer({club:'x_uru_0',manager:'Regressao 18405',seed:18405,rosterData:{}}),M=s.v18405RP.uru,P=M.periods.apertura,Y=M.periods.annual;
const f=s.schedule.flatMap(d=>d.fixtures).find(f=>f.country==='uru'&&f.v18405RP?.period==='apertura'&&f.home===s.user);
s.day=s.schedule.findIndex(d=>d.fixtures.includes(f));E.prepareStage(s);
const h=E.team(s,f.home),a=E.team(s,f.away),sum=b=>Object.values(b||{}).reduce((n,r)=>n+r.goals,0);
const r=E.applyIntlResult(s,f,E.fastMatch(s,f,'league'));let total=r.home+r.away;
A.equal(P.played,1);A.equal(Y.played,1);A.equal(h.stats.p,1);A.equal(sum(P.scorerStats),total);A.equal(sum(s.competitionStats['league:uru:1']),total);
const prior=[JSON.stringify(h.stats),JSON.stringify(a.stats)];M.annualLeader=h.id;M.contender=a.id;
for(const [i,d] of s.schedule.filter(d=>d.v18405Plans?.some(p=>p.country==='uru'&&p.period==='annual'&&p.phase==='final')).entries()){
 s.day=s.schedule.indexOf(d);E._rpPrep(s);
 const g=d.fixtures.find(f=>f.country==='uru'&&f.v18405RP?.phase==='final');A(g&&g.leg===i+1);
 const mat=E.fastMatch(s,g,'league');A.deepEqual(mat.aggregate,g.aggregate);const result=E.applyIntlResult(s,g,mat);total+=result.home+result.away;
 A.equal(JSON.stringify(h.stats),prior[0]);A.equal(JSON.stringify(a.stats),prior[1]);if(i===1)A.equal(result.qualifier,M.champion);
}
A(M.champion);A.equal(Y.ties.final.results.length,2);A.equal(sum(Y.scorerStats),total);A.equal(sum(s.competitionStats['league:uru:1']),total);A.equal(Y.standings[h.id].p,1);
A.equal(E.auditLeagueRecord1893(s,h.id).changed,false);
console.log(JSON.stringify({realMatchEngine:true,aggregateWinner:true,scorersNotDuplicated:true,regularOnlyForRelegation:true,actualAuditStable:true}));
"""
UI=r"""
window.__rp405={
 setup(ct){
  if(!state?.v18405RP) {
   state={year:2026,seed:405,teams:WorldCatalog.clubs.filter(t=>!t.v18397Inactive).map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:'x_uru_0',userCoachId:'test',userEmployed:true,schedule:[],worldHistory:[],internationalHistory:[],cupWinners:{},cupRunners:{},news:[]};E.setupSeason(state);
  }
  compCountry=ct;compDivision=1;
  let host=document.getElementById('rp405-test');if(!host){host=document.createElement('div');host.id='rp405-test';host.style.cssText='position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#281516;z-index:2147483647;';document.body.classList.add('v54-competitions-view');document.body.appendChild(host);}
  render=()=>{host.innerHTML='<div class="v54-competitions-screen" style="flex:1;min-height:0"><div class="v54-competition-shell" style="flex:1;min-height:0">'+v54LeagueTable()+'</div></div>';v197EmbedCompetitionTabsDOM(host);v247DecorateCompetitionStandings(host);};render();
 },
 groups(){const M=state.v18405RP.uru;M.groups=[M.ids.slice(0,8),M.ids.slice(8)];render();}
};
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 for mark in ('FUTBR_RIO_PLATA_LEAGUES_18405','FUTBR_RIO_PLATA_LEAGUES_UI_18405'):assert source.count(mark)==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 catalog=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('return {v18395Record,','return {_rpPrep:v18405Prepare,_rpRecord:v18405Record,_rpRank:v18405Rank,_rpRankPeriod:v18405RankPeriod,_rpDown:v18405Relegation,_repair:v100CoreEnsureLeagueSchedule,_pending:v100CorePendingLeagueFixtures,v18395Record,',1)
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
   page.goto('http://localhost:8405/',wait_until='domcontentloaded',timeout=180000);page.evaluate("()=>window.__rp405.setup('uru')")
   host=page.locator('#rp405-test')
   assert host.locator('tbody tr').count()==16 and '15 jogos por clube' in host.inner_text()
   host.locator('[data-v18405-period="short"]').click();page.evaluate('()=>window.__rp405.groups()')
   assert host.locator('tbody tr').count()==16 and host.locator('.v629-mls-conf').count()==2
   assert 'Intermedio' in host.inner_text()
   host.locator('[data-v18402-phase="playoffs"]').click()
   assert host.locator('.v222-tie').count()==1 and host.locator('.v222-score-head.one').count()==1
   host.locator('[data-v18405-period="annual"]').click()
   assert host.locator('tbody tr').count()==16 and '37 jogos por clube' in host.inner_text()
   host.locator('[data-v18402-phase="playoffs"]').click()
   assert host.locator('.v222-tie').count()==3 and host.locator('.v222-score-head.two').count()==1
   page.evaluate("()=>window.__rp405.setup('par')")
   assert host.locator('tbody tr').count()==12 and '22 jogos por clube' in host.inner_text()
   assert host.locator('[data-v18402-phase="playoffs"]').count()==0
   host.locator('[data-v18405-period="clausura"]').click()
   assert 'Clausura' in host.inner_text() and host.locator('tbody tr').count()==12
   host.locator('[data-v18405-period="annual"]').click()
   assert '44 jogos por clube' in host.inner_text()
   host.locator('[data-v18402-phase="results"]').click();assert host.locator('.v196-comp-result').count()==6
   host.locator('[data-v18402-result-step="1"]').click();assert 'Rodada 2' in host.inner_text()
   report.update(sharedCupCards=True,independentTournaments=True,uruguayGroupsUI=True,annualTableUI=True,resultsNavigation=True)
  except Exception:
   print('BROWSER_ERRORS',errors[-12:],flush=True);raise
  finally:browser.close()
 report.update(ok=True,version='18.405.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'rio-plata-leagues-18405-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()


