"""Performance-only changes: preserve packed formats, shard boundaries, identity,
atomic commits and mutable palette semantics. Refuse unknown source variants."""
from pathlib import Path
import sys, json, hashlib
from fix_player_checkpoint_reuse_18373 import fast_unpacker
from fix_career_start_preview_18394 import executable_inventory, verify_preview_script_survivors
VERSION='18.421.0'
# Verified public-updater receipt for successful run 52230351300. The
# complete 18.420 source is reproducible, including the main executable.
PUBLISHED_PREDECESSOR_SHA256='b487b25e5637ecd7c7111d2f4987ffbfea8ce12192e75a96609f929480a16e08'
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
# Keep normalize() and the ENTIRE authoritative(t) chain byte-for-byte.
# Cache only its pure hex-array validator, which is initialized before all
# consumers (including the stored manual palette validation on startup).
OLD_PALETTE="const asPalette=p=>Array.isArray(p)&&p.length===3&&p.every(P.valid)?p.map(c=>c.toLowerCase()):null;"
NEW_PALETTE="""// Cache values of ordinary dense palette arrays, never team identity or precedence.
const v18421PaletteCache=new WeakMap();
const v18421BasePalette=p=>Array.isArray(p)&&p.length===3&&p.every(P.valid)?p.map(c=>c.toLowerCase()):null;
const asPalette=p=>{
 if(!Array.isArray(p)||p.length!==3||Object.getPrototypeOf(p)!==Array.prototype||
    !Object.hasOwn(p,0)||!Object.hasOwn(p,1)||!Object.hasOwn(p,2)||
    p.every!==Array.prototype.every||p.map!==Array.prototype.map)return v18421BasePalette(p);
 const a=p[0],b=p[1],c=p[2],validator=P.valid;
 if(typeof a!=='string'||typeof b!=='string'||typeof c!=='string')return v18421BasePalette(p);
 const old=v18421PaletteCache.get(p);
 if(old&&a===old.a&&b===old.b&&c===old.c&&validator===old.validator)return old.result.slice();
 const result=v18421BasePalette(p);
 if(result)v18421PaletteCache.set(p,{a,b,c,validator,result:result.slice()});
 else v18421PaletteCache.delete(p);
 return result;
};"""
# This is the published predecessor's original normalize() function; it
# must not change, including the exact call into the full priority resolver.
ORIGINAL_NORMALIZE="""function normalize(t){
 const p=authoritative(t);if(!t||!p)return null;
 t.color=p[0];const same=a=>Array.isArray(a)&&a.length===3&&a.every((v,i)=>v===p[i]);
 if(!same(t.clubPalette))t.clubPalette=p.slice();
 for(const k of ['clubPalette1864','palette','colors','__v749Palette'])if(Array.isArray(t[k])&&!same(t[k]))t[k]=p.slice();
 return p;
}"""

def once(s,a,b,label):
 n=s.count(a)
 if n!=1:raise RuntimeError(f'18.421 {label}: expected one anchor, got {n}')
 return s.replace(a,b,1)
def apply_edits(s,edits,reverse=False):
 # Use one exact occurrence for every authorized change in either direction.
 # Reverse order matters if future edits overlap.
 for old,new,label in (reversed(edits) if reverse else edits):
  s=once(s,new if reverse else old,old if reverse else new,('reverse ' if reverse else '')+label)
 return s

def writer_patch(s,reverse=False):
 edits=[
  (OLD_PUSH,NEW_PUSH,'bounded synchronous row accumulator'),
  (OLD_HASH,NEW_HASH,'pack once for hash and compression'),
  ("const payload=key==='players'?await v18191uEncodePlayerChunk(raw):raw;",
   "const payload=key==='players'?await v18191uEncodePlayerChunk(raw,packed):raw;",'reuse packed payload')
 ]
 for expr in ('row','[year,id,records[id]]','[year,null,{},1]','[year,null,records,0]','[id,value[id]]'):
  edits.append(('await push('+expr+');','{const pending=push('+expr+');if(pending)await pending;}','conditional flush '+expr))
 return apply_edits(s,edits,reverse)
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
def patch(s,reverse=False):
 for mark in ('FUTBR_DISK_FIRST_RETURN_18417','FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','FUTBR_PLAYER_CHECKPOINT_REUSE_18373','FUTBR_ROSTER_PERSISTENCE_18420_UI','FUTBR_LATERALS_18420'):
  if mark not in s:raise RuntimeError('Missing predecessor '+mark)
 if s.count(ORIGINAL_NORMALIZE)!=1:raise RuntimeError('Missing unchanged authoritative color normalization')
 edits=[(OLD_ENCODE,NEW_ENCODE,'UI encoder optional prepared block')]
 for prefix in ('v18191u','v18191w','v18191m'):
  old,new=unpacker_patch(prefix)
  edits.append((old,new,'packed load bit traversal '+prefix))
 edits.append((OLD_PALETTE,NEW_PALETTE,'read-only palette validation cache'))
 if reverse:s=apply_edits(s,edits,True)
 a=s.index('/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN');b=s.index('/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */',a)
 s=s[:a]+writer_patch(s[a:b],reverse)+s[b:]
 if not reverse:s=apply_edits(s,edits)
 return s

