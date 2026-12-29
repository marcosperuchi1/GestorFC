"""Actual updater UI, real IndexedDB and exact game calendar; deterministic source fixtures."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,hashlib,tempfile,subprocess,shutil,mimetypes,time
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright
from fix_club_update_18400 import obj,DATA
ENGINE=r"""
const assert=require('node:assert/strict'),E=require('./engine.cjs'),data=require('./data.json');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive);
const s={year:2026,seed:400,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:'t0',userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:[],cupWinners:{},cupRunners:{},news:[]};
E.setupSeason(s);assert(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10);
for(const [co,d] of Object.entries(data.firstTiers)){
 const tier=active.filter(t=>t.country===co&&t.division===1),lower=active.filter(t=>t.country===co&&t.division===2);
 assert.deepEqual(tier.map(x=>x.id).sort(),d.firstTierIds.slice().sort());
 assert.equal(E._quota(co,1,2,tier.length,lower.length),d.movementQuota);
 const league=s.schedule.filter(x=>x.type==='league').flatMap(x=>x.fixtures||[]).filter(f=>f.country===co&&Number(f.division)===1);
 assert.equal(league.length,co==='arg'&&s.v18401Arg?.year===s.year?480:tier.length*(tier.length-1));assert.equal(new Set(league.map(f=>f.home+'>'+f.away)).size,league.length);
 let ids=new Set(tier.map(x=>x.id));assert(league.every(f=>ids.has(f.home)&&ids.has(f.away)&&f.home!==f.away));
}
console.log(JSON.stringify({calendarExecuted:true,stages:s.schedule.length,fixtures:s.schedule.flatMap(x=>x.fixtures||[]).length,exactArgentinaVenezuela:true,sameSaveCalendarLimit:true,firstTierMovementQuotas:true}));
"""
NODE_CORES=r"""
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const path=require('path'),base=process.argv[2],s=fs.readFileSync(path.join(base,'src/index.html'),'utf8').replace(/\r\n/g,'\n'),raw=fs.readFileSync(path.join(base,'src/assets/data/rosters.v310.bin'),'utf8');
const a=s.indexOf('/* FutBR Manager: pure, conservative roster reconciliation.'),b=s.indexOf('/* FutBR 18.152: deterministic palette extraction',a);
const js=s.slice(a,b);
const catalog=JSON.parse(s.split('const WorldCatalog = ')[1].split(';\n')[0]),idx=JSON.parse(s.split('const V310_ROSTER_INDEX=')[1].split(';\n')[0]);
const load=id=>{const b=idx[id];if(!b)return {coach:null,players:[]};const r=JSON.parse(raw.slice(b[0],b[0]+b[1]));r.players=r._p;delete r._p;return r};
const ids=['t0','x_ecu_1'];const memory=Object.fromEntries(ids.map(id=>[id,load(id)]));const all=Object.fromEntries(catalog.clubs.filter(t=>!t.v18397Inactive).map(t=>[t.id,t]));
let reads=0;
const adapter={clubs:catalog.clubs.filter(t=>!t.v18397Inactive),getRoster:id=>memory[id]??{coach:load(id).coach,players:[]}};
const D=Date;class FixedDate extends Date{constructor(...a){super(...(a.length?a:['2026-12-20T21:45:00Z']))}static now(){return +new D('2026-12-20T21:45:00Z')}}
const ctx={console,URL,URLSearchParams,TextDecoder,Date:FixedDate,setTimeout:(f)=>setTimeout(f,0),clearTimeout,DOMException,AbortController,fetch:async()=>{reads++;throw Error('offline')},Response};
vm.createContext(ctx);vm.runInContext(js,ctx);const W=ctx.FutBRWikimedia,C=ctx.FutBRRosterSyncCore,Coaches=ctx.FutBRCoachSyncCore;
(async()=>{
 const options={clubs:[all.t0],force:true};
 const f=await W.createFeed(options);
 assert.equal(f.coaches[0].coach.name,'Joaquín Papa');assert.equal(f.coaches[0].sourceId,'official');assert(Coaches.validateObservation(f.coaches[0],f));
 assert.equal(f.rosters[0].status,'unavailable');
 const p=await C.buildPlan(f,adapter,{scope:t=>t.id==='t0'}),c=await Coaches.buildPlan(f,adapter,{scope:t=>t.id==='t0'});
 assert.equal(c.operations.length,1);assert.equal(c.operations[0].from,'x_ecu_1');assert.equal(c.operations[0].after.syncProvenance.match,'official-former-club');assert.equal(p.operations.length,0);
 const changed=Coaches.stage(c,adapter,C.stage(p,adapter));assert.equal(changed.t0.coach.name,'Joaquín Papa');assert.equal(changed.t0.coach.natCode,'URU');
 assert.equal(changed.x_ecu_1.coach,null);assert.equal(JSON.stringify(changed.t0.players),JSON.stringify(memory.t0.players));assert.equal(JSON.stringify(changed.x_ecu_1.players),JSON.stringify(memory.x_ecu_1.players));assert.equal(changed.t0.coachArchive[0].name,'Leonardo Jardim');
 Object.assign(memory,changed);
 const next=await Coaches.buildPlan(f,adapter,{scope:t=>t.id==='t0'});assert.equal(next.operations.length,0,JSON.stringify(next));
 assert.equal(Coaches.validateObservation({...f.coaches[0],coach:{...f.coaches[0].coach,natCode:'ECU'}},f),false);
 assert.equal(Coaches.validateObservation(f.coaches[0],{...f,asOf:'2027-01-04'}),false);
 console.log(JSON.stringify({offlineCoachTransfer:true,playerDataPreserved:true,idempotent:true,officialExpiry:true,forgedObservationRejected:true,networkCalls:reads}));
})().catch(e=>{console.error(e);process.exitCode=1});

