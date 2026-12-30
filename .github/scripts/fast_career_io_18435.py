"""Lossless immutable archive reuse and faster exact player serialization.
Underlying IndexedDB stores, manifests, checkpoint commits and history remain.
"""
from pathlib import Path
import sys,json,hashlib
from optimize_runtime_18421 import apply_edits
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.435.0'
PUBLISHED_PREDECESSOR_SHA256='304a69a50867b9602f1569abf1cb4379f7bdb1b8bbcffe0b707722260e866db1'
MARK='FUTBR_FAST_CAREER_IO_18435'
# Archived shards have unique, never-mutated keys. Reuse is confined to the
# same historical career and namespace. Legacy or unprovable hashes copy.
COPY_HELP=r"""
/* FUTBR_FAST_CAREER_IO_18435: never share archive blocks with another career. */
const v18435CopyStats={reused:0,written:0,transactions:0,maxGroup:0};
function v18435SameCareer(a,b){
 const x=a?.root,y=b?.root;
 return a?.format===FORMAT&&b?.format===FORMAT&&!!x?.v1903CareerId&&
  !!x?.userCoachId&&!!x?.futbrSaveId&&x.v1903CareerId===y?.v1903CareerId&&
  x.userCoachId===y.userCoachId&&x.futbrSaveId===y.futbrSaveId&&
  String(x.v548Access?.owner||'')===String(y.v548Access?.owner||'');
}
function v18435CompatibleSpec(a,b){
 return !!b&&!!a&&!!a.archiveHash&&['sha256-json-v1','sha256-player-packed-json-v1'].includes(a.archiveHash)&&
  a.archiveHash===b.archiveHash&&(a.nested||null)===(b.nested||null)&&(a.encoding||null)===(b.encoding||null)&&!!a.isArray===!!b.isArray;
}
function v18435Candidate(spec,prior,i,scope,sourceKeys){
 const h=spec.hashes?.[i],k=prior?.keys?.[i];
 return scope&&v18435CompatibleSpec(spec,prior)&&typeof h==='string'&&/^[a-f0-9]{64}$/.test(h)&&h===prior.hashes?.[i]&&
  typeof k==='string'&&k.startsWith(scope)&&!sourceKeys.has(k)?k:null;
}
function v18435CopyStride(spec,keys,start){
 // Never enlarge the old browser/native payload ceiling for unknown or huge
 // legacy blocks. Only measured stored costs may unlock more small records.
 const cost=i=>{const n=spec?.v18432StoredCosts?.[i];return Number.isSafeInteger(n)&&n>0&&n<=1536*1024?n+String(keys[i]).length*6+128:Infinity;};
 let sum=cost(start),count=1;
 if(sum===Infinity)return spec?.v18432StoredCosts?.[start]==null?Math.min(4,keys.length-start):1;
 while(count<12&&start+count<keys.length){const n=cost(start+count);if(sum+n>1536*1024)break;sum+=n;count++;}
 return count;
}
async function v18435CopyBrowserGroup(group){
 if(!group.length||group.length>12)throw Error('Lote de cópia inválido.');
 const d=await db(),resolved=new Array(group.length);
 let problem=null;
 await new Promise((resolve,reject)=>{
  const tx=d.transaction('saves','readwrite'),os=tx.objectStore('saves');
  const abort=e=>{problem=e;try{tx.abort();}catch(_){}};
  group.forEach(({source,dest,reuse},i)=>{
   // Read the source to keep the legacy missing/null validation. A reused
   // destination needs only an existence lookup: hashes prove its content
   // from an earlier complete, immutable checkpoint of THIS career.
   const r=os.get(source);
   r.onsuccess=()=>{
    if(r.result==null){abort(Error('Bloco do save indisponível. Salvamento anterior foi preservado.'));return;}
    if(!reuse){os.put(r.result,dest);resolved[i]=dest;return;}
    const keyOnly=typeof os.getKey==='function',q=keyOnly?os.getKey(reuse):os.get(reuse);
    q.onsuccess=()=>{
     if(keyOnly?q.result===reuse:q.result!=null){resolved[i]=reuse;return;}
     // A missing older block is not a reason to destroy the new save.
     os.put(r.result,dest);resolved[i]=dest;
    };
   };
  });
  tx.oncomplete=resolve;
  tx.onerror=()=>reject(problem||tx.error||Error('Falha ao copiar os blocos do save'));
  tx.onabort=()=>reject(problem||tx.error||Error('Cópia de bloco interrompida'));
 });
 v18435CopyStats.transactions++;v18435CopyStats.maxGroup=Math.max(v18435CopyStats.maxGroup,group.length);
 for(let i=0;i<group.length;i++)if(resolved[i]===group[i].dest)v18435CopyStats.written++;else v18435CopyStats.reused++;
 return resolved;
}
"""
COPY_OLD=r"""async function copyManifest(src,prefix,onProgress){
 if(!src||src.format!==FORMAT)throw Error('Carreira incompleta: checkpoint em blocos não encontrado.');
 const result={...src,collections:{}};
 const created=[],n=manifestKeys(src).length;let count=0;
 try{
  for(const [collection,spec] of Object.entries(src.collections||{})){
   const keys=[],sourceKeys=spec?.keys||[];
   for(let i=0;i<sourceKeys.length;i+=4){
    const group=sourceKeys.slice(i,i+4).map((source,j)=>
     [source,prefix+':'+collection+':'+(i+j)]);
    // Track every attempted key even if a native batch partially commits.
    for(const pair of group)created.push(pair[1]);
    await v18382CopyChunkGroup(group);
    for(const pair of group)keys.push(pair[1]);
    count+=group.length;
    if(count%12===0||count===n){
     try{onProgress?.(count,n);}catch(_e){}
     if(count<n)await new Promise(r=>setTimeout(r,0));
    }
   }
   result.collections[collection]={...spec,keys};
  }
  return {manifest:result,created};
 }catch(error){
  // Only newly generated keys are cleaned; the source and previous manifest
  // are always retained. Finish the cleanup before reporting a failed copy.
  await delMany(created).catch(e=>console.warn('[18.382] limpeza de lote:',e));
  throw error;
 }
}"""
COPY_NEW=r"""async function copyManifest(src,prefix,onProgress,previous=null,scope=null){
 if(!src||src.format!==FORMAT)throw Error('Carreira incompleta: checkpoint em blocos não encontrado.');
 const result={...src,collections:{}};
 const created=[],allSource=new Set(manifestKeys(src)),n=manifestKeys(src).length;let count=0,lastProgress=0;
 const browser=!window.FutBRDesktop?.directStorage;
 const prior=browser&&scope&&v18435SameCareer(src,previous)?previous:null;
 try{
  for(const [collection,spec] of Object.entries(src.collections||{})){
   const keys=[],sourceKeys=spec?.keys||[];
   for(let i=0;i<sourceKeys.length;){
    // Native compatibility stays on the exact original four-key path.
    const stride=browser?v18435CopyStride(spec,sourceKeys,i):4;
    const group=sourceKeys.slice(i,i+stride).map((source,j)=>({
     source,dest:prefix+':'+collection+':'+(i+j),
     reuse:prior?v18435Candidate(spec,prior.collections?.[collection],i+j,scope,allSource):null
    }));
    if(browser){
     // A browser transaction is atomic. Only track actual newly written
     // keys, never any reused key from a prior complete manifest.
     const resolved=await v18435CopyBrowserGroup(group);
     for(let j=0;j<resolved.length;j++){
      keys.push(resolved[j]);if(resolved[j]===group[j].dest)created.push(resolved[j]);
     }
    }else{
     for(const item of group)created.push(item.dest);
     await v18382CopyChunkGroup(group.map(item=>[item.source,item.dest]));
     for(const item of group)keys.push(item.dest);
    }
    i+=group.length;count+=group.length;
    if(count-lastProgress>=12||count===n){
     lastProgress=count;try{onProgress?.(count,n);}catch(_e){}
     if(count<n){if(typeof globalThis.scheduler?.yield==='function')await globalThis.scheduler.yield();else await new Promise(r=>setTimeout(r,0));}
    }
   }
   result.collections[collection]={...spec,keys};
  }
  return {manifest:result,created};
 }catch(error){
  await delMany(created).catch(e=>console.warn('[18.435] limpeza de lote:',e));
  throw error;
 }
}"""
ARCHIVE_OLD=""" const {manifest}=await copyManifest(current,prefix,(done,total)=>progress?.(done,total));
 await put(ARCHIVE+slot.id,manifest);"""
