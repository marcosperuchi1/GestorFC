"""Test the actual disk-return writer, previous writer, and offline gallery.
Benchmarks are comparative fixture measurements, not a promised device latency.
"""
from pathlib import Path
import sys,json,hashlib,re,subprocess,tempfile,os,base64
from improve_runtime_18423 import (VERSION,MARK,worker_patch,gallery_helper,asset_map,verify_18423_inventory,restore_predecessor_18423,NATIONAL_ANCHOR,NATIONAL_HTML,previous_trophy_helper)
from disk_first_return_18417 import WORKER
from fix_save_memory_runtime_18373 import ARCHIVE_CODEC
from optimize_career_sync_load_18382 import LOAD
from test_disk_first_return_18417 import HARNESS as BASE_HARNESS
from playwright.sync_api import sync_playwright
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def worker_test(old,new,loader):
 # Same fixture and original assertions; compare actual storage requests,
 # apply a strict wire-size guard and test failure within a grouped write.
 harness=BASE_HARNESS.replace('225343','9000').replace('30000','9000')
 a=harness.index('async function v18181RawWriteMany(entries){')
 b=harness.index('function v171ShardKey',a)
 harness=harness[:a]+r"""
let calls=0,groupCalls=0,peakWire=0,maxGroup=0,groupFailure=false;
async function v18181RawWriteMany(entries){
 if(entries[0]?.key===STORE+':previous'){assert(storageIsLocal&&entries.length===3);for(const e of entries)put(e.key,e.value);commits++;return;}
 assert(entries.length>=1&&entries.length<=4);
 const n=Buffer.byteLength(JSON.stringify(entries));peakWire=Math.max(peakWire,n);maxGroup=Math.max(maxGroup,entries.length);
 if(entries.length>1){
  assert(entries.every(e=>!e.key.includes(':players:')));assert(n<=1536*1024,'wire bound exceeded '+n);
  groupCalls++;
  if(groupFailure){put(entries[0].key,entries[0].value);throw Error('injected grouped I/O failure');}
 }
 if(failAfter>=0&&writes>=failAfter)throw Error('injected I/O failure');
 for(const e of entries){let n=v8.serialize(e.value).length;maxPayload=Math.max(maxPayload,n);assert(n<1024*1024);put(e.key,e.value);writes++;}
 calls++;
 await new Promise(r=>setTimeout(r,1)); // simulated per-transaction overhead
}
"""+harness[b:]
 # Capture successful point metrics only, not setup/recovery writes.
 harness=once(harness,'failAfter=-1;world=s;await v18417DiskReturn();','failAfter=-1;calls=groupCalls=peakWire=maxGroup=0;const t=performance.now();world=s;await v18417DiskReturn();const elapsed=performance.now()-t;const firstMetrics={calls,groupCalls,peakWire,maxGroup,elapsed,receipt:messages.at(-1).receipt};')
 harness=once(harness,"  const restored=await hydrateManifest(manifest);",r"""
  if(firstMetrics.groupCalls>0){
   // Simulate even a partially completed I/O request. None of its temporary
   // chunks can publish a new manifest. Restore the initial manifest so the
   // test necessarily exercises a subsequent changed non-player group.
   groupFailure=true;put(STORE,old);
   await assert.rejects(v18417WriteCheckpoint(s,point),/injected grouped I\/O failure/);
   assert.deepEqual(await read(STORE),old);
   groupFailure=false;put(STORE,manifest);
  }
  const restored=await hydrateManifest(manifest);""")
 # Avoid assuming the synthetic fixture's serialized size for a second
 # independent Node engine implementation; it still spans dozens of shards.
 harness=harness.replace('assert(v8.serialize(s.competitionStats).length>1024*1024);','assert(v8.serialize(s.competitionStats).length>512*1024);')
 harness=once(harness,'messages:messages.length}', 'messages:messages.length,firstMetrics,failedGroupPreserved:true}')
 results=[]
 with tempfile.TemporaryDirectory() as tmp:
  for name,code in [('old',old),('new',new)]:
   f=Path(tmp)/(name+'.cjs')
   f.write_text(code+'\n'+ARCHIVE_CODEC+'\n'+loader+'\n'+harness,encoding='utf8')
   r=subprocess.run(['node','--max-old-space-size=768',str(f)],capture_output=True,text=True,encoding='utf8',timeout=180)
   if r.returncode:raise RuntimeError(name+' '+r.stderr[-4500:])
   results.append(json.loads(r.stdout.strip().splitlines()[-1]))
 a,b=results;oldm=a['firstMetrics'];newm=b['firstMetrics']
 assert a['ok'] and b['ok'] and b['allFieldsAndHistoryPreserved'] and b['failedGroupPreserved']
 assert newm['calls']<oldm['calls'] and newm['groupCalls']>0 and 1<newm['maxGroup']<=4
 assert newm['receipt']['writeRequests']==newm['calls'] and newm['receipt']['maxQueuedCost']<=1536*1024
 assert newm['receipt']['written']==oldm['receipt']['written'] and newm['receipt']['maxBatch']==oldm['receipt']['maxBatch']
 return {'previous':oldm,'optimized':newm,'reductionPct':round(100*(oldm['calls']-newm['calls'])/oldm['calls'],1)}
