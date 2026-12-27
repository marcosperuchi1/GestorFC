"""Verify manual transfer and incremental import using pure core and real UI/IndexedDB."""
from pathlib import Path
import hashlib,json,sys,shutil
from manual_transfers_18419 import patch_core,CORE_MARK,UI_MARK
from fix_player_roster_updates_18418 import patch
from playwright.sync_api import sync_playwright
JS=r"""
async()=>{
 const C=window.FutBRRosterSyncCore,A={id:'one',name:'Fixture One',country:'bra'},B={id:'two',name:'Fixture Two',country:'arg'},D={id:'three',name:'Fixture Three',country:'bra'};
 const assert=(x,msg)=>{if(!x)throw Error(msg||'Assertion failed')},clone=C.clone,now=new Date('2026-12-26T12:00:00Z'),later=new Date('2026-12-27T12:00:00Z');
 const p={name:'Verified Fixture Athlete',dob:'2001-01-02',age:25,pos:'MEI',natCode:'BRA',real:true,editorOvr:91,skillOverride:{pace:88},custom:{careerId:3},identityKey:'wikidata:Q1234567',externalIds:{wikidata:'Q1234567'},clubId:A.id};
 const others=Array.from({length:12},(_,i)=>({name:'Other Fixture '+i,pos:i<2?'GOL':'ZAG',real:true,editorOvr:60,age:24}));
 const mem={one:{players:[p,...others],coach:{name:'Original coach'}},two:{players:[{name:'Destination goalkeeper',pos:'GOL',age:24}],coach:{name:'Other coach'}},three:{players:[]}};
 const original=clone(mem),adapter={clubs:[A,B,D],getRoster:id=>mem[id],now:now.toISOString()};
 const expectThrow=(fn)=>{let yes=false;try{fn()}catch{yes=true}assert(yes,'Expected rejection')};
 const x=C.manualTransferPlan(adapter,A.id,B.id,0,C.fingerprint(p),now),moved=x.changed.two.players.at(-1);
 assert(x.changed.one.players.length===12&&x.changed.two.players.length===2&&!x.changed.one.players.some(v=>v.name===p.name),'Incorrect population');
 assert(moved.editorOvr===91&&moved.skillOverride.pace===88&&moved.custom.careerId===3&&moved.clubId===B.id&&moved.futbrManualTransfer.from===A.id,'Lost attributes/identity');
 assert(C.fingerprint(mem)===C.fingerprint(original)&&x.changed.one.coach.name==='Original coach'&&x.changed.two.coach.name==='Other coach','Original state mutated');
 expectThrow(()=>C.manualTransferPlan(adapter,A.id,A.id,0,C.fingerprint(p),now));
 expectThrow(()=>C.manualTransferPlan(adapter,A.id,B.id,0,'bad',now));
 mem.two.players.push(clone(p));expectThrow(()=>C.manualTransferPlan(adapter,A.id,B.id,0,C.fingerprint(p),now));mem.two.players.pop();
 Object.assign(mem,x.changed);
 const move=(from,to,date,id='fixture-transfer')=>({schemaVersion:1,sources:[{id:'official',name:'Synthetic fixture source',authorized:true,rightsReference:'Fixture license'}],transfers:[{id,sourceId:'official',confirmed:true,date,type:'permanent',fromClubId:from,toClubId:to,evidenceUrl:'https://example.invalid/notice',player:{id:'fixture001',name:p.name,dob:p.dob,pos:p.pos,natCode:p.natCode,externalIds:{wikidata:'Q1234567'}}}]});
 const invalid=move(B.id,A.id,'2026-12-25');invalid.sources[0].authorized=false;expectThrow(()=>C.importedTransferFeed(invalid,adapter.clubs,later));
 const bad=move(B.id,A.id,'2026-12-25');bad.transfers[0].player.externalIds.official='other';expectThrow(()=>C.importedTransferFeed(bad,adapter.clubs,later));
 const stale=C.importedTransferFeed(move(B.id,A.id,'2026-12-25'),adapter.clubs,later),live={...adapter,now:later.toISOString()};
 let plan=await C.buildPlan(stale,live);assert(!plan.operations.length&&plan.issues.some(i=>i.type==='manual-preserved'),JSON.stringify(plan.issues));
 const fresh=C.importedTransferFeed(move(B.id,D.id,'2026-12-27'),adapter.clubs,later);
 plan=await C.buildPlan(fresh,live);assert(plan.operations.length===1&&plan.operations[0].type==='transfer'&&plan.operations[0].to===D.id,JSON.stringify(plan));
 Object.assign(mem,C.stage(plan,live));assert(mem.three.players[0].editorOvr===91&&!mem.two.players.some(v=>v.name===p.name),'Import altered rating or duplicated');
 const repeat=await C.buildPlan(fresh,live);assert(!repeat.operations.length,'Reimport duplicated athlete');
 const wrong=C.importedTransferFeed(move(B.id,A.id,'2026-12-27'),adapter.clubs,later);plan=await C.buildPlan(wrong,live);assert(!plan.operations.length,'Unknown origin allowed');
 const missing=move(D.id,A.id,'2026-12-27');missing.transfers[0].player={...missing.transfers[0].player,id:'missing',name:'Missing Test Athlete',externalIds:{wikidata:'Q987654321'}};plan=await C.buildPlan(C.importedTransferFeed(missing,adapter.clubs,later),live);assert(!plan.operations.length,'Unknown identity added');
 return {ok:true,version:'18.419.0',atomicTwoClubPlan:true,attributesPreserved:true,duplicateAndStaleSelectionRejected:true,licenseRequired:true,datedManualProtection:true,incrementalMovement:true,incrementalIdempotent:true,unknownIdentityNotAdded:true};
}
"""
def core_source(source):
 a=source.index('/* FutBR Manager: pure, conservative roster reconciliation.')
 b=source.index('/* FutBR 18.151: conservative, pure coach reconciliation.',a)
 return source[a:b]
