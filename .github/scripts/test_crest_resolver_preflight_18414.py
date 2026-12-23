"""Exercise the actual patched resolver, plus two small source-shape regressions.
This can run before expensive Windows materialization; no browser or network."""
import json,re,subprocess,sys
from pathlib import Path
from fix_club_rosters_crests_18414 import patch_crest_lookup,patch_palette_lookup,patch_rosters,fill_prebuilt,missing_roles,squad,MIN_ROLES,TARGETS,DEFS,norm

def validate_runtime(source,recovered):
 # Same source extraction boundaries used by the already-passing 18.397 test.
 def between(start,end):
  i=source.index(start);return source[i:source.index(end,i)]
 node=(
  'const assert=require("node:assert/strict");\n'
  'const V300_CREST_INDEX={},V1875_CREST_ALIASES={},V1894_PORTABLE_CREST_INDEX={},v1894PortableCrestDeleted=new Set(),v4CrestCache={};'
  'const document={getElementById:()=>null};let v1894PortableCrestLookup=null;\n'
  +between('const v300CrestOverrides=Object.create(null)',"\n'use strict';")
  +'\n'+between('const v53Stamp=', '\nv4CrestURL=function(t)')
  +'\nconst id='+json.dumps(recovered)+';\n'
  '''
const real=V18414_REAL_CRESTS[id],data=real.data;
assert.equal(EmbeddedCrests[id].data,data,"recovered record");
assert.equal(v53Record(id).data,data,"display");
assert(id in EmbeddedCrests && Object.keys(EmbeddedCrests).includes(id),"enumeration");
EmbeddedCrests[id]={data:"generic",synthetic:true,generatedOnce:true};
v4CrestCache[id]={data:"generic-cache",synthetic:true,generatedOnce:true};
assert.equal(EmbeddedCrests[id].data,data,"replace a synthetic override");
assert.equal(v53Record(id).data,data,"replace cached synthetic image");
delete v4CrestCache[id];
EmbeddedCrests[id]={data:"manual",manual:true,checkedAt:"2026-01-01"};
assert.equal(EmbeddedCrests[id].data,"manual","manual storage");
assert.equal(v53Record(id).data,"manual","manual display");
v4CrestCache[id]={data:"new-manual",manual:true,checkedAt:"2026-02-01"};
assert.equal(v53Record(id).data,"new-manual","newest manual image wins");
delete EmbeddedCrests[id];delete v4CrestCache[id];
assert(!(id in EmbeddedCrests) && !Object.keys(EmbeddedCrests).includes(id),"explicit deletion");
assert(!v53Record(id)?.v18414Recovered,"do not restore manually deleted crest");
EmbeddedCrests[id]={data:"replacement",manual:true};
assert.equal(v53Record(id).data,"replacement","new manual image after deletion");
console.log("Recovered crest resolution, enumeration, manual priority, deletion: OK");
''')
 result=subprocess.run(['node','-'],input=node,text=True,encoding='utf8',capture_output=True,timeout=40)
 if result.returncode:raise RuntimeError(result.stderr[-4500:]+'\n'+result.stdout[-1500:])
 print(result.stdout.strip(),flush=True)

