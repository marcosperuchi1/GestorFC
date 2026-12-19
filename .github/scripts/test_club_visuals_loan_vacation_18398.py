"""Actual engine and Chromium UI regressions with deterministic match/worker fixtures."""
from pathlib import Path
import json,sys,hashlib,shutil,mimetypes,subprocess,tempfile,zlib,struct
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright
from test_player_loans_18395 import CHECKS
HERE=Path(__file__).resolve().parent
FIXTURE=CHECKS[CHECKS.index('const roles='):CHECKS.index('const originalCount=')]
ENGINE_HOOK=r'''return {_v18398TestAdvance(fn){advanceDay=fn;advanceDayAsync=async (s)=>fn(s);},v18395Record,'''
ENGINE_TEST=r'''
const assert=require('node:assert/strict'),E=require('./engine.cjs');
'''+FIXTURE+r'''
(async()=>{
s.userCoachId='coach';s.coaches.coach={id:'coach',name:'Coach',clubId:'a'};
E.managerSettings18371(s,{offerPopup:true,revision18371:1});
const step=w=>{w.day++;E.v18395Round(w,{type:'cup'});return {type:'cup'};};
E._v18398TestAdvance(step);
function begin(n=8){s.vacation={active:true,paused:false,remaining:n,completed:0,reason:''};}
E.v18395List(s,id,'end',50);begin();
await E.vacationStepAsync(s);
assert(s.vacation.paused&&!s.vacation.active&&s.vacation.remaining===7);
assert.match(s.vacation.reason,/empréstimo/);
const o1=E.v18395Offers(s)[0];assert(o1&&!o1.seen);
o1.seen=true;begin();await E.vacationStepAsync(s);
const o2=E.v18395Offers(s).find(o=>o.id!==o1.id);
assert(o2&&!o2.seen&&s.vacation.paused&&!s.vacation.active);
o2.seen=true;begin();await E.vacationStepAsync(s);
assert(s.vacation.active&&!s.vacation.paused,'Previously displayed proposals cannot repeatedly interrupt vacation');
const debt=E.team(s,o1.clubId),valid=E.team(s,o2.clubId);
debt.balance=1999;valid.balance=2000;
assert.equal(o1.share,50);assert.equal(p.wage,1000);
assert.deepEqual(E.v18395Offers(s).map(o=>o.id),[o2.id]);
assert.deepEqual(s.v18395LoanOffers.map(o=>o.id),[o2.id]);
assert.throws(()=>E.v18395Accept(s,o1.id),/venceu/);
assert.equal(E.v18395Offers(s).length,1);
const rec=E.v18395Accept(s,o2.id);assert.equal(rec.clubId,valid.id);assert.equal(p.clubId,valid.id);
assert.equal(s.v18395LoanOffers.length,0);
E.v18395Return(s,id);debt.balance=valid.balance=1e8;
const list=E.v18395List(s,id,'end',50);
E.managerSettings18371(s,{offerPopup:false,revision18371:2});begin();
E.vacationStep(s);assert(s.vacation.active&&!s.vacation.paused);
assert(E.v18395Offers(s).some(o=>!o.seen));
E.managerSettings18371(s,{offerPopup:true,revision18371:3});
E.vacationStep(s);assert(s.vacation.paused&&!s.vacation.active);
for(const o of E.v18395Offers(s))E.team(s,o.clubId).balance=0;
begin();await E.vacationStepAsync(s);assert(s.vacation.active&&!E.v18395Offers(s).length);
s.userEmployed=false;begin();await E.vacationStepAsync(s);assert(!s.vacation.active&&!E.v18395Offers(s).length);
console.log(JSON.stringify({ok:true,actualVacationEngine:true,affordabilityBoundary:true,prunesInsolvent:true,acceptValidRemaining:true,seenDoesNotInterrupt:true,settingsRespected:true,syncAndAsync:true,dismissalPreserved:true}));
})().catch(e=>{console.error(e);process.exit(1)});
'''
# This stub replaces only the heavy native worker run, not its caller's new
# return-to-squad hook, nor the engine or original loan/modal event handlers.
BROWSER_WORKER=r'''
runVacation=async function(){
 const w=state,day=w.day;
 v53Sim.active=true;v53Sim.syncing=true;
 await E.vacationStepAsync(w);
 window.__visual398.beforeHandoff={modal:modalKind,seen:E.v18395Offers(w).map(o=>o.seen),day:w.day};
 await new Promise(r=>setTimeout(r,0));
 state=JSON.parse(E.pack(w)).data;
 v53Sim.active=false;v53Sim.syncing=false;v53Sim.starting=false;v53Sim.patching=false;
};
'''
BROWSER_HOOK=r'''
window.__visual398={
 setup(popup=true){
  closeModal();
  v548Session={username:'loan-fixture',userId:'loan-fixture',plan:'premium',serverValidated:true};
  '''+FIXTURE+r'''
  state=s;state.vacation={active:false,paused:false};state.userCoachId='fixture-coach';
  state.coaches[state.userCoachId]={id:state.userCoachId,clubId:state.user,name:'Fixture'};
  v53Sim.active=false;v53Sim.starting=false;v53Sim.syncing=false;v53Sim.patching=false;v53Creating=false;
  view='squad';v622Settings().offerPopup=popup;
  this.own=id;this.other=a.roster.find(x=>s.players[x].pos==='MEI');this.packed=null;
  persist=()=>{this.packed=E.pack(state);};
  render=()=>{document.getElementById('app').innerHTML='<div class="v553-squad-head">'+button('v18396-open-loan-offers','Empréstimos','secondary')+'</div>';};
  render();E.v18395List(state,this.own,'end',50);
  E._v18398TestAdvance(w=>{w.day++;E.v18395Round(w,{type:'cup'});return {type:'cup'};});
  return this.snapshot();
 },
 async vacation(){
  view='vacation';state.vacation={active:true,paused:false,remaining:20,completed:0,reason:''};
  await runVacation();return this.snapshot();
 },
 cash(id,amount){E.team(state,id).balance=amount;},
 manualInbox(){v18395LoanManager();return this.snapshot();},
 snapshot(){
  return {modal:modalKind,view,day:state.day,vacation:state.vacation,records:Object.values(state.v18395Loans||{}),offers:E.v18395Offers(state),
   raw:state.v18395LoanOffers,shown:[...document.querySelectorAll('[data-v18396-loan-offer]')].map(el=>el.dataset.v18396LoanOffer),
   playerClub:E.player(state,this.own).clubId,packed:this.packed?JSON.parse(this.packed).data.v18395LoanOffers||[]:[],before:this.beforeHandoff};
 },
 async visuals(){
  const ids=Object.keys(v18397SeasonCrests),out=[];
  for(const id of ids){
   const t=WorldCatalog.clubs.find(t=>t.id===id),old={...t,color:'#56738b',clubPalette:['#56738b','#202731','#f0f2ed'],clubPalette1864:['#56738b','#202731','#f0f2ed']};
   const original=v51Colors(t),legacy=v51Colors(old);v51NormalizeTeamColor(old);
   const img=new Image();img.src=v4CrestURL(t);await img.decode();
   out.push({id,original,legacy,normalized:old.color,style:v514ClubStyle(old),url:img.getAttribute('src'),width:img.naturalWidth});
  }
  const t=WorldCatalog.clubs.find(t=>t.id===ids[0]);const id=t.id,cache=v4CrestCache[id];
  v4CrestCache[id]={data:'data:image/png;base64,OLD-AUTO',autoDownloaded:true};
  const fixed=v4CrestURL(t);v4CrestCache[id]={data:'data:image/png;base64,MANUAL',manual:true};
  const manual=v4CrestURL(t);
  if(cache)v4CrestCache[id]=cache;else delete v4CrestCache[id];
  const custom={...t,manualPalette18152:['#224466','#ffeecc','#881122']};
  return {out,fixed,manual,manualColors:v51Colors(custom)};
 }
};
'''

