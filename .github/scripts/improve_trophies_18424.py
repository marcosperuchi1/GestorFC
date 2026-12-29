"""Visual-only patch. Restore exact published predecessor to prove no gameplay or save changes."""
from pathlib import Path
import sys,json,hashlib,base64
from optimize_runtime_18421 import apply_edits
from improve_runtime_18423 import gallery_helper as previous_gallery,verify_18423_inventory
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.424.0'
PREDECESSOR='18.423.0'
PUBLISHED_PREDECESSOR_SHA256='27c4f69a8cba36960ed2a98c03efb4d809175aa12778b9ad518107f7bb8e6d82'
MARK='FUTBR_EXTENDED_TROPHY_GALLERY_18424'
KEYS={'cwc','icup','uecl','concacaf','afc2','caf2','ofc','supercopa_bra','league:fra:1','league:bel:1','league:tur:1','league:ksa:1','league:jpn:1','league:kor:1','league:col:1','league:uru:1','league:chi:1','league:ecu:1'}
def asset_map():
 data={}
 for f in sorted(Path(__file__).parent.glob('trophy_assets_18424_*.json')):
  part=json.loads(f.read_text(encoding='utf8'));assert not set(data)&set(part),f;data.update(part)
 assert set(data)==KEYS
 seen=set();total=0
 for key,v in data.items():
  assert v['src'].startswith('data:image/webp;base64,')
  b=base64.b64decode(v['src'].split(',',1)[1],validate=True)
  assert b[:4]==b'RIFF' and b[8:12]==b'WEBP' and len(b)<40000
  assert v['credit'] and v['kind'];sha=hashlib.sha256(b).hexdigest()
  assert sha not in seen;seen.add(sha);total+=len(b)
 assert total<420000
 return data
def gallery_helper():
 return """
// FUTBR_EXTENDED_TROPHY_GALLERY_18424: additional compact offline original artwork.
// Only the gallery renderer is extended; trophy histories and grouping are untouched.
const v18424TrophyAssets="""+json.dumps(asset_map(),ensure_ascii=False,separators=(',',':'))+r""";
const v18424PreviousPhoto=v59TrophyPhoto;
function v18424TrophyKey(g){
 const key=v18423TrophyKey(g);
 // Colombia awards the same top-flight championship trophy in both tournaments.
 // Do not map the Uruguayan Intermedio/League Cup or lower divisions.
 return /^league:col:1:(?:apertura|finalizacion)$/.test(key)?'league:col:1':key;
}
v59TrophyPhoto=function(g){
 const key=v18424TrophyKey(g);
 if(!Object.hasOwn(v18424TrophyAssets,key))return v18424PreviousPhoto(g);
 const entry=v18424TrophyAssets[key];
 const credit=`<details class="v18423-image-credit" style="position:absolute;z-index:5;left:6px;top:5px;max-width:calc(100% - 12px);font-size:10px;text-align:left;color:white"><summary aria-label="Créditos da imagem" title="Créditos da imagem" style="cursor:pointer;list-style:none;display:grid;place-items:center;width:18px;height:18px;border-radius:50%;background:#0008;color:#fff9;font-weight:700">ⓘ</summary><div style="margin-top:3px;max-height:76px;overflow:auto;max-width:250px;background:#101c18f5;padding:6px;border-radius:6px;line-height:1.35"><strong>${esc(entry.credit)}</strong><br>${esc(entry.kind)}</div></details>`;
 return `<div class="v59-trophy-photo v510-trophy-real ${esc(g.type||'other')}"><img src="${entry.src}" alt="Réplica artística da taça ${esc(g.name)}" loading="lazy" decoding="async">${credit}<span class="v510-trophy-source">RÉPLICA</span></div>`;
};
"""
def patch(s,reverse=False):
 anchor=previous_gallery()
 return apply_edits(s,[(anchor,anchor+gallery_helper(),'additional original offline trophy artwork')],reverse)
def set_version(s,reverse=False):
 for a,b in [("const EDITION='18.423.0';","const EDITION='18.424.0';"),("window.GestorFC.version='18.423.0';window.GestorFC.visualVersion='18.423.0';","window.GestorFC.version='18.424.0';window.GestorFC.visualVersion='18.424.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'version')],reverse)
 return s
def restore_predecessor_18424(source):return set_version(patch(source,True),True)
def verify_18424_inventory(source,audit):
 assert source.count(MARK)==1
 previous=restore_predecessor_18424(source)
 if hashlib.sha256(previous.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Not exact published 18.423')
 count=verify_18423_inventory(previous,audit)
 roundtrip=patch(previous)
 if "const EDITION='18.424.0';" in source:roundtrip=set_version(roundtrip)
 assert roundtrip==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 if hashlib.sha256(s.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Not exact published predecessor')
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18424_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'visualOnly':True,'allPreviousAssetsPreserved':True,'offlineTrophies':True,'newTrophies':len(asset_map()),'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'trophy-gallery-18424-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
