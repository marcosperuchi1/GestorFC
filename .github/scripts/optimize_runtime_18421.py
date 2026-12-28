"""Performance-only changes: preserve packed formats, shard boundaries, identity,
atomic commits and mutable palette semantics. Refuse unknown source variants."""
from pathlib import Path
import sys, json, hashlib
from fix_player_checkpoint_reuse_18373 import fast_unpacker
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.421.0'
MARK='FUTBR_RUNTIME_OPTIMIZATION_18421'
OLD_PUSH="""const push=async row=>{
   if(key==='players'){
    const n=v18417Cost(row);
    if(v18417PlayerBatchFull(rows,playerCost18417,n,state?.year))await flush();
    rows.push(row);playerCost18417+=n;
   }else{rows.push(row);if(rows.length>=limit)await flush();}
  };"""
NEW_PUSH="""/* FUTBR_RUNTIME_OPTIMIZATION_18421: only await actual shard flushes. */
  const push=row=>{
   if(key==='players'){
    const n=v18417Cost(row);
    if(v18417PlayerBatchFull(rows,playerCost18417,n,state?.year))
     return flush().then(()=>{rows.push(row);playerCost18417+=n;});
    rows.push(row);playerCost18417+=n;
   }else{rows.push(row);if(rows.length>=limit)return flush();}
   return null;
  };"""
OLD_HASH="const at=index++,hash=await fingerprint(key==='players'?raw.map(([id,p])=>v18191uPackPlayer(p,id)):raw);hashes.push(hash);"
NEW_HASH="const at=index++,packed=key==='players'?raw.map(([id,p])=>v18191uPackPlayer(p,id)):null,hash=await fingerprint(packed||raw);hashes.push(hash);"
OLD_ENCODE="async function v18191uEncodePlayerChunk(rows){const packed=rows.map(([id,p])=>v18191uPackPlayer(p,id)),text=JSON.stringify(packed);"
NEW_ENCODE="async function v18191uEncodePlayerChunk(rows,prepared18421=null){const packed=prepared18421||rows.map(([id,p])=>v18191uPackPlayer(p,id)),text=JSON.stringify(packed);"
OLD_PALETTE="""function normalize(t){
 const p=authoritative(t);if(!t||!p)return null;
 t.color=p[0];const same=a=>Array.isArray(a)&&a.length===3&&a.every((v,i)=>v===p[i]);
 if(!same(t.clubPalette))t.clubPalette=p.slice();
 for(const k of ['clubPalette1864','palette','colors','__v749Palette'])if(Array.isArray(t[k])&&!same(t[k]))t[k]=p.slice();
 return p;
}"""
NEW_PALETTE="""// This is a cache of validated palette values, never of teams or career state.
const v18421PaletteCache=new WeakMap(),v18421PaletteFields=['clubPalette1864','palette','colors','__v749Palette'];
function v18421NormalizedPalette(raw){
 if(!Array.isArray(raw)||raw.length!==3||!Object.hasOwn(raw,0)||!Object.hasOwn(raw,1)||!Object.hasOwn(raw,2))return asPalette(raw);
 const old=v18421PaletteCache.get(raw);
 if(old&&raw[0]===old.a&&raw[1]===old.b&&raw[2]===old.c)return old.p;
 const p=asPalette(raw);
 if(p)v18421PaletteCache.set(raw,{a:raw[0],b:raw[1],c:raw[2],p});else v18421PaletteCache.delete(raw);
 return p;
}
function v18421SamePalette(a,p){
 if(!Array.isArray(a)||a.length!==3)return false;
 if(Object.hasOwn(a,0)&&Object.hasOwn(a,1)&&Object.hasOwn(a,2))return a[0]===p[0]&&a[1]===p[1]&&a[2]===p[2];
 return a.every((v,i)=>v===p[i]);
}
function normalize(t){
 const p=v18421NormalizedPalette(manual[t?.id])||v18421NormalizedPalette(t?.manualPalette18152)||v18421NormalizedPalette(dynamic[t?.id]?.p)||v18421NormalizedPalette(AUTO[t?.id]?.p);
 if(!t||!p)return null;
 t.color=p[0];
 if(!v18421SamePalette(t.clubPalette,p))t.clubPalette=p.slice();
 for(const k of v18421PaletteFields)if(Array.isArray(t[k])&&!v18421SamePalette(t[k],p))t[k]=p.slice();
 return p.slice(); // no caller can mutate the cached palette
}"""
def once(s,a,b,label):
 n=s.count(a)
 if n!=1:raise RuntimeError(f'18.421 {label}: expected one anchor, got {n}')
 return s.replace(a,b,1)
