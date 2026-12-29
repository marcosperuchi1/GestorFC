"""Exercise full 2026/2027 Colombian calendar, real match engine and shared Chromium UI."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,sys,shutil,mimetypes
from urllib.parse import urlsplit,unquote

CALENDAR=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive),fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
function fixture(year,internationalHistory=[]){if(year>2026){A.equal(new Set(internationalHistory.filter(x=>x.year===year-1&&['lib','sud'].includes(x.id)).map(x=>x.id)).size,2,'later-season fixture requires both continental titleholders');}return {year,seed:404,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:'x_col_0',userCoachId:'test',schedule:[],worldHistory:[],internationalHistory,cupWinners:{},cupRunners:{},news:[]};}
const periods=['apertura','clausura'];
function simulate(s){
 const M=s.v18404Col,all=[];
 for(const [day,d] of s.schedule.entries()){
  s.day=day;E._colPrep(s);
  const games=d.fixtures.filter(f=>f.v18404COL),ids=games.flatMap(f=>[f.home,f.away]);
  A.equal(new Set(ids).size,ids.length,'duplicate club on matchday');
  for(const f of games){
   const m=f.v18404COL,P=M.periods[m.period];let h=1,a=0,w=f.home;
   if(m.leg===1){h=3;a=0;w=f.home;}if(m.leg===2){h=1;a=0;w=f.home;}
   const t=P.ties[m.phase]?.[m.tie];
   if(t&&m.leg===2){A.deepEqual(f.aggregate,[t.score[0],t.score[1]]);}
   f.result={home:h,away:a,winner:w};
   if(m.phase==='regular'){const H=E.team(s,f.home),B=E.team(s,f.away);H.stats.p++;B.stats.p++;H.stats.gf+=h;H.stats.ga+=a;B.stats.gf+=a;B.stats.ga+=h;H.stats.pts+=3;H.stats.w++;B.stats.l++;}
   E._colRecord(s,f,null);E._colRecord(s,f,null);all.push(f);
   if(t&&m.leg===2){A.equal(t.winner,t.b);A.deepEqual(t.score,[1,3]);}
  }
 }
 for(const k of periods){const P=M.periods[k];A(P.champion&&P.runnerUp);A.equal(P.regularPlayed,M.regularRounds*10);A(M.ids.every(id=>P.standings[id].p===M.regularRounds));
  if(P.format==='knockout'){
   A.deepEqual(Object.values(P.ties).map(t=>t.length),[4,2,1]);
   A.equal(P.ties.qf[0].a,P.seed[0]);A.equal(P.ties.qf[3].a,P.seed[1]);
   A.deepEqual(P.ties.sf[0]&&[P.ties.sf[0].a,P.ties.sf[0].b].sort(),[P.ties.qf[0].winner,P.ties.qf[1].winner].sort());
  }else{
   A.deepEqual(P.groups.map(g=>g.length),[4,4]);A.equal(new Set(P.groups.flat()).size,8);A.equal(P.groups[0][0],P.seed[0]);A.equal(P.groups[1][0],P.seed[1]);
   A(P.groups.flat().every(id=>P.groupStats[id].p===6));
   for(const [i,g] of P.groups.entries())A(P.groupCalendar[i].at(-1).some(f=>f.home===g[0]));
  }
  A.equal(P.ties.final[0].results.length,2);
 }
 A(M.ids.every(id=>E.team(s,id).stats.p===2*M.regularRounds));
 A.equal(Object.values(M.reclass).reduce((sum,r)=>sum+r.p,0),all.length*2);
 A.equal(s.v18322Champions.filter(x=>x.country==='col').length,2);
 A(!s.v18110LeagueTitles[s.year+'|league:col:1']);
 return all;
}
function checkContinental(s){
 const lib=s.competitions.lib,sud=s.competitions.sud,entries=[...lib.directGroup,...lib.libPhase2Base,...lib.libPhase1];
 A.equal(lib.directGroup.length,28);A.equal(lib.libPhase2Base.length,13);A.equal(lib.libPhase1.length,6);
 A.equal(entries.length,47);A.equal(new Set(entries).size,47);
 A.equal(sud.participants.length,44);A.equal(new Set(sud.participants).size,44);
 A(sud.participants.every(id=>!entries.includes(id)));
 if(s.year===2027){
  for(const rec of s.internationalHistory)A(lib.directGroup.includes(rec.champion));
  for(const champ of new Set(s.v18404ColPrevious.champions))A(lib.directGroup.includes(champ));
  A.equal(entries.filter(id=>E.team(s,id).country==='col').length,4);
  A.equal(sud.sudFirstByCountry.col.length,4);
  A(sud.sudFirstByCountry.col.includes(s.worldHistory[0].countries[0].cup),'national cup priority');
 }
}
let continuation=null;
for(const year of [2026,2027]){
 // Start 2027 with the actual short-tournament champions and complete prior
 // continental titleholder records. A synthetic empty 2027 world is invalid:
 // the existing Libertadores selector correctly requires two extra holders.
 const s=year===2026?fixture(2026):continuation;
 A(s&&s.year===year);E.setupSeason(s);checkContinental(s);const M=s.v18404Col;
 A(M&&M.ids.length===20);A(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10,'calendar limit: '+s.schedule.length);
 const required=year===2026?52:56,leagueDays=s.schedule.filter(d=>d.type==='league'&&!d.v100CompletionRepair);
 A.equal(E._colDates(M),required);
 A(leagueDays.length>=required,'reserved league dates: '+leagueDays.length+'/'+required);
 A.equal(leagueDays.filter(d=>d.v18404COLPlan).length,year===2026?14:16);
 A.equal(leagueDays.filter(d=>d.v18404COLPlan||d.fixtures.some(f=>f.v18404COL)).length,required);
 // The real legacy optimizer used to trim the still-empty tail to other leagues'
 // final date. Test the exact function on a copy before the Colombian installer.
 const empty=()=>Array.from({length:required+2},(_,i)=>({type:'league',round:i+1,fixtures:i<46?[{id:'other-'+i}]:[],prepared:true}));
 const reserved={year,day:0,v18404Col:M,schedule:empty()};
 E._trim(reserved,38); A.equal(reserved.schedule.length,required);
 A.equal(reserved.schedule.at(-1).round,required);
 const legacy={year,day:0,schedule:empty()}; E._trim(legacy,38); A.equal(legacy.schedule.length,46);
 const regular=s.schedule.flatMap(d=>d.fixtures).filter(f=>f.v18404COL);
 A.equal(regular.length,year===2026?380:400);A.equal(M.periods.apertura.format,year===2026?'knockout':'quadrangular');
 A.equal(E._repair(s,true).missing,0);A(!E._pending(s).some(f=>f.country==='col'&&f.division===1));
 for(const id of M.ids){const fs=regular.filter(f=>f.home===id||f.away===id);A.equal(fs.length,M.regularRounds*2);A.equal(fs.filter(f=>f.home===id).length,M.regularRounds);}
 if(year===2027){const derby=regular.filter(f=>f.v18404COL.period==='apertura'&&f.v18404COL.round===10);A.equal(derby.length,10); A.equal(new Set(derby.flatMap(f=>[f.home,f.away])).size,20);A(derby.some(f=>[f.home,f.away].includes('x_col_0')&&[f.home,f.away].includes('x_col_6')));}
 const matches=k=>regular.filter(f=>f.v18404COL.period===k).map(f=>[f.v18404COL.round,f.home,f.away]);
 A.deepEqual(matches('apertura').map(([r,h,a])=>[r,a,h]),matches('clausura'));
 A.deepEqual(E._colGroupOrder(['a','b','c'],{a:{pts:8,gf:1,ga:9},b:{pts:8,gf:10,ga:1},c:{pts:9,gf:0,ga:0}},['a','d','b','c']),['c','a','b'],'group head wins points tie but not lower points');
 const played=simulate(s);A.equal(played.length,year===2026?420:452);
 const packed=JSON.parse(E.pack(s)).data;A.deepEqual(packed.v18404Col,s.v18404Col);
 // Relegation order uses previous season data when supplied, excluding knockout.
 const a=M.ids[0],b=M.ids[1];E.team(s,a).stats.pts=0;E.team(s,a).stats.p=38;E.team(s,b).stats.pts=20;E.team(s,b).stats.p=38;
 s.v18404ColHistory=[{year:year-1,records:{[a]:{p:38,pts:114}}}];
 const order=E._colDown(s,M);A(order.indexOf(a)<order.indexOf(b));
 if(year===2026){
  const old={year:2026,day:3,teams:s.teams.filter(t=>t.country==='col'&&t.division===1),schedule:E.roundRobin(M.ids,true).map((gs,i)=>({round:i+1,type:'league',fixtures:gs.map((f,j)=>({...f,id:'legacy-'+i+'-'+j,country:'col',division:1,result:null}))}))};
  const before=JSON.stringify(old.schedule);A.equal(E._repair(old,true).missing,0);A.equal(JSON.stringify(old.schedule),before);A.equal(E._pending(old).length,380);
  const titleholders=[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}];
  A(titleholders.every(x=>active.some(t=>t.id===x.champion)));
  continuation=fixture(2027,titleholders);
  const champions=periods.map(k=>M.periods[k].champion),reclass=E._colOrder(M.ids,M.reclass);
  continuation.v18404ColPrevious={year:2026,champions,order:reclass};
  continuation.worldHistory=[{year:2026,countries:[{country:'col',cup:[...reclass].reverse().find(id=>!champions.includes(id))}]}];
 }
}
console.log(JSON.stringify({calendar2026:true,calendar2027:true,colombiaDatesRetained:true,legacyTrimPreserved:true,reversedHomeAway:true,derbyRound:true,seededKnockout:true,quadrangularGroups:true,groupHeadHomeLast:true,aggregateWinner:true,reclassificationAllPhases:true,twoChampionsArchived:true,noFakeAnnualTitle:true,rollingRelegation:true,legacySchedulePreserved:true,packedModel:true,continentalChampions:true,continentalSlotsAndCupPriority:true,seasonContinuationWithHistory:true}));
"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const s=E.createCareer({club:'x_col_0',manager:'Regressao 18404',seed:18404,rosterData:{}}),M=s.v18404Col,P=M.periods.apertura;
const f=s.schedule.flatMap(d=>d.fixtures).find(f=>f.v18404COL?.period==='apertura'&&f.home===s.user);
s.day=s.schedule.findIndex(d=>d.fixtures.includes(f));E.prepareStage(s);
const h=E.team(s,f.home),a=E.team(s,f.away),sum=map=>Object.values(map||{}).reduce((n,r)=>n+r.goals,0);
let m=E.fastMatch(s,f,'league'),r=E.applyIntlResult(s,f,m),total=r.home+r.away;
A.equal(P.regularPlayed,1);A.equal(h.stats.p,1);A.equal(sum(P.scorerStats),total);A.equal(sum(s.competitionStats['league:col:1']),total);
const prior=[JSON.stringify(h.stats),JSON.stringify(a.stats)];
P.regularPlayed=M.regularRounds*10;P.seed=[h.id,a.id,...M.ids.filter(id=>![h.id,a.id].includes(id))];
P.ties.final=[{a:h.id,b:a.id,score:[0,0],results:[],winner:null}];
for(const [i,d] of s.schedule.filter(d=>d.v18404COLPlan?.period==='apertura'&&d.v18404COLPlan.phase==='final').entries()){
 s.day=s.schedule.indexOf(d);E._colPrep(s);const g=d.fixtures.find(f=>f.v18404COL?.phase==='final');A(g&&g.leg===i+1);
 const mat=E.fastMatch(s,g,'league');A.deepEqual(mat.aggregate,g.aggregate);const result=E.applyIntlResult(s,g,mat);total+=result.home+result.away;
 A.equal(JSON.stringify(h.stats),prior[0]);A.equal(JSON.stringify(a.stats),prior[1]);if(i===1)A.equal(result.qualifier,P.champion);
}
A(P.champion);A.equal(sum(P.scorerStats),total);A.equal(sum(s.competitionStats['league:col:1']),total);A.equal(E.auditLeagueRecord1893(s,h.id).changed,false);A.equal(M.reclass[h.id].p,3);
A(!('scorerStats' in E.v18404ColLiveSnapshot(s).periods.apertura));
console.log(JSON.stringify({realMatchEngine:true,scorersNotDuplicated:true,regularOnlyForRelegation:true,workerSnapshotCompact:true,actualAuditStable:true}));
"""
UI=r"""
window.__col404={
 setup(){
  state={year:2026,seed:404,teams:WorldCatalog.clubs.filter(t=>!t.v18397Inactive).map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:'x_col_0',userCoachId:'test',userEmployed:true,schedule:[],worldHistory:[],internationalHistory:[],cupWinners:{},cupRunners:{},news:[]};E.setupSeason(state);compCountry='col';compDivision=1;
  const host=document.createElement('div');host.id='col404-test';host.style.cssText='position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#281516;z-index:2147483647;';
  document.body.classList.add('v54-competitions-view');document.body.appendChild(host);
  render=()=>{host.innerHTML='<div class="v54-competitions-screen" style="flex:1;min-height:0"><div class="v54-competition-shell" style="flex:1;min-height:0">'+v54LeagueTable()+'</div></div>';v197EmbedCompetitionTabsDOM(host);v247DecorateCompetitionStandings(host);};render();
 },
 groups(){const M=state.v18404Col,P=M.periods.clausura,ids=M.ids.slice(0,8);P.groups=[ids.slice(0,4),ids.slice(4)];P.groupStats=Object.fromEntries(ids.map(id=>[id,{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]} ]));render();}
};
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 for mark in ('FUTBR_COLOMBIA_TOURNAMENTS_18404','FUTBR_COLOMBIA_TOURNAMENTS_UI_18404'):assert source.count(mark)==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 catalog=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('return {v18395Record,','return {_trim:v662TrimLegacyLeagueTail,_colDates:v18404ColDates,_colOrder:v18404ColOrder,_colGroupOrder:v18404ColGroupOrder,_colPrep:v18404ColPrepare,_colRecord:v18404ColRecord,_colDown:v18404ColRelegationOrder,_repair:v100CoreEnsureLeagueSchedule,_pending:v100CorePendingLeagueFixtures,v18395Record,',1)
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
   page.goto('http://localhost:8404/',wait_until='domcontentloaded',timeout=180000);page.evaluate('()=>window.__col404.setup()')
   host=page.locator('#col404-test')
   assert host.locator('tbody tr').count()==20 and '19 jogos por clube' in host.inner_text()
   host.locator('[data-v18402-phase="playoffs"]').click()
   assert host.locator('.v222-tie').count()==7 and host.locator('.v222-links path').count()==6
   assert host.locator('.v222-score-head.two').count()==7
   host.locator('[data-v18402-col-period="clausura"]').click()
   assert 'Finalización' in host.inner_text() and host.locator('tbody tr').count()==20
   host.locator('[data-v18402-phase="playoffs"]').click();assert host.locator('.v222-tie').count()==1
   page.evaluate('()=>window.__col404.groups()')
   assert host.locator('tbody tr').count()==8 and host.locator('.v629-mls-conf').count()==2
   host.locator('[data-v18402-col-period="annual"]').click()
   assert host.locator('tbody tr').count()==20 and 'Reclassificação acumulada' in host.inner_text()
   host.locator('[data-v18402-phase="results"]').click();assert host.locator('.v196-comp-result').count()==10
   host.locator('[data-v18402-result-step="1"]').click();assert 'Rodada 2' in host.inner_text()
   report.update(sharedCupBracket=True,independentSemesters=True,quadrangularUI=True,annualTableUI=True,resultsNavigation=True)
  except Exception:
   print('BROWSER_ERRORS',errors[-12:],flush=True);raise
  finally:browser.close()
 report.update(ok=True,version='18.404.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'colombia-tournaments-18404-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

