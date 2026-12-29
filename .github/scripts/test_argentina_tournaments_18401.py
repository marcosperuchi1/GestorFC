"""Mandatory real-engine and Chromium UI regression for the Argentina split season."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,sys,shutil,mimetypes
from urllib.parse import urlsplit,unquote
CALENDAR=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive),fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
function fixture(year){return {year,seed:401,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:'t0',userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:[],cupWinners:{},cupRunners:{},news:[]}}
const s=fixture(2026);E.setupSeason(s);
console.log('setup',s.schedule.length,s.v18401Arg.regularRounds,s.v18401Arg.groups.map(g=>g.length));
const m=s.v18401Arg;const data=require('./argentina_format_18401.json');A.deepEqual(m.groups.map(g=>g.slice().sort()),data.groups2026.map(g=>g.slice().sort()));
const regular=s.schedule.flatMap(d=>d.fixtures||[]).filter(f=>f.country==='arg'&&f.division===1);
A.equal(regular.length,480);for(const [a,b] of [...data.rivalries2026,...data.extra2026])A.equal(regular.filter(f=>(f.home===a&&f.away===b)||(f.home===b&&f.away===a)).length,2);A(regular.every(f=>f.v18401AR));A.equal(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10,true);
for(const p of ['apertura','clausura']){
 const fs=regular.filter(f=>f.v18401AR.period===p),home={},away={};
 for(const f of fs){home[f.home]=(home[f.home]||0)+1;away[f.away]=(away[f.away]||0)+1;}
 A.equal(fs.length,240);A(m.participants.every(i=>home[i]===8&&away[i]===8));
}
const pending=E._pending(s);A(!pending.some(f=>f.country==='arg'&&f.division===1));
A.equal(E._repair(s,true).missing,0);
for(const [i,d] of s.schedule.entries()){
 s.day=i;E._prep(s);
 for(const f of d.fixtures.filter(f=>f.v18401AR)){
   const home=E.team(s,f.home),away=E.team(s,f.away);
   const r=f.result={home:1,away:0,winner:f.home};
   if(f.v18401AR.phase==='regular'){home.stats.p++;home.stats.pts+=3;home.stats.gf++;home.stats.w++;away.stats.p++;away.stats.ga++;away.stats.l++;}
   E._record(s,f,null);E._record(s,f,null);
 }
}
A.equal(m.periods.apertura.regularPlayed,240);A.equal(m.periods.clausura.regularPlayed,240);
A(m.annualDone&&m.annualChampion&&m.periods.apertura.champion&&m.periods.clausura.champion);
A(m.participants.every(id=>E.team(s,id).stats.p===32));A.equal(s.v18322Champions.length,3);
for(const p of ['apertura','clausura'])A.deepEqual(Object.values(m.periods[p].ties).map(t=>t.length),[8,4,2,1]);
A.equal(m.relegated.length,2);A.equal(new Set(m.relegated).size,2);A.equal(s.v18110LeagueTitles['2026|league:arg:1:apertura'].clubId,m.periods.apertura.champion);
console.log('finish',s.v18322Champions.map(r=>[r.competition,r.champion,r.runner]),m.relegated);
const old={year:2026,day:4,teams:s.teams.filter(t=>t.country==='arg'&&t.division===1),schedule:E.roundRobin(m.participants,true).map((gs,i)=>({round:i+1,type:'league',fixtures:gs.map((f,j)=>({...f,id:'legacy-'+i+'-'+j,country:'arg',division:1,result:null}))})),history:[{year:2025}]};
const oldBefore=JSON.stringify(old.schedule);A.equal(E._repair(old,true).missing,0);A.equal(JSON.stringify(old.schedule),oldBefore);A.equal(E._pending(old).length,870);
const packed=JSON.parse(E.pack(s)).data;A.deepEqual(packed.v18401Arg,s.v18401Arg);A.deepEqual(packed.v18322Champions,s.v18322Champions);
const n=fixture(2027);n.v18401ArgHistory=[{year:2026,records:{},apertura:m.periods.apertura.champion,clausura:m.periods.clausura.champion}];n.previousPlacements={arg:m.participants};n.worldHistory=[{year:2026,countries:[{country:'arg',cup:'t324'}]}];n.internationalHistory=[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}];E.setupSeason(n);
const nr=n.schedule.flatMap(d=>d.fixtures||[]).filter(f=>f.v18401AR);
A.equal(nr.length,450);A.equal(n.v18401Arg.groups.length,1);A.equal(n.v18401Arg.regularRounds,15);
const rivals=new Set(data.rivalries2026.flatMap(([a,b])=>[a+'>'+b,b+'>'+a]));for(const k of ['apertura','clausura'])for(let i=1;i<=15;i++){const games=nr.filter(f=>f.v18401AR.period===k&&f.v18401AR.round===i);A.equal(games.length,15);A.equal(games.filter(f=>rivals.has(f.home+'>'+f.away)).length,1);}
for(const id of n.v18401Arg.participants){const f=nr.filter(f=>f.home===id||f.away===id);A.equal(f.length,30);A.equal(f.filter(f=>f.home===id).length,15);A.equal(new Set(f.map(f=>f.home===id?f.away:f.home)).size,29);}
A(n.competitions.lib.directGroup.includes(m.periods.apertura.champion));A(n.competitions.lib.directGroup.includes(m.periods.clausura.champion));A(n.competitions.lib.directGroup.includes('t324'));
console.log('2027 ok',n.schedule.length);
console.log(JSON.stringify({fullCalendar2026:true,officialGroupMembership:true,officialInterzonalPairs:true,continentalChampionsReserved:true,bothZoneChampionships:true,annualTable:true,exactKnockoutBracket:true,balancedHomeAway:true,legacyCalendarPreserved:true,oldRepairDoesNotPollute:true,packedModelPreserved:true,announcedCalendar2027:true,noCalendarOverflow:true,calendar2026Stages:s.schedule.length,calendar2027Stages:n.schedule.length}));

"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
console.log('creating actual career fixture');
let s=E.createCareer({club:'t321',manager:'Regressao 18401',seed:18401,rosterData:{}});
console.log('created',s.teams.length,Object.keys(s.players).length,s.v18401Arg?.format,s.schedule.length);
const f=s.schedule.flatMap(d=>d.fixtures).find(f=>f?.home==='t321'&&f.v18401AR?.phase==='regular');
s.day=s.schedule.findIndex(d=>d.fixtures.includes(f));E.prepareStage(s);
const home=E.team(s,f.home),away=E.team(s,f.away);
let m=E.fastMatch(s,f,'league');const r=E.applyIntlResult(s,f,m);
console.log('regular',r.home,r.away);
A.equal(home.stats.p,1);A.equal(away.stats.p,1);
const p=s.v18401Arg.periods.apertura;A.equal(p.regularPlayed,1);A.equal(p.standings[f.home].p,1);
const sum=map=>Object.values(map||{}).reduce((a,r)=>a+r.goals,0);
A.equal(sum(p.scorerStats),r.home+r.away);A.equal(sum(s.competitionStats['league:arg:1']),r.home+r.away);
const stage=s.schedule.find(d=>d.v18401ARPlan?.period==='apertura'&&d.v18401ARPlan?.phase==='r16');
p.ties.r16=[{home:f.home,away:f.away,winner:null}];
const ko={id:'test-argentina-knockout',home:f.home,away:f.away,country:'arg',division:1,knockout:true,leg:1,legs:1,result:null,v18401AR:{period:'apertura',phase:'r16',tie:0}};
s.day=s.schedule.indexOf(stage);stage.fixtures.push(ko);stage.v18401ARPrepared=true;
const before=[JSON.stringify(home.stats),JSON.stringify(away.stats)];
m=E.fastMatch(s,ko,'league');const result=E.applyIntlResult(s,ko,m);
A.equal(JSON.stringify(home.stats),before[0]);A.equal(JSON.stringify(away.stats),before[1]);A([home.id,away.id].includes(p.ties.r16[0].winner));
A.equal(sum(p.scorerStats),r.home+r.away+result.home+result.away);
A.equal(sum(s.v18401Arg.annualScorerStats),r.home+r.away);
A.equal(sum(s.competitionStats['league:arg:1']),r.home+r.away+result.home+result.away);
A.equal(Object.keys(s.competitionStats).filter(x=>x.startsWith('league:arg:1:')).length,0);
const snapshot=E.v18401ARLiveSnapshot(s);A(!('annualScorerStats' in snapshot));A(!('scorerStats' in snapshot.periods.apertura));A.deepEqual(snapshot.periods.apertura.standings,p.standings);A.deepEqual(snapshot.periods.apertura.ties,p.ties);A.equal(sum(p.scorerStats),r.home+r.away+result.home+result.away);
console.log('KO',result.home,result.away,result.pens, 'winner',p.ties.r16[0].winner);
A.equal(E.auditLeagueRecord1893(s,f.home).changed,false);
console.log('real match scorer and league audit passed');

console.log(JSON.stringify({actualMatchEngine:true,actualKnockoutEngine:true,playoffsDoNotAddAnnualPoints:true,scorerBucketsNoDoubleCount:true,userLeagueAuditPreserved:true,compactWorkerSnapshot:true,fullFixturePlayers:Object.keys(s.players).length}));

"""
UI=r"""
window.__arg401={
 setup(){
  state={year:2026,seed:401,teams:WorldCatalog.clubs.filter(t=>!t.v18397Inactive).map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:'t321',userCoachId:'test',userEmployed:true,schedule:[],worldHistory:[],internationalHistory:[],cupWinners:{},cupRunners:{},news:[]};
  E.setupSeason(state);compCountry='arg';compDivision=1;
  const host=document.createElement('div');host.id='arg401-test';host.style.cssText='position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#281516;z-index:2147483647;';
  document.body.classList.add('v54-competitions-view');document.body.appendChild(host);render=()=>{host.innerHTML='<div class="v54-competitions-screen" style="flex:1;min-height:0"><div class="v54-competition-shell" style="flex:1;min-height:0">'+v54LeagueTable()+'</div></div>';v197EmbedCompetitionTabsDOM(host);v247DecorateCompetitionStandings(host);};render();
  return {year:state.year,groups:state.v18401Arg.groups.map(x=>x.length)};
 },
 final(){
  const P=state.v18401Arg.periods.apertura;
  P.champion='t321';P.runnerUp='t320';P.ties.final=[{home:'t321',away:'t320',winner:'t321',result:{home:2,away:1,pens:null}}];
  render();
 },
 current(){return v18401ARView;},
 historicLabels(){return [v18322CompLabel('league:arg:1:apertura'),v18322CompLabel('league:arg:1:clausura')];}
};
"""
def main():
    root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
    assert source.count('FUTBR_ARGENTINA_TOURNAMENTS_18401')==source.count('FUTBR_ARGENTINA_TOURNAMENTS_UI_18401')==1
    a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
    catalog=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
    engine=source[a:b];anchor='return {v18395Record,'
    assert engine.count(anchor)==1
    engine=engine.replace(anchor,'return {_record:v18401ARRecord,_prep:v18401ARPrepare,_repair:v100CoreEnsureLeagueSchedule,_pending:v100CorePendingLeagueFixtures,v18395Record,',1)
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(catalog,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;',encoding='utf8')
        (d/'argentina_format_18401.json').write_bytes(Path(__file__).with_name('argentina_format_18401.json').read_bytes())
        report={}
        for name,code in [('calendar',CALENDAR),('actual_match',MATCH)]:
            (d/'test.cjs').write_text(code,encoding='utf8')
            proc=subprocess.run(['node','--max-old-space-size=4096',str(d/'test.cjs')],capture_output=True,text=True,timeout=240,encoding='utf8')
            if proc.returncode:raise RuntimeError(name+': '+proc.stderr[-5000:]+'\n'+proc.stdout[-1500:])
            row=json.loads(proc.stdout.strip().splitlines()[-1]);report.update(row);print(name,json.dumps(row),flush=True)
    # CSP remains active. Use direct evaluate / locator waits, never eval polling.
    from playwright.sync_api import sync_playwright
    a=source.index('let state=null,saved=null');b=source.index('</script>',a);at=source.rfind('})();',a,b);assert at>=a
    html=source[:at]+UI+'\n'+source[at:]
    with sync_playwright() as pw:
        exe=None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('chromium-browser')
        browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage','--no-sandbox'],**({'executable_path':exe} if exe else {}))
        page=browser.new_page(viewport={'width':1366,'height':850});page.set_default_timeout(90000)
        def route(req):
            u=urlsplit(req.request.url)
            if u.hostname=='localhost' and req.request.resource_type=='document':req.fulfill(status=200,content_type='text/html; charset=utf-8',body=html);return
            if u.hostname=='localhost' and unquote(u.path).startswith('/assets/'):
                asset=(root/'src'/unquote(u.path).lstrip('/')).resolve()
                if asset.is_relative_to((root/'src/assets').resolve()) and asset.is_file():req.fulfill(path=str(asset),content_type=mimetypes.guess_type(asset)[0] or 'application/octet-stream');return
            req.abort()
        page.route('**/*',route)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)[:500]))
        try:
            page.goto('http://localhost:8401/',wait_until='domcontentloaded',timeout=180000)
            result=page.evaluate('()=>window.__arg401.setup()');assert result['groups']==[15,15],result
            host=page.locator('#arg401-test')
            assert host.locator('tbody tr').count()==30
            assert host.locator('.v18402-split-panel > .panel-head').is_visible()
            assert host.locator('.v216-mls-stage').count()==0
            assert 'Zona A' in host.inner_text() and 'Zona B' in host.inner_text()
            host.locator('[data-v18401-ar="clausura"]').click()
            assert page.evaluate('()=>window.__arg401.current()')=='clausura'
            assert host.locator('tbody tr').count()==30
            host.locator('[data-v18401-ar="annual"]').click()
            assert page.evaluate('()=>window.__arg401.current()')=='annual'
            assert host.locator('table').count()==1 and host.locator('tbody tr').count()==30
            assert '32 jogos por clube' in host.inner_text()
            host.locator('[data-v18401-ar="apertura"]').click()
            page.evaluate('()=>window.__arg401.final()')
            assert host.locator('.v216-mls-stage').count()==0
            host.locator('[data-v18402-phase="playoffs"]').click()
            assert host.locator('table').count()==0 and host.locator('.v222-tie').count()==15
            assert 'Campeão do Apertura:' in host.inner_text() and host.locator('.v222-final .v222-leg').all_inner_texts()==['2','1']
            host.locator('[data-v18402-phase="results"]').click()
            assert host.locator('.v18402-results').is_visible() and host.locator('table').count()==0
            host.locator('[data-v18402-phase="regular"]').click()
            assert host.locator('tbody tr').count()==30 and host.locator('.v216-mls-stage').count()==0
            assert page.evaluate('()=>window.__arg401.historicLabels()')==['Argentina · Apertura','Argentina · Clausura']
            report.update(actualLeagueRenderer=True,phaseButtonsClicked=True,annualTableUi=True,finalScoreUi=True,distinctHistoricalLabels=True)
        except Exception:
            print('BROWSER_ERRORS',errors[-12:],flush=True);raise
        finally:browser.close()
    report.update(ok=True,version='18.401.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
    (root/'argentina-tournaments-18401-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

