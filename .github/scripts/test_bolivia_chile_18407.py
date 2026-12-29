"""Full-source calendar, real match, save, and Chromium regression for the Bolivian and Chilean formats."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,sys,shutil,mimetypes
from urllib.parse import urlsplit,unquote

CALENDAR=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive),fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
const fixture=(year,previous)=>({year,seed:407,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:active.find(t=>t.country==='bol'&&t.division===1).id,userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[],v18407Previous:previous,cupWinners:{},cupRunners:{},news:[]});
let previous;
for(const year of [2026,2027]){
 const s=fixture(year,previous);E.setupSeason(s);A(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10);A.equal(E._repair(s,true).missing,0);
 A(!E._pending(s).some(f=>['bol','chi'].includes(f.country)&&f.division===1));
 const {bol:B,chi:C}=s.v18407South;A(B&&C);A.equal(B.ids.length,16);A.equal(C.ids.length,16);A.equal(s.cupProgress.bol.length,0);
 const reg=s.schedule.flatMap(d=>d.fixtures).filter(f=>f.v18407SC?.phase==='regular');
 A.equal(reg.length,480);
 const groups=s.schedule.flatMap(d=>d.fixtures).filter(f=>f.v18407SC?.phase==='group');A.equal(groups.length,112);
 for(const M of [B,C]){
  const rows=reg.filter(f=>f.country===M.country);A.equal(new Set(rows.map(f=>f.home+'>'+f.away)).size,240);
  A.deepEqual(rows.slice(0,120).map(f=>[f.home,f.away]),rows.slice(120).map(f=>[f.away,f.home]));
  A.deepEqual(M.groups.map(g=>g.length),[4,4,4,4]);A.equal(new Set(M.groups.flat()).size,16);
  const cross=groups.filter(f=>f.country===M.country&&!M.groups.some(g=>g.includes(f.home)&&g.includes(f.away)));
  A.equal(cross.length,M.country==='bol'?16:0);
  const both=new Set(cross.map(f=>f.home+'>'+f.away));A(cross.every(f=>both.has(f.away+'>'+f.home)));
 }
 if(year===2027){
  const lib=s.competitions.lib,entries=[...lib.directGroup,...lib.libPhase2Base,...lib.libPhase1];
  A.equal(entries.length,47);A.equal(new Set(entries).size,47);
  for(const [ct,p] of Object.entries(previous)){
   A.equal(entries.filter(id=>E.team(s,id).country===ct).length,4);
   A(lib.directGroup.includes(p.order[0]));A(lib.directGroup.includes(p.order[1]));
   for(const id of (ct==='bol'?[p.cup]:[p.lib3,p.lib4]))if(!p.order.slice(0,2).includes(id))A(lib.libPhase2Base.includes(id));
   if(!entries.includes(p.sudCup)&&p.sudCup)A(s.competitions.sud.sudFirstByCountry[ct].includes(p.sudCup));
  }
 }
 s.cupWinners.chi=C.seeds[8];s.cupRunners.chi=C.seeds[9];
 const seen=new Set(),counts={bol:0,chi:0};
 for(const [day,d] of s.schedule.entries()){
  s.day=day;E._scPrep(s);E._scPrep(s);
  const fs=d.fixtures.filter(f=>['bol','chi'].includes(f.country));A.equal(new Set(fs.flatMap(f=>[f.home,f.away])).size,fs.length*2);
  for(const f of fs.filter(f=>f.v18407SC)){
   A(!seen.has(f.id));seen.add(f.id);const x=f.v18407SC,M=s.v18407South[f.country];let h=0,a=0;
   if(x.phase==='regular'&&year===2027){const best=M.ids[0];h=f.home===best?2:0;a=f.away===best?2:0;}
   if(x.period==='cup'&&x.phase!=='group')h=x.leg===1?3:1;
   if(x.phase==='title'||x.phase==='qualification')h=1;
   if(x.phase==='retention'){const winner=year===2026?M.retention.upper:M.retention.lower;h=f.home===winner?2:0;a=f.away===winner?2:0;}
   f.result={home:h,away:a,winner:h>=a?f.home:f.away};E._scRecord(s,f,null);E._scRecord(s,f,null);if(x.period==='cup')counts[f.country]++;
  }
 }
 for(const M of [B,C]){
  A(M.champion&&M.runner&&M.periods.cup.champion);A.equal(M.periods.annual.played,240);A(M.ids.every(i=>M.periods.annual.standings[i].p===30));
  A.equal(new Set(M.finalOrder).size,16);A.equal(M.finalOrder[0],M.champion);A.equal(M.finalOrder[1],M.runner);
 }
 A.equal(B.periods.cup.played,64);A(B.ids.every(i=>B.periods.cup.standings[i].p===8));A.equal(Object.keys(B.periods.cup.ties).length,7);A.equal(counts.bol,78);
 A.equal(C.periods.cup.played,48);A(C.ids.every(i=>C.periods.cup.standings[i].p===6));A.equal(Object.keys(C.periods.cup.ties).length,year===2026?3:7);A.equal(counts.chi,year===2026?53:61);
 A.equal(!!C.periods.playoff.ties.title0,year===2026);A(C.qualification.winner&&C.qualification.lib3);A.equal(new Set([...C.finalOrder.slice(0,2),C.qualification.winner,C.qualification.lib3]).size,4);
 A(B.retention.played);A.equal(E._scQuota(s,'bol',1,2,2),year===2026?1:2);A.equal(E._scQuota(s,'chi',1,2,2),2);
 A.equal(s.v18322Champions.filter(x=>['bol','chi'].includes(x.country)).length,4);A.equal(s.cupWinners.bol,B.periods.cup.champion);A.equal(s.cupRunners.bol,B.periods.cup.runner);
 A.deepEqual(JSON.parse(E.pack(s)).data.v18407South,s.v18407South);A(!('scorerStats' in E.v18407Snapshot(s).chi.periods.cup));
 previous=Object.fromEntries([[B.country,B],[C.country,C]].map(([ct,M])=>[ct,{year,order:M.finalOrder,cup:M.periods.cup.champion,runner:M.periods.cup.runner,lib3:M.qualification?.lib3,lib4:M.qualification?.winner,sudCup:ct==='bol'?M.periods.cup.runner:M.qualification.loser}]));
 if(year===2026){const old={year,day:3,teams:s.teams.filter(t=>t.country==='bol'&&t.division===1),schedule:E.roundRobin(B.ids,true).map((gs,i)=>({round:i+1,type:'league',fixtures:gs.map((f,j)=>({...f,id:'legacy-'+i+'-'+j,country:'bol',division:1,result:null}))}))};const snap=JSON.stringify(old.schedule);A.equal(E._repair(old,true).missing,0);A.equal(JSON.stringify(old.schedule),snap);A.equal(E._pending(old).length,240);}
}
console.log(JSON.stringify({calendar2026:true,calendar2027:true,annual30Rounds:true,boliviaInterseries:true,boliviaKnockout:true,boliviaRetention:true,chile2026Semifinals:true,chile2027Quarterfinals:true,chileTitlePlayoff:true,chileContinentalPlayoff:true,continentalSlots:true,championsArchived:true,legacySchedulePreserved:true,packedModel:true,workerSnapshotCompact:true}));
"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const club=E.WorldCatalog.clubs.find(t=>t.country==='bol'&&t.division===1&&!t.v18397Inactive).id;
const s=E.createCareer({club,manager:'Regressao 18407',seed:18407,rosterData:{}}),M=s.v18407South.bol,P=M.periods.cup,Y=M.periods.annual;
const f=s.schedule.flatMap(d=>d.fixtures).find(f=>f.country==='bol'&&f.v18407SC?.phase==='regular'&&f.home===s.user);
s.day=s.schedule.findIndex(d=>d.fixtures.includes(f));E.prepareStage(s);
const h=E.team(s,f.home),a=E.team(s,f.away),sum=b=>Object.values(b||{}).reduce((n,r)=>n+r.goals,0);
const r=E.applyIntlResult(s,f,E.fastMatch(s,f,'league'));
A.equal(Y.played,1);A.equal(h.stats.p,1);A.equal(sum(Y.scorerStats),r.home+r.away);A.equal(sum(s.competitionStats['league:bol:1']),r.home+r.away);
let total=0;
const g=s.schedule.flatMap(d=>d.fixtures).find(f=>f.country==='bol'&&f.v18407SC?.phase==='group'&&f.home===s.user);
s.day=s.schedule.findIndex(d=>d.fixtures.includes(g));
const priorGroup=[JSON.stringify(E.team(s,g.home).stats),JSON.stringify(E.team(s,g.away).stats)];
const gr=E.applyIntlResult(s,g,E.fastMatch(s,g,'league'));total+=gr.home+gr.away;
A.equal(P.played,1);A.equal(JSON.stringify(E.team(s,g.home).stats),priorGroup[0]);A.equal(JSON.stringify(E.team(s,g.away).stats),priorGroup[1]);
const prior=[JSON.stringify(h.stats),JSON.stringify(a.stats)];
for(const [i,d] of s.schedule.filter(d=>d.v18407Plans?.some(p=>p.country==='bol'&&p.phase==='final')).entries()){
 s.day=s.schedule.indexOf(d);
 E._scTie(M,d,{period:'cup',phase:'final',leg:i+1,legs:2},'final0',h.id,a.id,0);
 const f=d.fixtures.find(f=>f.country==='bol'&&f.v18407SC?.phase==='final');A(f&&f.leg===i+1);
 const mat=E.fastMatch(s,f,'league');A.deepEqual(mat.aggregate,f.aggregate);const result=E.applyIntlResult(s,f,mat);total+=result.home+result.away;
 A.equal(JSON.stringify(h.stats),prior[0]);A.equal(JSON.stringify(a.stats),prior[1]);if(i===1)A.equal(result.qualifier,P.champion);
}
A(P.champion);A.equal(P.ties.final0.results.length,2);A.equal(sum(P.scorerStats),total);A.equal(sum(s.competitionStats['cup:bol']),total);
A.equal(sum(s.competitionStats['league:bol:1']),r.home+r.away);A.equal(Y.standings[h.id].p,1);
A.equal(E.auditLeagueRecord1893(s,h.id).changed,false);
console.log(JSON.stringify({realMatchEngine:true,aggregateWinner:true,scorersNotDuplicated:true,annualPointsPreserved:true,actualAuditStable:true}));
"""
UI=r"""
window.__south407={
 setup(ct,year=2026){
  if(!state?.v18407South||state.year!==year){
   state={year,seed:407,teams:WorldCatalog.clubs.filter(t=>!t.v18397Inactive).map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:WorldCatalog.clubs.find(t=>t.country==='bol'&&t.division===1).id,userCoachId:'test',userEmployed:true,schedule:[],worldHistory:[],internationalHistory:year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[],cupWinners:{},cupRunners:{},news:[]};E.setupSeason(state);
  }
  compCountry=ct;compDivision=1;v18402Views[ct].period='auto';v18402Views[ct].phase='regular';
  let host=document.getElementById('south407-test');if(!host){host=document.createElement('div');host.id='south407-test';host.style.cssText='position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#281516;z-index:2147483647;';document.body.classList.add('v54-competitions-view');document.body.appendChild(host);}
  render=()=>{host.innerHTML='<div class="v54-competitions-screen" style="flex:1;min-height:0"><div class="v54-competition-shell" style="flex:1;min-height:0">'+v54LeagueTable()+'</div></div>';v197EmbedCompetitionTabsDOM(host);v247DecorateCompetitionStandings(host);};render();
 },
};
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 for mark in ('FUTBR_BOLIVIA_CHILE_18407','FUTBR_BOLIVIA_CHILE_UI_18407'):assert source.count(mark)==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 catalog=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('return {v18395Record,','return {_scPrep:v18407Prepare,_scRecord:v18407Record,_scQuota:v18407Quota,_scTie:v18407Tie,_repair:v100CoreEnsureLeagueSchedule,_pending:v100CorePendingLeagueFixtures,v18395Record,',1)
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
   page.goto('http://localhost:8407/',wait_until='domcontentloaded',timeout=180000);page.evaluate("()=>window.__south407.setup('bol')")
   host=page.locator('#south407-test')
   assert host.locator('tbody tr').count()==16 and '30 jogos por clube' in host.inner_text()
   host.locator('[data-v18407-period="cup"]').click();assert host.locator('tbody tr').count()==16 and host.locator('.v629-mls-conf').count()==4 and '8 jogos por clube' in host.inner_text()
   host.locator('[data-v18402-phase="playoffs"]').click();assert host.locator('.v222-tie').count()==7 and host.locator('.v222-score-head.two').count()==7
   host.locator('[data-v18402-phase="results"]').click();assert host.locator('.v196-comp-result').count()==8
   host.locator('[data-v18402-result-step="1"]').click();assert 'Rodada 2' in host.inner_text()
   host.locator('[data-v18407-period="playoff"]').click();assert host.locator('.v222-tie').count()==1
   page.evaluate("()=>window.__south407.setup('chi')")
   assert host.locator('tbody tr').count()==16 and '30 jogos por clube' in host.inner_text()
   host.locator('[data-v18407-period="cup"]').click();assert host.locator('tbody tr').count()==16 and host.locator('.v629-mls-conf').count()==4 and '6 jogos por clube' in host.inner_text()
   host.locator('[data-v18402-phase="playoffs"]').click();assert host.locator('.v222-tie').count()==3 and host.locator('.v222-score-head.two').count()==2
   page.evaluate("()=>window.__south407.setup('chi',2027)")
   host.locator('[data-v18407-period="cup"]').click()
   host.locator('[data-v18402-phase="playoffs"]').click();assert host.locator('.v222-tie').count()==7 and host.locator('.v222-score-head.two').count()==6
   host.locator('[data-v18407-period="playoff"]').click();assert 'Vaga na Libertadores' in host.inner_text() and host.locator('.v222-tie').count()==2
   report.update(sharedCupCards=True,independentTournaments=True,cupGroupsUI=True,annualTableUI=True,resultsNavigation=True)
  except Exception:
   print('BROWSER_ERRORS',errors[-12:],flush=True);raise
  finally:browser.close()
 report.update(ok=True,version='18.407.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'bolivia-chile-18407-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

