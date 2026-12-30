"""Exercise role boundaries, legacy migration, native checkpoint and upgrade preservation."""
from pathlib import Path
import sys,hashlib,json,shutil
from roster_persistence_18420 import patch_core,CORE_MARK,UI_MARK
from fix_player_roster_updates_18418 import patch as patch18418
from normalize_laterals_18420 import core_patch as patchLaterals
from manual_transfers_18419 import patch_core as patch18419
from playwright.sync_api import sync_playwright
from set_desktop_version_18420 import set_runtime_version
from fix_career_start_preview_18394 import executable_inventory

JS=r"""
()=>{
 const C=window.FutBRRosterSyncCore,assert=(v,m)=>{if(!v)throw Error(m||'Assertion failed')};
 assert(['LD','LE','LB','RB','LAT','RWB','LWB'].every(x=>C.canonicalPosition(x)==='LAT'),'Canonical LAT missing');
 const legacyNative={overrides:{a:{players:[{name:'Stale bundled athlete'}]},b:{players:[{name:'Independent edit',editorOvr:77}]}},meta:{generation:0,history:[]}};
 const origin={players:[{name:'Preserved other player'}],removedCanonicalKeys:['name:correct transfer'],futbrSync:{authoritative:true,revision:5}},target={players:[{name:'Correct Transfer',editorOvr:83,skillOverride:{pace:93}}],futbrSync:{authoritative:true,revision:5}};
 const web={overrides:{a:origin,c:target},meta:{generation:1,history:[{type:'manual-transfer'}]},undo:{generation:1,before:{a:null,c:null},after:{a:C.fingerprint(origin),c:C.fingerprint(target)}}};
 const b=C.mergeLegacyRosters(legacyNative,web,{a:{players:[{name:'Old fallback'}]}});
 assert(b.overrides.a===origin&&b.overrides.c===target&&b.overrides.b.players[0].editorOvr===77&&!!b.undo,'Legacy native/editor and web migration failed');
 assert(b.overrides.c.players[0].skillOverride.pace===93&&!b.overrides.a.players.some(x=>x.name==='Correct Transfer'),'Identity or attribute lost');
 const undone=C.mergeLegacyRosters({overrides:{a:origin,c:target},meta:{generation:1,history:[]}}, {overrides:{},meta:{generation:2,history:[{type:'undo'}]}}, {a:origin});
 assert(!Object.keys(undone.overrides).length&&undone.meta.generation===2&&!undone.undo,'Undo restored obsolete roster');
 const fallback=C.mergeLegacyRosters({}, {}, {a:{players:[{name:'Very old edit'}]}});
 assert(fallback.overrides.a.players[0].name==='Very old edit','Old editor fallback lost');
 assert(C.mergeLegacyRosters({overrides:{z:target},meta:{generation:3,history:[]}},web,{}).overrides.z===target,'Newer native authority lost');
 let rejected=false;try{C.validateRosterBundle({schemaVersion:9,overrides:{},meta:{generation:0,history:[]}})}catch{rejected=true}assert(rejected,'Invalid snapshot accepted');
 return {ok:true,version:'18.420.0',legacyMigrationPreservesOverrides:true,newestCompleteTransactionWins:true,undoDoesNotResurrect:true,oldEditorFallbackPreserved:true,invalidBundleRejected:true};
}
"""
def core_source(source):
 a=source.index('/* FutBR Manager: pure, conservative roster reconciliation.')
 b=source.index('/* FutBR 18.151: conservative, pure coach reconciliation.',a)
 return source[a:b]

