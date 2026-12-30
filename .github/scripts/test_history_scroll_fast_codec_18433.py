"""Test long histories, actual refresh markup, and lossless old/new codecs."""
from pathlib import Path
import sys,os,json,hashlib,shutil
from history_scroll_fast_codec_18433 import *
from playwright.sync_api import sync_playwright
from test_disk_player_reuse_18417 import player_codec,codec_from_source
FIELDS=('ok','careerHeaderFixed','allCareerYearsReachable','scrollPositionRetained','unemployedNoticeFits','compactWindowReachable','otherHistoriesReachable','standaloneTableReachable','nativeCodecExercised','codecBytesIdentical','legacyCodecCompatible','invalidBase64Rejected','compressedPlayersIdentical','mixedPlayerFieldsPreserved')
LEGACY=r"""
*{box-sizing:border-box}body{margin:0;color:#eee;background:#15202d;--panel2:#203044}
.main-wrap{margin-left:240px;min-height:100vh}.topbar{height:82px;background:#182632;position:sticky;top:0}.main{padding:12px 20px}.panel{border:1px solid #456;border-radius:10px}
body.v636-career-view .main{height:calc(100vh - 78px);overflow:hidden;display:flex;flex-direction:column}body.v636-career-view #v555-page{flex:1;min-height:0}
#v555-page{height:100%;overflow:hidden}
#v555-notices:not(:empty){height:64px;padding:12px;margin-bottom:12px;border:1px solid #456}
.v636-career-page{height:100%;min-height:0;display:flex;flex-direction:column;gap:10px}.v636-career-head{height:120px;flex:none;background:#202e40}
.v636-career-table-panel{display:flex;flex-direction:column;min-height:0;flex:1;overflow:hidden}.panel-head{flex:0 0 auto;height:60px;padding:16px;background:#203044}
.v636-career-scroll{min-height:0;flex:1;overflow:auto}.v636-career-table thead{position:sticky;top:0}.v636-career-table{width:100%;white-space:nowrap}table{border-collapse:collapse;width:100%}th,td{height:42px;border-bottom:1px solid #456;padding:4px 8px}
.v123-stage,.v126-stage{height:380px;overflow:hidden}.v123-panel,.v126-panel{height:100%;min-height:0;}#modal-root .v123-panel:not([data-v123-panel="career"]){overflow:hidden!important;scrollbar-width:none!important}
.v123-timeline,.v126-timeline{display:grid;gap:6px}.history-card{height:42px;border:1px solid #456}.v123-panel[hidden],.v126-panel[hidden]{display:none!important}
@media(max-width:900px){.main-wrap{margin-left:0}.v636-career-head{height:170px}.v636-career-table-panel{min-height:430px}.v636-career-scroll{max-height:62vh}}
"""
def markup(n=80):
 rows=''.join(f'<tr><td>{2105-i}</td><td>Clube {i}</td><td>{i}</td></tr>' for i in range(n))
 return '<div class="v636-career-page"><section class="v636-career-head">Treinador · salvar · sair</section><section class="panel v636-career-table-panel"><div class="panel-head">Histórico da carreira</div>'+SCROLL_NEW+'<thead><tr><th>Ano</th><th>Clube</th><th>Pts.</th></tr></thead><tbody>'+rows+'</tbody></table></div></section></div>'
def js_render(source):
 if source:
  a=source.index('function v555RenderPage(root){')
  b=source.index('let v555PaletteScheduled=',a)
  return source[a:b].strip()
 return 'function v555RenderPage(root){const page=root.querySelector("#v555-page"),notices=root.querySelector("#v555-notices");notices.innerHTML=v555NoticesHTML();let v18220PageHTML=renderPage();'+RENDER_NEW+'v555LastView=view;}'