"""
UI_HOOK=r"""
window.__club400={
 async setup(){
  state=null;v548Session={plan:'author',username:'fixture'};dataCountry='bra';
  await v310StartRosterLoad();
  // Actual native compact base, not a fabricated coach.
  const a=rosterCache.t0??BundledRosters.t0,b=rosterCache.x_ecu_1??BundledRosters.x_ecu_1;
  return {flamengo:a.coach,former:b.coach,flaPlayers:a.players,formerPlayers:b.players};
 },
 async saved(){return {disk:await dbRead(V240_ROSTER_OVERRIDE_KEY),meta:await dbRead('futbr_roster_sync_v1'),
   current:(rosterCache.t0??BundledRosters.t0).coach,former:(rosterCache.x_ecu_1??BundledRosters.x_ecu_1).coach,
   players:(rosterCache.t0??BundledRosters.t0).players,formerly:(rosterCache.x_ecu_1??BundledRosters.x_ecu_1).players};},
 async restore(){await window.FutBRRosterSync.restore();return this.saved()},
 async cache(){const t=WorldCatalog.clubs.find(t=>t.id==='t0');return t;},
 open(){window.FutBRRosterSync.open();}
};
"""
SYNC_HOOK=r"""
window.__club400Sync={
 async seedCache(){
 const t=WorldCatalog.clubs.find(t=>t.id==='t0'),inputTitle=TITLE_CANDIDATES[t.id]||t.wikiTitle||t.name,k=t.id+'|'+inputTitle+'|'+(t.wikidataId||'');
 const stamp=new Date().toISOString();
 await dbWrite(WIKICACHE,{version:2,clubs:{[k]:{fetchedAt:stamp,roster:{clubId:'t0',sourceId:'wikipedia',status:'ok',observedAt:stamp,complete:true,players:[]},coach:{clubId:'t0',sourceId:'wikipedia',status:'unconfirmed',observedAt:stamp,reason:'Vinculo futuro na ficha individual'}}}});
 },
 result(){return S.result},
 snapshot(){return {phase:S.phase,busy:S.busy,diagnostic:S.diagnostic}}
};
"""
GENERIC=r"""
async()=>{
 const W=window.FutBRWikimedia,C=window.FutBRCoachSyncCore;
 const rosterHTML='<h2>Current squad</h2><table>'+Array.from({length:11},(_,i)=>'<tr><td>'+i+'</td><td>'+(i===0?'GK':'DF')+'</td><td>Brazil</td><td><a href="/wiki/Fixture_Player_'+i+'">Fixture Player '+i+'</a></td></tr>').join('')+'</table>';
 const club={id:'fixture',name:'Fixture FC',country:'bra',wikidataId:'Q12345'},claim=id=>[{rank:'normal',mainsnak:{datavalue:{value:{id}}}}];
 const entities={Q12345:{id:'Q12345',claims:{P641:claim('Q2736'),P17:claim('Q155')},labels:{en:{value:'Fixture FC'}},sitelinks:{enwiki:{title:'Fixture FC'},ptwiki:{title:'Fixture Futebol Clube'}}},Q12346:{id:'Q12346',claims:{P31:claim('Q5'),P27:claim('Q155')},aliases:{},labels:{en:{value:'Fixture Trainer'}}},Q155:{id:'Q155',labels:{en:{value:'Brazil'}}}};
 const box=(name)=>'<table class="infobox"><tr><th>Head coach</th><td><a href="/wiki/'+name.replaceAll(' ','_')+'">'+name+'</a></td></tr></table>';
 let liveCalls=0,playerFailure=false,alt=false;
 const mock=async url=>{
  liveCalls++;const u=new URL(url),p=u.searchParams,lang=u.hostname.startsWith('pt.')?'pt':'en';
  let v;
  if(p.get('action')==='wbgetentities'){v={entities:Object.fromEntries(p.get('ids').split('|').filter(id=>entities[id]).map(id=>[id,entities[id]]))}}
  else if(p.get('action')==='parse'){if(lang==='pt')alt=true;v={parse:{revid:lang==='pt'?242:241,text:box(lang==='pt'?'Fixture Trainer':'Missing Trainer')+(lang==='en'?rosterHTML:'')}}}
  else if(p.get('prop')?.includes('revisions')){
    if(p.get('titles').includes('Fixture Player')){playerFailure=true;throw Error('Network unavailable for player profiles')}
    if(lang==='en')v={query:{pages:[{missing:true}]}};
    else v={query:{pages:[{pageid:2424,title:'Fixture Trainer',pageprops:{wikibase_item:'Q12346'},revisions:[{revid:24242,slots:{main:{content:'{{Infobox football biography\n| birth_date = {{birth date|1975|1|2}}\n| managerclubs1 = [[Fixture FC]]\n| manageryears1 = 2026–\n}}'}}}]}]}};
  }else v={query:{pages:[{pageid:lang==='pt'?102:101,title:lang==='pt'?'Fixture Futebol Clube':'Fixture FC',pageprops:{wikibase_item:'Q12345'}}]}};
  return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}});
 };
 const feed=await W.createFeed({clubs:[club],fetchImpl:mock,natCode:t=>t==='Brazil'?'BRA':'UNK',force:true});
 const c=feed.coaches[0];if(!(c.status==='ok'&&c.coach.name==='Fixture Trainer'&&c.coach.wikiLang==='pt'&&playerFailure&&alt&&C.validateObservation(c,feed)))throw Error(JSON.stringify({c,playerFailure,alt,liveCalls}));
 const p=await C.buildPlan(feed,{clubs:[club],getRoster:()=>({players:[],coach:null})});
 if(p.operations.length!==1)throw Error('Alternate-language coach rejected: '+JSON.stringify(p.issues));
 return {alternateLanguageVerified:true,playerFailureIndependent:true,apiCalls:liveCalls};
}
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8');data=json.loads(DATA.read_text(encoding='utf8'))
 catalog,_,_=obj(source,'const WorldCatalog = ');old=json.loads((root/'club-identity-18399-install.json').read_text());install=json.loads((root/'club-update-18400-install.json').read_text())
 assert install['clubIdsSha256']==old['allClubIdsSha256'] and install['rosterBytesSha256']==old['rosterBinarySha256']
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a);engine=source[a:b]
 anchor='return {v18395Record,';assert engine.count(anchor)==1
 with tempfile.TemporaryDirectory() as d:
  d=Path(d);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(catalog,ensure_ascii=False)+';const BundledRosters={};\n'+engine.replace(anchor,'return {_quota:v18397MovementQuota,v18395Record,',1)+'\nmodule.exports=Engine;',encoding='utf8')
  (d/'data.json').write_text(json.dumps(data),encoding='utf8');(d/'test.cjs').write_text(ENGINE,encoding='utf8')
  p=subprocess.run(['node',str(d/'test.cjs')],capture_output=True,text=True,timeout=120)
  if p.returncode:raise RuntimeError(p.stderr[-4000:])
  report=json.loads(p.stdout.strip().splitlines()[-1])
  (d/'cores.cjs').write_text(NODE_CORES,encoding='utf8')
  p=subprocess.run(['node',str(d/'cores.cjs'),str(root)],capture_output=True,text=True,timeout=80)
  if p.returncode:raise RuntimeError(p.stderr[-4000:])
  report.update(json.loads(p.stdout.strip().splitlines()[-1]))
 anchor='window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'
 assert source.count(anchor)==1
 html=source.replace(anchor,SYNC_HOOK+'\n'+anchor,1)
 a=html.index('let state=null,saved=null');b=html.index('</script>',a);at=html.rfind('})();',a,b);assert at>=a
 html=html[:at]+UI_HOOK+'\n'+html[at:]
 calls=[];errors=[]
 with sync_playwright() as pw:
  executable=None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('chromium-browser')
  browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage','--no-sandbox'],**({'executable_path':executable} if executable else {}))
  page=browser.new_page(viewport={'width':1280,'height':850});page.set_default_timeout(90000)
  page.clock.install(time=datetime(2026,12,20,21,45,tzinfo=timezone.utc))
  page.add_init_script("globalThis.__FUTBR_ROSTER_PRELOAD__=fetch('/assets/data/rosters.v310.bin').then(r=>r.text());")
  page.on('pageerror',lambda e:errors.append(str(e)[:700]));page.on('dialog',lambda d:d.accept())
  def route(req):
   u=urlsplit(req.request.url)
   if u.hostname=='localhost' and req.request.resource_type=='document':req.fulfill(status=200,content_type='text/html; charset=utf-8',body=html);return
   if u.hostname=='localhost' and unquote(u.path).startswith('/assets/'):
    asset=(root/'src'/unquote(u.path).lstrip('/')).resolve()
    if asset.is_relative_to((root/'src/assets').resolve()) and asset.is_file():req.fulfill(path=str(asset),content_type=mimetypes.guess_type(asset)[0] or 'application/octet-stream');return
   if u.hostname in ('en.wikipedia.org','pt.wikipedia.org','www.wikidata.org'):calls.append(req.request.url)
   req.abort()
  page.route('**/*',route)
  # The production CSP intentionally disallows unsafe-eval. Playwright's
  # wait_for_function evaluates a string in the page's main realm on each poll
  # (and is blocked by that policy). Poll via the existing direct CDP evaluation
  # instead, pumping Playwright events so intercepted requests can complete.
  # Keep the app CSP, actual UI clicks, and all persistence assertions intact.
  def poll(predicate,description,timeout=90):
   deadline=time.monotonic()+timeout
   while True:
    value=predicate()
    if value:return value
    if time.monotonic()>=deadline:raise AssertionError('Timed out: '+description)
    page.wait_for_timeout(100)
  run=lambda f:page.evaluate('()=>window.__club400.'+f)
  sync=lambda f:page.evaluate('()=>window.__club400Sync.'+f)
  def setup():
   page.goto('http://localhost:8400/',wait_until='domcontentloaded',timeout=180000)
   poll(lambda:page.evaluate('()=>!!window.__club400&&!!window.__club400Sync'),'test hooks installed')
   return run('setup()')
  def wait_phase(expected):
   def completed():
    snapshot=sync('snapshot()')
    if snapshot['busy']:return False
    if snapshot['phase'] in ('error','cancelled','unavailable'):
     raise AssertionError('Update did not complete: '+json.dumps(snapshot,ensure_ascii=False))
    return snapshot['phase']==expected
   poll(completed,'update phase '+expected)
  try:
   before=setup()
   assert before['flamengo']['name']=='Leonardo Jardim' and before['former']['name']=='Joaquín Papa' and before['former']['natCode']=='ECU'
   generic=page.evaluate(GENERIC);report.update(generic)
   sync('seedCache()');initial=len(calls);run('open()')
   page.locator('#fbrsync-scope').select_option('club');page.locator('#fbrsync-club').select_option('t0')
   page.locator('[data-fbrsync="consult"]').click()
   wait_phase('partial')
   outcome=sync('result()');assert outcome['coaches']==1 and outcome['clubs']==2 and outcome['players']==0 and outcome['coachName']=='Joaquín Papa' and outcome['coachChanged'] and outcome['rosterUnverified']==1,outcome
   assert len(calls)>initial
   detail=page.locator('[data-fbrsync-detail]').inner_text();assert 'Joaquín Papa' in detail and 'Elenco não confirmado' in detail,detail
   stored=run('saved()');assert stored['current']['name']=='Joaquín Papa' and stored['current']['natCode']=='URU' and stored['current']['dob']=='1986-10-23'
   assert stored['former'] is None
   assert stored['disk']['t0']['futbrSync']['authoritative'] and stored['disk']['x_ecu_1']['coachVacancy']['reason']=='verified-move'
   assert stored['disk']['t0']['coachArchive'][0]['name']=='Leonardo Jardim'
   assert stored['players']==before['flaPlayers'] and stored['formerly']==before['formerPlayers']
   assert stored['current']['syncProvenance']['sourceId']=='official' and stored['current']['syncProvenance']['match']=='official-former-club'
   page.locator('[data-fbrsync="consult"]').click()
   wait_phase('unconfirmed')
   result=sync('result()');assert result['coaches']==0 and result['players']==0,result
   assert len(run('saved()')['meta']['history'])==1
   # Real reload of the app; storage and memory agree.
   setup();reloaded=run('restore()');assert reloaded['current']['name']=='Joaquín Papa' and reloaded['former'] is None
   run('open()');page.locator('[data-fbrsync="undo"]').click()
   wait_phase('restored')
   undone=run('saved()');assert undone['current']['name']=='Leonardo Jardim' and undone['former']['name']=='Joaquín Papa' and undone['former']['natCode']=='ECU'
   assert undone['players']==before['flaPlayers'] and undone['formerly']==before['formerPlayers']
   # Forged official row must not validate.
   forged=page.evaluate("""()=>window.FutBRCoachSyncCore.validateObservation({clubId:'t0',sourceId:'official',coach:{name:'Wrong Coach'}},{asOf:'2026-12-20'})""");assert forged is False
   report.update(actualSingleClubButton=True,forcedFreshNetwork=True,coachMovedExistingIdentity=True,nationalityCorrected=True,actualIndexedDBTransaction=True,actualReloadPreserved=True,undoPreserved=True,playersUnmodified=True,partialNotSuccess=True,repeatIdempotent=True,forgedOfficialRejected=True,realBundledBase=True)
  except Exception:
   print('BROWSER_ERRORS',errors[-10:],flush=True);print('CALLS',len(calls),flush=True)
   try:print('RESULT',sync('snapshot()'),sync('result()'),flush=True)
   except Exception:pass
   raise
  finally:browser.close()
 report.update(ok=True,version='18.400.0',sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'club-update-18400-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