NATIVE_MOCK=r"""
(()=>{
 const prefix='fbr-native-18420-test:',read=key=>JSON.parse(localStorage.getItem(prefix+key)||'null')??undefined;
 const write=(key,value)=>{localStorage.setItem(prefix+key,JSON.stringify(value));};
 const remove=key=>localStorage.removeItem(prefix+key);
 window.__fbrNative18420={
  available:true,read:async key=>read(key),write:async(key,value)=>write(key,value),
  remove:async key=>remove(key),removeMany:async keys=>keys.forEach(remove),
  commitCheckpoint:async(key,snapshot,meta)=>{if(window.__fbrNativeFail)throw Error('Injected disk write failure');const old=read(key);if(old!==undefined)write(key+':previous',old);write(key,snapshot);write(key+':meta',meta);},
  commitManifest:async(key,manifest,old,meta)=>{if(old!=null)write(key+':previous',old);write(key,manifest);write(key+':meta',meta);},
  info:async()=>({portable:false,fullscreen:false}),toggleFullscreen:async()=>false,openDataFolder:async()=>true
 };
})();
"""
HOOK=r"""
window.__fbr18420={
 role(plan){v548Session={plan,username:'fixture',serverValidated:true};paint();},
 open(){window.FutBRRosterSync.open();},
 importNow(){return v18419Import();},templateNow(){return v18419Template();},
 phase(){return {phase:S.phase,busy:S.busy,error:S.error,diagnostic:S.diagnostic};},
 async bundle(){return window.FutBRDesktop.read(V18420_ROSTER_BUNDLE);},
 async verifyPackagedPriority(id){
  const saved=await dbRead(V240_ROSTER_OVERRIDE_KEY);
  const result=v142MergedRoster(id,saved[id],{players:[{name:'New packaged default must not replace user roster'}]});
  return result===saved[id]&&result.players.some(p=>p.name==='Futbr Verificado Fixture');
 },
 async failedNativeWrite(){
  const before=await v18420Snapshot(true);window.__fbrNativeFail=true;
  try{await v18420NativeTransaction(before.overrides,before.meta.generation,(disk,meta)=>({disk:{...disk,testLost:{players:[]}},meta:{...meta,generation:meta.generation+1},undo:null}));return false;}
  catch(e){return String(e.message).includes('Injected disk write failure')&&Core.fingerprint(await v18420Snapshot(true))===Core.fingerprint(before);}
  finally{window.__fbrNativeFail=false;}
 }
};
"""
def actual(root,full,browser):
 import mimetypes
 from urllib.parse import urlsplit,unquote
 from playwright.sync_api import expect
 from test_player_roster_updates_18418 import APP_HOOK
 a='window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'
 assert full.count(a)==1 and full.count('window.FutBRDesktop=api;')==1
 html=full.replace(a,HOOK+'\n'+a,1)
 start=html.index('let state=null,saved=null');end=html.index('</script>',start);at=html.rfind('})();',start,end);assert at>=start
 html=html[:at]+APP_HOOK+'\n'+html[at:]
 # Both navigations share the real browser IndexedDB; the second simulates
 # the current desktop bridge with an independently persisted native store.
 native=False
 edition=json.loads((root/'src-tauri/tauri.conf.json').read_text(encoding='utf8'))['version']
 version=edition
 assert edition in ('18.420.0','18.421.0','18.422.0','18.423.0','18.424.0','18.425.0','18.426.0','18.427.0','18.428.0','18.429.0','18.430.0','18.431.0','18.432.0','18.433.0','18.434.0','18.435.0')
 page=browser.new_page(viewport={'width':1280,'height':850});page.set_default_timeout(120000)
 page.add_init_script(NATIVE_MOCK)
 page.add_init_script("globalThis.__FUTBR_ROSTER_PRELOAD__=fetch('/assets/data/rosters.v310.bin').then(r=>r.text());")
 page.on('dialog',lambda d:d.accept())
 def route(req):
  u=urlsplit(req.request.url)
  if u.hostname=='localhost' and req.request.resource_type=='document':
   body=html
   if native:body=body.replace('window.FutBRDesktop=api;','window.FutBRDesktop=window.__fbrNative18420;',1)
   if version!=edition:
    marker="const EDITION='"+edition+"';"
    bridge="window.GestorFC.version='"+edition+"';window.GestorFC.visualVersion='"+edition+"';"
    assert body.count(marker)==body.count(bridge)==1
    body=body.replace(marker,"const EDITION='"+version+"';",1).replace(bridge,"window.GestorFC.version='"+version+"';window.GestorFC.visualVersion='"+version+"';",1)
   req.fulfill(status=200,content_type='text/html; charset=utf-8',body=body);return
  if u.hostname=='localhost' and unquote(u.path).startswith('/assets/'):
   asset=(root/'src'/unquote(u.path).lstrip('/')).resolve()
   if asset.is_relative_to((root/'src/assets').resolve()) and asset.is_file():req.fulfill(path=str(asset),content_type=mimetypes.guess_type(asset)[0] or 'application/octet-stream');return
  req.abort()
 page.route('**/*',route)
 sig='Futbr Verificado Fixture'
 def ready(seed):
  page.goto('http://localhost:8420/',wait_until='domcontentloaded',timeout=180000)
  page.wait_for_function('()=>!!window.__fbr18418&&!!window.__fbr18420',timeout=90000)
  return page.evaluate('(seed)=>window.__fbr18418.setup(seed)',seed)
 def saved():return page.evaluate('()=>window.__fbr18418.saved()')
 def names(rows):return {p['name'] for p in rows}
 def role(x):page.evaluate('(x)=>window.__fbr18420.role(x)',x)
 def open_ui():page.evaluate('()=>window.__fbr18420.open()')
 def phase(p):
  page.wait_for_function('(p)=>{const x=window.__fbr18420.phase();return !x.busy&&(x.phase===p||x.phase==="error")}',arg=p,timeout=90000)
  observed=page.evaluate('()=>window.__fbr18420.phase()');assert observed['phase']==p,observed
 def check_version():
  try:page.wait_for_function("(version)=>document.readyState==='complete'&&window.GestorFC?.version===version&&window.GestorFC?.visualVersion===version",arg=version,timeout=20000)
  except Exception:
   print('Runtime version diagnostics:',page.evaluate("()=>({runtime:window.GestorFC?.version,visual:window.GestorFC?.visualVersion,edition:document.documentElement.dataset.futbrBuildEdition,ready:document.readyState})"),flush=True)
   raise
 def action(a):return page.locator('[data-fbrsync="'+a+'"]')
 try:
  before=ready(True);assert names(before['origin'])=={sig} and not before['target'],before
  check_version()
  role('premium');open_ui()
  expect(action('consult')).to_be_visible();expect(action('manual')).to_be_visible();expect(action('import')).to_be_hidden();expect(action('template')).to_be_hidden()
  forbidden=page.evaluate("async()=>{try{await window.__fbr18420.importNow();return false}catch(e){return String(e.message).includes('somente ao Autor')}}")
  assert forbidden,'Premium could directly invoke import'
  assert page.evaluate("()=>{try{window.__fbr18420.templateNow();return false}catch(e){return String(e.message).includes('somente ao Autor')}}")
  role('author');expect(action('import')).to_be_visible();expect(action('template')).to_be_visible()
  role('premium');expect(action('import')).to_be_hidden()
  action('manual').click()
  page.locator('[data-m-country="from"]').select_option('ecu')
  page.locator('[data-m-club="from"]').select_option('x_ecu_1')
  page.locator('[data-m-players] tr').filter(has_text=sig).get_by_role('button',name='Transferir jogador').click()
  page.locator('[data-m-country="to"]').select_option('bra')
  page.locator('[data-m-club="to"]').select_option('t0')
  page.locator('[data-fbrmanual="confirm"]').click()
  expect(page.locator('[data-m-status]')).to_contain_text('transferido para',timeout=90000)
  moved=saved();assert names(moved['target'])=={sig} and not moved['origin'],moved
  # Replace only executable version labels and boot under the native path.
  # The previous IndexedDB transaction must migrate, not be reset to defaults.
  native=True;version='18.'+str(int(edition.split('.')[1])+1)+'.0';reload=ready(False)
  for key in ('target','diskTarget','workerTarget'):assert names(reload[key])=={sig},reload
  for key in ('origin','diskOrigin','workerOrigin'):assert not reload[key],reload
  assert reload['target'][0]['editorOvr']==82 and reload['target'][0]['skillOverride']['pace']==91
  # Check the installed and simulated editions against the real historical scripts.
  check_version()
  assert page.evaluate("()=>window.__fbr18420.verifyPackagedPriority('t0')")
  bundle=page.evaluate("()=>window.__fbr18420.bundle()");assert bundle['schemaVersion']==1 and bundle['meta']['generation']>=1 and bundle['undo'],bundle
  assert page.evaluate("()=>window.__fbr18420.failedNativeWrite()"),'Native checkpoint error changed current data'
  role('premium');open_ui();expect(action('undo')).to_be_enabled();action('undo').click();phase('restored')
  restored=saved()
  for key in ('target','diskTarget','workerTarget'):assert not restored[key],restored
  for key in ('origin','diskOrigin','workerOrigin'):assert names(restored[key])=={sig},restored
  assert page.evaluate("()=>window.FutBRDesktop.read('futbr_roster_database_v1:previous').then(x=>!!x&&x.meta.generation>=1)")
  # The native envelope takes precedence on another restart. The stale legacy
  # web transaction must not reapply the just-undone transfer.
  again=ready(False);check_version()
  for key in ('target','diskTarget','workerTarget'):assert not again[key],again
  for key in ('origin','diskOrigin','workerOrigin'):assert names(again[key])=={sig},again
  role('free');open_ui();expect(page.locator('#fbrsync-root')).to_have_count(0)
  return {'premiumUpdateAndManual':True,'authorOnlyImportAndTemplate':True,'freeBlocked':True,'legacyIndexedDBMigratedToNative':True,'versionChangePreservedRoster':True,'packagedBaseCannotOverride':True,'nativeCheckpointFailurePreserved':True,'nativeUndoAndReload':True}
 finally:page.close()