def visual(page,source):
 h='<style>'+CSS+'</style><style>'+LEGACY+'</style><div class="main-wrap"><header class="topbar">FutBR Manager</header><main id="main-content" class="main"><div id="v555-notices"></div><div id="v555-page"></div></main></div>'
 render=js_render(source)
 for w,hgt in [(1920,1080),(1366,768),(1024,600),(800,600),(1200,550)]:
  for note in ('','Treinador livre. O histórico permanece disponível.'):
   # set_content replaces the DOM, but can retain global lexical bindings.
   # Isolate each fixture even when the same browser page is reused.
   page.goto('about:blank');page.set_viewport_size({'width':w,'height':hgt});page.set_content(h);page.evaluate('document.body.className="v636-career-view"')
   page.evaluate("""({html,note,render})=>{
    const script=document.createElement('script');script.textContent=
    '(()=>{let view="career",v555LastView="career",v555Perf={pageRenders:0};'+
    'const renderPage=()=>'+JSON.stringify(html)+',v555NoticesHTML=()=>'+JSON.stringify(note)+';'+
    'const v551CleanScreen=()=>{},v554CleanLegacyCopy=()=>{},v548ApplyFeatureLocks=()=>{},v1882EnhanceCountrySelects=()=>{},v54ApplyPositionOrder=()=>{},v5MarkSelection=()=>{},v510ApplyTrophyPhotos=()=>{},v555ScheduleDecor=()=>{};'+render+
    'window.repaintCareer=()=>v555RenderPage(document.body);window.repaintCareer();})();';document.body.appendChild(script);
    if(!document.querySelector('.v636-career-scroll'))throw Error('Career fixture failed to render');
   }""",{'html':markup(),'note':note,'render':render})
   assert page.locator('.v636-career-scroll tbody tr').count()==80,(w,hgt,note,'fixture rows missing')
   report=page.evaluate("""()=>{const el=document.querySelector('.v636-career-scroll'),head=el.querySelector('thead'),last=el.querySelector('tbody tr:last-child'),content=document.querySelector('#main-content'),summary=document.querySelector('.v636-career-head');
   const before=summary.getBoundingClientRect().top,scroll=el.scrollHeight-el.clientHeight;el.scrollTop=scroll;
   const v=el.getBoundingClientRect(),t=last.getBoundingClientRect(),header=head.getBoundingClientRect(),outer=content.getBoundingClientRect();
   const visible=scroll>0&&el.scrollTop>0&&t.bottom<=v.bottom+2&&t.top>=v.top;
   const retained=el.scrollTop;window.repaintCareer();const fresh=document.querySelector('.v636-career-scroll');
   return {reachable:visible,sticky:Math.abs(header.top-v.top)<3,summaryStable:Math.abs(before-document.querySelector('.v636-career-head').getBoundingClientRect().top)<3,retained:Math.abs(fresh.scrollTop-retained)<3,desktopFit:innerWidth<=900||innerHeight<600||v.bottom<=innerHeight+1,rows:fresh.querySelectorAll('tbody tr').length,accessible:fresh.tabIndex===0};}""")
   assert all(v is True for k,v in report.items() if k!='rows') and report['rows']==80,(w,hgt,note,report)
 # Independent long history of each modal, with inactive tab hidden.
 page.set_viewport_size({'width':1366,'height':768})
 cards=''.join(f'<article class="history-card">Ano {i}</article>' for i in range(100))
 modal=''.join(f'<div class="{p}-stage"><section class="{p}-panel" data-{p}-panel="{tab}"><div class="{p}-timeline">{cards}</div></section></div>' for p in ('v123','v126') for tab in ('career','honors'))
 page.set_content('<style>'+CSS+'</style><style>'+LEGACY+'</style><div id="modal-root">'+modal+'</div>')
 assert page.evaluate("""()=>[...document.querySelectorAll('#modal-root section')].every(p=>{p.scrollTop=p.scrollHeight;return p.scrollTop>0&&p.querySelector('article:last-child').getBoundingClientRect().bottom<=p.getBoundingClientRect().bottom+3})""")
 # Standalone calendar/history fallback (not group brackets).
 rows=''.join(f'<tr><td>{i}</td></tr>' for i in range(120))
 page.set_content('<style>'+CSS+'</style><style>'+LEGACY+'</style><div id="v555-page"><section class="panel"><div class="table-scroll"><table><thead><tr><th>Jornada</th></tr></thead><tbody>'+rows+'</tbody></table></div></section></div>')
 assert page.evaluate("""()=>{const e=document.querySelector('.table-scroll');e.scrollTop=e.scrollHeight;return e.scrollTop>0&&e.querySelector('tr:last-child').getBoundingClientRect().bottom>=0&&e.querySelector('tbody tr:last-child').getBoundingClientRect().bottom<=e.getBoundingClientRect().bottom+2}""")
 return dict.fromkeys(FIELDS[1:8],True)
