"""Browser regression of original click dispatch and new loan dialogs.
Uses actual engine/UI closures, small synthetic squads and no remote account.
Persistence is tested separately by the Engine test; no live save is written.
"""
from pathlib import Path
from urllib.parse import urlsplit,unquote
import json,hashlib,sys,mimetypes,shutil
from playwright.sync_api import sync_playwright
from test_player_loans_18395 import CHECKS

def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 fixture=CHECKS[CHECKS.index('const roles='):CHECKS.index('const originalCount=')]
 hook=r'''
window.__loanUI18395={
 setup(){
  v548Session={username:'loan-fixture',userId:'loan-fixture',plan:'premium',serverValidated:true};
  '''+fixture+r'''
  state=s;state.vacation={active:false,paused:false};state.userCoachId='fixture-coach';
  state.coaches[state.userCoachId]={id:state.userCoachId,clubId:state.user,name:'Fixture'};
  v53Sim.active=false;v53Sim.starting=false;v53Sim.syncing=false;v53Sim.patching=false;v53Creating=false;
  persist=()=>{};render=()=>document.getElementById('app');
  this.own=id;this.external=b.roster.find(id=>s.players[id].pos==='MEI');
  document.getElementById('app').innerHTML='<button data-action="v18395-manager">Meus empréstimos</button>'+button('v18395-list','Anunciar atleta','secondary','data-player="'+this.own+'"')+button('v18395-request','Negociar outro atleta','secondary','data-player="'+this.external+'"');
  return this.snapshot();
 },
 advance(){state.day++;E.v18395Round(state,{type:'cup'});v18395LoanManager();},
 snapshot(){return {own:this.own,external:this.external,records:Object.values(state.v18395Loans||{}),offers:E.v18395Offers(state),listings:Object.keys(state.v18395LoanListings||{}),clubs:state.teams.map(t=>({id:t.id,roster:t.roster.slice()}))};},
 fixtureProfile(id){return showPlayer(id);}
};
'''
 a=source.index('let state=null,saved=null');b=source.index('</script>',a);at=source.rfind('})();',a,b)
 assert 'FUTBR_PLAYER_LOANS_UI_18395' in source and at>a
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
  try:
   page.goto('http://localhost:8395/',wait_until='domcontentloaded',timeout=180000)
   page.wait_for_function('!!window.__loanUI18395')
   initial=page.evaluate('()=>window.__loanUI18395.setup()')
   page.locator('[data-action="v18395-manager"]').click()
   assert page.locator('#modal-root').get_by_text('Nenhum empréstimo ativo.').is_visible()
   page.locator('#modal-root .modal-footer [data-action="close"]').click()
   page.locator('[data-action="v18395-list"]').click()
   page.locator('#v18395-term').select_option('end');page.locator('#v18395-share').select_option('50')
   page.locator('[data-action="v18395-list-confirm"]').click()
   assert initial['own'] in page.evaluate('()=>window.__loanUI18395.snapshot().listings')
   page.evaluate('()=>window.__loanUI18395.advance()')
   page.locator('[data-action="v18395-accept"]').click()
   snapshot=page.evaluate('()=>window.__loanUI18395.snapshot()')
   assert snapshot['records'][0]['ownerId']=='a' and snapshot['records'][0]['share']==50
   assert snapshot['records'][0]['playerId']==initial['own']
   page.locator('#modal-root .modal-footer [data-action="close"]').click()
   page.locator('[data-action="v18395-request"]').click()
   page.locator('#v18395-share').select_option('100')
   page.locator('[data-action="v18395-request-confirm"]').click()
   snapshot=page.evaluate('()=>window.__loanUI18395.snapshot()')
   assert len(snapshot['records'])==2 and any(r['playerId']==initial['external'] and r['clubId']=='a' for r in snapshot['records'])
   assert page.locator('#modal-root').get_by_text('Empréstimos ativos (2)').is_visible()
   page.set_viewport_size({'width':900,'height':650})
   assert page.locator('#modal-root .modal-body').is_visible()
   (root/'artifacts').mkdir(exist_ok=True)
   page.screenshot(path=str(root/'artifacts/player-loans-18395.png'))
  except Exception:
   print('BROWSER_ERRORS',errors[-10:],flush=True);raise
  finally:browser.close()
 report={'ok':True,'version':'18.395.0','originalClickDispatch':True,'loanTermAndSalaryControls':True,'listingAcceptance':True,'borrowing':True,'activeManagerRendered':True,'smallWindow':True,'fixtureOnlyNoRealSave':True,'sourceSha256':hashlib.sha256(source.encode()).hexdigest()}
 (root/'player-loans-ui-18395-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