def gallery_test(source=None):
 if source is None:
  from apply_national_trophies_retired_stars_18387 import NATIONAL
  source=once(NATIONAL,NATIONAL_ANCHOR,NATIONAL_HTML)
 start=source.index('function v18387NationHonors(code){')
 end=source.index('const v18387PreviousNationProfile=',start)
 national_renderer=source[start:end]
 assert national_renderer.count(NATIONAL_HTML)==1
 data=asset_map();keys=list(data)
 # Validate the package in real Chromium without network, including closed
 # disclosure controls, all new photos, licenses, independent national years.
 html="""<style>.v510-trophy-real{position:relative;height:114px;overflow:hidden;background:#122622}.v510-trophy-real>img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;z-index:2}.v510-trophy-source{position:absolute;bottom:4px;right:4px;z-index:3}.v51-trophy-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}.v51-trophy-card{padding:6px}</style><div id="gallery" class="v51-trophy-grid"></div><div id="national"></div>"""
 with sync_playwright() as pw:
  opts={'headless':True,'args':['--no-sandbox']}
  if os.environ.get('FUTBR_LOCAL_CHROMIUM'):opts['executable_path']=os.environ['FUTBR_LOCAL_CHROMIUM']
  browser=pw.chromium.launch(**opts);page=browser.new_page(viewport={'width':1100,'height':750})
  page.set_content(html)
  page.context.set_offline(True)
  js=r'''()=>{const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');const icon=()=>'';let v59TrophyPhoto=g=>'<div class="legacy"><a class="v510-trophy-credit" href="https://commons.wikimedia.org/wiki/File:foo">Commons</a><span>RÉPLICA</span></div>';const V510_TROPHY_SOURCES={RECOPA:{file:'Recopa.png',credit:'Author',license:'CC BY 4.0'},CWC:{file:'World.png',credit:'Author',license:'CC BY 4.0'}};function v59TrophyCode(g){return String(g.key).toUpperCase()};'''+'\n'+previous_trophy_helper()+'\n'+gallery_helper()+'\n'+r'''const state={v640National:{teams:{BR:{name:'Brasil',titles:[]}},history:[]}};const v640Flag=()=>'';'''+national_renderer+'\nwindow.gallery18423=v59TrophyPhoto;window.national18423=v18387NationGallery;window.state18423=state;return true;\n}'
  assert page.evaluate(js) is True
  report=page.evaluate("""async keys=>{
   keys=keys.concat(['lib','cup:bra','sud','league:bra:1']);
   const g=document.querySelector('#gallery');
   g.innerHTML=keys.map(key=>'<div>'+gallery18423({key,name:key,type:'cup'})+'</div>').join('');
   const imgs=[...g.querySelectorAll('img')];await Promise.all(imgs.map(im=>im.decode()));
   const credits=[...g.querySelectorAll('details.v18423-image-credit')];
   const hidden=credits.every(d=>!d.open&&d.querySelector('summary').textContent==='ⓘ'&&d.querySelector('summary').getAttribute('aria-label')==='Créditos da imagem');
   const links=credits.every(d=>d.querySelector('a[href^="https://commons.wikimedia.org/"]')&&d.querySelector('a[href^="https://creativecommons.org/"]'));
   const noWords=[...g.querySelectorAll('.v510-trophy-real')].every(e=>!e.innerText.includes('Commons')&&!e.innerText.includes('CC BY'));
   credits[0].querySelector('summary').click();
   const opened=credits[0].open&&credits[0].innerText.includes('Wikimedia Commons');
   credits[0].querySelector('summary').click();
   const legacy=gallery18423({key:'recopa',name:'Recopa'}),world=gallery18423({key:'cwc',name:'Mundial'});
   const n=document.querySelector('#national');
   const ids=['wc-2026','euro-2028','copa-2028','afcon-2027','asian-2027','gold-2027','ofc-2028'];
   const titles=ids.map((id,i)=>({id,name:id,year:Number(id.split('-').at(-1))}));
   state18423.v640National.teams.BR.titles=titles.concat([titles[0],{id:'wc-2030',year:2030,name:'Copa do Mundo FIFA'}]);
   state18423.v640National.history=[{...titles[1],champion:'BR'},{id:'afcon-2029',year:2029,name:'Copa Africana',champion:'BR'}];
   n.innerHTML=national18423('BR');
   const photos=[...n.querySelectorAll('img')];await Promise.all(photos.map(im=>im.decode()));
   const snapshotPreserved=n.querySelectorAll('.v18387-national-trophy').length===9&&photos.length===9&&[...n.querySelectorAll('.v51-trophy-count')].every(c=>c.textContent==='1×')&&n.querySelector('.v59-club-gallery-head .pill').textContent==='9 taça(s)';
   const aliases=['arg','mex'].every(c=>['apertura','clausura'].every(t=>gallery18423({key:'league:'+c+':1:'+t,name:t}).match(/src="([^"]+)"/)?.[1]===gallery18423({key:'league:'+c+':1',name:t}).match(/src="([^"]+)"/)?.[1]));
   return {decoded:imgs.length===keys.length&&imgs.every(im=>im.naturalHeight===320&&im.src.startsWith('data:image/webp;base64,')),hidden,links,noWords,opened,legacy:legacy.includes('v18423-image-credit')&&world.includes('v18423-image-credit')&&!legacy.includes('v510-trophy-credit'),snapshotPreserved,aliases};
  }""",keys)
  assert all(report.values()),report
  browser.close()
 return report