ARCHIVE_NEW=""" const {manifest,created}=await copyManifest(current,prefix,(done,total)=>progress?.(done,total),old,ARCHIVE+slot.id+':');
 try{await put(ARCHIVE+slot.id,manifest);}catch(e){await delMany(created).catch(()=>{});throw e;}"""
STALE_OLD="if(old?.format===FORMAT){const stale=manifestKeys(old);delMany(stale).catch(e=>console.warn('Limpeza de save antigo:',e));}"
STALE_NEW="if(old?.format===FORMAT){const keep=new Set(manifestKeys(manifest)),stale=manifestKeys(old).filter(k=>!keep.has(k));delMany(stale).catch(e=>console.warn('Limpeza de save antigo:',e));}"
RESTORE_OLD=""" const {manifest}=await copyManifest(archived,prefix,progress);
 const prev=await get(BASE).catch(()=>null);
 const oldPrevious=await get(BASE+':previous').catch(()=>null);"""
RESTORE_NEW=""" const prev=await get(BASE).catch(()=>null);
 const oldPrevious=await get(BASE+':previous').catch(()=>null);
 // Only the immediately previous working checkpoint may contribute reusable
 // working keys and only if its career/coach/save/account identity matches.
 // A restored archive never references its own archive keys directly.
 const {manifest,created}=await copyManifest(archived,prefix,progress,oldPrevious,BASE+':v171:');"""
