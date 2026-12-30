"""Lossless native base64 fast path and bounded scrolling over exact 18.432."""
from pathlib import Path
import sys,json,hashlib
from tactics_bounded_io_18432 import apply_edits,verify_18432_inventory
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.433.0'
PUBLISHED_PREDECESSOR_SHA256='e081d06fce6674dbd4fc753da7e96312baf126501c4e18f8c7e8615f13d8330f'
MARK='FUTBR_HISTORY_SCROLL_FAST_CODEC_18433'
CSS=r"""
/* FUTBR_HISTORY_SCROLL_FAST_CODEC_18433
   Keep the existing summary, notices and toolbar outside the history scroll.
   No fixed topbar estimate: the main area receives the actual remaining space. */
@media (min-width:901px) and (min-height:600px){
 body .main-wrap:has(#v555-page .v636-career-page){
  height:100dvh!important;max-height:100dvh!important;min-height:0!important;
  display:flex!important;flex-direction:column!important;overflow:hidden!important;
 }
 body .main-wrap:has(#v555-page .v636-career-page)>.topbar{flex:0 0 auto!important;}
 body .main-wrap:has(#v555-page .v636-career-page)>#main-content.main{
  flex:1 1 0!important;display:flex!important;flex-direction:column!important;
  height:auto!important;max-height:none!important;min-height:0!important;overflow:hidden!important;box-sizing:border-box!important;
 }
 body #main-content:has(.v636-career-page)>#v555-notices{flex:0 0 auto!important;min-height:0!important;}
 body #main-content:has(.v636-career-page)>#v555-notices:empty{display:none!important;}
 body #main-content>#v555-page:has(>.v636-career-page){
  flex:1 1 0!important;display:flex!important;flex-direction:column!important;
  height:auto!important;max-height:none!important;min-height:0!important;overflow:hidden!important;
 }
 body #v555-page>.v636-career-page{
  flex:1 1 0!important;display:flex!important;flex-direction:column!important;
  height:auto!important;max-height:none!important;min-height:0!important;overflow:hidden!important;
 }
 body #v555-page .v636-career-page>:is(.v636-career-head,.v18365-career-note){flex:0 0 auto!important;}
 body #v555-page .v636-career-page>.v636-career-table-panel{
  flex:1 1 0!important;display:flex!important;flex-direction:column!important;
  height:auto!important;max-height:none!important;min-height:0!important;overflow:hidden!important;
 }
 body #v555-page .v636-career-table-panel>.panel-head{flex:0 0 auto!important;}
 body #v555-page .v636-career-table-panel>.v636-career-scroll{
  flex:1 1 0!important;height:auto!important;max-height:none!important;min-height:0!important;
  min-width:0!important;overflow:auto!important;overscroll-behavior:contain;scrollbar-gutter:stable;
 }
}
@media (max-width:900px),(max-height:599px){
 /* Small windows scroll the main shell even in the fixed desktop viewport. */
 body .main-wrap:has(#v555-page .v636-career-page){
  height:100dvh!important;min-height:0!important;max-height:100dvh!important;overflow-y:auto!important;overflow-x:hidden!important;overscroll-behavior:contain;
 }
 body #main-content:has(.v636-career-page){height:auto!important;max-height:none!important;overflow:visible!important;}
 body #main-content>#v555-page:has(>.v636-career-page),body #v555-page>.v636-career-page{height:auto!important;max-height:none!important;overflow:visible!important;}
 body #v555-page .v636-career-table-panel{height:auto!important;min-height:0!important;overflow:hidden!important;}
 body #v555-page .v636-career-scroll{max-height:60dvh!important;min-height:120px!important;overflow:auto!important;scrollbar-gutter:stable;overscroll-behavior:contain;}
}
body #v555-page .v636-career-scroll .v636-career-table{width:100%;min-width:720px;}
body #v555-page .v636-career-scroll .v636-career-table thead{
 position:sticky!important;top:0!important;z-index:3!important;
 background:var(--panel2,var(--panel,#17232d))!important;
}
/* Existing log/result/ranking wrappers must shrink within their layouts.
   Do not override group tables, knockout diagrams or their own scrolling. */
body #v555-page :is(.v623-transfer-scroll,.v625-results-scroll,.v615-ranking-scroll,.v566-ledger-scroll,.v620-scout-scroll){
 min-height:0!important;min-width:0!important;overflow:auto!important;scrollbar-gutter:stable;overscroll-behavior:contain;
}
#modal-root :is(.v625-results-scroll,.v737-national-day-scroll){min-height:0!important;overflow:auto!important;scrollbar-gutter:stable;overscroll-behavior:contain;}
/* Fallback cap only long standalone tables, never the many group panels. */
body #v555-page>.panel>.table-scroll:has(>table>tbody>tr:nth-child(21)),
body #v555-page .v54-competition-shell>.panel>.table-scroll:has(>table>tbody>tr:nth-child(21)){
 max-height:max(140px,calc(100dvh - 250px));min-height:0;overflow:auto;scrollbar-gutter:stable;
}
body #v555-page>.panel>.table-scroll:has(>table>tbody>tr:nth-child(21)) thead,
body #v555-page .v54-competition-shell>.panel>.table-scroll:has(>table>tbody>tr:nth-child(21)) thead{
 position:sticky;top:0;z-index:2;background:var(--panel2,var(--panel,#17232d));
}
/* Profiles already have a fixed-height stage. Long cards/chronologies
   scroll within the selected tab, never clip the final season. */
#modal-root .v123-panel:is([data-v123-panel="career"],[data-v123-panel="honors"]):not([hidden]),
#modal-root .v126-panel:is([data-v126-panel="career"],[data-v126-panel="honors"]):not([hidden]){
 min-height:0!important;max-height:100%!important;overflow-y:auto!important;overscroll-behavior:contain!important;
 scrollbar-width:auto!important;scrollbar-gutter:stable;
}
#modal-root .v123-panel .v123-timeline,#modal-root .v126-panel .v126-timeline{
 grid-auto-rows:max-content;align-content:start;
}
"""
STYLE='<style id="futbr-player-honors-grouped-18384">'
# Preserve the actual scroll offset only when refreshing this same view.
# Switching tabs or creating another shell starts at the top as before.
RENDER_OLD='page.innerHTML=v18220PageHTML;/* 18.320: previous rank warm-up disabled */v555Perf.pageRenders++;'
RENDER_NEW='''const careerScroll18433=view==='career'&&v555LastView===view?page.querySelector('.v636-career-scroll'):null;
 const top18433=careerScroll18433?.scrollTop||0,left18433=careerScroll18433?.scrollLeft||0;
 page.innerHTML=v18220PageHTML;
 if(top18433||left18433){const next18433=page.querySelector('.v636-career-scroll');if(next18433){next18433.scrollTop=top18433;next18433.scrollLeft=left18433;}}
 /* 18.320: previous rank warm-up disabled */v555Perf.pageRenders++;'''