def predecessor_source_sha256(source):
 # The only permitted post-optimization source variation is the pair of
 # exact authoritative desktop version declarations, not historical writers.
 old_edition="const EDITION='18.420.0';"
 old_bridge="window.GestorFC.version='18.420.0';window.GestorFC.visualVersion='18.420.0';"
 new_edition=old_edition.replace('18.420.0',VERSION)
 new_bridge=old_bridge.replace('18.420.0',VERSION)
 if new_edition in source or new_bridge in source:
  source=once(source,new_edition,old_edition,'published predecessor edition')
  source=once(source,new_bridge,old_bridge,'published predecessor version bridge')
 return hashlib.sha256(source.encode('utf8')).hexdigest()

def verify_optimized_inventory(source,audit,expected_predecessor_sha256=PUBLISHED_PREDECESSOR_SHA256):
 # 18.421 intentionally edits existing codec/storage code, including the
 # separately scoped executable runtime. Never bless arbitrary new hashes.
 # Undo only the exact reviewed edits, then require the ORIGINAL 18.394
 # executable manifest (all detached script contents, ids and order).
 # Finally prove the round trip reproduces the full candidate byte-for-byte.
 if source.count(MARK)!=1:raise RuntimeError('Expected exactly one 18.421 optimization marker')
 original=patch(source,reverse=True)
 count=verify_preview_script_survivors(original,audit)
 if predecessor_source_sha256(original)!=expected_predecessor_sha256:
  raise RuntimeError('18.421 not derived exactly from the approved 18.420 source')
 if patch(original)!=source:raise RuntimeError('Optimization edit round trip differs')
 before=executable_inventory(original);after=executable_inventory(source)
 def identity(rows):return [(r['attrs'],r['id'],r['main']) for r in rows]
 if identity(before)!=identity(after) or len(after)!=count:raise RuntimeError('Optimization added, removed, reordered or replaced an executable script')
 changed=[{'index':i,'id':r['id'],'before':r['sha256'],'after':after[i]['sha256']} for i,r in enumerate(before) if r['sha256']!=after[i]['sha256']]
 print(json.dumps({'verifiedOriginalExecutableCount':count,'optimizedExecutableCount':len(after),'exactAuthorizedDetachedEdits':changed},ensure_ascii=False),flush=True)
 return count

def main():
 root=Path(sys.argv[1]);p=root/'src/index.html'
 original=p.read_text(encoding='utf8')
 if hashlib.sha256(original.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:
  raise RuntimeError('Materialized 18.420 source differs from successful published build 52230351300')
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 verify_preview_script_survivors(original,audit)
 s=patch(original)
 if patch(s,reverse=True)!=original:raise RuntimeError('Optimization did not preserve the original source on reverse')
 verify_optimized_inventory(s,audit)
 p.write_text(s,encoding='utf8')
 result={'ok':True,'version':VERSION,'packedSaveFormatPreserved':True,'shardBoundariesPreserved':True,'onlyAwaitShardFlush':True,'packChangedPlayersOnce':True,'sparsePackedFieldsOnly':True,'paletteCacheValueChecked':True,'paletteAuthorityPreserved':True,'exactOptimizationInventoryVerified':True,'publishedPredecessorSourceSha256':PUBLISHED_PREDECESSOR_SHA256,'sourceSha256':hashlib.sha256(s.encode()).hexdigest()}
 (root/'runtime-optimization-18421-install.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