COMMIT_OLD=""" const d=await db();await new Promise((resolve,reject)=>{
  const tx=d.transaction('saves','readwrite'),os=tx.objectStore('saves');
  if(prev)os.put(prev,BASE+':previous');"""
COMMIT_NEW=""" try{const d=await db();await new Promise((resolve,reject)=>{
  const tx=d.transaction('saves','readwrite'),os=tx.objectStore('saves');
  if(prev)os.put(prev,BASE+':previous');"""
COMMIT_END_OLD="""tx.onabort=()=>reject(tx.error||Error('Troca de carreira interrompida'));
 });
 // Only the current"""
COMMIT_END_NEW="""tx.onabort=()=>reject(tx.error||Error('Troca de carreira interrompida'));
 });}catch(e){await delMany(created).catch(()=>{});throw e;}
 // Only the current"""
# Every outer row/values array is freshly created by PackPlayer. Nested
# objects must be genuine own data properties (no accessors or toJSON), else
# the old validating replacer runs unchanged. Depth cap only selects fallback.
JSON_HELP=r"""
function v18435JsonValue(v,depth=0){
 if(v===null)return true;
 const t=typeof v;
 if(t==='string'||t==='boolean')return true;
 if(t==='number')return Number.isFinite(v);
 if(t!=='object'||depth>48||'toJSON' in v)return false;
 if(Array.isArray(v)){
  if(Object.getPrototypeOf(v)!==Array.prototype)return false;
  for(let i=0;i<v.length;i++){const d=Object.getOwnPropertyDescriptor(v,i);if(!d||!Object.hasOwn(d,'value')||!v18435JsonValue(d.value,depth+1))return false;}
  return true;
 }
 if(Object.getPrototypeOf(v)!==Object.prototype&&Object.getPrototypeOf(v)!==null)return false;
 for(const k of Object.keys(v)){const d=Object.getOwnPropertyDescriptor(v,k);if(!d||!Object.hasOwn(d,'value')||!v18435JsonValue(d.value,depth+1))return false;}
 return true;
}
function v18435PackedJsonOK(packed){
 if('toJSON' in Array.prototype||'toJSON' in Object.prototype)return false;
 // Only called on arrays freshly constructed by the authoritative packer.
 for(const row of packed){
  if(!v18435JsonValue(row[0])||!v18435JsonValue(row[1])||!v18435JsonValue(row[2]))return false;
  for(const value of row[3])if(!v18435JsonValue(value))return false;
  if(row.length>4&&!v18435JsonValue(row[4]))return false;
 }
 return true;
}
"""
W_JSON_OLD="""function v18373PreparePackedPlayers(rows){
 const packed=rows.map(([id,p])=>v18191wPackPlayer(p,id));let hashable=true;
 const text=JSON.stringify(packed,(key,value)=>{"""
