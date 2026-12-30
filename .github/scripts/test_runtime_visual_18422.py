"""Browser tests for the actual new drag helper, offline assets and task yield."""
from pathlib import Path
import sys,json,hashlib,base64,os,subprocess,tempfile
from playwright.sync_api import sync_playwright
from improve_runtime_18422 import (
 DRAG_HELPER,DRAG_ANCHOR,NEW_DRAG,OLD_DRAG,OLD_YIELD,NEW_YIELD,TROPHY_ANCHOR,trophy_helper,
 patch,restore_predecessor,verify_18422_inventory,VERSION,WORKER_YIELD,NEW_WORKER_YIELD,NEW_PAINT)
def main():
 pre=sys.argv[1]=='--preflight';root=None if pre else Path(sys.argv[1])
 drag,trophies,yieldcode=DRAG_HELPER,trophy_helper(),NEW_YIELD
 if root:
  source=(root/'src/index.html').read_text(encoding='utf8')
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from improve_runtime_18423 import verify_18423_inventory,restore_predecessor_18423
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
  source=restore_predecessor_18423(source)
  assert verify_18422_inventory(source,audit)==128
  assert source.count(NEW_DRAG)==source.count(DRAG_HELPER)==source.count(trophies)==source.count(NEW_YIELD)==source.count(WORKER_YIELD)==source.count(NEW_WORKER_YIELD)==source.count(NEW_PAINT)==1
  # The predecessor is reconstructed byte-for-byte: the live drop and
  # tournament logic, all storage chunk sizes and historical fields survive.
  assert patch(restore_predecessor(source)).replace("const EDITION='18.421.0';","const EDITION='18.422.0';",1).replace("window.GestorFC.version='18.421.0';window.GestorFC.visualVersion='18.421.0';","window.GestorFC.version='18.422.0';window.GestorFC.visualVersion='18.422.0';",1)==source
 with tempfile.TemporaryDirectory() as tmp:
  f=Path(tmp)/'cooperative.cjs';f.write_text(NEW_YIELD+'\n'+WORKER_YIELD+'\n'+NEW_PAINT+'\n'+"const assert=require('node:assert/strict');\nlet heartbeats=0,lookups=0,first={textContent:'',isConnected:true},second={textContent:'',isConnected:true},current=first;\nconst v18417Disk={},document={getElementById(){lookups++;return {querySelector(){return current}}}},v18416Heartbeat=()=>heartbeats++;\nv18417Paint(46);v18417Paint(46.5);v18417Paint(47);assert.equal(lookups,1);assert.equal(first.textContent,'47%');\nfirst.isConnected=false;current=second;v18417Paint(48);assert.equal(lookups,2);assert.equal(second.textContent,'48%');assert.equal(heartbeats,4);\n(async()=>{\n let n=120,t=performance.now();for(let i=0;i<n;i++)await new Promise(r=>setTimeout(r,0));const old=performance.now()-t;\n t=performance.now();for(let i=0;i<n;i++)await yieldUI();const updated=performance.now()-t;\n t=performance.now();for(let i=0;i<n;i++)await v18422WorkerYield();const worker=performance.now()-t;\n let schedulerCalls=0;globalThis.scheduler={yield(){schedulerCalls++;return new Promise(r=>setImmediate(r))}};await yieldUI();await v18422WorkerYield();assert.equal(schedulerCalls,2);\n globalThis.scheduler=undefined;globalThis.MessageChannel=undefined;await yieldUI();await v18422WorkerYield();\n console.log(JSON.stringify({ok:true,taskCount:n,oldTimerMs:Math.round(old),messageChannelMs:Math.round(updated),workerMs:Math.round(worker),fallback:true,heartbeatPreserved:true,cacheRevalidated:true}));\n})().catch(e=>{console.error(e);process.exitCode=1});\n",encoding='utf8')
  r=subprocess.run(['node',str(f)],text=True,encoding='utf8',capture_output=True,timeout=25)
  if r.returncode:raise RuntimeError(r.stderr)
  cooperative=json.loads(r.stdout.strip().splitlines()[-1]);assert cooperative['ok'] and cooperative['heartbeatPreserved'] and cooperative['cacheRevalidated']
 with sync_playwright() as pw:
  opts={'headless':True,'args':['--no-sandbox']}
  if os.environ.get('FUTBR_LOCAL_CHROMIUM'):opts['executable_path']=os.environ['FUTBR_LOCAL_CHROMIUM']
  browser=pw.chromium.launch(**opts)
  page=browser.new_page(viewport={'width':1000,'height':750})
  page.set_content("""<style>
  .v600-tactics-page{display:flex}.v5-pitch{width:440px;height:420px;position:relative;overflow:hidden;background:#143f25}
  .v5-footballer{position:absolute;display:flex;flex-direction:column;align-items:center;width:116px;height:108px;border-radius:16px;background:#af2822;color:#fff;padding:4px}
  .v5-reserve{display:flex;width:300px;height:60px;background:#af2822;align-items:center}
  .v5-shirt{font-weight:bold}.v5-energy{background:green;color:white}.v5-pitch .v5-shirt{font-size:24px}
  </style><div class="v600-tactics-page"><div class="v5-pitch" data-v5-board="club"><button class="v5-footballer" data-v5-player="starter" data-v5-context="club" style="top:15%;left:20%"><span class="v5-shirt">89</span><span>Starter</span></button></div>
  <div><button id="source" class="v5-reserve v538-kit-card" draggable="true" data-v5-player="p1" data-v5-context="club" style="--v538-kit-bg:#af2822"><span class="v5-shirt">77</span><span class="v5-tile-name">Saad Al-Mutairi</span><span class="v5-tile-meta"><span class="v150-role">ZAG</span></span><span class="v5-energy" data-energy="100%">100%</span><span class="v5-condition">100%</span></button></div></div><div id="gallery"></div>""")
  # Explicitly return a boolean: Playwright invokes a bare function-valued
  # result with its evaluation argument (null when omitted).
  assert page.evaluate("()=>{\n"+drag+"\nwindow.v18422SetDragImage=v18422SetDragImage;return true;\n}") is True
  result=page.evaluate("""()=>{
    const source=document.getElementById('source'),sample=document.querySelector('.v5-footballer'),box=sample.getBoundingClientRect();let output=null;
    const original=source.outerHTML;
    v18422SetDragImage({dataTransfer:{setDragImage:(p,x,y)=>{const r=p.getBoundingClientRect();output={w:r.width,h:r.height,x,y,
      sameSize:r.width===box.width&&r.height===box.height,pitchCard:p.classList.contains('v5-footballer')&&!p.classList.contains('v5-reserve'),
      meta:p.querySelector('.v5-tile-name').textContent==='Saad Al-Mutairi'&&p.querySelector('.v5-shirt').textContent==='77'&&p.querySelector('.v150-role').textContent==='ZAG'&&p.querySelector('.v5-energy').dataset.energy==='100%',
      noninteractive:getComputedStyle(p).pointerEvents==='none'&&!p.hasAttribute('data-v5-player')&&p.getAttribute('aria-hidden')==='true',
      kit:p.style.getPropertyValue('--v538-kit-bg')==='#af2822',sourceUnchanged:source.outerHTML===original};}}},source);
    return output;
  }""")
  assert result and all(result[k] for k in ('sameSize','pitchCard','meta','noninteractive','kit','sourceUnchanged')),result
  assert abs(result['x']-result['w']/2)<=1 and abs(result['y']-result['h']/2)<=1
  page.wait_for_function("!document.querySelector('.v18422-drag-image')")
  # Verify every embedded WEBP actually decodes with no network connection,
  # and the existing Recopa/Mundial and other cups still use original renderer.
  assert page.evaluate("()=>{\nvar esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\"/g,'&quot;');var v59TrophyPhoto=g=>'ORIGINAL:'+g.key;\n"+trophies+"\nwindow.gallery18422=v59TrophyPhoto;return true;\n}") is True
  context=page.context;context.set_offline(True)
  asset_result=page.evaluate("""async()=>{
   const keys=['lib','cup:bra','sud','league:bra:1'];
   const container=document.getElementById('gallery');
   container.innerHTML=keys.map(key=>gallery18422({key,name:key,type:'cup'})).join('');
   await Promise.all(Array.from(container.querySelectorAll('img'),img=>img.decode()));
   return {decoded:container.querySelectorAll('img').length===4&&Array.from(container.querySelectorAll('img')).every(img=>img.naturalHeight===320&&img.src.startsWith('data:image/webp;base64,')),
     credits:container.querySelectorAll('a[href^="https://commons.wikimedia.org/"]').length===4&&container.querySelectorAll('a[href^="https://creativecommons.org/"]').length===4,
     preserved:['recopa','cwc','ucl','cup:eng','league:bra:2'].every(key=>gallery18422({key})==='ORIGINAL:'+key)};
  }""")
  assert all(asset_result.values()),asset_result
  # Compare real timer vs cooperative task. Timings are evidence only, not a
  # flaky release threshold. Each branch is exercised, including old WebView.
  speed=page.evaluate("""async()=>{"""+yieldcode+"""
   const n=64,old=()=>new Promise(r=>setTimeout(r,0)),measure=async fn=>{const t=performance.now();for(let i=0;i<n;i++)await fn();return performance.now()-t};
   let timer=await measure(old),fast=await measure(yieldUI);
   const oldScheduler=globalThis.scheduler,oldChannel=globalThis.MessageChannel;
   Object.defineProperty(globalThis,'scheduler',{value:undefined,configurable:true});
   let fallback=await measure(yieldUI);
   Object.defineProperty(globalThis,'MessageChannel',{value:undefined,configurable:true});
   let timerFallback=await measure(yieldUI);
   Object.defineProperty(globalThis,'scheduler',{value:oldScheduler,configurable:true});
   Object.defineProperty(globalThis,'MessageChannel',{value:oldChannel,configurable:true});
   return {timerMs:timer,cooperativeMs:fast,messageChannelMs:fallback,timerFallbackMs:timerFallback,n};
  }""")
  assert speed['n']==64 and all(speed[k]>=0 for k in ('timerMs','cooperativeMs','messageChannelMs','timerFallbackMs'))
  browser.close()
 report={'ok':True,'version':VERSION,'sameSquareDragCard':True,'originalDragSourceUnchanged':True,'previewCleanup':True,'offlineTrophyImagesDecoded':True,'trophyCreditsAndExistingImagesPreserved':True,'boundedCooperativeYield':True,'fallbackYieldTested':True,'taskTiming':speed,'workerAndHeartbeat':cooperative,'dragGeometry':result}
 if root:
  report['sourceSha256']=hashlib.sha256(final_source.encode()).hexdigest()
  (root/'runtime-visual-18422-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
