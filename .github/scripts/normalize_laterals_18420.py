"""Uniform fullback position, preserving formation geometry and old save compatibility."""
from pathlib import Path
import sys,json,hashlib

VERSION='18.420.0'
MARK='FUTBR_LATERALS_18420'
# Self-contained in all three execution contexts: core, bundled roster codec,
# and engine (which is copied verbatim into the dedicated simulation worker).
CANON=r"""function v18420CanonicalPosition(value){
 if(value==='LAT'||value==='GOL'||value==='ZAG'||value==='VOL'||value==='MEI'||value==='ATA'||value==='MC'||value==='MD'||value==='ME'||value==='PD'||value==='PE'||value==='CA'||value==='SA')return value;
 return typeof value==='string'&&/^(?:LD|LE|RB|LB|RWB|LWB|LAT|lateral(?:[ -]direit[oa]|[ -]esquerd[oa])?|(?:left|right)[ -](?:wing[ -])?back|full[ -]?back|wing[ -]?back)$/i.test(value.trim())?'LAT':value;
}
function v18420NormalizeLateral(p,fill=true){
 if(!p||typeof p!=='object')return p;
 const pos=v18420CanonicalPosition(p.pos);
 if(pos!==p.pos)p.pos=pos;
 if(p.naturalPosition!=null||fill&&pos==='LAT'){
  const n=pos==='LAT'?'LAT':v18420CanonicalPosition(p.naturalPosition);
  if(n!==p.naturalPosition)p.naturalPosition=n;
 }
 if(p.specificPosition!=null&&v18420CanonicalPosition(p.specificPosition)==='LAT'&&p.specificPosition!=='LAT')p.specificPosition='LAT';
 const a=p.secondaryPositions;
 if(Array.isArray(a)&&a.some(x=>v18420CanonicalPosition(x)==='LAT'&&(x!=='LAT'||pos==='LAT'||p.naturalPosition==='LAT'||a.indexOf(x)!==a.lastIndexOf(x)))){
  p.secondaryPositions=[...new Set(a.map(v18420CanonicalPosition))].filter(x=>x!=='LAT'||(pos!=='LAT'&&p.naturalPosition!=='LAT'));
 }
 return p;
}
"""
def once(s,a,b):
 n=s.count(a)
 if n!=1:raise RuntimeError(f'LAT 18.420 anchor expected once, got {n}: {a[:160]}')
 return s.replace(a,b,1)
def core_patch(c):
 c=once(c,"const POS=new Set(['GOL','ZAG','LAT','VOL','MEI','ATA']);",CANON+"\nconst POS=new Set(['GOL','ZAG','LAT','VOL','MEI','ATA']);")
 c=once(c,'const x={p:{...p,externalIds:', 'const x={p:{...p,pos:v18420CanonicalPosition(p.pos),externalIds:')
 c=once(c,'if(!POS.has(p.pos))','if(!POS.has(x.p.pos))')
 c=once(c,'function v18418RoleCompatible(a,b,estimated){','function v18418RoleCompatible(a,b,estimated){\n a=v18420CanonicalPosition(a);b=v18420CanonicalPosition(b);')
 c=once(c,'if(p.wikiTitle){after.wikiTitle=', 'v18420NormalizeLateral(after,false);\n  if(p.wikiTitle){after.wikiTitle=')
 c=once(c,'const after=clone(p);','const after=v18420NormalizeLateral(clone(p),false);')
 c=once(c,'!POS.has(x.player.pos)','!POS.has(v18420CanonicalPosition(x.player.pos))')
 c=once(c,'const p=clone(x.player);','const p=v18420NormalizeLateral(clone(x.player),false);')
 # Public pure helper for the manually edited roster display, without modifying
 # original persisted snapshots or invalidating their undo fingerprints.
 c=once(c,'return Object.freeze({validate,buildPlan,stage,','return Object.freeze({canonicalPosition:v18420CanonicalPosition,validate,buildPlan,stage,')
 return c

