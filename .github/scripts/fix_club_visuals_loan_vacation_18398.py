"""18.398: reviewed club palettes, local transparent assets, and loan vacation handoff."""
from pathlib import Path
import base64, hashlib, json, re, struct, sys, zlib

HERE=Path(__file__).resolve().parent
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
def one(s,a,b):
    if s.count(a)!=1:raise RuntimeError('Expected unique patch anchor: '+a[:120]+' (found '+str(s.count(a))+')')
    return s.replace(a,b,1)
def sha(b):return hashlib.sha256(b).hexdigest()

ENGINE=r'''/* FUTBR_CLUB_VISUALS_LOAN_VACATION_18398 */
  function v18398LoanAffordable(p,to,share){
    if(!p||!to||!Number.isFinite(Number(to.balance)))return false;
    const portion=Math.round((Number(p.wage)||0)*Number(share)/100);
    return Number.isFinite(portion)&&Number(to.balance)>=portion*4;
  }
  function v18398PruneLoanOffers(s){
    if(!Array.isArray(s?.v18395LoanOffers)||!s.v18395LoanOffers.length)return [];
    if(!s.players||!Array.isArray(s.teams)||!s.teams.length||!team(s,s.user))return [];
    const old=s.v18395LoanOffers;
    const valid=old.filter(o=>{
      const l=s.v18395LoanListings?.[o.playerId],p=player(s,o.playerId),to=team(s,o.clubId);
      return !s.seasonDone&&s.userEmployed&&!s.v640National?.userTeam&&o.ownerId===s.user&&
        o.year===Number(s.year)&&o.expiresDay>=Number(s.day)&&l?.ownerId===o.ownerId&&
        l.year===o.year&&l.term===o.term&&Number(l.share)===Number(o.share)&&
        p?.clubId===o.ownerId&&!p.listed&&!v18395Has(s,p.id)&&
        to?.id!==o.ownerId&&v18395Terms(o.term,o.share)&&v18398LoanAffordable(p,to,o.share);
    });
    if(valid.length!==old.length)s.v18395LoanOffers=valid;
    return valid;
  }
  function v18398PauseForLoanOffer(s){
    // The same sparse inbox is validated by both the live worker and UI.
    const offers=v18398PruneLoanOffers(s);
    if(!s.vacation||!s.vacation.active||s.seasonDone||s.live||
       !s.userEmployed||s.v640National?.userTeam||!managerSettings18371(s).offerPopup||
       !offers.some(o=>o.seen!==true))return false;
    s.vacation.active=false;s.vacation.paused=true;
    s.vacation.reason='Proposta de empréstimo recebida. Decida antes de retomar as férias.';
    return true;
  }
'''
UI=r'''
/* FUTBR_CLUB_VISUALS_LOAN_VACATION_UI_18398 */
// A vacation run is not a normal post-match handoff. Wait for the actual
// worker's full returned world; never present a partial state or mark an
// offer as seen during simulation. Retain transfer-proposal priority.
let v18398ReturnInbox=null;
function v18398OfferIdentity(){
 return state?JSON.stringify([String(state.v1903CareerId||''),String(state.userCoachId||''),state.user,Number(state.year)]):null;
}
function v18398OpenReturnInbox(){
 if(!v18398ReturnInbox)return false;
 if(v18398ReturnInbox!==v18398OfferIdentity()||!v18395UserClub()||state.seasonDone||
    state.vacation?.active||state.live||!v622Settings().offerPopup){
  v18398ReturnInbox=null;return false;
 }
 if(v53Creating||v53Sim?.active||v53Sim?.starting||v53Sim?.syncing||v53Sim?.patching||modalKind)return false;
 if(!v18396ValidLoanOffers().some(o=>o.seen!==true)){v18398ReturnInbox=null;return false;}
 v18398ReturnInbox=null;
 if(view!=='squad'){view='squad';render();}
 v622MaybeOpenOffers();return true;
}
const v18398BaseRunVacation=runVacation;
runVacation=async function(...args){
 const identity=v18398OfferIdentity(),wasActive=!!state?.vacation?.active;
 v18398ReturnInbox=null;
 const out=await v18398BaseRunVacation(...args);
 if(wasActive&&identity&&identity===v18398OfferIdentity()&&state?.vacation?.paused&&!state.vacation.active&&
    !state.seasonDone&&v18395UserClub()&&v622Settings().offerPopup&&
    v18396ValidLoanOffers().some(o=>o.seen!==true)){
  v18398ReturnInbox=identity;v18398OpenReturnInbox();
 }
 return out;
};
const v18398BaseCloseModal=closeModal;
closeModal=function(...args){
 const out=v18398BaseCloseModal(...args);
 if(v18398ReturnInbox)queueMicrotask(v18398OpenReturnInbox);
 return out;
};
const v18398BaseLoanAct=act;
act=function(el,...args){
 const a=el?.dataset?.action,id=el?.dataset?.offer;
 const round=['v18396-accept-loan','v18396-reject-loan'].includes(a)&&modalKind===V18396_LOAN_MODAL;
 const manager=['v18395-accept','v18395-reject'].includes(a)&&modalKind==='v18395-loans';
 // If finances changed while the dialog was already visible, silently remove
 // the stale card and refresh the remaining valid offers instead of leaving
 // a permanently unacceptably funded proposal in the inbox.
 if((round||manager)&&id&&v18395UserClub()&&!v53Creating&&!v53Sim?.active&&!v53Sim?.starting&&!v53Sim?.syncing&&!v53Sim?.patching&&
    !E.v18395Offers(state).some(o=>o.id===id)){
  const visible=round?v18396DisplayedLoanIds.filter(x=>x!==id):null;
  persist();closeModal();render();
  if(round){if(visible.length)v18396ShowLoanOfferCards(visible);}else v18395LoanManager();
  toast('Esta proposta foi retirada. As condições não estão mais disponíveis.','warn');return;
 }
 return v18398BaseLoanAct(el,...args);
};
'''

