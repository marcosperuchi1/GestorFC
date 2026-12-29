"""Full-source calendar, real match, save, and Chromium regression for the Mexican and Costa Rican formats."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,sys,shutil,mimetypes
from urllib.parse import urlsplit,unquote

CALENDAR=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive),fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
const fixture=(year,previous)=>({year,seed:408,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:active.find(t=>t.country==='mex'&&t.division===1).id,userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[],v18408Previous:previous,cupWinners:{},cupRunners:{},news:[]});
A.equal(active.find(t=>t.id==='v691_mex_atlante-f-c_127sas5').division,1);
A.equal(active.find(t=>t.id==='x_mex_16').division,2);
let previous;
for(const year of [2026,2027]){
 const s=fixture(year,previous);E.setupSeason(s);A(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10);A.equal(E._repair(s,true).missing,0);
 A(!E._pending(s).some(f=>['mex','crc'].includes(f.country)&&f.division===1));
 const {mex:M,crc:C}=s.v18408North;A(M&&C);A.equal(M.ids.length,18);A.equal(C.ids.length,10);A.equal(s.cupProgress.mex.length,0);A.equal(s.cupProgress.crc.length,0);
 const reg=s.schedule.flatMap(d=>d.fixtures).filter(f=>f.v18408NC?.phase==='regular');A.equal(reg.length,486);
 for(const mod of [M,C]){
  const games=k=>reg.filter(f=>f.country===mod.country&&f.v18408NC.period===k).map(f=>[f.home,f.away]);
  A.deepEqual(games('apertura').map(([h,a])=>[a,h]),games('clausura'));
  A.equal(new Set(games('apertura').map(x=>x.join('>'))).size,mod.country==='mex'?153:90);
 }
 if(year===2027){
  const cc=s.competitions.concacaf,expected=E._ncCandidates(s,'mex').slice(0,6);
  A.equal(cc.participants.length,27);A.equal(new Set(cc.participants).size,27);
  A.equal(cc.participants.filter(id=>E.team(s,id).country==='mex').length,6);A(expected.every(id=>cc.participants.includes(id)));
  A(cc.byes.includes(expected[0]));A.equal(new Set(E._ncCandidates(s,'crc').slice(0,4)).size,4);
 }
 const seen=new Set(),counts={mex:0,crc:0};
 for(const [day,d] of s.schedule.entries()){
  s.day=day;E._ncPrep(s);E._ncPrep(s);
  const fs=d.fixtures.filter(f=>['mex','crc'].includes(f.country));A.equal(new Set(fs.flatMap(f=>[f.home,f.away])).size,fs.length*2);
  for(const f of fs.filter(f=>f.v18408NC)){
   A(!seen.has(f.id));seen.add(f.id);const x=f.v18408NC,mod=s.v18408North[f.country],P=mod.periods[x.period];let h=0,a=0;
   if(x.phase==='regular'){const best=mod.ids[x.period==='apertura'?0:1];h=f.home===best?2:0;a=f.away===best?2:0;}
   else if(x.seeded){
    A(!f.knockout);const t=P.ties[x.tie];
    if(year===2027&&x.phase==='qf'&&x.tie==='qf0'){h=f.home===t.b?2:0;a=f.away===t.b?2:0;}
   }else{const t=P.ties[x.tie],best=f.country==='crc'&&x.phase==='final'&&year===2027?t.b:t.a;h=f.home===best?2:0;a=f.away===best?2:0;}
   f.result={home:h,away:a,winner:h>=a?f.home:f.away};E._ncRecord(s,f,null);E._ncRecord(s,f,null);
   if(x.phase!=='regular')counts[f.country]++;
   if(x.seeded&&x.leg===2&&P.ties[x.tie].score[0]===P.ties[x.tie].score[1]){A.equal(f.result.qualifier,P.ties[x.tie].a);A(f.result.v18408SeedAdvantage);}
   if(f.country==='mex'&&x.phase==='sf'&&x.leg===1){
    const q=Object.entries(P.ties).filter(([key])=>key.startsWith('qf')).map(([,t])=>t.winner).sort((a,b)=>P.order.indexOf(a)-P.order.indexOf(b));
    const t=P.ties[x.tie];A.deepEqual([t.a,t.b],x.tie==='sf0'?[q[0],q[3]]:[q[1],q[2]]);
   }
  }
 }
 for(const mod of [M,C]){const [A1,C1,Y]=['apertura','clausura','annual'].map(k=>mod.periods[k]);A(A1.champion&&C1.champion);A(!Y.champion);A.equal(A1.played,mod.country==='mex'?153:90);A.equal(C1.played,A1.played);A.equal(Y.played,2*A1.played);A(mod.ids.every(i=>Y.standings[i].p===(mod.country==='mex'?34:36)));}
 A.equal(counts.mex,28);A.equal(counts.crc,year===2027?16:12);
 for(const k of ['apertura','clausura']){const P=C.periods[k];A.equal(!!P.ties.grand0,year===2027);if(year===2027)A.equal(P.ties.grand0.a,P.order[0]);else A.equal(P.champion,P.order[0]);}
 A.equal(s.v18322Champions.filter(x=>['mex','crc'].includes(x.country)).length,4);
 A.equal(E._ncQuota(s,'mex',1,2,3),0);A.equal(E._ncQuota(s,'crc',1,2,3),1);
 A.deepEqual(JSON.parse(E.pack(s)).data.v18408North,s.v18408North);A(!('scorerStats' in E.v18408Snapshot(s).mex.periods.apertura));
 previous=Object.fromEntries([[M.country,M],[C.country,C]].map(([ct,mod])=>{const P=mod.periods,order=E._ncRank(mod,'annual'),champions=[P.apertura.champion,P.clausura.champion],runners=[P.apertura.runner,P.clausura.runner],points=Object.fromEntries(mod.ids.map(id=>[id,P.annual.standings[id].pts]));return [ct,{year,order,champions,runners,points}]}));
 if(year===2026){const old={year,day:3,teams:s.teams.filter(t=>t.country==='mex'&&t.division===1),schedule:E.roundRobin(M.ids,true).map((gs,i)=>({round:i+1,type:'league',fixtures:gs.map((f,j)=>({...f,id:'legacy-'+i+'-'+j,country:'mex',division:1,result:null}))}))};const snap=JSON.stringify(old.schedule);A.equal(E._repair(old,true).missing,0);A.equal(JSON.stringify(old.schedule),snap);A.equal(E._pending(old).length,306);}
}
console.log(JSON.stringify({calendar2026:true,calendar2027:true,atlanteTopTier:true,mexico17Rounds:true,noPlayIn:true,mexicoReseeding:true,seededAggregateTie:true,crc18Rounds:true,crcDirectTitle:true,crcGrandFinal:true,annualOnlyRegularPoints:true,movementQuotas:true,mexicoSixContinentalSlots:true,crcQualificationPriority:true,fourTitlesArchived:true,noGenericCup:true,legacySchedulePreserved:true,packedModel:true,workerSnapshotCompact:true}));
"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const club=E.WorldCatalog.clubs.find(t=>t.country==='mex'&&t.division===1&&!t.v18397Inactive).id;
const s=E.createCareer({club,manager:'Regressao 18408',seed:18408,rosterData:{}}),M=s.v18408North.mex,P=M.periods.apertura,Y=M.periods.annual;
const f=s.schedule.flatMap(d=>d.fixtures).find(f=>f.country==='mex'&&f.v18408NC?.phase==='regular'&&f.home===s.user);
s.day=s.schedule.findIndex(d=>d.fixtures.includes(f));E.prepareStage(s);
const h=E.team(s,f.home),a=E.team(s,f.away),sum=b=>Object.values(b||{}).reduce((n,r)=>n+r.goals,0);
const r=E.applyIntlResult(s,f,E.fastMatch(s,f,'league'));let total=r.home+r.away;
A.equal(P.played,1);A.equal(Y.played,1);A.equal(h.stats.p,1);A.equal(sum(P.scorerStats),total);
const prior=[JSON.stringify(h.stats),JSON.stringify(a.stats)];P.order=[h.id,a.id,...M.ids.filter(id=>id!==h.id&&id!==a.id)];
for(const phase of ['qf','final']){
 for(const [i,d] of s.schedule.filter(d=>d.v18408Plans?.some(p=>p.country==='mex'&&p.period==='apertura'&&p.phase===phase)).entries()){
  s.day=s.schedule.indexOf(d);E._ncTie(M,d,{period:'apertura',phase,leg:i+1,legs:2},phase+'0',h.id,a.id,0);
  const g=d.fixtures.find(f=>f.country==='mex'&&f.v18408NC?.phase===phase);A(g&&g.leg===i+1);
  const mat=E.fastMatch(s,g,'league');A.deepEqual(mat.aggregate,g.aggregate);if(phase==='qf')A(!mat.pens);
  const result=E.applyIntlResult(s,g,mat);total+=result.home+result.away;
  A.equal(JSON.stringify(h.stats),prior[0]);A.equal(JSON.stringify(a.stats),prior[1]);if(i===1)A.equal(result.qualifier,P.ties[phase+'0'].winner);
 }
}
A(P.champion);A.equal(P.ties.final0.results.length,2);A.equal(sum(P.scorerStats),total);A.equal(sum(Y.scorerStats),total);A.equal(sum(s.competitionStats['league:mex:1']),total);A.equal(Y.standings[h.id].p,1);
A.equal(E.auditLeagueRecord1893(s,h.id).changed,false);
console.log(JSON.stringify({realMatchEngine:true,aggregateWinner:true,scorersNotDuplicated:true,annualPointsPreserved:true,actualAuditStable:true}));
"""
UI=r"""
window.__north408={
 setup(ct,year=2026){
  if(!state?.v18408North||state.year!==year){
   state={year,seed:408,teams:WorldCatalog.clubs.filter(t=>!t.v18397Inactive).map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:WorldCatalog.clubs.find(t=>t.country==='mex'&&t.division===1).id,userCoachId:'test',userEmployed:true,schedule:[],worldHistory:[],internationalHistory:year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[],cupWinners:{},cupRunners:{},news:[]};E.setupSeason(state);
  }
  compCountry=ct;compDivision=1;v18402Views[ct].period='auto';v18402Views[ct].phase='regular';
  let host=document.getElementById('north408-test');if(!host){host=document.createElement('div');host.id='north408-test';host.style.cssText='position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#281516;z-index:2147483647;';document.body.classList.add('v54-competitions-view');document.body.appendChild(host);}
  render=()=>{host.innerHTML='<div class="v54-competitions-screen" style="flex:1;min-height:0"><div class="v54-competition-shell" style="flex:1;min-height:0">'+v54LeagueTable()+'</div></div>';v197EmbedCompetitionTabsDOM(host);v247DecorateCompetitionStandings(host);};render();
 },
};
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 for mark in ('FUTBR_MEXICO_COSTA_RICA_18408','FUTBR_MEXICO_COSTA_RICA_UI_18408'):assert source.count(mark)==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 catalog=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('return {v18395Record,','return {_ncPrep:v18408Prepare,_ncRecord:v18408Record,_ncQuota:v18408Quota,_ncTie:v18408Tie,_ncCandidates:v18408Candidates,_ncRank:v18408Rank,_repair:v100CoreEnsureLeagueSchedule,_pending:v100CorePendingLeagueFixtures,v18395Record,',1)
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
   page.goto('http://localhost:8408/',wait_until='domcontentloaded',timeout=180000);page.evaluate("()=>window.__north408.setup('mex')")
   host=page.locator('#north408-test')
   assert host.locator('tbody tr').count()==18 and '17 jogos por clube' in host.inner_text()
   host.locator('[data-v18402-phase="playoffs"]').click();assert host.locator('.v222-tie').count()==7 and host.locator('.v222-score-head.two').count()==7
   host.locator('[data-v18402-phase="results"]').click();assert host.locator('.v196-comp-result').count()==9
   host.locator('[data-v18402-result-step="1"]').click();assert 'Rodada 2' in host.inner_text()
   host.locator('[data-v18408-period="clausura"]').click();assert host.locator('tbody tr').count()==18 and 'Clausura' in host.inner_text()
   host.locator('[data-v18408-period="annual"]').click();assert host.locator('tbody tr').count()==18 and '34 jogos por clube' in host.inner_text() and 'Sem acesso/rebaixamento' in host.inner_text()
   page.evaluate("()=>window.__north408.setup('crc')")
   assert host.locator('tbody tr').count()==10 and '18 jogos por clube' in host.inner_text()
   host.locator('[data-v18402-phase="playoffs"]').click();assert host.locator('.v222-tie').count()==4 and 'Grande Final' in host.inner_text()
   host.locator('[data-v18408-period="annual"]').click();assert host.locator('tbody tr').count()==10 and '36 jogos por clube' in host.inner_text()
   report.update(sharedCupCards=True,independentTournaments=True,grandFinalUI=True,annualTableUI=True,resultsNavigation=True)
  except Exception:
   print('BROWSER_ERRORS',errors[-12:],flush=True);raise
  finally:browser.close()
 report.update(ok=True,version='18.408.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'mexico-costa-rica-18408-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