def engine_patch(e):
 e=once(e,'const SLOT_INFO={',f'/* {MARK} */\n  '+CANON+'\n  const SLOT_INFO={')
 e=once(e,"LD:['Lateral direito','LAT'],LE:['Lateral esquerdo','LAT'],","LAT:['Lateral','LAT'],LD:['Lateral','LAT'],LE:['Lateral','LAT'],")
 a=e.index('const LAYOUTS={');b=e.index('function v10SecondaryPositions',a)
 layout=e[a:b];n=layout.count("['LD',");assert n>=15 and n==layout.count("['LE',"),n
 e=e[:a]+layout.replace("['LD',","['LAT',").replace("['LE',","['LAT',")+e[b:]
 e=once(e,"LD:['MD'],LE:['ME'],","LAT:['MD','ME'],")
 e=once(e,'const n=hash5(id)%3===0?2:1,key=natural', "const n=natural==='LAT'?2:hash5(id)%3===0?2:1,key=natural")
 e=once(e,'if(!p)continue;(grouped[p.pos]??=[]).push(p);','if(!p)continue;v18420NormalizeLateral(p,false);(grouped[p.pos]??=[]).push(p);')
 e=once(e,"LAT:['LD','LE']","LAT:['LAT']")
 e=once(e,'function createPlayer(s,pos,base,age){const id=v4_createPlayer(s,pos,base,age);initTraits(player(s,id));return id;}',"function createPlayer(s,pos,base,age){const id=v4_createPlayer(s,v18420CanonicalPosition(pos),base,age),p=player(s,id);initTraits(p);if(p.pos==='LAT'){p.naturalPosition='LAT';p.specificPositionEstimated=true;p.secondaryPositions=v10SecondaryPositions('LAT',p.id);}return id;}")
 for a,b in [("x<=29?'LE':x>=71?'LD'","x<=29||x>=71?'LAT'"),("x<=17?'LE':x>=83?'LD'","x<=17||x>=83?'LAT'"),("x<=16?'LE':x>=84?'LD'","x<=16||x>=84?'LAT'")]:e=once(e,a,b)
 e=once(e,'if(!p)return 0;if(!SLOT_INFO[role])return fit(p,role);',"if(!p)return 0;role=v18420CanonicalPosition(role);if(!SLOT_INFO[role])return fit(p,role);\n    if(role==='LAT'&&(v18420CanonicalPosition(p.pos)==='LAT'||v18420CanonicalPosition(p.naturalPosition)==='LAT'))return 1;")
 e=once(e,'if(p.secondaryPositions?.includes(role))return .96;',"if(p.secondaryPositions?.includes(role)||role==='LAT'&&p.secondaryPositions?.some(x=>v18420CanonicalPosition(x)==='LAT'))return .96;")
 e=once(e,"const pair={LD:'LE',LE:'LD',PD:","const pair={PD:")
 # Ensure the role quality lookup sees the same role even if called directly
 # with a legacy code; leave other positions and all attributes unchanged.
 e=once(e,'const a=p.attributes||attributes(p),r=SLOT_INFO[role]?.[1]||role;','role=v18420CanonicalPosition(role);const a=p.attributes||attributes(p),r=SLOT_INFO[role]?.[1]||role;')
 e=once(e,'for(const [id,p] of Object.entries(s.players)){if(!owned.has(id)', 'for(const [id,p] of Object.entries(s.players)){v18420NormalizeLateral(p);if(!owned.has(id)')
 e=once(e,"p.naturalPosition='LD';\n        p.secondaryPositions=['LE','MD'];","p.naturalPosition='LAT';\n        p.secondaryPositions=['MD'];")
 # Decode legacy/verified user roster aliases before assigning the engine role.
 e=once(e,".includes(rp.pos)?rp.pos:'MEI',dbOvr=", ".includes(v18420CanonicalPosition(rp.pos))?v18420CanonicalPosition(rp.pos):'MEI',dbOvr=")
 # Consolidated V2 free agents use a separate seed path. It is present in
 # current materialized releases; legacy fixtures do not contain this path.
 original=".includes(rp.pos)?rp.pos:'MEI',base=clamp(Number(rp.editorOvr)||60,35,95)"
 canonical=".includes(v18420CanonicalPosition(rp.pos))?v18420CanonicalPosition(rp.pos):'MEI',base=clamp(Number(rp.editorOvr)||60,35,95)"
 if 'const prebuiltFree=Array.isArray(rosterData?.__free__?.players)' in e:e=once(e,original,canonical)
 # Use the existing migration pass (not a new full-world pass every round).
 e=once(e,'function migrate(s){\n    const isNew=', 'function migrate(s){\n    for(const id of s.free||[])v18420NormalizeLateral(s.players[id]);for(const t of s.teams)for(const id of t.proReserve||[])v18420NormalizeLateral(s.players[id]);\n    const isNew=')
 e=once(e,'slotRole,slotCoords,positionFit,roleQuality,','slotRole,slotCoords,positionFit,roleQuality,canonicalPosition:v18420CanonicalPosition,normalizeLateral:v18420NormalizeLateral,')
 return e