SCROLL_OLD='<div class="v636-career-scroll"><table class="v636-career-table">'
SCROLL_NEW='<div class="v636-career-scroll" tabindex="0" role="region" aria-label="Histórico da carreira"><table class="v636-career-table">'
def codec_edits(prefix):
 # Both APIs use the same standard alphabet/padding; fall back to the old
 # atob/btoa implementation on older WebView2 and decoder rejection.
 a=f"function {prefix}ArrayBufferToBase64(ab){{const u=new Uint8Array(ab);let s='';"
 b=f"function {prefix}ArrayBufferToBase64(ab){{const u=new Uint8Array(ab);if(typeof u.toBase64==='function')return u.toBase64();let s='';"
 c=f"function {prefix}Base64ToBytes(s){{const b=atob(String(s||'')),u=new Uint8Array(b.length);"
 d=f"function {prefix}Base64ToBytes(s){{const input=String(s||'');if(typeof Uint8Array.fromBase64==='function'){{try{{return Uint8Array.fromBase64(input);}}catch(e){{/* retain legacy acceptance and error semantics */}}}}const b=atob(input),u=new Uint8Array(b.length);"
 return [(a,b,'native base64 encoding '+prefix),(c,d,'native base64 decoding '+prefix)]
def patch(s,reverse=False):
 edits=[(STYLE,STYLE+'\n'+CSS,'history layout'),(RENDER_OLD,RENDER_NEW,'preserve career scroll on rerender'),(SCROLL_OLD,SCROLL_NEW,'keyboard accessible history')]
 for prefix in ('v18191u','v18191w'):edits+=codec_edits(prefix)
 return apply_edits(s,edits,reverse)
def version(s,reverse=False):
 edits=[("const EDITION='18.432.0';","const EDITION='18.433.0';"),("window.GestorFC.version='18.432.0';window.GestorFC.visualVersion='18.432.0';","window.GestorFC.version='18.433.0';window.GestorFC.visualVersion='18.433.0';")]
 for a,b,label in ((a,b,'desktop version') for a,b in edits):
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,label)],reverse)
 return s
def restore_predecessor_18433(source):return version(patch(source,True),True)
def verify_18433_inventory(source,audit):
 assert source.count(MARK)==1
 previous=restore_predecessor_18433(source)
 assert hashlib.sha256(previous.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published 18.432'
 count=verify_18432_inventory(previous,audit);again=patch(previous)
 if "const EDITION='18.433.0';" in source:again=version(again)
 assert again==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode()).hexdigest()==PUBLISHED_PREDECESSOR_SHA256
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18433_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'boundedCareerScroll':True,'historyTabsScrollable':True,'scrollRetention':True,'nativeBase64FastPath':True,'legacyBase64Fallback':True,'sameSaveFormat':True,'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'history-scroll-fast-codec-18433-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
