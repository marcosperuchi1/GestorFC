"""18.394: make the real in-scope career identity card follow the start mode."""
from pathlib import Path
import hashlib,json,re,sys

MARK='FUTBR_CAREER_START_PREVIEW_18394'
CSS='''<style id="futbr-career-start-preview-18394">
/* The legacy fixed club slot has !important sizing/visibility rules. */
html .welcome.v570-career-start .setup-card [data-v643-club-only="1"].v643-club-only-hidden:not(#club-preview),
html .welcome .setup-card [data-v643-club-only="1"].v643-club-only-hidden:not(#club-preview) {display:none!important;}
html .welcome.v570-career-start .setup-card #club-preview.v18394-national-mode,
html .welcome .setup-card #club-preview.v18394-national-mode {
 display:block!important;visibility:visible!important;opacity:1!important;
 min-height:0!important;height:auto!important;max-height:none!important;
 width:100%!important;overflow:visible!important;margin:0!important;
}
html .welcome .setup-card #club-preview.v18394-national-mode:empty {
 display:none!important;
}
html .welcome .setup-card #club-preview.v18394-national-mode .v18394-national-card {
 display:flex!important;align-items:center;box-sizing:border-box;gap:15px!important;
 width:100%;min-height:100px;padding:12px 16px;border:1px solid var(--line);
 border-radius:10px;background:var(--panel);color:var(--text);
}
html .welcome .setup-card #club-preview.v18394-national-mode .v18394-flag {
 flex:0 0 74px;display:flex;align-items:center;justify-content:center;
}
html .welcome .setup-card #club-preview.v18394-national-mode .v640-flag.large {
 display:inline-flex!important;width:70px;height:54px;align-items:center;justify-content:center;
 font-size:50px;line-height:1;
}
html .welcome .setup-card #club-preview.v18394-national-mode .v640-flag img {
 max-width:70px!important;max-height:54px!important;width:auto!important;height:auto!important;
 object-fit:contain;
}
html .welcome .setup-card #club-preview.v18394-national-mode .preview-info {min-width:0;flex:1;}
html .welcome .setup-card #club-preview.v18394-national-mode h3 {
 font-size:17px!important;margin:0 0 5px!important;line-height:1.25!important;overflow-wrap:anywhere;
}
html .welcome .setup-card #club-preview.v18394-national-mode .v18394-national-meta {
 font-size:11px;line-height:1.4;color:var(--muted);
}
html .welcome .setup-card #v643-national-preview.v18394-duplicate {display:none!important;}
@media(max-width:760px){
 html .welcome .setup-card #club-preview.v18394-national-mode .v18394-national-card{min-height:90px;padding:10px;gap:9px!important;}
 html .welcome .setup-card #club-preview.v18394-national-mode .v18394-flag{flex-basis:60px;}
}
</style>'''
HELPER=r'''/* FUTBR_CAREER_START_PREVIEW_18394 */
function v18394RenderNationalPreview(host){
 const root=host.closest('.setup-card');
 const select=root?.querySelector('#v643-start-national');
 const duplicate=root?.querySelector('#v643-national-preview');
 host.classList.add('v18394-national-mode');
 host.classList.remove('v643-club-only-hidden','v746-preview-empty');
 host.removeAttribute('aria-hidden');
 duplicate?.classList.add('v18394-duplicate');
 // Always clear the previous identity when the selection is unavailable.
 const code=String(select?.value||'').trim().toUpperCase();
 const association=code?v640AssocCatalog().find(a=>a.code===code):null;
 if(!association){host.replaceChildren();host.removeAttribute('data-v18394-national');return;}
 // Repaint only if the current identity changed or a legacy renderer replaced it.
 if(host.dataset.v18394National===code&&host.querySelector('.v18394-national-card'))return;
 const conf=V640_CONF_NAMES[association.conf]||association.conf||'';
 host.dataset.v18394National=code;
 host.innerHTML=`<div class="v18394-national-card"><div class="v18394-flag">${v640Flag(code,'large')}</div><div class="preview-info"><h3>${esc(association.name)}</h3><div class="v18394-national-meta">${esc(conf)}</div></div></div>`;
}
function v18394LeaveNationalPreview(host){
 host.classList.remove('v18394-national-mode','v643-club-only-hidden');
 host.removeAttribute('data-v18394-national');
 host.closest('.setup-card')?.querySelector('#v643-national-preview')?.classList.remove('v18394-duplicate');
}
'''
OLD_UPDATE='function v643UpdateNationalPreview(){'
NEW_UPDATE=r'''function v643UpdateNationalPreview(){
 const host=document.querySelector('.welcome .setup-card #club-preview');
 if(host){
  if(v643WelcomeMode()==='national'){v18394RenderNationalPreview(host);return;}
  if(host.classList.contains('v18394-national-mode'))renderClubPreview();
 }
'''
CLUB_ANCHOR="""renderClubPreview=function(){
 const host=document.querySelector('.welcome #club-preview');
 if(!host)return;
 host.classList.add('v744-preview-slot','v746-preview-slot');"""
CLUB_NEW="""renderClubPreview=function(){
 const host=document.querySelector('.welcome #club-preview');
 if(!host)return;
 host.classList.add('v744-preview-slot','v746-preview-slot');
 if(v643WelcomeMode()==='national'){v18394RenderNationalPreview(host);return;}
 v18394LeaveNationalPreview(host);"""