def decoder_patch(decoder):
 # The last return of the per-player map is the same in both V1 and V2.
 # Limit the change to this function and assert exactly one map/return.
 decoder=once(decoder,'function v310DecodeCompactRoster(r){','function v310DecodeCompactRoster(r){\n'+CANON)
 if decoder.count('x.players=A.map(')!=1:raise RuntimeError('Expected exactly one compact roster player map')
 return once(decoder,'return p});return x;','return v18420NormalizeLateral(p,false)});return x;')

def patch(s):
 if MARK in s:raise RuntimeError('LAT 18.420 already applied')
 a=s.index('/* FutBR Manager: pure, conservative roster reconciliation.');b=s.index('/* FutBR 18.151: conservative, pure coach reconciliation.',a)
 s=s[:a]+core_patch(s[a:b])+s[b:]
 a=s.index('const Engine = (() => {');b=s.index("if(typeof module!=='undefined'&&module.exports)",a)
 # Engine source is also the source used to create the native simulation worker.
 s=s[:a]+engine_patch(s[a:b])+s[b:]
 # Only patch the roster decoder itself, independently copied into the worker.
 # The consolidated V2 catalog decodes v[14] (squad) and v[15] (potential)
 # after the v[12] metadata, unlike the old decoder. Never match the fields
 # preceding the terminal callback return; keep all of them verbatim.
 a=s.index('function v310DecodeCompactRoster(r){');b=s.index('/*V310_BUNDLED_START*/',a)
 s=s[:a]+decoder_patch(s[a:b])+s[b:]
 s=once(s,'function v5Role(p){return p.real&&p.specificPositionEstimated?p.pos:p.naturalPosition||p.pos;}','function v5Role(p){return E.canonicalPosition(p.pos)===\'LAT\'?\'LAT\':E.canonicalPosition(p.real&&p.specificPositionEstimated?p.pos:p.naturalPosition||p.pos);}')
 s=s.replace('esc(p.naturalPosition&&!p.specificPositionEstimated?p.naturalPosition:p.pos)',"esc(E.canonicalPosition(p.pos)==='LAT'?'LAT':E.canonicalPosition(p.naturalPosition&&!p.specificPositionEstimated?p.naturalPosition:p.pos))")
 # Other source parsers already support English variants; also normalize
 # local/Portuguese aliases rather than guessing a side.
 s=s.replace('RB|LB|RWB|LWB)\\b','RB|LB|RWB|LWB|LD|LE)\\b')
 # JSON/editor validation: accept historical aliases, emit canonical position.
 for a,b in [("!['GOL','ZAG','LAT','VOL','MEI','ATA'].includes(p.pos))throw Error(id+", "!['GOL','ZAG','LAT','VOL','MEI','ATA'].includes(E.canonicalPosition(p.pos)))throw Error(id+"),("return {name:p.name.trim(),pos:p.pos,age","return {name:p.name.trim(),pos:E.canonicalPosition(p.pos),age")]:
  assert s.count(a)==2,(a,s.count(a));s=s.replace(a,b)
 s=once(s,"[p.name,p.pos,p.age??'—',p.editorOvr??'—']","[p.name,Core.canonicalPosition(p.pos),p.age??'—',p.editorOvr??'—']")
 # Runtime roster repair and replacement routines can also receive a legacy
 # persisted overlay. No changes to the stored overlay before fingerprinting.
 a=s.index('let state=null,saved=null');b=s.find('</script>',a);b=len(s) if b<0 else b;head,ui,tail=s[:a],s[a:b],s[b:]
 import re
 ui=re.sub(r'\brp\.pos\b','E.canonicalPosition(rp.pos)',ui)
 ui=ui.replace("includes(rp?.pos)","includes(E.canonicalPosition(rp?.pos))")
 # Preserve raw broad-position values for internal logic, but don't display
 # old historic fullback codes on any roster/player cards.
 ui=ui.replace('${p.pos}','${E.canonicalPosition(p.pos)}').replace('${esc(p.pos)}','${esc(E.canonicalPosition(p.pos))}')
 s=head+ui+tail
 return s
def main():
 root=Path(sys.argv[1]);path=root/'src/index.html';s=patch(path.read_text(encoding='utf8'))
 path.write_text(s,encoding='utf8')
 report={'ok':True,'version':VERSION,'canonicalFullback':True,'geometryPreserved':True,'workerIncluded':True,'sourceSha256':hashlib.sha256(s.encode()).hexdigest()}
 (root/'laterals-18420-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()

