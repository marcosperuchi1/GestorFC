"""Actual post-round and offer-modal regression in Chromium; isolated squads."""
from pathlib import Path
from urllib.parse import urlsplit,unquote
import json,hashlib,sys,mimetypes,shutil
from playwright.sync_api import sync_playwright
from test_player_loans_18395 import CHECKS

def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 fixture=CHECKS[CHECKS.index('const roles='):CHECKS.index('const originalCount=')]
 hook=r'''
window.__loanRound396={
 setup(popup=true){
  closeModal();
  v548Session={username:'loan-fixture',userId:'loan-fixture',plan:'premium',serverValidated:true};
  '''+fixture+r'''
  state=s;state.vacation={active:false,paused:false};state.userCoachId='fixture-coach';
  state.coaches[state.userCoachId]={id:state.userCoachId,clubId:state.user,name:'Fixture'};
  v53Sim.active=false;v53Sim.starting=false;v53Sim.syncing=false;v53Sim.patching=false;v53Creating=false;
  view='squad';v622Settings().offerPopup=popup;
  this.own=id;this.other=a.roster.find(x=>s.players[x].pos==='MEI');
  this.packed=null;
  persist=()=>{this.packed=E.pack(state);};
  // Stub only the full-world roster renderer. Modal markup, game engine,
  // post-round handoff, and event dispatch are the actual shipped functions.
  render=()=>{document.getElementById('app').innerHTML='<div class="v553-squad-head">'+button('v18396-open-loan-offers','Empréstimos','secondary')+'</div>';};
  render();E.v18395List(state,this.own,'end',50);
  return this.snapshot();
 },
 seedPermanent(){
  E.player(state,this.other).listed=true;
  state.v622TransferOffers=[{id:'permanent-fixture',playerId:this.other,buyerId:'b',fee:100000,year:state.year,day:state.day,expiresDay:state.day+3,status:'pending',seen:false}];
 },
 advance(){
  const complete=state.day;state.day++;state.lastDay=complete;E.v18395Round(state,{type:'cup'});
  v552OpenSquadAfterRound(complete);return this.snapshot();
 },
 repeat(){v552OpenSquadAfterRound(state.lastDay);return this.snapshot();},
 reload(){
  if(!this.packed)throw Error('Seen flags were not saved');
  state=JSON.parse(this.packed).data;view='squad';render();return this.snapshot();
 },
 snapshot(){
  return {own:this.own,modal:modalKind,records:Object.values(state.v18395Loans||{}),offers:E.v18395Offers(state),
   shown:[...document.querySelectorAll('[data-v18396-loan-offer]')].map(el=>el.dataset.v18396LoanOffer),
   playerClub:E.player(state,this.own).clubId,contract:E.player(state,this.own).contract,
   listed:!!state.v18395LoanListings?.[this.own],permanent:state.v622TransferOffers||[],
   packed:this.packed?JSON.parse(this.packed).data.v18395LoanOffers||[]:[]};
 }
};
'''
 a=source.index('let state=null,saved=null');b=source.index('</script>',a);at=source.rfind('})();',a,b)
 assert 'FUTBR_LOAN_OFFER_ROUND_18396' in source and at>a
 html=source[:at]+hook+'\n'+source[at:]
 errors=[]
 with sync_playwright() as pw:
  executable=None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('chromium-browser')
  kwargs={'executable_path':executable} if executable else {}
  browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage','--no-sandbox'],**kwargs)
  page=browser.new_page(viewport={'width':1366,'height':768});page.set_default_timeout(15000)
  page.on('pageerror',lambda e:errors.append(str(e)[:500]))
  page.on('dialog',lambda d:d.dismiss())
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
  run=lambda js:page.evaluate('()=>window.__loanRound396.'+js)
  footer=page.locator('#modal-root .modal-footer [data-action="close"]')
  modal=page.locator('#modal-root')
  try:
   page.goto('http://localhost:8396/',wait_until='domcontentloaded',timeout=180000)
   page.wait_for_function('!!window.__loanRound396')
   run('setup()')
   first=run('advance()')
   assert first['modal']=='v18396-round-loan-offers' and len(first['offers'])==1 and len(first['shown'])==1,first
   original=first['offers'][0]
   assert original['seen'] and first['packed'][0]['id']==original['id'] and first['packed'][0]['seen']
   assert modal.get_by_text('Propostas de empréstimo recebidas').is_visible()
   assert modal.get_by_text('50% do salário',exact=True).is_visible()
   assert modal.get_by_text('Club '+original['clubId'],exact=True).is_visible()
   assert modal.get_by_text('Decidir depois',exact=True).is_visible()
   (root/'artifacts').mkdir(exist_ok=True)
   page.screenshot(path=str(root/'artifacts/loan-offers-round-18396.png'))
   footer.click()
   deferred=run('snapshot()')
   assert deferred['offers'][0]['id']==original['id'] and deferred['modal'] is None
   assert run('reload()')['offers'][0]['seen']
   assert run('repeat()')['modal'] is None
   page.wait_for_timeout(120)
   assert run('snapshot()')['modal'] is None
   second=run('advance()')
   assert second['modal']=='v18396-round-loan-offers' and len(second['offers'])==2 and len(second['shown'])==1,second
   new=next(o for o in second['offers'] if o['id']!=original['id'])
   assert second['shown']==[new['id']]
   page.locator('[data-action="v18396-reject-loan"]').click()
   rejected=run('snapshot()')
   assert rejected['listed'] and len(rejected['offers'])==1 and rejected['offers'][0]['id']==original['id']
   after=run('advance()')
   assert after['modal'] is None and len(after['offers'])==1
   page.locator('[data-action="v18396-open-loan-offers"]').click()
   assert run('snapshot()')['shown']==[original['id']]
   page.locator('[data-action="v18396-accept-loan"]').click()
   accepted=run('snapshot()')
   assert accepted['playerClub']==original['clubId'] and accepted['contract']==3 and not accepted['offers'] and len(accepted['records'])==1
   run('setup(false)')
   muted=run('advance()')
   assert muted['modal'] is None and len(muted['offers'])==1 and muted['offers'][0]['seen'] is False
   page.locator('[data-action="v18396-open-loan-offers"]').click()
   assert run('snapshot()')['offers'][0]['seen']
   footer.click()
   run('setup()');run('seedPermanent()')
   both=run('advance()')
   assert both['modal']=='transfer-offers' and both['permanent'][0]['seen'] and both['offers'][0]['seen'] is False,both
   assert modal.get_by_text('Propostas recebidas',exact=True).is_visible()
   footer.click()
   page.wait_for_function('()=>window.__loanRound396.snapshot().modal==="v18396-round-loan-offers"')
   assert run('snapshot()')['offers'][0]['seen']
   footer.click()
   page.wait_for_timeout(120)
   assert run('snapshot()')['modal'] is None
  except Exception:
   print('BROWSER_ERRORS',errors[-10:],flush=True);raise
  finally:browser.close()
 report={'ok':True,'version':'18.396.0','actualPostRoundHook':True,'originalTransferPriority':True,
   'offersBeforeNextFrame':True,'readFlagSurvivesPackedReload':True,'noRepeatedSeenOffer':True,
   'newOffersOnly':True,'acceptRejectThroughRealClicks':True,'decisionDeferredWithoutLoss':True,
   'manualInbox':True,'settingRespected':True,'fixtureOnlyNoRealSave':True,
   'sourceSha256':hashlib.sha256(source.encode()).hexdigest()}
 (root/'loan-offer-round-18396-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