def validate_palette_runtime(source,known,expected):
 # Exercise the actual patched authoritative expression, not a reimplementation.
 found=re.search(r'function authoritative\(t\)\{[^\n]*?;\}',source)
 assert found,'Authoritative palette resolver was not found'
 resolver=found.group(0)
 # Fixtures emulate the data maps used by the historical resolver; the
 # 18.399 name-guarded identity override must not disappear.
 node='const assert=require("node:assert/strict");\n'
 node+='const V18414_CLUB_PALETTES='+json.dumps({known:expected})+';\n'
 node+='const known='+json.dumps(known)+', expected='+json.dumps(expected)+';\n'
 node+="""
 const explicit=t=>t?.manual||null;
 const asPalette=p=>Array.isArray(p)?p:null;
 const older=['#122334','#ffffff','#111111'], identity=['#654321','#111111','#ffffff'];
 const local=['#175634','#ffffff','#111111'], automatic=['#123456','#fafafa','#161616'];
 const manual=['#ff0000','#ffffff','#222222'];
 const V18399_IDENTITY_PALETTES={old:{name:'Correct club',p:identity},[known]:{name:'Known',p:identity}};
 const V18398_CLUB_PALETTES={old:older,[known]:older};
 const dynamic={dyn:{p:local},[known]:{p:local}};
 const AUTO={auto:{p:automatic},[known]:{p:automatic}};
 """+resolver+"""
 assert.deepEqual(authoritative({id:known,name:'Known'}),expected,'reviewed palette');
 assert.deepEqual(authoritative({id:known,name:'Known',manual}),manual,'manual priority');
 assert.deepEqual(authoritative({id:'old',name:'Wrong club'}),older,'identity-name mismatch falls back');
 assert.deepEqual(authoritative({id:'dyn',name:'Dynamic club'}),local,'older dynamic fallback');
 assert.deepEqual(authoritative({id:'auto',name:'Automatic club'}),automatic,'older automatic fallback');
 assert.equal(authoritative({id:'unknown',name:'Unknown club'}),null,'unknown club fallback');
 """+("assert.deepEqual(authoritative({id:'old',name:'Correct club'}),identity,'18.399 identity priority');\n" if 'V18399_IDENTITY_PALETTES' in resolver else '')+"""
 console.log('Palette resolver: new colors, manual priority and legacy fallbacks OK');
 """
 result=subprocess.run(['node','-'],input=node,text=True,encoding='utf8',capture_output=True,timeout=30)
 if result.returncode:raise RuntimeError(result.stderr[-4500:]+'\n'+result.stdout[-1500:])
 print(result.stdout.strip(),flush=True)

# The fixtures deliberately retain both a legacy and a refactored first
# statement: the patch must not depend on the failing line.
FIXTURE=r"""
const v300CrestOverrides=Object.create(null),v300CrestCache=new Map(),v18397SeasonCrests={};
function v300CrestRecord(id){
 FIRST
 if(!v1894PortableCrestDeleted.has(id)&&v1894PortableCrestLookup){const p=v1894PortableCrestLookup(id);if(p?.data||p?.url)return p;}
 if(!v1894PortableCrestDeleted.has(id)&&v18397SeasonCrests[id])return v18397SeasonCrests[id];
}
let EmbeddedCrests=new Proxy(v300CrestOverrides,{
 get(t,p){return v300CrestRecord(String(p));},
 set(t,p,v){v1894PortableCrestDeleted.delete(p);t[p]=v;return true;},
 deleteProperty(t,p){delete t[p];v1894PortableCrestDeleted.add(p);return true;},
 has(t,p){return !v1894PortableCrestDeleted.has(p)&&(Object.prototype.hasOwnProperty.call(t,p)||Object.prototype.hasOwnProperty.call(v18397SeasonCrests,p)||Object.prototype.hasOwnProperty.call(V300_CREST_INDEX,p));},
 ownKeys(t){return [...new Set([...Object.keys(v18397SeasonCrests),...Object.keys(V300_CREST_INDEX),...Object.keys(t)])].filter(id=>!v1894PortableCrestDeleted.has(id));},
 getOwnPropertyDescriptor(t,p){if(!v1894PortableCrestDeleted.has(p)&&(Object.prototype.hasOwnProperty.call(t,p)||Object.prototype.hasOwnProperty.call(v18397SeasonCrests,p)||Object.prototype.hasOwnProperty.call(V300_CREST_INDEX,p)))return {enumerable:true,configurable:true};}
});
'use strict';
const v53Stamp=r=>Date.parse(r?.checkedAt||r?.date||'')||0;
const v53Manual=r=>!r?.synthetic&&!!(r?.manual||r?.data&&!r.autoDownloaded);
function v53Record(id){const a=EmbeddedCrests[id],b=v4CrestCache[id];if(a?.data&&a.synthetic&&!b?.synthetic&&b?.data)return b;if(b?.data&&b.synthetic&&!a?.synthetic&&a?.data)return a;if(v53Manual(a)&&v53Manual(b))return v53Stamp(b)>v53Stamp(a)?b:a;if(v53Manual(a))return a;if(v53Manual(b))return b;if(b?.data)return b;if(a?.data)return a;return v53Stamp(b)>=v53Stamp(a)?b||a:a||b;}
v4CrestURL=function(t){};
"""
def validate_squad_preflight():
 # Verify all twenty real squad definitions, independent of the historic
 # game database, then exercise the short and confirmed-position cases.
 by={id:{'id':id,'country':id.split('_')[1]} for id in TARGETS}
 boot={}
 rows,_,_,_=patch_rosters(boot,{},'',by)
 assert set(rows)==set(TARGETS)
 real=support=0
 for id,r in rows.items():
  assert not missing_roles(r['_p']) and not missing_roles(r['_p'],True),id
  assert all(squad(p)=='senior' for p in r['_p'])
  actual=[p for p in r['_p'] if p[12].get('real')]
  assert len(actual)==r['v18414RealCount']
  real+=len(actual);support+=len(r['v18414Support'])
  assert len(r['_p'])==len(actual)+len(r['v18414Support'])
 # Exact shortage that blocked career creation: two MEI, three VOL. Other
 # roles meet the engine floor. One estimated midfielder can be adapted.
 def record(pos,i,est=False):
  return ['Fixture '+pos+' '+str(i),pos,24,'UNK',62,int(est),None,None,pos+str(i),None,None,None,{'real':True}]
 base=[record(pos,i) for pos,n in MIN_ROLES.items() for i in range(n if pos!='MEI' else 2)]
 base += [record('ATA',i) for i in range(3,8)]
 base += [record('VOL',2,True)]
 assert len(base)>=20 and missing_roles(base,True)=={'MEI':1}
 original_ids={p[8] for p in base}
 groups={norm(p[0]):'M' for p in base if p[1] in ('VOL','MEI')}
 adjust,extras=fill_prebuilt('fixture',base,60,'ned',groups,{norm(p[0]) for p in base})
 assert len(adjust)==1 and not extras and not missing_roles(base,True)
 assert {p[8] for p in base}==original_ids
 # Remove one goalkeeper with a confirmed position and forbid all role
 # adaptations: a prebuilt, explicitly fictional supplement is necessary.
 base=[p for p in base if p[8]!='GOL0']
 for p in base:p[5]=0
 adjust,extras=fill_prebuilt('fixture2',base,60,'sco',{}, {norm(p[0]) for p in base})
 assert not adjust and len(extras)==1 and extras[0]['position']=='GOL'
 assert base[-1][12]['real'] is False and base[-1][12]['initialFiller'] and base[-1][12]['supportFictional']
 assert not missing_roles(base,True)
 print(f'All 20 reviewed squads satisfy prebuilt professional positions: {real} real source rows, {support} simulated support rows in source-only fixture.')
 
