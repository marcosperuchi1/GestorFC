"""End-to-end source query, player reconciliation and lossless staging in Chromium.
Network is deterministic, intentionally testing the actual updater's public
browser API against the two previously broken Wikipedia table layouts.
"""
from pathlib import Path
import hashlib,json,sys,shutil
from playwright.sync_api import sync_playwright
from fix_player_roster_updates_18418 import patch,MARK
JS=r"""
async()=>{
 const C=window.FutBRRosterSyncCore,W=window.FutBRWikimedia;
 const assert=(v,msg)=>{if(!v)throw Error(msg||'Assertion failed')};
 const asOf=new Date().toISOString().slice(0,10),now=new Date().toISOString();
 const yr=new Date().getUTCFullYear(),born=yr-25;
 const club={id:'source',name:'Fixture Eleven',country:'bra',wikidataId:'Q12345',base:69,aliases:['Fixture Eleven FC']},old={id:'old',name:'Fixture Athletic',country:'bra',wikidataId:'Q33333',base:61};
 const names=['Alonso Fictest','Bernardo Fictest','Caio Qualitest','Dimas Testfield','Emilio Fixture','Fabio Trialman','Geraldo Simulado','Hercules Provan','Icaro Proviso','Jorge Testador','Kleber Avalton','Luiz Verifson','Marcio Veriton'];
 const roles=['GOL','LAT','MEI','ATA','ZAG','VOL','ATA','MEI','ZAG','ATA','LAT','GOL','MEI'];
 const posLabel={GOL:'Goleiro',LAT:'Lateral',MEI:'Meia',ATA:'Atacante',ZAG:'Zagueiro',VOL:'Volante'};
 const entity=(id,name,claims={})=>({id,labels:{pt:{value:name},en:{value:name}},claims,aliases:{},sitelinks:{}});
 const cl=id=>[{rank:'normal',mainsnak:{datavalue:{value:{id}}}}];
 const time=y=>({snaktype:'value',datavalue:{value:{time:'+'+y+'-01-01T00:00:00Z',precision:11,calendarmodel:'http://www.wikidata.org/entity/Q1985727'}}});
 function member(q,start,end){return {rank:'normal',mainsnak:{datavalue:{value:{id:q}}},qualifiers:{P580:[time(start)],...(end?{P582:[time(end)]}:{})}};}
 const clubEntity={...entity('Q12345','Fixture Eleven',{P641:cl('Q2736'),P17:cl('Q155')}),sitelinks:{enwiki:{title:'Fixture Eleven FC'},ptwiki:{title:'Fixture Eleven Futebol Clube'}}};
 const entities={Q12345:clubEntity,Q33333:entity('Q33333','Fixture Athletic',{P641:cl('Q2736'),P17:cl('Q155')}),Q155:entity('Q155','Brazil')};
 // Two unrelated athletes sharing a date of birth and nationality must not be rejected.
 names.forEach((name,i)=>{entities['Q'+(90000+i)]=entity('Q'+(90000+i),name,{P31:cl('Q5'),P27:cl('Q155'),P54:i===4?[member('Q33333',yr-1)]:i===3?[member('Q12345',yr-1)]:i===1?[member('Q33333',yr-4,yr-1),member('Q12345',yr-1)]:[member('Q12345',yr-1)]});});
 const row=(name,i)=>'<tr><td>'+String(i+1)+'</td><td>'+(i===5?name:'<a href="./'+name.replaceAll(' ','_')+'">'+name+'</a>')+'</td><td>'+posLabel[roles[i]]+'</td><td>'+(i===3?'':'Brasil')+'</td></tr>';
 const ptHTML='<h2>Elenco profissional</h2><table><tr><th>N.º</th><th>Jogador</th><th>Posição</th><th>Nacionalidade</th></tr>'+names.map(row).join('')+'</table><h3>Emprestados</h3><table><tr><th>Nome</th><th>Posição</th></tr><tr><td><a href="./Wrong_Player">Wrong Player</a></td><td>Atacante</td></tr></table>';
 const outgoingName='Nivaldo Destino',heldName='Octavio Preservado';
 const out={name:outgoingName,age:25,dob:born+'-05-07',natCode:'BRA',pos:'ATA',editorOvr:83,real:true,identityKey:'wikidata:Q99901',externalIds:{wikidata:'Q99901'},wikiTitle:outgoingName,wikiLang:'pt',skillOverride:{att:85}};
 const held={name:heldName,age:25,dob:born+'-05-07',natCode:'BRA',pos:'MEI',editorOvr:71,real:true};
 entities.Q99901=entity('Q99901',outgoingName,{P31:cl('Q5'),P27:cl('Q155'),P54:[member('Q12345',yr-4,yr-1),member('Q33333',yr-1)]});
 const departedProfile='{{Info/Futebolista\n| nome = '+outgoingName+'\n| nascimento = {{birth date|'+born+'|5|7}}\n| posicao = Atacante\n| clubeatual = [[Fixture Athletic]]\n}}';
 const enHTML='<h2>Current squad</h2><p>No current roster available in this language.</p>';
 const list=W.parseSquad(ptHTML,'pt');assert(list.players.length===13&&list.complete,'Portuguese header order not recognised: '+JSON.stringify(list));assert(list.players[5].unlinked,'Unlinked row not retained');assert(list.players.every(p=>p.name!=='Wrong Player'),'Loan-out table was imported');
 const short=W.parseSquad('<h2>Elenco</h2><table><tr><th>Nome</th><th>Posição</th></tr>'+names.slice(2,5).map((x,i)=>'<tr><td><a href="./'+x.replaceAll(' ','_')+'">'+x+'</a></td><td>Meia</td></tr>').join('')+'</table>','pt');assert(short.players.length===3&&!short.complete,'Verified partial roster not recognised');
 const profile=(i)=>'{{Info/Futebolista\n| nome = '+names[i]+'\n| nascimento = {{birth date|'+born+'|5|7}}\n| posicao = '+posLabel[roles[i]]+'\n'+(i===4?'| clubeatual = [[Fixture Athletic]]\n':i===3?'':i===1?'| clubes1 = [[Fixture Athletic]]\n| anos1 = '+(yr-4)+'–'+(yr-1)+'\n| clubes2 = [[Fixture Eleven Futebol Clube]]\n| anos2 = '+(yr-1)+'–\n':'| clubeatual = [[Fixture Eleven Futebol Clube]]\n')+'}}';
 assert(W.currentClub(profile(1),club,'Fixture Eleven Futebol Clube',entities.Q90001,'Q12345',asOf)==='confirmed','Open numbered club history not recognised');
 assert(W.currentClub(profile(3),club,'Fixture Eleven Futebol Clube',entities.Q90003,'Q12345',asOf)==='confirmed','Dated Wikidata membership not recognised');
 assert(W.currentClub(profile(4),club,'Fixture Eleven Futebol Clube',entities.Q90004,'Q12345',asOf)==='conflict','Explicit different club was not rejected');
 assert(W.currentClub('{{Info/Futebolista|clubes1=[[Fixture Eleven Futebol Clube]]|anos1='+(yr-4)+'–'+(yr-2)+'}}',club,'Fixture Eleven Futebol Clube',null,'Q12345',asOf)==='ended','Ended membership accepted');
 assert(W.currentClub('{{Info/Futebolista|clubes1=[[Fixture Eleven Futebol Clube]]|anos1='+(yr+1)+'–}}',club,'Fixture Eleven Futebol Clube',null,'Q12345',asOf)==='future','Future membership accepted');
 let altCalls=0,profileCalls=0;
 const mock=async url=>{
  const u=new URL(url),p=u.searchParams,pt=u.hostname.startsWith('pt.'),action=p.get('action');let result;
  if(action==='wbgetentities')result={entities:Object.fromEntries((p.get('ids')||'').split('|').filter(q=>entities[q]).map(q=>[q,entities[q]]))};
  else if(action==='parse'){if(pt)altCalls++;result={parse:{revid:pt?123002:123001,text:pt?ptHTML:enHTML}};}
  else if((p.get('prop')||'').includes('revisions')){profileCalls++;result={query:{pages:p.get('titles').split('|').map(x=>{if(x===outgoingName)return {title:x,pageid:12342,pageprops:{wikibase_item:'Q99901'},revisions:[{revid:23456,slots:{main:{content:departedProfile}}}]};const i=names.indexOf(x);return i<0||i===12?{title:x,missing:true}:{title:x,pageid:10000+i,pageprops:{wikibase_item:'Q'+(90000+i)},revisions:[{revid:20000+i,slots:{main:{content:profile(i)}}}]}})}};}
  else result={query:{pages:[{title:pt?'Fixture Eleven Futebol Clube':'Fixture Eleven FC',pageid:pt?345:344,pageprops:{wikibase_item:'Q12345'}}]}};
  return new Response(JSON.stringify(result),{status:200,headers:{'Content-Type':'application/json'}});
 };
 const feed=await W.createFeed({clubs:[club,old],scope:t=>t.id===club.id,force:true,getRoster:id=>id===club.id?{players:[out,held]}:{players:[]},natCode:x=>/Brazil|Brasil|BRA/i.test(x)?'BRA':'UNK',fetchImpl:mock});
 assert(altCalls>0&&profileCalls>0,'Alternate roster API not used');
 const roster=feed.rosters.find(r=>r.clubId===club.id);assert(roster&&roster.players.length===13&&roster.evidenceUrl.includes('pt.wikipedia.org'),JSON.stringify(feed));
 assert(roster.status==='partial'&&roster.players.filter(p=>p.membership.confirmed).length===11,'Confirmed/unconfirmed observations: '+JSON.stringify(roster));
 assert(roster.players[3].natCode==='BRA','Wikidata country fallback failed');
 const departure=feed.rosters.find(r=>r.outboundFrom===club.id);assert(departure?.clubId===old.id&&departure.players.length===1&&departure.players[0].name===outgoingName,'Verified outbound player not observed '+JSON.stringify(feed));
 const orig={name:names[0],age:25,dob:born+'-05-07',natCode:'BRA',pos:'GOL',editorOvr:87,skillOverride:{pace:92},star:true,real:true,identityKey:'wikidata:Q90000',externalIds:{wikipedia:'en:54321',wikidata:'Q90000'},custom:{intact:1}};
 const transfer={name:names[1],age:25,natCode:'BRA',pos:'LAT',editorOvr:79,custom:{oldId:77},real:true};
 const memory={source:{players:[orig,out,held],coach:{name:'Coach original'}},old:{players:[transfer,{name:'Old keeper unaffected',age:29,natCode:'BRA',pos:'GOL',editorOvr:62,real:true}],coach:{name:'Other coach'}}};
 const adapter={clubs:[club,old],getRoster:id=>memory[id]};
 const plan=await C.buildPlan(feed,adapter,{scope:t=>t.id===club.id});
 assert(plan.operations.some(o=>o.type==='transfer'&&o.name===transfer.name&&o.method==='verified-former-club-composite'),'Legacy transfer not applied '+JSON.stringify(plan.issues));
 assert(plan.operations.some(o=>o.type==='transfer'&&o.name===outgoingName&&o.from===club.id&&o.to===old.id),'Verified departure did not move');
 assert(plan.operations.some(o=>o.type==='update'&&o.name===orig.name),'Stable cross-language identity not linked '+JSON.stringify(plan.issues));
 assert(plan.operations.filter(o=>o.type==='add').length>=8,'Verified new players not added '+JSON.stringify(plan.issues));
 assert(!plan.operations.some(o=>[names[4],names[12]].includes(o.name)),'Unconfirmed player applied');
 const changed=C.stage(plan,adapter);assert(changed.source.players.length===12,'Wrong number after staging');
 assert(changed.source.players.find(p=>p.name===orig.name).editorOvr===87&&changed.source.players.find(p=>p.name===orig.name).skillOverride.pace===92&&changed.source.players.find(p=>p.name===orig.name).custom.intact===1,'Existing rating/attributes changed');
 assert(changed.source.players.find(p=>p.name===transfer.name).editorOvr===79&&!changed.old.players.some(p=>p.name===transfer.name),'Original identity was cloned or lost');
 assert(changed.old.players.find(p=>p.name===outgoingName)?.editorOvr===83&&!changed.source.players.some(p=>p.name===outgoingName)&&changed.source.players.some(p=>p.name===heldName),'Departure or absent-only protection failed');
 assert(changed.source.coach.name==='Coach original'&&changed.old.coach.name==='Other coach','Player staging altered coach');
 Object.assign(memory,changed);
 const repeat=await C.buildPlan(feed,adapter,{scope:t=>t.id===club.id});assert(repeat.operations.length===0,'Repeat not idempotent '+JSON.stringify(repeat.operations));
 // Replay the full-base browser regression using the SAME names and date
 // of birth. A surname/initial collision must not outweigh two different
 // verified Wikidata IDs; an unlinked legacy candidate must remain blocked.
 const sig='Futbr Verificado Fixture',fresh='Futbr Novo Fixture',dob=born+'-05-07';
 const existing={name:sig,age:25,dob,natCode:'BRA',pos:'MEI',real:true,editorOvr:82,skillOverride:{pace:91},externalIds:{wikidata:'Q999999991'},identityKey:'wikidata:Q999999991'};
 const observe=(id,name,q)=>({id:'pt:'+id,name,dob,natCode:'BRA',pos:'MEI',externalIds:{wikidata:q,wikipedia:'pt:'+id},wikiTitle:name,wikiLang:'pt',membership:{status:'current',confirmed:true}});
 const observedTransfer=observe(999999991,sig,'Q999999991'),observedNew=observe(999999992,fresh,'Q999999992');
 const narrow=players=>({...feed,rosters:[{...roster,status:'partial',complete:false,players}],warnings:[]});
 const sample={source:{players:[]},old:{players:[existing]}};
 const sampleAdapter={clubs:[club,old],getRoster:id=>sample[id]};
 const two=await C.buildPlan(narrow([observedTransfer,observedNew]),sampleAdapter,{scope:t=>t.id===club.id});
 assert(two.operations.length===2&&two.operations.some(o=>o.type==='transfer'&&o.name===sig)&&two.operations.some(o=>o.type==='add'&&o.name===fresh),'False duplicate on distinct verified Wikidata identities: '+JSON.stringify(two.issues));
 const twoStaged=C.stage(two,sampleAdapter);
 assert(twoStaged.source.players.length===2&&twoStaged.old.players.length===0&&twoStaged.source.players.find(p=>p.name===sig).editorOvr===82&&twoStaged.source.players.find(p=>p.name===sig).skillOverride.pace===91,'Same birthday distinct identities lost data');
 // Without independent identity evidence same token + birthday remains an
 // unresolved possible duplicate. Do not relax broad duplicate protections.
 const unlinked={...existing};delete unlinked.externalIds;delete unlinked.identityKey;
 sample.old={players:[unlinked]};
 const ambiguous=await C.buildPlan(narrow([observedNew]),sampleAdapter,{scope:t=>t.id===club.id});
 assert(ambiguous.operations.length===0&&ambiguous.issues.some(i=>i.type==='possible-duplicate'),'Ambiguous legacy player was duplicated');
 sample.old={players:[existing]};
 const exactConflict=await C.buildPlan(narrow([{...observedNew,name:sig,wikiTitle:sig}]),sampleAdapter,{scope:t=>t.id===club.id});
 assert(exactConflict.operations.length===0&&exactConflict.issues.some(i=>i.type==='id-conflict'),'Existing exact-name/ID conflict was overwritten');
 return {ok:true,version:'18.418.0',mixedColumnLayouts:true,partialPositiveEvidence:true,alternateLanguageRoster:true,numberedCareerMembership:true,datedWikidataMembership:true,conflictsAndPastFutureBlocked:true,nationalityFallback:true,crossLanguageIdentity:true,legacyTransferNoDuplicate:true,sameBirthdayDistinctPlayers:true,similarNamesDistinctVerifiedIds:true,ambiguousLegacyStillBlocked:true,exactIdConflictBlocked:true,existingAttributesPreserved:true,coachIndependent:true,verifiedDeparture:true,absenceNeverDeletes:true,idempotent:true,confirmed:11,operations:plan.operations.length,transferCount:plan.operations.filter(x=>x.type==='transfer').length};
}
"""
# Real app UI, native local base and IDB. The only substituted dependency is
# the already-validated network feed; the standalone test above exercises its
# API extraction independently.
APP_HOOK=r"""
window.__fbr18418={
 async setup(seed){
  state=null;v548Session={plan:'author',username:'fixture'};dataCountry='bra';
  await v310StartRosterLoad();await window.FutBRRosterSync.restore();
  const tid='t0',oid='x_ecu_1',sig='Futbr Verificado Fixture',fresh='Futbr Novo Fixture';
  const born=(new Date().getUTCFullYear()-25)+'-05-07';
  if(seed){
   const src=rosterCache[oid]??BundledRosters[oid];
   if(!src||!Array.isArray(src.players)||src.players.length>58)throw Error('Origin fixture base invalid');
   const synthetic={name:sig,age:25,dob:born,natCode:'BRA',pos:'MEI',real:true,editorOvr:82,skillOverride:{pace:91},externalIds:{wikidata:'Q999999991'},identityKey:'wikidata:Q999999991'};
   const r={...src,players:[...src.players,synthetic],futbrSync:{authoritative:true,revision:1}};
   const disk=await dbRead(V240_ROSTER_OVERRIDE_KEY)||{};await dbWrite(V240_ROSTER_OVERRIDE_KEY,{...disk,[oid]:r});rosterCache[oid]=r;
  }
  const t=WorldCatalog.clubs.find(c=>c.id===tid),now=new Date(),stamp=now.toISOString();
  const obs=(id,name,q)=>({id:'pt:'+id,name,dob:born,natCode:'BRA',pos:'MEI',externalIds:{wikidata:q,wikipedia:'pt:'+id},wikiTitle:name,wikiLang:'pt',membership:{status:'current',confirmed:true},evidenceUrl:'https://pt.wikipedia.org/wiki/'+name.replaceAll(' ','_')});
  window.__fbr18418Fixture={schemaVersion:1,releaseId:'wiki-fixture-'+(+now),revision:+now,asOf:stamp.slice(0,10),publishedAt:stamp,expiresAt:new Date(+now+86400000).toISOString(),sources:[{id:'wikipedia',name:'Wikipedia fixture',authorized:true,rightsReference:'Synthetic test only'}],clubs:[{gameId:tid,name:t.name,country:t.country}],rosters:[{clubId:tid,sourceId:'wikipedia',status:'partial',complete:false,observedAt:stamp,players:[obs(999999991,sig,'Q999999991'),obs(999999992,fresh,'Q999999992')]}],coaches:[],warnings:[]};
  return this.saved();
 },
 open(){window.FutBRRosterSync.open();},
 async saved(){
  const tid='t0',oid='x_ecu_1',filter=r=>(r?.players||[]).filter(p=>p.name.startsWith('Futbr ')&&p.name.endsWith(' Fixture'));
  const disk=await dbRead(V240_ROSTER_OVERRIDE_KEY)||{};
  return {target:filter(rosterCache[tid]),origin:filter(rosterCache[oid]),diskTarget:filter(disk[tid]),diskOrigin:filter(disk[oid]),workerTarget:filter(v310RosterOverrides[tid]),workerOrigin:filter(v310RosterOverrides[oid]),targetCoach:rosterCache[tid]?.coach,originCoach:rosterCache[oid]?.coach};
 }
};
"""
def test_real_app(root,full,browser):
 import mimetypes,time
 from urllib.parse import urlsplit,unquote
 a='window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'
 b='async function requestFeed(signal){'
 assert full.count(a)==1 and full.count(b)==1
 html=full.replace(a,"window.__fbr18418Sync={snapshot:()=>({phase:S.phase,busy:S.busy,result:S.result,diagnostic:S.diagnostic})};\n"+a,1)
 html=html.replace(b,b+"\n if(window.__fbr18418Fixture)return window.__fbr18418Fixture;",1)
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
 def ready():
  page.goto('http://localhost:8418/',wait_until='domcontentloaded',timeout=180000)
  until=time.monotonic()+90
  while not page.evaluate('()=>!!window.__fbr18418&&!!window.__fbr18418Sync'):
   if time.monotonic()>until:raise AssertionError('Real app hooks unavailable')
   page.wait_for_timeout(100)
 def wait_phase(expected):
  until=time.monotonic()+120
  while True:
   x=page.evaluate('()=>window.__fbr18418Sync.snapshot()')
   if not x['busy']:
    if x['phase']==expected:return x
    if x['phase'] in ('error','cancelled','unavailable','unconfirmed','nochange'):raise AssertionError('Real app update: '+json.dumps(x,ensure_ascii=False))
   if time.monotonic()>until:raise AssertionError('Wait phase '+expected+': '+json.dumps(x,ensure_ascii=False))
   page.wait_for_timeout(100)
 def saved():return page.evaluate('()=>window.__fbr18418.saved()')
 def open_ui():page.evaluate('()=>window.__fbr18418.open()')
 def names(rows):return {p['name'] for p in rows}
 sig='Futbr Verificado Fixture';fresh='Futbr Novo Fixture'
 try:
  ready();before=page.evaluate('()=>window.__fbr18418.setup(true)')
  assert names(before['origin'])=={sig} and not before['target'],before
  open_ui();page.locator('#fbrsync-scope').select_option('club');page.locator('#fbrsync-club').select_option('t0')
  page.locator('[data-fbrsync="consult"]').click();x=wait_phase('partial')
  assert x['result']['players']==2 and x['result']['playerTransfers']==1 and x['result']['playerAdditions']==1,x
  stored=saved()
  for k in ('target','diskTarget','workerTarget'):assert names(stored[k])=={sig,fresh},stored
  for k in ('origin','diskOrigin','workerOrigin'):assert not stored[k],stored
  moved=next(p for p in stored['target'] if p['name']==sig);assert moved['editorOvr']==82 and moved['skillOverride']['pace']==91
  assert stored.get('targetCoach')==before.get('targetCoach') and stored.get('originCoach')==before.get('originCoach')
  ready();page.evaluate('()=>window.__fbr18418.setup(false)');reload=saved()
  assert names(reload['target'])=={sig,fresh} and not reload['origin'] and names(reload['workerTarget'])=={sig,fresh},reload
  open_ui();page.locator('[data-fbrsync="undo"]').click();wait_phase('restored');undone=saved()
  assert not undone['target'] and not undone['diskTarget'] and not undone['workerTarget'],undone
  assert names(undone['origin'])=={sig} and names(undone['diskOrigin'])=={sig} and names(undone['workerOrigin'])=={sig},undone
  return dict(actualPlayerButton=True,actualPlayerIndexedDB=True,newCareerOverrideObserved=True,actualPlayerReload=True,actualPlayerUndo=True)
 finally:page.close()

def main():
 pre=sys.argv[1]=='--preflight';root=None if pre else Path(sys.argv[1]).resolve()
 if pre:
  source=patch(Path(__file__).with_name('fixture_roster_18418.js').read_text(encoding='utf8'),fixture=True)
 else:
  full=(root/'src/index.html').read_text(encoding='utf8')
  a=full.index('/* FutBR Manager: pure, conservative roster reconciliation.')
  b=full.index('/* FutBR 18.152: deterministic palette extraction',a)
  source=full[a:b];assert MARK in source
  assert "summary.playersConfirmed=feed.rosters.reduce" in full and "window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'1.4.0'" in full
 with sync_playwright() as pw:
  executable=None if Path(pw.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('chromium-browser')
  browser=pw.chromium.launch(headless=True,args=['--disable-dev-shm-usage','--no-sandbox'],**({'executable_path':executable} if executable else {}))
  page=browser.new_page();page.set_default_timeout(120000);page.add_script_tag(content=source)
  report=page.evaluate(JS);page.close()
  if root:report.update(test_real_app(root,full,browser))
  browser.close()
 if root:report['sourceSha256']=hashlib.sha256(full.encode()).hexdigest();(root/'player-roster-updates-18418-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