def codecs(page,source):
 previous=restore_predecessor_18433(source) if source else None
 # Separate scopes to ensure the exact original and new codecs are executed.
 def code(prefix):
  old=codec_from_source(previous,prefix) if previous else player_codec(prefix)
  new=codec_from_source(source,prefix) if source else apply_edits(old,codec_edits(prefix))
  def factory(n,c):return 'const '+n+'=(()=>{'+c+'\nreturn {encode:'+prefix+'EncodePlayerChunk,decode:'+prefix+'DecodePlayerChunk,b64:'+prefix+'ArrayBufferToBase64,bytes:'+prefix+'Base64ToBytes};})();'
  return factory('old'+prefix,old)+factory('new'+prefix,new)
 page.set_content('<html></html>');page.add_script_tag(content=code('v18191u')+code('v18191w'))
 report=page.evaluate("""async()=>{const canonical=v=>JSON.stringify(v,(k,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,x[k]])):x),eq=(a,b)=>canonical(a)===canonical(b),check=(x,msg)=>{if(!x)throw Error(msg)};const rng=()=>{let n=773;return()=>{n=(Math.imul(n,1664525)+1013904223)>>>0;return n>>>24}};const rand=rng(),arrays=[new Uint8Array(0),new Uint8Array([0]),new Uint8Array([255,0]),Uint8Array.from({length:262144},rand),Uint8Array.from({length:167772},rand)];const p=Uint8Array.prototype,enc=p.toBase64,dec=Uint8Array.fromBase64;check(typeof enc==='function'&&typeof dec==='function','Chromium native base64 not available');
 let encCalls=0,decCalls=0;p.toBase64=function(...a){encCalls++;return enc.apply(this,a)};Uint8Array.fromBase64=function(...a){decCalls++;return dec.apply(this,a)};
 const pairs=[[oldv18191u,newv18191u],[oldv18191w,newv18191w]],rows=Array.from({length:512},(_,i)=>['p'+i,{id:'p'+i,name:'Joaquim Éder '+i,age:25,pos:'LAT',real:i%2===0,skills:{att:i%99},custom:{x:[1,null,'東京'],other:i}}]);
 let oldMs=0,newMs=0;
 for(const [old,n] of pairs){
  for(const a of arrays){const s=old.b64(a.buffer);check(n.b64(a.buffer)===s,'bytes changed');check(eq([...n.bytes(s)],[...a]),'decode changed');}
  for(const bad of ['*?!','a','AB===']){let x=false,y=false;try{old.bytes(bad)}catch(e){x=true}try{n.bytes(bad)}catch(e){y=true}check(x&&y,'invalid data accepted');}
  const a=await old.encode(rows),b=await n.encode(rows);check(eq(a,b),'packed gzip changed');
  check(eq(await old.decode(b),await n.decode(a))&&eq(await n.decode(b),rows),'player details changed');
  const v=arrays[3];let t=performance.now();for(let i=0;i<16;i++){const s=old.b64(v.buffer);old.bytes(s);}oldMs+=performance.now()-t;
  t=performance.now();for(let i=0;i<16;i++){const s=n.b64(v.buffer);n.bytes(s);}newMs+=performance.now()-t;
  p.toBase64=undefined;Uint8Array.fromBase64=undefined;
  check(n.b64(v.buffer)===old.b64(v.buffer)&&eq([...n.bytes(old.b64(v.buffer))],[...v]),'old browser fallback failed');
  check(eq(await n.decode(a),rows),'old browser compressed save failed');
  p.toBase64=function(...a){encCalls++;return enc.apply(this,a)};Uint8Array.fromBase64=function(...a){decCalls++;return dec.apply(this,a)};
 }
 check(encCalls>0&&decCalls>0,'native path not exercised');p.toBase64=enc;Uint8Array.fromBase64=dec;
 return {nativeCodecExercised:true,codecBytesIdentical:true,legacyCodecCompatible:true,invalidBase64Rejected:true,compressedPlayersIdentical:true,mixedPlayerFieldsPreserved:true,conversionOldMs:Math.round(oldMs),conversionNewMs:Math.round(newMs),encodedCalls:encCalls,decodedCalls:decCalls};}""")
 return report
def main():
 root=None if sys.argv[1]=='--preflight' else Path(sys.argv[1]);source=None
 if root:
  source=(root/'src/index.html').read_text(encoding='utf8')
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from fast_career_io_18435 import verify_18435_inventory,restore_predecessor_18435
  assert verify_18435_inventory(source,audit)==128
  final_source=source;source=restore_predecessor_18435(source)
  from premium_welcome_18434 import verify_18434_inventory,restore_predecessor_18434
  assert verify_18434_inventory(source,audit)==128
  source=restore_predecessor_18434(source)
  assert verify_18433_inventory(source,audit)==128
  assert SCROLL_NEW in source and CSS in source
 with sync_playwright() as pw:
  kwargs={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
  if os.getenv('FUTBR_PREFLIGHT_CHROMIUM'):kwargs['executable_path']=os.environ['FUTBR_PREFLIGHT_CHROMIUM']
  browser=pw.chromium.launch(**kwargs);page=browser.new_page()
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  report={'ok':True,'version':VERSION,**visual(page,source),**codecs(page,source)}
  browser.close()
  assert not errors,errors
 assert all(report.get(x) is True for x in FIELDS),report
 if root:
  report['sourceSha256']=hashlib.sha256(final_source.encode()).hexdigest()
  (root/'history-scroll-fast-codec-18433-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