def main():
 validate_squad_preflight()
 records={'known':{'data':'data:image/webp;base64,TEST','synthetic':False,'autoDownloaded':True,'v18414Recovered':True}}
 for first in ["if(Object.prototype.hasOwnProperty.call(v300CrestOverrides,id)&&v300CrestOverrides[id]?.data)return v300CrestOverrides[id];",
               "const record=v300CrestOverrides[id]; if(record?.data||record?.url)return record;"]:
  validate_runtime(patch_crest_lookup(FIXTURE.replace('FIRST',first),records),'known')
 # Exact 18.398 and 18.399 source expressions (the latter caused the CI failure).
 palette=['#144e7b','#ffffff','#121212']
 legacy='function authoritative(t){return explicit(t)||asPalette(V18398_CLUB_PALETTES[t?.id])||asPalette(dynamic[t?.id]?.p)||asPalette(AUTO[t?.id]?.p);}'
 inherited=legacy.replace('asPalette(V18398_CLUB_PALETTES','asPalette(V18399_IDENTITY_PALETTES[t?.id]?.name===t?.name?V18399_IDENTITY_PALETTES[t.id].p:null)||asPalette(V18398_CLUB_PALETTES')
 for original in (legacy,inherited):
  updated=patch_palette_lookup(original,{'known':palette})
  # The change must not alter any character of the inherited fallback chain.
  assert updated.split('asPalette(V18414_CLUB_PALETTES[t?.id])||',1)[1]==original.split('return explicit(t)||',1)[1]
  validate_palette_runtime(updated,'known',palette)
 print("Both inherited source shapes for crest and palette resolvers passed.")
if __name__=='__main__':main()