def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 palettes=json.loads((HERE/'club_palettes_18398.json').read_text());assert len(palettes)==60
 catalog=json.loads(source.split('const WorldCatalog = ',1)[1].split(';\n',1)[0])
 badges=json.JSONDecoder().raw_decode(source.split('v18397SeasonCrests=',1)[1])[0]
 assert set(badges)==set(palettes)
 for id,r in badges.items():
  t=next(t for t in catalog['clubs'] if t['id']==id);assert t['clubPalette']==palettes[id] and t['color']==palettes[id][0]
  raw=(root/'src'/r['url']).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256']
  if r.get('v18398Transparent'):assert raw[24:26]==b'\x08\x06'
 assert sum(bool(r.get('v18398Transparent')) for r in badges.values())==38
 assert 'await E.vacationStepAsync(world,progress)' in source and 'if(!world.vacation?.active||world.seasonDone||pause)break;' in source
 anchor='return {v18395Record,';assert source.count(anchor)==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 with tempfile.TemporaryDirectory() as d:
  d=Path(d);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(catalog,ensure_ascii=False)+';const BundledRosters={};\n'+source[a:b].replace(anchor,ENGINE_HOOK,1)+'\nmodule.exports=Engine;',encoding='utf8')
  (d/'test.cjs').write_text(ENGINE_TEST,encoding='utf8')
  proc=subprocess.run(['node',str(d/'test.cjs')],capture_output=True,text=True,timeout=60)
  if proc.returncode:raise RuntimeError(proc.stderr[-5000:])
  engine=json.loads(proc.stdout.strip().splitlines()[-1])
 html=source.replace(anchor,ENGINE_HOOK,1)
 a=html.index('/* FUTBR_CLUB_VISUALS_LOAN_VACATION_UI_18398 */')
 html=html[:a]+BROWSER_WORKER+'\n'+html[a:]
 a=html.index('let state=null,saved=null');b=html.index('</script>',a);at=html.rfind('})();',a,b)
 html=html[:at]+BROWSER_HOOK+'\n'+html[at:]
 errors=[]
 with sync_playwright() as pw:
  executable=None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('chromium-browser')
  kw={'executable_path':executable} if executable else {}
  browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage','--no-sandbox'],**kw)
  page=browser.new_page(viewport={'width':1366,'height':768});page.set_default_timeout(20000)
  page.on('pageerror',lambda e:errors.append(str(e)[:500]));page.on('dialog',lambda d:d.dismiss())
  def route(req):
   u=urlsplit(req.request.url)
   if u.hostname=='localhost' and req.request.resource_type=='document':
    req.fulfill(status=200,content_type='text/html; charset=utf-8',body=html);return
   if u.hostname=='localhost' and unquote(u.path).startswith('/assets/'):
    asset=(root/'src'/unquote(u.path).lstrip('/')).resolve()
    if asset.is_relative_to((root/'src/assets').resolve()) and asset.is_file():
     req.fulfill(path=str(asset),content_type=mimetypes.guess_type(asset)[0] or 'application/octet-stream');return
   req.abort()
  page.route('**/*',route)
  run=lambda js:page.evaluate('()=>window.__visual398.'+js)
  footer=page.locator('#modal-root .modal-footer [data-action="close"]')
  try:
   page.goto('http://localhost:8398/',wait_until='domcontentloaded',timeout=180000)
   page.wait_for_function('!!window.__visual398')
   visual=run('visuals()')
   assert len(visual['out'])==60
   for row in visual['out']:
    p=palettes[row['id']]
    assert row['original']==row['legacy']==p and row['normalized']==p[0] and row['width']>=32,row
    assert '--v514-club-a:'+p[0] in row['style'] and row['url']==badges[row['id']]['url'],row
   assert visual['fixed']==badges[visual['out'][0]['id']]['url']
   assert visual['manual']=='data:image/png;base64,MANUAL' and visual['manualColors']==['#224466','#ffeecc','#881122']
   run('setup()')
   first=run('vacation()')
   assert first['view']=='squad' and first['modal']=='v18396-round-loan-offers',first
   assert first['vacation']['paused'] and not first['vacation']['active'] and first['vacation']['remaining']==19
   assert first['before']['modal'] is None and first['before']['seen']==[False]
   o1=first['offers'][0];assert o1['seen'] and first['packed'][0]['seen']
   footer.click();assert run('snapshot()')['modal'] is None
   second=run('vacation()')
   assert len(second['offers'])==2 and len(second['shown'])==1 and second['modal']=='v18396-round-loan-offers',second
   o2=next(o for o in second['offers'] if o['id']!=o1['id'])
   run('cash('+json.dumps(o2['clubId'])+',0)')
   page.locator('[data-action="v18396-accept-loan"]').click()
   removed=run('snapshot()')
   assert removed['modal'] is None and [o['id'] for o in removed['offers']]==[o1['id']] and not removed['records'],removed
   run('manualInbox()')
   assert page.locator('[data-action="v18395-accept"]').count()==1
   page.locator('[data-action="v18395-accept"]').click()
   accepted=run('snapshot()');assert accepted['playerClub']==o1['clubId'] and len(accepted['records'])==1 and not accepted['offers']
   run('setup(false)')
   muted=run('vacation()')
   assert muted['modal'] is None and muted['offers'][0]['seen'] is False and muted['vacation']['active']
   (root/'artifacts').mkdir(exist_ok=True)
   run('setup()');run('vacation()')
   page.screenshot(path=str(root/'artifacts/loan-vacation-18398.png'))
  except Exception:
   print('BROWSER_ERRORS',errors[-10:],flush=True);raise
  finally:browser.close()
 report={**engine,'version':'18.398.0','all60Palettes':True,'legacyPaletteRepair':True,'manualOverridesPreserved':True,'all60OfflineCrestsDecoded':True,'transparentCrests':38,
  'actualReturnHook':True,'onlyAfterFullReturn':True,'staleCardRemovedOnClick':True,'validOfferAcceptedThroughRealClick':True,
  'seenPersisted':True,'workerStopConditionVerified':True,'fixtureOnlyNoRealSave':True,
  'sourceSha256':hashlib.sha256(source.encode()).hexdigest()}
 (root/'club-visuals-loan-vacation-18398-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
