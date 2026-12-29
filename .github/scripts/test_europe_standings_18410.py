"""Validate the actual final engine and the actual split standings in Chromium."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,sys,shutil,mimetypes
from urllib.parse import urlsplit,unquote

UI_FLAGS=("portugalPlayoffTab","portugueseReserveZones","turkeyPlayoffTab","turkeyQualificationZones")

CALENDAR=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive),fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
const make=year=>({year,seed:410,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:active.find(t=>t.country==='eng'&&t.division===2).id,userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[],previousPlacements:null,competitionStats:{},cupWinners:{},cupRunners:{},news:[]});
for(const year of [2026,2027]){
 const s=make(year);E.setupSeason(s);const links=Object.fromEntries(Object.entries(s.v18410Europe.links).filter(([k,m])=>!m.v18413Extra));
 A.deepEqual(Object.keys(links).sort(),['eng:1','eng:2','eng:3','esp:1','fra:1','ger:1','ger:2','ita:1','por:1','tur:1']);
 for(const [ct,div,n] of [['eng',1,20],['eng',2,24],['eng',3,24],['eng',4,24],['esp',1,20],['esp',2,22],['ger',1,18],['ger',2,18],['ger',3,20],['fra',1,18],['fra',2,18],['ita',1,20],['ita',2,20],['por',1,18],['por',2,18],['tur',1,18],['tur',2,20]]){
  const ids=s.teams.filter(t=>t.country===ct&&t.division===div).map(t=>t.id),fs=s.schedule.flatMap(d=>d.fixtures||[]).filter(f=>f.country===ct&&f.division===div);A.equal(ids.length,n,ct+div);A.equal(fs.length,n*(n-1),ct+div);A.equal(new Set(fs.map(f=>f.home+'>'+f.away)).size,fs.length);
  ids.forEach((id,i)=>{E.team(s,id).stats={...fresh(),p:2*(n-1),pts:60-i,w:10,gf:60-i,ga:i};});
 }
 const days=s.schedule.filter(d=>d.v18410Slot!=null);A.equal(days.length,5);
 A.deepEqual(days.map(d=>d.v18410Slot),[0,1,2,3,4]);A(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10,'calendar limit '+year+': '+s.schedule.length);
 A(s.v18410Europe.calendar.reused>=2,'expected at least two available national dates '+year);
 const participating=new Set(s.teams.filter(t=>Object.values(links).some(m=>t.country===m.ct&&[m.upper,m.lower].includes(Number(t.division)))).map(t=>t.id));
 const earliest=s.schedule.indexOf(days[0]),eligibleGames=s.schedule.flatMap((d,i)=>(d.type==='league'&&(d.fixtures||[]).some(f=>participating.has(f.home)||participating.has(f.away)))?[i]:[]);
 A(eligibleGames.every(i=>i<earliest),'all eligible regular fixtures must precede playoffs');
 const seen=new Set(),counts={};
 for(const d of days){
  s.day=s.schedule.indexOf(d);E._euPrep(s);E._euPrep(s);
  for(const f of d.fixtures.filter(f=>f.v18410Playoff))A(!d.fixtures.some(g=>g!==f&&[g.home,g.away].some(id=>id===f.home||id===f.away)),'playoff club double booked');
  for(const f of d.fixtures.filter(f=>f.v18410Playoff)){
   A(!seen.has(f.id));seen.add(f.id);const x=f.v18410Playoff,M=links[x.link],t=M.ties[x.key];counts[x.link]=(counts[x.link]||0)+1;
   // Force underdog promotion in 2026. For the German/French barrages,
   // test both a successful challenger and an incumbent staying up.
   const winner=x.seeded?t.a:(year===2026?t.b:t.a);
   f.result={home:f.home===winner?1:0,away:f.away===winner?1:0,winner};E._euRecord(s,f,null);E._euRecord(s,f,null);
   if(x.leg===x.legs)A.equal(t.winner,winner);
   A.equal(f.division,null);
  }
 }
 A.deepEqual(counts,{'eng:1':7,'eng:2':5,'eng:3':5,'esp:1':6,'ger:1':2,'ger:2':2,'fra:1':4,'ita:1':8,'por:1':2,'tur:1':5});
 for(const M of Object.values(links)){
  A(M.winner);const link=E._euLink(s,M.ct,{upper:M.upper,lower:M.lower,up:[],down:[]});
  A.equal(link.up.length,link.down.length);A.equal(new Set(link.up).size,link.up.length);A.equal(new Set(link.down).size,link.down.length);
  if(['barrage','france'].includes(M.mode))A.equal(link.up.length,year===2026?3:2);else{A.equal(link.up.length,M.auto+1);A(link.up.includes(M.winner));}
  A(link.up.every(id=>E.team(s,id).division===M.lower));A(link.down.every(id=>E.team(s,id).division===M.upper));
 }
 A.deepEqual(JSON.parse(E.pack(s)).data.v18410Europe,s.v18410Europe);
}
const legacy={year:2026},link={upper:1,lower:2,up:['a'],down:['b']};A.equal(E._euLink(legacy,'eng',link),link);
console.log(JSON.stringify({fiveLeagues:true,regularRounds:true,englandSevenFixtures:true,germanBarrages:true,franceLadder:true,spainPlayoff:true,italyPlayoff:true,balancedMovement:true,packedSave:true,legacyUntouched:true,noSameDayDuplicate:true,calendarDatesReused:true,calendarBudget2026And2027:true}));
"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const club=E.WorldCatalog.clubs.find(t=>t.country==='eng'&&t.division===2&&!t.v18397Inactive).id;
const s=E.createCareer({club,manager:'Regressao 18410',seed:18410,rosterData:{}}),M=s.v18410Europe.links['eng:1'],a=club,b=s.teams.find(t=>t.country==='eng'&&t.division===2&&t.id!==a).id;
const h=E.team(s,a),v=E.team(s,b);
const regular=s.schedule.flatMap(d=>d.fixtures||[]).find(f=>f.country==='eng'&&f.division===2&&(f.home===a||f.away===a));
s.day=s.schedule.findIndex(d=>d.fixtures.includes(regular));E.applyIntlResult(s,regular,E.fastMatch(s,regular,'league'));
const prior=[JSON.stringify(h.stats),JSON.stringify(v.stats)];
for(let leg=1;leg<=2;leg++){
 const d=s.schedule.find(x=>x.v18410Slot===leg);s.day=s.schedule.indexOf(d);E._euTie(s,M,d,['sf0',a,b,leg,2,false,false]);
 const f=d.fixtures.at(-1),m=E.fastMatch(s,f,'league');A.deepEqual(m.aggregate,f.aggregate);
 const r=E.applyIntlResult(s,f,m);A(f.result);A.equal(JSON.stringify(h.stats),prior[0]);A.equal(JSON.stringify(v.stats),prior[1]);if(leg===2)A.equal(r.qualifier,M.ties.sf0.winner);
}
A(M.ties.sf0.winner);A.equal(M.ties.sf0.results.length,2);A(s.competitionStats['playoff:eng:2']);A.equal(E.auditLeagueRecord1893(s,a).changed,false);
console.log(JSON.stringify({realMatchEngine:true,regularStatsPreserved:true,separatePlayoffScorers:true}));
"""
UI=r"""
window.__eu410={
 setup(ct,div=1,period='annual'){
  if(!state?.v18410Europe){
   state={year:2026,seed:410,teams:WorldCatalog.clubs.filter(t=>!t.v18397Inactive).map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:['W','D','L','W','W']}})),playerIndex:{},players:{},free:[],coaches:{},user:WorldCatalog.clubs.find(t=>t.country==='arg'&&t.division===1).id,userEmployed:true,schedule:[],worldHistory:[],internationalHistory:[],previousPlacements:null,competitionStats:{},cupWinners:{},cupRunners:{},news:[]};
   E.setupSeason(state);
  }
  compCountry=ct;compDivision=div;v196CompetitionViewByMode.set('league','main');
  if(ct==='arg')v18401ARView=period;
  if(v18402Views[ct]){v18402Views[ct].period=period;v18402Views[ct].phase='regular';}
  let host=document.getElementById('eu410-test');if(!host){host=document.createElement('div');host.id='eu410-test';host.style.cssText='position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;z-index:2147483647;background:#15232c';document.body.classList.add('v54-competitions-view');document.body.append(host);}
  render=()=>{host.innerHTML='<div class="v54-competitions-screen" style="flex:1;min-height:0"><div class="v54-competition-shell" style="flex:1;min-height:0">'+v54LeagueTable()+'</div></div>';v197EmbedCompetitionTabsDOM(host);v247DecorateCompetitionStandings(host);};render();
 }
};
window.__eu412Rank=(ct)=>{
 const ts=E.table(state,ct,2);ts.forEach((t,i)=>{t.stats.pts=60-i;if(ct==='por'&&/ B$/i.test(t.name))t.stats.pts=100+i;});
 render();
};
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 for mark in ['FUTBR_EUROPE_STANDINGS_18410','FUTBR_EUROPE_STANDINGS_UI_18410','futbr-standings-layout-18410']:assert source.count(mark)==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 cat=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('return {v18395Record,','return {_euPrep:v18410Prepare,_euRecord:v18410Record,_euTie:v18410MakeTie,_euLink:v18410ResolveLink,v18395Record,',1)
 report={}
 with tempfile.TemporaryDirectory() as tmp:
  d=Path(tmp);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(cat,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;',encoding='utf8')
  for name,code in [('calendar',CALENDAR),('match',MATCH)]:
   (d/'test.cjs').write_text(code,encoding='utf8');r=subprocess.run(['node','--max-old-space-size=4096',str(d/'test.cjs')],capture_output=True,text=True,timeout=300,encoding='utf8')
   if r.returncode:raise RuntimeError(name+': '+r.stderr[-5000:]+'\n'+r.stdout[-2000:])
   report.update(json.loads(r.stdout.strip().splitlines()[-1]));print(name,r.stdout.strip().splitlines()[-1],flush=True)
 from playwright.sync_api import sync_playwright
 a=source.index('let state=null,saved=null');b=source.index('</script>',a);at=source.rfind('})();',a,b);html=source[:at]+UI+'\n'+source[at:]
 with sync_playwright() as pw:
  exe=None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('chromium-browser')
  browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage','--no-sandbox'],**({'executable_path':exe} if exe else {}))
  page=browser.new_page(viewport={'width':1640,'height':940});page.set_default_timeout(90000)
  def route(req):
   u=urlsplit(req.request.url)
   if u.hostname=='localhost' and req.request.resource_type=='document':req.fulfill(status=200,content_type='text/html; charset=utf-8',body=html);return
   if u.hostname=='localhost' and unquote(u.path).startswith('/assets/'):
    asset=(root/'src'/unquote(u.path).lstrip('/')).resolve()
    if asset.is_relative_to((root/'src/assets').resolve()) and asset.is_file():req.fulfill(path=str(asset),content_type=mimetypes.guess_type(asset)[0] or 'application/octet-stream');return
   req.abort()
  page.route('**/*',route);errors=[];page.on('pageerror',lambda e:errors.append(str(e)[:500]))
  def setup(ct,d=1,p='annual'):page.evaluate('([ct,d,p])=>window.__eu410.setup(ct,d,p)',[ct,d,p])
  def geom():
   return page.locator('#eu410-test table.v18410-balanced-table').evaluate_all("""tables=>tables.map(t=>{const h=[...t.querySelectorAll('thead th')],r=[...t.querySelectorAll('tbody tr:first-child td')],b=r[1].querySelector('.v247-standing-club-box');return {w:t.getBoundingClientRect().width,club:b.getBoundingClientRect().width,cols:r.map(x=>x.getBoundingClientRect().width),aligned:h.every((x,i)=>Math.abs(x.getBoundingClientRect().left-r[i].getBoundingClientRect().left)<=1)};})""")
  try:
   page.goto('http://localhost:8410/',wait_until='domcontentloaded',timeout=180000);host=page.locator('#eu410-test')
   for ct in ['arg','ven','col','uru','par','mex','crc']:
    setup(ct);g=geom();assert g and all(.28<x['club']/x['w']<.35 and x['aligned'] and min(x['cols'][2:10])>=35 for x in g),(ct,g)
   setup('arg',1,'apertura');g=geom();assert len(g)==2 and all(.35<x['club']/x['w']<.46 and x['aligned'] for x in g),g
   page.set_viewport_size({'width':1366,'height':768});setup('arg');g=geom();assert .28<g[0]['club']/g[0]['w']<.35
   page.set_viewport_size({'width':390,'height':844});setup('arg');g=geom();assert 610<=g[0]['w'] and g[0]['aligned'];assert host.locator('.v629-mls-conf-scroll').evaluate('e=>e.scrollWidth>e.clientWidth')
   page.set_viewport_size({'width':1640,'height':940});setup('bra');assert not host.locator('table.v18410-balanced-table').count()
   setup('usa');assert not host.locator('table.v18410-balanced-table').count()
   setup('eng',2);host.locator('[data-v196-comp-view="playoffs"]').click();assert 'Championship' in host.inner_text() and 'League One' in host.inner_text() and host.locator('.v18410-playoff-tie').count()==8
   host.locator('[data-v196-comp-view="main"]').click();assert host.locator('tbody tr').count()==24
   setup('por',2);page.evaluate("window.__eu412Rank('por')")
   rows=host.locator('tbody tr').evaluate_all("rs=>rs.map(r=>({name:r.cells[1].innerText,zone:r.className}))")
   reserves=[r for r in rows if r['name'].strip().endswith(' B')];assert len(reserves)>=2 and all('v510-zone-promotion' not in r['zone'] and 'v18410-zone-playoff' not in r['zone'] for r in reserves),rows
   assert sum('v510-zone-promotion' in r['zone'] for r in rows)==2 and sum('v18410-zone-playoff' in r['zone'] for r in rows)==1,rows
   host.locator('[data-v196-comp-view="playoffs"]').click();assert 'Liga Portugal' in host.inner_text() and host.locator('.v18410-playoff-tie').count()==1
   setup('tur',2);page.evaluate("window.__eu412Rank('tur')")
   rows=host.locator('tbody tr').evaluate_all("rs=>rs.map(r=>r.className)")
   assert all('v510-zone-promotion' in r for r in rows[:2]) and all('v18410-zone-playoff' in r for r in rows[2:7]) and 'v18410-zone-playoff' not in rows[7] and all('v510-zone-relegation' in r for r in rows[-4:]),rows
   host.locator('[data-v196-comp-view="playoffs"]').click();assert '3º colocado' in host.inner_text() and host.locator('.v18410-playoff-tie').count()==4
   for ct,d,n,ties,label in [('ned',2,20,6,'Eerste Divisie'),('bel',1,18,3,'Challenger Pro League'),('bel',2,15,3,'Challenger Pro League'),('sco',1,12,3,'SPFL'),('sco',2,10,3,'SPFL')]:
    setup(ct,d)
    assert host.locator('tbody tr').count()==n,(ct,d,host.inner_text())
    if ct=='sco':assert ('38 jogos' if d==1 else '36 jogos') in host.inner_text(),host.inner_text()
    host.locator('[data-v196-comp-view="playoffs"]').click()
    assert label in host.inner_text() and host.locator('.v18410-playoff-tie').count()==ties,(ct,d,host.inner_text())
   report['newLeagueTabsAndStandings']=True
   report.update({k:True for k in UI_FLAGS})
   report.update(singleTableProportion=True,twoGroupProportion=True,headerAlignment=True,mobileInternalScroll=True,brazilMlsUnchanged=True,europePlayoffTab=True)
  except Exception:
   print('BROWSER_ERRORS',errors[-12:],flush=True);raise
  finally:browser.close()
 report.update(ok=True,version='18.410.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'europe-standings-18410-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