def writer_patch(s):
 s=once(s,OLD_PUSH,NEW_PUSH,'bounded synchronous row accumulator')
 s=once(s,OLD_HASH,NEW_HASH,'pack once for hash and compression')
 s=once(s,"const payload=key==='players'?await v18191uEncodePlayerChunk(raw):raw;", "const payload=key==='players'?await v18191uEncodePlayerChunk(raw,packed):raw;",'reuse packed payload')
 # Await only a real flush, retaining all loops, sparse-array and archive semantics.
 for expr in ('row','[year,id,records[id]]','[year,null,{},1]','[year,null,records,0]','[id,value[id]]'):
  s=once(s,'await push('+expr+');','{const pending=push('+expr+');if(pending)await pending;}','conditional flush '+expr)
 return s
def unpacker_patch(prefix):
 old=fast_unpacker(prefix)
 # Preserve the exact ordered Object.fromEntries result and unknown fields.
 # Visit only present bits, rather than all 60+ field slots per player.
 a=old.index(' for(let i=0;')
 b=old.index(' if(extra',a)
 new=old[:a]+f''' for(let mask=lo>>>0;mask;mask=(mask&(mask-1))>>>0){{
  const i=31-Math.clz32(mask&-mask);
  if(i<{prefix}PlayerFields.length)entries.push([{prefix}PlayerFields[i],vals[i]]);
 }}
 for(let mask=hi>>>0;mask;mask=(mask&(mask-1))>>>0){{
  const i=63-Math.clz32(mask&-mask);
  if(i<{prefix}PlayerFields.length)entries.push([{prefix}PlayerFields[i],vals[i]]);
 }}
'''+old[b:]
 return old,new
def patch(s):
 for mark in ('FUTBR_DISK_FIRST_RETURN_18417','FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','FUTBR_PLAYER_CHECKPOINT_REUSE_18373','FUTBR_ROSTER_PERSISTENCE_18420_UI','FUTBR_LATERALS_18420'):
  if mark not in s:raise RuntimeError('Missing predecessor '+mark)
 a=s.index('/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN');b=s.index('/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */',a)
 s=s[:a]+writer_patch(s[a:b])+s[b:]
 s=once(s,OLD_ENCODE,NEW_ENCODE,'UI encoder optional prepared block')
 for prefix in ('v18191u','v18191w','v18191m'):
  old,new=unpacker_patch(prefix)
  s=once(s,old,new,'packed load bit traversal '+prefix)
 s=once(s,OLD_PALETTE,NEW_PALETTE,'read-only palette validation cache')
 return s
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html'
 original=p.read_text(encoding='utf8');s=patch(original)
 if executable_inventory(s)!=executable_inventory(original):raise RuntimeError('Performance patch changed preserved executable scripts')
 p.write_text(s,encoding='utf8')
 result={'ok':True,'version':VERSION,'packedSaveFormatPreserved':True,'shardBoundariesPreserved':True,'onlyAwaitShardFlush':True,'packChangedPlayersOnce':True,'sparsePackedFieldsOnly':True,'paletteCacheValueChecked':True,'sourceSha256':hashlib.sha256(s.encode()).hexdigest()}
 (root/'runtime-optimization-18421-install.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