def png_check(raw,w,h):
    # Full PNG chunk integrity and RGBA header. No runtime image service.
    if raw[:8]!=b'\x89PNG\r\n\x1a\n' or raw[12:16]!=b'IHDR' or struct.unpack('>II',raw[16:24])!=(w,h) or raw[24:26]!=b'\x08\x06':
        raise ValueError('Expected RGBA PNG at reviewed dimensions')
    i=8
    while i<len(raw):
        size=struct.unpack('>I',raw[i:i+4])[0]
        chunk=raw[i+4:i+8+size]
        if zlib.crc32(chunk)!=struct.unpack('>I',raw[i+8+size:i+12+size])[0]:raise ValueError('PNG CRC mismatch')
        i+=12+size
        if chunk[:4]==b'IEND':
            if i!=len(raw):raise ValueError('Trailing PNG bytes')
            return
    raise ValueError('PNG end missing')

def main():
    root=Path(sys.argv[1]).resolve()
    src=root/'src/index.html';s=src.read_text(encoding='utf8')
    if 'FUTBR_CLUB_VISUALS_LOAN_VACATION_18398' in s:raise RuntimeError('Already installed')
    palettes=json.loads((HERE/'club_palettes_18398.json').read_text())
    assert len(palettes)==60 and all(len(p)==3 and all(re.fullmatch(r'#[a-f0-9]{6}',v) for v in p) for p in palettes.values())
    header='const WorldCatalog = '
    start=s.index(header)+len(header)
    catalog,end=json.JSONDecoder().raw_decode(s[start:])
    matched=set()
    for t in catalog['clubs']:
        if t['id'] in palettes:
            p=palettes[t['id']]
            t['color']=p[0];t['clubPalette']=p;t['clubPalette1864']=p
            matched.add(t['id'])
    if matched!=set(palettes):raise RuntimeError('Palette/catalog IDs mismatch')
    s=s[:start]+js(catalog)+s[start+end:]
    start=s.index('v18397SeasonCrests=')+len('v18397SeasonCrests=')
    crests,end=json.JSONDecoder().raw_decode(s[start:])
    assert set(crests)==matched
    updated={}
    for f in sorted(HERE.glob('club_crests_18398_*.json')):
        d=json.loads(f.read_text())
        if set(d)&set(updated):raise RuntimeError('Duplicate crest payload')
        updated.update(d)
    assert len(updated)==38 and set(updated)<=matched
    for id,r in updated.items():
        rec=crests[id];old=root/'src'/rec['url'];raw=base64.b64decode(r['png'],validate=True)
        assert old.suffix=='.jpg' and sha(old.read_bytes())==r['originalSha256']==rec['sha256']
        assert 0<r['transparentPixels']<r['width']*r['height']
        png_check(raw,r['width'],r['height'])
        new=old.with_suffix('.png');new.write_bytes(raw)
        rec['url']=rec['url'][:-4]+'.png';rec['sha256']=sha(raw);rec['v18398Transparent']=True
        old.unlink()
    s=s[:start]+js(crests)+s[start+end:]
    s=one(s,'function authoritative(t){return explicit(t)||asPalette(dynamic[t?.id]?.p)||asPalette(AUTO[t?.id]?.p);}',
        'const V18398_CLUB_PALETTES='+js(palettes)+';\nfunction authoritative(t){return explicit(t)||asPalette(V18398_CLUB_PALETTES[t?.id])||asPalette(dynamic[t?.id]?.p)||asPalette(AUTO[t?.id]?.p);}')
    # Preserve both local and portable manual crest overrides, including
    # explicit deletion. Old automatic cached copies no longer mask the pack.
    a='function v53Record(id){const a=EmbeddedCrests[id],b=v4CrestCache[id];'
    s=one(s,a,a+'''if(v18397SeasonCrests[id]?.url&&!v1894PortableCrestDeleted.has(id)){
 const manualOverride=v300CrestOverrides[id];if(v53Manual(manualOverride))return manualOverride;
 if(v53Manual(a)&&v53Manual(b))return v53Stamp(b)>v53Stamp(a)?b:a;
 if(v53Manual(a))return a;if(v53Manual(b))return b;
 return v18397SeasonCrests[id];}''')
    # Shared exact affordability predicate for creation, display and acceptance.
    s=one(s,"const portion=Math.round((Number(p.wage)||0)*Number(share)/100);\n    if(to.balance<portion*4)return 'O destino não possui caixa para assumir sua parte dos salários.';",
          "if(!v18398LoanAffordable(p,to,share))return 'O destino não possui caixa para assumir sua parte dos salários.';")
    a='''function v18395Offers(s,id){
    return (s?.v18395LoanOffers||[]).filter(o=>o.ownerId===s.user&&o.year===Number(s.year)&&
      o.expiresDay>=Number(s.day)&&(id==null||o.playerId===id)&&s.v18395LoanListings?.[o.playerId]);
  }'''
    s=one(s,a,ENGINE+'''function v18395Offers(s,id){
    return v18398PruneLoanOffers(s).filter(o=>id==null||o.playerId===id);
  }''')
    s=one(s,'if(s.v18395LoanOffers)s.v18395LoanOffers=s.v18395LoanOffers.filter(o=>o.year===year&&o.expiresDay>=day&&listings[o.playerId]);',
          'v18398PruneLoanOffers(s);')
    # The sync and async engine paths both stop before the next jornada.
    anchor='if((!s.vacation.untilSeason&&!s.vacation.remaining)||s.seasonDone||(!s.userEmployed&&!s?.v640National?.userTeam)){s.vacation.active=false;s.vacation.paused=true;}'
    assert s.count(anchor)==2
    s=s.replace(anchor,anchor+'\n    v18398PauseForLoanOffer(s);')
    a='''/* FUTBR_LOAN_OFFER_ROUND_18396 */'''
    at=s.index(a);end=s.index('</script>',at);before=s.rfind('})();',at,end)
    assert at<before<end
    s=s[:before]+UI+'\n'+s[before:]
    css="""<style id="futbr-18398-crest-contrast">
    [data-crest="v18397_bra_primavera_mt"] img[src^="assets/crests/v18397/"],
    [data-crest="v18397_bra_sao_joseense_pr"] img[src^="assets/crests/v18397/"],
    [data-crest="v18397_eng_leyton_orient"] img[src^="assets/crests/v18397/"] {
      filter:drop-shadow(0 0 .65px rgba(255,255,255,.85)) !important;
    }
    </style>"""
    s=one(s,'</head>',css+'\n</head>')

    src.write_text(s,encoding='utf8')
    report={'ok':True,'version':'18.398.0','palettes':len(palettes),'transparentCrests':len(updated),'existingAssetsRetained':len(crests)-len(updated),
      'manualColorAndCrestOverridesPreserved':True,'identifiersAndRostersUntouched':True}
    (root/'club-visuals-loan-vacation-18398-install.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report),flush=True)
if __name__=='__main__':main()