W_JSON_NEW=JSON_HELP+"""function v18373PreparePackedPlayers(rows){
 const packed=rows.map(([id,p])=>v18191wPackPlayer(p,id));let hashable=true;
 const text=v18435PackedJsonOK(packed)?JSON.stringify(packed):JSON.stringify(packed,(key,value)=>{"""
UI_JSON_OLD="""async function fingerprint(rows,captured18431=null){
  let text;
  try{text=JSON.stringify(rows,(k,v)=>{"""
UI_JSON_NEW=JSON_HELP+"""async function fingerprint(rows,captured18431=null){
  let text;
  try{text=captured18431&&v18435PackedJsonOK(rows)?JSON.stringify(rows):JSON.stringify(rows,(k,v)=>{"""
def codec_edits(prefix):
 # Keep historical decoder API for all other callers. Fast unpack uses
 # ordinary assignment only for known non-inherited fields; extra keys retain
 # exact descriptor/ordering, even symbol or literal __proto__ data.
 a=f""" const [id,lo,hi,vals,extra]=r,entries=[['id',String(id)]];
 for(let mask=lo>>>0;mask;mask=(mask&(mask-1))>>>0){{
  const i=31-Math.clz32(mask&-mask);
  if(i<{prefix}PlayerFields.length)entries.push([{prefix}PlayerFields[i],vals[i]]);
 }}
 for(let mask=hi>>>0;mask;mask=(mask&(mask-1))>>>0){{
  const i=63-Math.clz32(mask&-mask);
  if(i<{prefix}PlayerFields.length)entries.push([{prefix}PlayerFields[i],vals[i]]);
 }}
 if(extra&&typeof extra==='object')for(const key of Reflect.ownKeys(extra))
  if(Object.prototype.propertyIsEnumerable.call(extra,key))entries.push([key,extra[key]]);
 return Object.fromEntries(entries);"""
 b=f""" const [id,lo,hi,vals,extra]=r,out={{id:String(id)}};
 for(let mask=lo>>>0;mask;mask=(mask&(mask-1))>>>0){{
  const i=31-Math.clz32(mask&-mask);
  if(i<{prefix}PlayerFields.length){{const k={prefix}PlayerFields[i];if(k in Object.prototype)Object.defineProperty(out,k,{{value:vals[i],writable:true,enumerable:true,configurable:true}});else out[k]=vals[i];}}
 }}
 for(let mask=hi>>>0;mask;mask=(mask&(mask-1))>>>0){{
  const i=63-Math.clz32(mask&-mask);
  if(i<{prefix}PlayerFields.length){{const k={prefix}PlayerFields[i];if(k in Object.prototype)Object.defineProperty(out,k,{{value:vals[i],writable:true,enumerable:true,configurable:true}});else out[k]=vals[i];}}
 }}
 if(extra&&typeof extra==='object')for(const key of Reflect.ownKeys(extra))
  if(Object.prototype.propertyIsEnumerable.call(extra,key))Object.defineProperty(out,key,{{value:extra[key],writable:true,enumerable:true,configurable:true}});
 return out;"""
 return [(a,b,'allocate final player directly '+prefix)]