# The 18.393 source has 129 nonempty executable inline scripts; 18.394
# intentionally removes exactly one obsolete detached preview controller.
# Record the identity/hash of every survivor, not just a relaxed count.
RETIRED_ID='futbr-18342-national-choice-preview'
PREVIEW_PRIOR_SCRIPT_COUNT=129
MAIN_ANCHOR='let state=null,saved=null'
def executable_inventory(html):
    rows=[];main=0
    for attrs,body in re.findall(r'<script\b([^>]*)>([\s\S]*?)</script>',html,re.I):
        match=re.search(r'\btype=["\']([^"\']+)["\']',attrs,re.I)
        typ=match.group(1).lower() if match else ''
        if typ and typ not in ('text/javascript','application/javascript','module'):continue
        if not body.strip():continue
        ident=re.search(r'\bid=["\']([^"\']+)["\']',attrs,re.I)
        is_main=MAIN_ANCHOR in body
        if is_main:main+=1
        # Only these exact two version-bridge declarations are allowed to
        # change in non-main scripts during the later version bumps.
        normalized=re.sub(r"const EDITION='18\.(?:393|394|395|396|397)\.0';","const EDITION='VERSION_BRIDGE';",body)
        normalized=re.sub(r"window\.GestorFC\.version='18\.(?:393|394|395|396|397)\.0';window\.GestorFC\.visualVersion='18\.(?:393|394|395|396|397)\.0';",
                          "window.GestorFC.version='VERSION_BRIDGE';window.GestorFC.visualVersion='VERSION_BRIDGE';",normalized)
        rows.append({'attrs':attrs,'id':ident.group(1) if ident else None,'main':is_main,
                     'sha256':None if is_main else hashlib.sha256(normalized.encode('utf-8')).hexdigest()})
    if main!=1:raise RuntimeError('Expected one authoritative game script, found '+str(main))
    return rows

def audit_preview_script_retirement(before,after):
    original=executable_inventory(before)
    survivors=executable_inventory(after)
    removed=[r for r in original if r['id']==RETIRED_ID]
    if len(original)!=PREVIEW_PRIOR_SCRIPT_COUNT:
        raise RuntimeError('Unexpected 18.393 executable inventory: '+str(len(original)))
    if len(removed)!=1 or removed[0]['main']:
        raise RuntimeError('Expected exactly the obsolete detached preview script')
    expected=[r for r in original if r['id']!=RETIRED_ID]
    if survivors!=expected:
        raise RuntimeError('Preview correction unexpectedly changed or removed another executable script')
    return {'priorCount':len(original),'survivingCount':len(survivors),
            'retiredScript':RETIRED_ID,'retiredScriptSha256':removed[0]['sha256'],
            'survivingScripts':survivors,'onlyObsoletePreviewScriptRemoved':True}

def verify_preview_script_survivors(source,audit):
    if (audit.get('priorCount')!=PREVIEW_PRIOR_SCRIPT_COUNT or
        audit.get('survivingCount')!=PREVIEW_PRIOR_SCRIPT_COUNT-1 or
        audit.get('retiredScript')!=RETIRED_ID or
        audit.get('onlyObsoletePreviewScriptRemoved') is not True or
        not re.fullmatch(r'[0-9a-f]{64}',str(audit.get('retiredScriptSha256','')))):
        raise RuntimeError('Missing exact 18.394 obsolete-preview retirement proof')
    actual=executable_inventory(source)
    if len(actual)!=PREVIEW_PRIOR_SCRIPT_COUNT-1 or actual!=audit.get('survivingScripts'):
        raise RuntimeError('Final executable inventory differs from preserved 18.394 scripts: '+str(len(actual)))
    if any(r['id']==RETIRED_ID for r in actual):
        raise RuntimeError('Obsolete detached preview controller was restored')
    return len(actual)

def once(s,before,after,label):
 if s.count(before)!=1:raise RuntimeError('18.394 '+label+': expected exactly one source anchor')
 return s.replace(before,after,1)
def patch(s):
 if MARK in s:raise RuntimeError('Duplicate 18.394 patch')
 # Both target functions live INSIDE the same original game closure; never
 # install an external wrapper that silently exits because globals are absent.
 start=s.index('let state=null,saved=null');end=s.index('</script>',start)
 if not start<s.index(OLD_UPDATE)<s.index(CLUB_ANCHOR)<end:raise RuntimeError('Career preview is outside game scope')
 s=once(s,OLD_UPDATE,HELPER+'\n'+NEW_UPDATE,'original national preview')
 s=once(s,CLUB_ANCHOR,CLUB_NEW,'final club preview')
 # The old 18.342 browser-global wrapper cannot access the game closure.
 # Its own isolated test has already run earlier in the build chain.
 for tag,id in [('style','futbr-18342-national-choice-preview-style'),('script','futbr-18342-national-choice-preview')]:
  pattern=rf'<{tag} id="{id}">[\s\S]*?</{tag}>'
  s,n=re.subn(pattern,'',s,count=1)
  if n!=1 and 'FUTBR_COACH_CAREER_CHRONOLOGY_18393' in s:raise RuntimeError('Missing previous preview patch '+id)
 return once(s,'</head>',CSS+'\n</head>','career identity style')
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';source=p.read_text(encoding='utf-8')
 if 'FUTBR_COACH_CAREER_CHRONOLOGY_18393' not in source:raise RuntimeError('18.393 predecessor missing')
 final=patch(source)
 audit=audit_preview_script_retirement(source,final)
 p.write_text(final,encoding='utf-8')
 report={'ok':True,'version':'18.394.0','sameGameScope':True,'modeAwareClubRenderer':True,'selectionChangeUpdatesPrimaryCard':True,'noClubOrNationalChoiceMutation':True,'sourceSha256':hashlib.sha256(final.encode()).hexdigest(),'scriptRetirementAudit':audit}
 (root/'career-start-preview-18394-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps({**report,"scriptRetirementAudit":{k:v for k,v in audit.items() if k!="survivingScripts"}}))
if __name__=='__main__':main()