def check_runtime_version(browser):
 # Exercise the exact historical 18.159 writer from the real source; a final
 # script throws before it can repair anything, and another writer runs late.
 fixture="""<!doctype html><html><head></head><body>
 <script>let state=null,saved=null;window.GestorFC={};window.GestorFC.version='18.419.0';window.GestorFC.visualVersion='18.419.0';</script>
 <script id="futbr-v18159-fixes">
 try{if(window.GestorFC&&typeof window.GestorFC==='object'){window.GestorFC.version='18.159';window.GestorFC.visualVersion='18.159';}}catch(_e){}
 window.legacy18159Ran=true;
 </script>
 <script>
 const G=window.GestorFC;
 function legacy(){G.version='18.155';G.visualVersion='18.155';}
 legacy();document.addEventListener('DOMContentLoaded',legacy,{once:true});window.addEventListener('load',legacy,{once:true});
 setTimeout(()=>{G.version='18.103';G.visualVersion='18.103';window.legacyLateRan=true;},40);
 </script>
 <script>window.legacyFailureReached=true;throw Error('Historical script failed before its last line');</script>
 <script type="application/json">{"data":"not an executable script"}</script></body></html>"""
 patched=set_runtime_version(fixture)
 assert patched.count('<script')==fixture.count('<script')
 assert "window.GestorFC.version='18.159';window.GestorFC.visualVersion='18.159';" in patched
 assert executable_inventory(patched)==executable_inventory(fixture), "Detached script inventory changed"
 for version in ('18.420.0','18.421.0','18.422.0','18.423.0','18.424.0','18.425.0','18.426.0','18.427.0','18.428.0','18.429.0','18.430.0','18.431.0','18.432.0','18.433.0','18.434.0','18.435.0'):
  doc=patched.replace("window.GestorFC.version='18.420.0';window.GestorFC.visualVersion='18.420.0';","window.GestorFC.version='"+version+"';window.GestorFC.visualVersion='"+version+"';",1)
  page=browser.new_page()
  try:
   page.set_content(doc,wait_until='load')
   page.wait_for_function('()=>window.legacy18159Ran&&window.legacyLateRan&&window.legacyFailureReached')
   observed=page.evaluate("()=>({runtime:window.GestorFC.version,visual:window.GestorFC.visualVersion,marker:document.documentElement.dataset.futbrBuildEdition})")
   assert observed=={'runtime':version,'visual':version,'marker':version},observed
  finally:page.close()
 print('Runtime version ordering regression approved for original and simulated updated version.',flush=True)

def main():
 pre=sys.argv[1]=='--preflight';root=None if pre else Path(sys.argv[1]).resolve()
 if pre:
  source=patchLaterals(patch_core(patch18419(patch18418(Path(__file__).with_name('fixture_roster_18418.js').read_text(encoding='utf8'),fixture=True))))
 else:
  source=(root/'src/index.html').read_text(encoding='utf8');assert source.count(CORE_MARK)==source.count(UI_MARK)==1
 with sync_playwright() as pw:
  executable=None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('chromium-browser')
  browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage','--no-sandbox'],**({'executable_path':executable} if executable else {}))
  check_runtime_version(browser)
  page=browser.new_page();page.add_script_tag(content=core_source(source));report=page.evaluate(JS);page.close()
  if root:report.update(actual(root,source,browser));report['sourceSha256']=hashlib.sha256(source.encode()).hexdigest();(root/'roster-persistence-18420-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
  browser.close()
 print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()