def decode_edits(prefix):
 a=f'async function {prefix}DecodePlayerChunk(chunk){{'
 b=f'async function {prefix}DecodePlayerChunk(chunk,apply18435=null){{'
 c=f"return JSON.parse(text).map(r=>{{const p={prefix}UnpackPlayer(r);return [p.id,p];}});"
 d=f"const packed=JSON.parse(text);if(typeof apply18435==='function'){{if(!Array.isArray(packed))throw Error('Bloco de jogadores inválido.');for(const row of packed)apply18435({prefix}UnpackPlayer(row));return null;}}return packed.map(r=>{{const p={prefix}UnpackPlayer(r);return [p.id,p];}});"
 return [(a,b,'chunk decode callback '+prefix),(c,d,'avoid transient player tuple array '+prefix)]
def hydrate_edits(prefix):
 a=f"if(key==='players'&&rows?.format==={prefix}PlayerFormat)rows=await {prefix}DecodePlayerChunk(rows);"
 b=f"""if(key==='players'&&rows?.format==={prefix}PlayerFormat){{
      if(!spec?.nested&&!spec?.isArray){{
       await {prefix}DecodePlayerChunk(rows,p=>{{const id=String(p.id);if(id in Object.prototype)Object.defineProperty(dst,id,{{value:p,writable:true,enumerable:true,configurable:true}});else dst[id]=p;}});
       rows=[];
      }}else rows=await {prefix}DecodePlayerChunk(rows);
     }}"""
 return [(a,b,'stream decoded players into target '+prefix)]
def scope(s,start,end,edits,reverse=False):
 a=s.index(start);b=s.index(end,a);return s[:a]+apply_edits(s[a:b],edits,reverse)+s[b:]
def patch(s,reverse=False):
 edits=[(COPY_OLD,COPY_HELP+COPY_NEW,'bounded independent delta copy'),(ARCHIVE_OLD,ARCHIVE_NEW,'reuse same archived career'),(STALE_OLD,STALE_NEW,'retain reused archive keys'),(RESTORE_OLD,RESTORE_NEW,'reuse prior same working career'),(COMMIT_OLD,COMMIT_NEW,'cleanup failed swap'),(COMMIT_END_OLD,COMMIT_END_NEW,'finish failed swap cleanup'),(W_JSON_OLD,W_JSON_NEW,'fast validated worker packed serialization'),(UI_JSON_OLD,UI_JSON_NEW,'fast validated UI packed serialization')]
 for prefix in ('v18191u','v18191w','v18191m'):edits+=codec_edits(prefix)
 for prefix in ('v18191u','v18191w'):edits+=decode_edits(prefix)
 jobs=[lambda x:apply_edits(x,edits,reverse),lambda x:scope(x,' async function hydrateManifest(manifest,progress=null){',' async function loadDirect(',hydrate_edits('v18191u'),reverse),lambda x:scope(x,'async function v171DecodeManifest(x){','async function decode(x){',hydrate_edits('v18191w'),reverse)]
 for f in (reversed(jobs) if reverse else jobs):s=f(s)
 return s
def version(s,reverse=False):
 for a,b in [("const EDITION='18.434.0';","const EDITION='18.435.0';"),("window.GestorFC.version='18.434.0';window.GestorFC.visualVersion='18.434.0';","window.GestorFC.version='18.435.0';window.GestorFC.visualVersion='18.435.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'desktop version')],reverse)
 return s
def restore_predecessor_18435(s):return version(patch(s,True),True)
def verify_18435_inventory(source,audit):
 from premium_welcome_18434 import verify_18434_inventory
 assert source.count(MARK)==1
 previous=restore_predecessor_18435(source)
 assert hashlib.sha256(previous.encode()).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published 18.434'
 count=verify_18434_inventory(previous,audit);again=patch(previous)
 if "const EDITION='18.435.0';" in source:again=version(again)
 assert again==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode()).hexdigest()==PUBLISHED_PREDECESSOR_SHA256
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18435_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'sameSaveFormat':True,'fullExactHashes':True,'archiveReuseScopedToSameCareer':True,'noCrossCareerShardSharing':True,'stagedCommitAndCleanup':True,'boundedCopy':True,'legacyFallbackPreserved':True,'losslessPlayerCodec':True,'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'fast-career-io-18435-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
