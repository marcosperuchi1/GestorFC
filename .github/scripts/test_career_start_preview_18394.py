"""Browser regression on the real packaged game and its original DOM handlers.

Only a transient in-memory HTML copy exposes the UI entry for an isolated test.
The installed HTML never includes the test hook, and all network is blocked.
"""
from pathlib import Path
from urllib.parse import unquote,urlsplit
import json,hashlib,sys,shutil,mimetypes
from playwright.sync_api import sync_playwright

HOOK=r'''
/* TEST_ONLY_CAREER_PREVIEW_18394 */
window.__careerPreviewTest18394={
 async open(raw){
  state=null;
  v548Session={username:'career-preview-integration',userId:'career-preview-integration',plan:'premium',serverValidated:true};
  // Real roster asset when running the fully prepared desktop; the older
  // archive already embeds its database. No real account or network needed.
  if(typeof v310RosterText!=='undefined'&&!v310RosterText){
   if(typeof raw!=='string')throw Error('Prepared roster asset missing');
   v310AcceptRosterText(raw);
  }
  v643StartMode='club';renderWelcome();
 },
 openFree(){v548Session={...v548Session,plan:'free'};renderWelcome();},
 refresh(){renderClubPreview();},
 render(){renderWelcome();},
 mode(){return v643WelcomeMode();},
 national(){const select=document.querySelector('#v643-start-national');return {code:select?.value||'', name:v640AssocCatalog().find(a=>a.code===select?.value)?.name||''};}
};
'''
def inject(source):
 assert 'FUTBR_CAREER_START_PREVIEW_18394' in source
 assert 'TEST_ONLY_CAREER_PREVIEW_18394' not in source
 start=source.index('let state=null,saved=null');end=source.index('</script>',start)
 anchor=source.rfind('})();',start,end)
 assert start<source.index('FUTBR_CAREER_START_PREVIEW_18394')<anchor<end
 return source[:anchor]+'\n'+HOOK+'\n'+source[anchor:]

def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf-8-sig')
 html=inject(source)
 checks={};errors=[]
 with sync_playwright() as pw:
  executable=None
  if not Path(pw.chromium.executable_path).exists():executable=shutil.which('chromium') or shutil.which('chromium-browser')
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
   page.goto('http://localhost:8394/',wait_until='domcontentloaded',timeout=180000)
   page.wait_for_function('!!window.__careerPreviewTest18394',timeout=60000)
   page.wait_for_timeout(1500)
   roster=root/'src/assets/data/rosters.v310.bin'
   # Use the actual packaged roster; avoid relying on a browser request to a synthetic origin.
   raw=roster.read_text(encoding='utf-8') if roster.is_file() else None
   page.evaluate('(raw)=>window.__careerPreviewTest18394.open(raw)',raw)
   del raw
   page.locator('.welcome #club-select').wait_for(state='attached')
   # Choose a real club using the visible in-game crest dropdown.
   club=page.locator('.welcome #club-select')
   opt=club.locator('option').evaluate_all('(xs)=>xs.find(x=>x.value&&!x.disabled)?.value')
   assert opt,'No actual club available'
   page.locator('.welcome #v674-club-trigger').click()
   page.locator('.welcome .v674-club-option').first.click()
   opt=club.input_value();assert opt
   card=page.locator('.welcome #club-preview')
   page.wait_for_function("document.querySelector('#club-preview h3')?.textContent?.trim().length>0")
   name=card.locator('h3').inner_text();assert name
   assert card.is_visible(), 'Initial club not visible'
   assert not card.locator('.v18394-national-card').count()
   print('ACTUAL_CLUB',name,flush=True)
   page.locator('.welcome [data-v643-start="national"]').click()
   def national_snapshot():
    wanted=page.evaluate('()=>window.__careerPreviewTest18394.national()')
    assert wanted['code'] and wanted['name'],wanted
    assert card.is_visible(), 'National card not visible'
    assert card.get_attribute('data-v18394-national')==wanted['code'],(wanted,card.inner_text())
    assert card.locator('h3').inner_text()==wanted['name'],(wanted,card.inner_text())
    assert card.locator('.v18394-flag .v640-flag').is_visible()
    assert card.locator('.v742-crest-stack,.v738-start-metrics,.v746-selected-preview').count()==0
    assert not page.locator('#v643-national-preview').is_visible()
    assert not page.locator('.welcome .setup-card .country-filters').first.is_visible()
    assert not page.locator('.welcome #v674-club-trigger').is_visible()
    assert page.evaluate('()=>window.__careerPreviewTest18394.mode()')=='national'
    assert name not in card.inner_text(), card.inner_text()
    return wanted
   first=national_snapshot();checks['clickClubToNationalImmediate']=True
   select=page.locator('#v643-start-national')
   other=select.locator('option').evaluate_all('(xs)=>xs.find(x=>x.value&&x.value!==x.parentElement.value)?.value')
   assert other, 'Need a second actual national team'
   select.select_option(other)
   second=national_snapshot();assert second['code']!=first['code']
   checks['changedNationalFlagAndName']=True
   select.evaluate("e=>{e.selectedIndex=-1;e.dispatchEvent(new Event('change',{bubbles:true}));}")
   assert not card.is_visible() and not card.inner_text().strip(), 'Stale identity shown when national choice is empty'
   select.select_option(other);national_snapshot();checks['emptySelectionClearsCard']=True
   conf=page.locator('#v643-start-conf');other_conf=conf.locator('option').evaluate_all('(xs)=>xs.find(x=>x.value&&x.value!==x.parentElement.value)?.value')
   assert other_conf;conf.select_option(other_conf);national_snapshot();checks['confederationChange']=True
   for _ in range(3):
    page.evaluate('()=>window.__careerPreviewTest18394.refresh()')
    national_snapshot()
   page.wait_for_timeout(350);national_snapshot();checks['lateClubRefreshCannotOverwrite']=True
   page.locator('.welcome [data-v643-start="club"]').click()
   assert card.is_visible() and card.locator('h3').inner_text()==name
   assert card.get_attribute('data-v18394-national') is None and club.input_value()==opt
   checks['switchBackRestoresClub']=True
   page.locator('.welcome [data-v643-start="national"]').click();national_snapshot()
   page.evaluate('()=>window.__careerPreviewTest18394.render()');page.wait_for_timeout(350);national_snapshot()
   checks['actualWelcomeRerender']=True
   page.set_viewport_size({'width':900,'height':650});page.wait_for_timeout(150);national_snapshot();checks['smallWindow']=True
   page.set_viewport_size({'width':1366,'height':768});page.wait_for_timeout(150)
   (root/'artifacts').mkdir(exist_ok=True)
   page.screenshot(path=str(root/'artifacts/career-start-preview-18394.png'),full_page=True)
   if 'freeNationalStartBlocked:true' in source:
    page.evaluate('()=>window.__careerPreviewTest18394.openFree()');page.wait_for_timeout(350)
    assert page.locator('.welcome [data-v643-start="national"]').count()==0
    assert page.evaluate('()=>window.__careerPreviewTest18394.mode()')=='club'
    checks['freePlanStillCannotStartNational']=True
  except Exception:
   print('BROWSER_ERRORS',errors[-15:],flush=True)
   try: print('DOM',page.locator('body').inner_text()[:1800],flush=True)
   except Exception:pass
   raise
  finally:browser.close()
 report={'ok':True,'version':'18.394.0','actualGameSource':True,'originalClickAndChangeHandlers':True,'sourceSha256':hashlib.sha256(source.encode()).hexdigest(),**checks}
 (root/'career-start-preview-18394-tests.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
