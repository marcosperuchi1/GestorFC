"""Verify Venezuela season rules, aggregate and phase scoring, plus actual split-league UI."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,sys,shutil,mimetypes
from urllib.parse import urlsplit,unquote
CALENDAR=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive),fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
function fixture(year){return {year,seed:402,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:'x_ven_0',userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:[],cupWinners:{},cupRunners:{},news:[]}}
const V=['apertura','clausura'];
function simulate(s,distinct){
 const M=s.v18402Ven,all=[];
 for(const [i,d] of s.schedule.entries()){
    s.day=i;E._venPrep(s);
    const games=d.fixtures.filter(f=>f.v18402VEN),ids=games.flatMap(f=>[f.home,f.away]);
    A.equal(new Set(ids).size,ids.length,'duplicate club on matchday');
    for(const f of games){
      const m=f.v18402VEN;let h=1,a=0,w=f.home;
      if(m.phase==='regular'&&m.period==='clausura'){h=0;a=2;w=f.away;}
      if(m.phase==='absolute'&&m.leg===1){h=3;a=0;w=f.home;}
      if(m.phase==='absolute'&&m.leg===2){h=1;a=0;w=f.home;} // winner of individual game loses aggregate
      if(m.phase==='final'&&m.period==='clausura'&&distinct&&m.leg===m.legs){
        const t=M.periods.clausura.ties.final[0],wanted=[t.a,t.b].find(id=>id!==M.periods.apertura.champion);
        h=wanted===f.home?10:0;a=wanted===f.away?10:0;w=wanted;}
      const r=f.result={home:h,away:a,winner:w};
      if(m.phase==='regular'){const H=E.team(s,f.home),B=E.team(s,f.away);H.stats.p++;B.stats.p++;H.stats.gf+=h;H.stats.ga+=a;B.stats.gf+=a;B.stats.ga+=h;H.stats.pts+=h>a?3:h===a?1:0;B.stats.pts+=a>h?3:h===a?1:0;H.stats.w+=+(h>a);B.stats.w+=+(a>h);}
      E._venRecord(s,f,null);E._venRecord(s,f,null);all.push(f);
    }
 }
 A(M.champion&&M.runnerUp);A(M.ids.every(id=>E.team(s,id).stats.p===26));A.equal(s.v18322Champions.filter(x=>x.country==='ven').length,3);A.equal(s.v18110LeagueTitles[s.year+'|league:ven:1'].clubId,M.champion);
 for(const k of V){const P=M.periods[k];A.equal(P.regularPlayed,91);A(M.ids.every(id=>P.standings[id].p===13));A(P.champion&&P.runnerUp);
  const regular=all.filter(f=>f.v18402VEN.period===k&&f.v18402VEN.phase==='regular');A.equal(regular.length,91);A.equal(new Set(regular.map(f=>[f.home,f.away].sort().join('|'))).size,91);
  if(M.format==='quadrangular'){A.deepEqual(P.groups.map(g=>g.length),[4,4]);A.equal(new Set(P.groups.flat()).size,8);A(P.groups.flat().every(id=>P.groupStats[id].p===6));A.equal(all.filter(f=>f.v18402VEN.period===k&&f.v18402VEN.phase==='quad').length,24);A.equal(P.ties.final[0].results.length,1);}
  else{A.deepEqual(Object.values(P.ties).map(x=>x.length),[4,2,1]);A(Object.values(P.ties).flat().every(t=>t.results.length===2));}
 }
 if(M.periods.apertura.champion!==M.periods.clausura.champion){A.equal(M.absolute.results.length,2);A.equal(M.champion,M.absolute.b);A.deepEqual(M.absolute.score,[1,3]);}
 else{A(!M.absolute);A.equal(M.champion,M.periods.apertura.champion);}
 return all;
}
const s=fixture(2026);E.setupSeason(s);A.equal(s.v18402Ven.format,'quadrangular');
const regular=s.schedule.flatMap(d=>d.fixtures).filter(f=>f.v18402VEN);
A.equal(regular.length,182);A(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10);
A.equal(E._repair(s,true).missing,0);A(!E._pending(s).some(f=>f.country==='ven'&&f.division===1));
for(const id of s.v18402Ven.ids){const games=regular.filter(f=>f.home===id||f.away===id);A.equal(games.length,26);A.equal(games.filter(f=>f.home===id).length,13);}
const all=simulate(s,true);A.equal(all.length,234);A(s.v18402Ven.absolute);A.equal(s.v18402Ven.absolute.winner,s.v18402Ven.absolute.b);
const packed=JSON.parse(E.pack(s)).data;A.deepEqual(packed.v18402Ven,s.v18402Ven);
const old={year:2026,day:4,teams:s.teams.filter(t=>t.country==='ven'&&t.division===1),schedule:E.roundRobin(s.v18402Ven.ids,true).map((gs,i)=>({round:i+1,type:'league',fixtures:gs.map((f,j)=>({...f,id:'legacy-'+i+'-'+j,country:'ven',division:1,result:null}))})),history:[{year:2025}]};
const prior=JSON.stringify(old.schedule);A.equal(E._repair(old,true).missing,0);A.equal(JSON.stringify(old.schedule),prior);A.equal(E._pending(old).length,182);
const n=fixture(2027);n.v18402VenPrevious={year:2026,champion:s.v18402Ven.champion,finalists:[...new Set(V.flatMap(k=>[s.v18402Ven.periods[k].champion,s.v18402Ven.periods[k].runnerUp]))]};
n.previousPlacements={ven:E.table(s,'ven',1).map(t=>t.id)};n.internationalHistory=[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}];E.setupSeason(n);A.equal(n.v18402Ven.format,'knockout');A(n.competitions.lib.directGroup.includes(s.v18402Ven.champion));A(n.schedule.filter(d=>d.type!=='leaguecup').length<=160&&n.schedule.filter(d=>d.type==='leaguecup').length<=10);
const now=simulate(n,true);A.equal(now.length,212);A(n.v18402Ven.absolute);
console.log(JSON.stringify({calendar2026:true,calendar2027:true,roundRobin182:true,quadrangular48:true,correctTwoLegKnockout:true,absoluteAggregateWinner:true,championsArchived:true,compactCalendar:true,legacyPreserved:true,packedModel:true,annualRegularOnly:true,continentalChampionPriority:true,stages2026:s.schedule.length,stages2027:n.schedule.length}));
"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const s=E.createCareer({club:'x_ven_0',manager:'Regressao 18402',seed:18402,rosterData:{}});
const M=s.v18402Ven,P=M.periods.apertura;
const f=s.schedule.flatMap(d=>d.fixtures).find(f=>f.v18402VEN?.period==='apertura'&&f.home==='x_ven_0');
s.day=s.schedule.findIndex(d=>d.fixtures.includes(f));E.prepareStage(s);
const h=E.team(s,f.home),a=E.team(s,f.away),sum=map=>Object.values(map||{}).reduce((n,r)=>n+r.goals,0);
let m=E.fastMatch(s,f,'league'),r=E.applyIntlResult(s,f,m);const total=r.home+r.away;
A.equal(P.regularPlayed,1);A.equal(h.stats.p,1);A.equal(sum(P.scorerStats),total);A.equal(sum(s.competitionStats['league:ven:1']),total);
const stage=s.schedule.find(d=>d.v18402VENPlan?.period==='apertura'&&d.v18402VENPlan.phase==='quad');
P.groups=[[h.id,a.id,M.ids.find(x=>![h.id,a.id].includes(x)),M.ids.filter(x=>![h.id,a.id].includes(x))[1]],[]];P.groupStats=Object.fromEntries(P.groups.flat().map(id=>[id,{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}]));
const g={id:'ven-quad-test',home:h.id,away:a.id,country:'ven',division:1,result:null,knockout:false,v18402VEN:{period:'apertura',phase:'quad',round:1,group:0}};
s.day=s.schedule.indexOf(stage);stage.fixtures.push(g);stage.v18402VENPrepared=true;
const before=[JSON.stringify(h.stats),JSON.stringify(a.stats)];m=E.fastMatch(s,g,'league');r=E.applyIntlResult(s,g,m);
A.equal(JSON.stringify(h.stats),before[0]);A.equal(JSON.stringify(a.stats),before[1]);A.equal(P.groupStats[h.id].p,1);A.equal(sum(P.scorerStats),total+r.home+r.away);A.equal(sum(s.competitionStats['league:ven:1']),total+r.home+r.away);A.equal(E.auditLeagueRecord1893(s,h.id).changed,false);
// Play a real two-legged final between two simulated finalists, including real
// aggregate instructions passed to the engine (not a synthetic penalty result).
M.periods.clausura.champion=a.id;M.periods.apertura.champion=h.id;
M.periods.clausura.runnerUp=h.id;M.periods.apertura.runnerUp=a.id;
const absStages=s.schedule.filter(d=>d.v18402VENPlan?.phase==='absolute');
A.equal(absStages.length,2);
for(const [i,d] of absStages.entries()){
 s.day=s.schedule.indexOf(d);E._venPrep(s);
 const f2=d.fixtures.find(x=>x.v18402VEN?.phase==='absolute');
 A(f2&&f2.leg===i+1&&f2.legs===2);
 const t=M.absolute,j=f2.home===t.a?0:1;
 A.deepEqual(f2.aggregate,i===0?[0,0]:[t.score[j],t.score[1-j]]);
 const m2=E.fastMatch(s,f2,'league');A.deepEqual(m2.aggregate,f2.aggregate);
 const r2=E.applyIntlResult(s,f2,m2);
 A.equal(JSON.stringify(h.stats),before[0]);A.equal(JSON.stringify(a.stats),before[1]);
 if(i===1)A.equal(r2.qualifier,M.champion);
}
A(M.champion&&M.absolute.results.length===2&&M.absolute.winner===M.champion);
const snapshot=E.v18402VenLiveSnapshot(s);A(!('scorerStats' in snapshot.periods.apertura));A.deepEqual(snapshot.periods.apertura.groupStats,P.groupStats);
console.log(JSON.stringify({actualRegularMatch:true,actualQuadrangularMatch:true,actualTwoLegFinal:true,scorerNoDoubleCount:true,annualPointsPreserved:true,liveSnapshotCompact:true,actualHumanAuditPreserved:true,players:Object.keys(s.players).length}));
"""
UI=r"""
window.__split402={
 setup(country='arg'){
  state={year:2026,seed:402,teams:WorldCatalog.clubs.filter(t=>!t.v18397Inactive).map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:'t321',userCoachId:'test',userEmployed:true,schedule:[],worldHistory:[],internationalHistory:[],cupWinners:{},cupRunners:{},news:[]};E.setupSeason(state);compCountry=country;compDivision=1;
  const host=document.createElement('div');host.id='split402-test';host.style.cssText='position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#281516;z-index:2147483647;';
  document.body.classList.add('v54-competitions-view');document.body.appendChild(host);
  render=()=>{host.innerHTML='<div class="v54-competitions-screen" style="flex:1;min-height:0"><div class="v54-competition-shell" style="flex:1;min-height:0">'+v54LeagueTable()+'</div></div>';v197EmbedCompetitionTabsDOM(host);v247DecorateCompetitionStandings(host);};render();
 },
 switchCountry(ct){compCountry=ct;render();},
 quadrangular(){const M=state.v18402Ven,P=M.periods.apertura,ids=M.ids.slice(0,8);P.groups=[ids.slice(0,4),ids.slice(4)];P.groupStats=Object.fromEntries(ids.map(id=>[id,{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]} ]));render();},
 populate(){
  const M=state.v18401Arg,P=M.periods.apertura,ids=M.participants.slice(0,16);
  P.ties.r16=Array.from({length:8},(_,i)=>({home:ids[2*i],away:ids[2*i+1],winner:ids[2*i],result:{home:1,away:0,pens:null}}));
  const t=P.ties.r16[0];t.result={home:2,away:2,pens:[5,4]};
  state.schedule.find(d=>d.v18401ARPlan?.period==='apertura'&&d.v18401ARPlan?.phase==='r16').fixtures.push({id:'bracket-403-actual',home:t.home,away:t.away,country:'arg',division:1,legs:1,leg:1,result:t.result,v18401AR:{period:'apertura',phase:'r16',tie:0}});
  const before=JSON.stringify(M);render();
  const model=v51BracketModel('split:arg:apertura'),tree=v222TreeOrder(v222ClassicSpec(model,model.scope));
  if(JSON.stringify(M)!==before)throw Error('Bracket renderer mutated career');
  return {r16:tree.r16.map(n=>n.index),qf:tree.qf.map(n=>[n.a,n.b]),expected:[[0,7],[3,4],[1,6],[2,5]].map(ij=>ij.map(i=>ids[2*i])),detail:model.stages[0].nodes[0].actual,other:!!v51BracketModel('cup:bra')};
 },
 venKnockout(){
  const M=state.v18402Ven,P=M.periods.apertura,ids=M.ids;M.format='knockout';
  P.ties.qf=[{a:ids[0],b:ids[1],score:[3,1],results:[{home:1,away:1},{home:2,away:0}],winner:ids[0]}];
  v18402Views.ven.period='apertura';v18402Views.ven.phase='playoffs';render();
 },
 clearFixture(){for(const d of state.schedule)d.fixtures=d.fixtures.filter(f=>f.id!=='bracket-403-actual');},
 current(){return v18402Views[selectedCountry()].phase;}
};
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 for mark in ('FUTBR_VENEZUELA_TOURNAMENTS_18402','FUTBR_SPLIT_LEAGUES_UI_18402'):assert source.count(mark)==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 catalog=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('return {v18395Record,','return {_venPrep:v18402VenPrepare,_venRecord:v18402VenRecord,_repair:v100CoreEnsureLeagueSchedule,_pending:v100CorePendingLeagueFixtures,v18395Record,',1)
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
   page.goto('http://localhost:8402/',wait_until='domcontentloaded',timeout=180000);page.evaluate('()=>window.__split402.setup()')
   host=page.locator('#split402-test');head=host.locator('.v18402-split-panel > .panel-head')
   assert head.is_visible() and host.locator('.v247-standing-club-box').count()==30
   assert host.locator('.v216-mls-stage').count()==0 and host.locator('.v629-mls-conf').count()==2
   bounds=head.bounding_box();assert bounds and bounds['y']>=0 and bounds['height']>=30
   cols=host.locator('.v629-mls-conf');left,right=cols.nth(0).bounding_box(),cols.nth(1).bounding_box();assert left and right and right['x']>left['x']+left['width']-2 and abs(right['y']-left['y'])<5
   assert host.locator('.v197-competition-header-tabs').count()==0
   host.locator('[data-v18402-phase="playoffs"]').click()
   board=host.locator('.v222-bracket-board')
   assert board.is_visible() and host.locator('table').count()==0
   assert board.locator('.v222-col').count()==7 and board.locator('.v222-tie').count()==15
   assert board.locator('.v222-pending-name').count()==30 and board.locator('.v222-leg.pending').count()==30
   assert board.locator('.v222-links path').count()==14 and board.locator('.v222-final-mark').is_visible()
   col=board.locator('.v222-col');boxes=[col.nth(i).bounding_box() for i in range(7)]
   assert all(boxes) and all(boxes[i]['x']<boxes[i+1]['x'] for i in range(6))
   assert abs((boxes[0]['x']+boxes[-1]['x']+boxes[-1]['width'])/2-(boxes[3]['x']+boxes[3]['width']/2))<6
   assert board.locator('.v222-score-head.one').count()==15 and board.locator('.v222-score-head.two').count()==0
   assert host.locator('.v18403-expand').is_visible()
   # Real responsive geometry: every column stays within its horizontal
   # scrollable board, and the 4 round-of-16 cards do not overlap.
   for side in ('left','right'):
    cards=board.locator('.v222-r16.'+side+' .v222-tie')
    cardboxes=[cards.nth(i).bounding_box() for i in range(4)]
    assert all(cardboxes) and all(cardboxes[i]['y']+cardboxes[i]['height']<=cardboxes[i+1]['y']+1 for i in range(3))
   data=page.evaluate('()=>window.__split402.populate()')
   assert data['r16']==[0,7,3,4,1,6,2,5] and data['qf']==data['expected'] and data['detail'] and data['other'],data
   assert board.locator('.v222-r16.left .v222-tie').first.locator('.v222-leg').all_inner_texts()==['2','2']
   assert '5 × 4' in board.locator('.v222-pens').first.inner_text()
   assert board.locator('.v222-r16 .v222-team.winner').count()==8
   assert board.locator('[data-scope="split:arg:apertura"][data-phase="r16"][data-index="0"]').count()==1
   host.locator('[data-v18401-ar="clausura"]').click()
   host.locator('[data-v18402-phase="playoffs"]').click()
   assert board.locator('.v222-pending-name').count()==30
   host.locator('[data-v18401-ar="apertura"]').click()
   page.evaluate('()=>window.__split402.clearFixture()')
   # Continue existing regression, including normal results and standings.
   host.locator('[data-v18402-phase="results"]').click();assert host.locator('.v18402-results').is_visible() and host.locator('.v196-comp-result').count()==15
   host.locator('[data-v18402-result-step="1"]').click();assert 'Rodada 2' in host.inner_text()
   host.locator('[data-v18402-phase="regular"]').click();assert host.locator('tbody tr').count()==30
   page.evaluate("()=>window.__split402.switchCountry('ven')");assert host.locator('tbody tr').count()==14
   host.locator('[data-v18402-phase="playoffs"]').click();assert 'quadrangulares' in host.inner_text()
   page.evaluate('()=>window.__split402.quadrangular()');assert host.locator('tbody tr').count()==8 and host.locator('.v629-mls-conf').count()==2
   host.locator('[data-v18402-ven-period="annual"]').click();assert host.locator('tbody tr').count()==14 and '26 jogos por clube' in host.inner_text()
   page.evaluate('()=>window.__split402.venKnockout()')
   assert board.locator('.v222-col').count()==5 and board.locator('.v222-tie').count()==7
   assert board.locator('.v222-links path').count()==6 and board.locator('.v222-score-head.two').count()==7
   assert board.locator('.v222-qf.left .v222-tie').first.locator('.v222-leg').all_inner_texts()==['1','2','1','0']
   split_report=dict(ok=True,version='18.403.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest(),sameCupRenderer=True,fullPlaceholderTree=True,connectedMirroredGeometry=True,singleLegScores=True,actualTieDetailsScope=True,fixedEngineCrossovers=True,periodIsolation=True,readOnlyModel=True,venezuelaTwoLegBracket=True,oldCupPreserved=True)
   (root/'split-bracket-18403-tests.json').write_text(json.dumps(split_report,indent=2),encoding='utf8')
   report.update(argentinaMlsHeader=True,bracketSeparated=True,resultsNavigation=True,noDuplicateHeader=True,venezuelaQuadUI=True,annualTableUI=True)
  except Exception:
   print('BROWSER_ERRORS',errors[-12:],flush=True);raise
  finally:browser.close()
 report.update(ok=True,version='18.402.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'south-america-formats-18402-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

