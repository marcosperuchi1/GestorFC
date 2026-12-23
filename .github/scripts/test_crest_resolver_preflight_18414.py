"""Exercise the actual patched resolver, plus two small source-shape regressions.
This can run before expensive Windows materialization; no browser or network."""
import json,subprocess,sys
from pathlib import Path
from fix_club_rosters_crests_18414 import patch_crest_lookup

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
def main():
 records={'known':{'data':'data:image/webp;base64,TEST','synthetic':False,'autoDownloaded':True,'v18414Recovered':True}}
 for first in ["if(Object.prototype.hasOwnProperty.call(v300CrestOverrides,id)&&v300CrestOverrides[id]?.data)return v300CrestOverrides[id];",
               "const record=v300CrestOverrides[id]; if(record?.data||record?.url)return record;"]:
  validate_runtime(patch_crest_lookup(FIXTURE.replace('FIRST',first),records),'known')
 print("Both legacy and refactored resolver source shapes passed.")
if __name__=='__main__':main()