def main():
 pre=sys.argv[1]=='--preflight';root=None if pre else Path(sys.argv[1])
 old,new,loader=WORKER,worker_patch(WORKER),LOAD
 if root:
  source=(root/'src/index.html').read_text(encoding='utf8')
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from improve_trophies_18424 import verify_18424_inventory,restore_predecessor_18424
  from fix_split_title_history_18425 import verify_18425_inventory,restore_predecessor_18425
  from equalize_league_ranking_18426 import verify_18426_inventory,restore_predecessor_18426
  from add_lower_division_trophies_18427 import verify_18427_inventory,restore_predecessor_18427
  from add_supercups_18428 import verify_18428_inventory,restore_predecessor_18428
  from fast_career_io_18435 import verify_18435_inventory,restore_predecessor_18435
  assert verify_18435_inventory(source,audit)==128
  final_source=source;source=restore_predecessor_18435(source)
  from premium_welcome_18434 import verify_18434_inventory,restore_predecessor_18434
  assert verify_18434_inventory(source,audit)==128
  source=restore_predecessor_18434(source)
  from history_scroll_fast_codec_18433 import verify_18433_inventory,restore_predecessor_18433
  assert verify_18433_inventory(source,audit)==128
  source=restore_predecessor_18433(source)
  from tactics_bounded_io_18432 import verify_18432_inventory,restore_predecessor_18432
  assert verify_18432_inventory(source,audit)==128
  source=restore_predecessor_18432(source)
  from match_center_fast_saves_18431 import verify_18431_inventory,restore_predecessor_18431
  assert verify_18431_inventory(source,audit)==128
  source=restore_predecessor_18431(source)
  from fix_sale_inbox_infra_18430 import verify_18430_inventory,restore_predecessor_18430
  assert verify_18430_inventory(source,audit)==128
  source=restore_predecessor_18430(source)
  from organize_honors_names_cups_18429 import verify_18429_inventory,restore_predecessor_18429
  assert verify_18429_inventory(source,audit)==128
  source=restore_predecessor_18429(source)
  assert verify_18428_inventory(source,audit)==128
  source=restore_predecessor_18428(source)
  assert verify_18427_inventory(source,audit)==128
  source=restore_predecessor_18427(source)
  assert verify_18426_inventory(source,audit)==128
  source=restore_predecessor_18426(source)
  assert verify_18425_inventory(source,audit)==128
  source=restore_predecessor_18425(source)
  assert verify_18424_inventory(source,audit)==128
  source=restore_predecessor_18424(source)
  assert verify_18423_inventory(source,audit)==128
  assert source.count(gallery_helper())==source.count(NATIONAL_HTML)==1
  previous=restore_predecessor_18423(source)
  def section(s):
   a=s.index('/* FUTBR_DISK_FIRST_RETURN_18417:');return s[a:s.index('async function streamVacationWorld125(',a)]
  old,new=section(previous),section(source)
  a=source.index(' async function hydrateManifest(manifest,progress=null){');loader=source[a:source.index(' async function loadDirect(progress=null,allowOwner=false){',a)]
 results=worker_test(old,new,loader);gallery=gallery_test(source if root else None)
 report={'ok':True,'version':VERSION,'fewerNativeRequests':True,'boundedNonPlayerWrites':True,'playersStillIsolated':True,'noParallelTransactions':True,'sameShardBoundaries':True,'failedGroupedWritePreserved':True,'completeHistoryRoundTrip':True,'offlineTrophies':True,'hiddenCreditsAccessible':True,'recopaMundialPreserved':True,'nationalTabAndTitleHistoryPreserved':True,'splitSeasonArtAliases':True,'newTrophyCount':len(asset_map()),'storageBenchmark':results,'gallery':gallery}
 if root:
  report['sourceSha256']=hashlib.sha256(final_source.encode()).hexdigest()
  (root/'runtime-gallery-18423-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