def actual(root,full,browser):
 import mimetypes
 from urllib.parse import urlsplit,unquote
 from test_player_roster_updates_18418 import APP_HOOK
 from playwright.sync_api import expect
 a='window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'
 assert full.count(a)==1
 html=full.replace(a,"window.__fbr18419Sync={snapshot:()=>({phase:S.phase,busy:S.busy,result:S.result,diagnostic:S.diagnostic,error:S.error})};\n"+a,1)
 start=html.index('let state=null,saved=null');end=html.index('</script>',start);at=html.rfind('})();',start,end);assert at>=start
 html=html[:at]+APP_HOOK+'\n'+html[at:]
 page=browser.new_page(viewport={'width':1280,'height':850});page.set_default_timeout(120000)
 page.add_init_script("globalThis.__FUTBR_ROSTER_PRELOAD__=fetch('/assets/data/rosters.v310.bin').then(r=>r.text());")
 page.on('dialog',lambda d:d.accept())
 def route(req):
  u=urlsplit(req.request.url)
  if u.hostname=='localhost' and req.request.resource_type=='document':req.fulfill(status=200,content_type='text/html; charset=utf-8',body=html);return
  if u.hostname=='localhost' and unquote(u.path).startswith('/assets/'):
   asset=(root/'src'/unquote(u.path).lstrip('/')).resolve()
   if asset.is_relative_to((root/'src/assets').resolve()) and asset.is_file():req.fulfill(path=str(asset),content_type=mimetypes.guess_type(asset)[0] or 'application/octet-stream');return
  req.abort()
 page.route('**/*',route)
 sig='Futbr Verificado Fixture'
 def ready(seed):
  page.goto('http://localhost:8419/',wait_until='domcontentloaded',timeout=180000)
  page.wait_for_function('()=>!!window.__fbr18418&&!!window.__fbr18419Sync',timeout=90000)
  return page.evaluate('(seed)=>window.__fbr18418.setup(seed)',seed)
 def saved():return page.evaluate('()=>window.__fbr18418.saved()')
 def names(rows):return {p['name'] for p in rows}
 def phase(p):
  page.wait_for_function('(p)=>{const x=window.__fbr18419Sync.snapshot();return !x.busy&&x.phase===p}',arg=p,timeout=90000)
 def open_ui():
  page.evaluate('()=>window.FutBRRosterSync.open()')
 try:
  before=ready(True);assert names(before['origin'])=={sig} and not before['target'],before
  open_ui();page.locator('#fbrsync-scope').select_option('club');page.locator('#fbrsync-club').select_option('t0')
  page.locator('[data-fbrsync="manual"]').click()
  page.locator('[data-m-country="from"]').select_option('ecu')
  page.locator('[data-m-club="from"]').select_option('x_ecu_1')
  page.locator('[data-m-players] tr').filter(has_text=sig).get_by_role('button',name='Transferir jogador').click()
  page.locator('[data-m-country="to"]').select_option('bra')
  page.locator('[data-m-club="to"]').select_option('t0')
  page.locator('[data-fbrmanual="confirm"]').click()
  expect(page.locator('[data-m-status]')).to_contain_text('transferido para',timeout=90000)
  moved=saved()
  for k in ('target','diskTarget','workerTarget'):assert names(moved[k])=={sig},moved
  for k in ('origin','diskOrigin','workerOrigin'):assert not moved[k],moved
  assert moved['target'][0]['editorOvr']==82 and moved['target'][0]['skillOverride']['pace']==91
  assert moved.get('targetCoach')==before.get('targetCoach') and moved.get('originCoach')==before.get('originCoach')
  reload=ready(False);assert names(reload['target'])=={sig} and not reload['origin'] and names(reload['workerTarget'])=={sig},reload
  open_ui();page.locator('[data-fbrsync="undo"]').click();phase('restored')
  undone=saved()
  assert not undone['target'] and not undone['diskTarget'] and not undone['workerTarget'],undone
  assert names(undone['origin'])=={sig} and names(undone['diskOrigin'])=={sig} and names(undone['workerOrigin'])=={sig},undone
  # Import the same synthetic player from an authorized fixture file using the actual chooser.
  player=undone['origin'][0]
  payload={'schemaVersion':1,'sources':[{'id':'official','name':'Fixture source','authorized':True,'rightsReference':'Synthetic test only'}],
      'transfers':[{'id':'fixture-move','sourceId':'official','confirmed':True,'date':page.evaluate("()=>new Date().toISOString().slice(0,10)"),'type':'permanent','fromClubId':'x_ecu_1','toClubId':'t0','evidenceUrl':'https://example.invalid/fixture','player':{'id':'fixture-move-player','name':sig,'dob':player['dob'],'pos':'MEI','natCode':'BRA','externalIds':{'wikidata':'Q999999991'}}}]}
  with page.expect_file_chooser() as chooser:page.locator('[data-fbrsync="import"]').click()
  chooser.value.set_files({'name':'transfer-fixture.json','mimeType':'application/json','buffer':json.dumps(payload).encode()})
  phase('done');imported=saved()
  assert names(imported['target'])=={sig} and not imported['origin'] and names(imported['workerTarget'])=={sig},imported
  page.locator('[data-fbrsync="undo"]').click();phase('restored')
  return {'actualManualButton':True,'actualManualIndexedDB':True,'actualManualReload':True,'actualManualUndo':True,'actualImportFile':True}
 finally:page.close()
def main():
 pre=sys.argv[1]=='--preflight';root=None if pre else Path(sys.argv[1]).resolve()
 if pre:source=patch_core(patch(Path(__file__).with_name('fixture_roster_18418.js').read_text(encoding='utf8'),fixture=True))
 else:
  source=(root/'src/index.html').read_text(encoding='utf8');assert source.count(CORE_MARK)==source.count(UI_MARK)==1
 with sync_playwright() as pw:
  executable=None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('chromium-browser')
  browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage','--no-sandbox'],**({'executable_path':executable} if executable else {}))
  page=browser.new_page();page.add_script_tag(content=core_source(source));report=page.evaluate(JS);page.close()
  if root:report.update(actual(root,source,browser));report['sourceSha256']=hashlib.sha256(source.encode()).hexdigest();(root/'manual-transfers-18419-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
  browser.close()
 print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
