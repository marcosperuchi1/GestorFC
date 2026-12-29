"""Visual-only patch. Restore exact published predecessor to prove no gameplay or save changes."""
from pathlib import Path
import sys,json,hashlib,base64
from optimize_runtime_18421 import apply_edits
from equalize_league_ranking_18426 import gallery_helper as previous_gallery,verify_18426_inventory
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.427.0'
PREDECESSOR='18.426.0'
PUBLISHED_PREDECESSOR_SHA256='43024b5bf2074454195d1fe2209bbee0f35d83ac860653b2fc64e2638b3eeb1a'
MARK='FUTBR_LOWER_DIVISION_TROPHIES_18427'
ACTIVE={'league:bra:2','league:bra:3','league:bra:4','league:eng:2','league:esp:2','league:ita:2','league:ger:2','league:fra:2','league:por:2','league:ned:2','league:bel:2','league:sco:2','league:arg:2','league:tur:2','league:uru:1:leaguecup','league:uru:1:intermedio','league:chi:1:leaguecup','league:ecu:1:leaguecup'}
# These titles do not have an active edition in the previous calendar.
# Exact renderer identifiers are reserved for future competition support.
RESERVED={'efl_cup','uefa_supercup','supercup_eng','supercup_esp','supercup_ita','supercup_ger','supercup_fra','supercup_por','supercup_ned','supercup_bel','supercup_tur','scottish_league_cup'}
KEYS=ACTIVE|RESERVED
def asset_map():
 data={}
 for f in sorted(Path(__file__).parent.glob('trophy_assets_18427_*.json')):
  part=json.loads(f.read_text(encoding='utf8'));assert not set(data)&set(part),f;data.update(part)
 assert set(data)==KEYS
 seen=set();total=0
 for key,v in data.items():
  assert v['src'].startswith('data:image/webp;base64,')
  b=base64.b64decode(v['src'].split(',',1)[1],validate=True)
  assert b[:4]==b'RIFF' and b[8:12]==b'WEBP' and len(b)<40000
  assert v['credit'] and v['kind'];sha=hashlib.sha256(b).hexdigest()
  assert sha not in seen;seen.add(sha);total+=len(b)
 assert total<840000
 return data
def gallery_helper():
 return """
// FUTBR_LOWER_DIVISION_TROPHIES_18427: additional compact offline original artwork.
// Only the gallery renderer is extended; competition schedules, ranking, saves and title history are untouched.
const v18427TrophyAssets="""+json.dumps(asset_map(),ensure_ascii=False,separators=(',',':'))+r""";
const v18427PreviousPhoto=v59TrophyPhoto;
function v18427TrophyKey(g){
 // Exact identities only: never use top-flight art for lower divisions,
 // and never substitute a secondary cup or supercup for the national cup.
 return String(g.key||'').toLowerCase();
}
v59TrophyPhoto=function(g){
 const key=v18427TrophyKey(g);
 if(!Object.hasOwn(v18427TrophyAssets,key))return v18427PreviousPhoto(g);
 const entry=v18427TrophyAssets[key];
 const credit=`<details class="v18423-image-credit" style="position:absolute;z-index:5;left:6px;top:5px;max-width:calc(100% - 12px);font-size:10px;text-align:left;color:white"><summary aria-label="Créditos da imagem" title="Créditos da imagem" style="cursor:pointer;list-style:none;display:grid;place-items:center;width:18px;height:18px;border-radius:50%;background:#0008;color:#fff9;font-weight:700">ⓘ</summary><div style="margin-top:3px;max-height:76px;overflow:auto;max-width:250px;background:#101c18f5;padding:6px;border-radius:6px;line-height:1.35"><strong>${esc(entry.credit)}</strong><br>${esc(entry.kind)}</div></details>`;
 return `<div class="v59-trophy-photo v510-trophy-real ${esc(g.type||'other')}"><img src="${entry.src}" alt="Réplica artística da taça ${esc(g.name)}" loading="lazy" decoding="async">${credit}<span class="v510-trophy-source">RÉPLICA</span></div>`;
};
"""
def patch(s,reverse=False):
 anchor=previous_gallery()
 return apply_edits(s,[(anchor,anchor+gallery_helper(),'additional original offline trophy artwork')],reverse)
def set_version(s,reverse=False):
 for a,b in [("const EDITION='18.426.0';","const EDITION='18.427.0';"),("window.GestorFC.version='18.426.0';window.GestorFC.visualVersion='18.426.0';","window.GestorFC.version='18.427.0';window.GestorFC.visualVersion='18.427.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'version')],reverse)
 return s
def restore_predecessor_18427(source):return set_version(patch(source,True),True)
def verify_18427_inventory(source,audit):
 assert source.count(MARK)==1
 previous=restore_predecessor_18427(source)
 if hashlib.sha256(previous.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Not exact published 18.426')
 count=verify_18426_inventory(previous,audit)
 roundtrip=patch(previous)
 if "const EDITION='18.427.0';" in source:roundtrip=set_version(roundtrip)
 assert roundtrip==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 if hashlib.sha256(s.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Not exact published predecessor')
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18427_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'visualOnly':True,'allPreviousAssetsPreserved':True,'offlineTrophies':True,'newTrophies':len(asset_map()),'activeCompetitionArt':len(ACTIVE),'reservedCompetitionArt':len(RESERVED),'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'trophy-gallery-18427-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
