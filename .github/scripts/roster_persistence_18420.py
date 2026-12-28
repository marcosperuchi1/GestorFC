"""18.420: author-only import and version-independent, atomic desktop roster overlay."""
from pathlib import Path
import sys,json,hashlib
VERSION='18.420.0'
CORE_MARK='FUTBR_ROSTER_PERSISTENCE_18420_CORE'
UI_MARK='FUTBR_ROSTER_PERSISTENCE_18420_UI'

CORE=r"""
/* FUTBR_ROSTER_PERSISTENCE_18420_CORE */
function v18420Record(value){return !!value&&typeof value==='object'&&!Array.isArray(value);}
function v18420Legacy(value){
 const x=value||{},overrides=x.overrides??{},meta=x.meta??{generation:0,history:[]};
 if(!v18420Record(overrides)||!v18420Record(meta)||!Number.isSafeInteger(Number(meta.generation??0))||Number(meta.generation??0)<0||!Array.isArray(meta.history??[]))fail('Base local inválida; nenhum elenco foi substituído.');
 return {overrides,meta:{...meta,generation:Number(meta.generation??0),history:meta.history||[]},undo:x.undo??null};
}
function v18420ValidBundle(value){
 if(!v18420Record(value)||value.schemaVersion!==1||!v18420Record(value.overrides)||!v18420Record(value.meta)||!Array.isArray(value.meta.history)||!Number.isSafeInteger(value.meta.generation)||value.meta.generation<0)fail('Base local protegida: não foi possível ler as atualizações do usuário.');
 return value;
}
function v18420MergeLegacy(native,web,fallback){
 const a=v18420Legacy(native),b=v18420Legacy(web);
 // Prefer the newest complete reconciliation transaction. At an equal
 // generation, the legacy updater's IndexedDB is the transaction authority.
 const fromWeb=b.meta.generation>=a.meta.generation&&(b.meta.generation>0||Object.keys(b.overrides).length>0);
 const primary=fromWeb?b:a,secondary=fromWeb?a:b,overrides={...primary.overrides};
 const undos=primary.meta.history.filter(h=>h?.type==='undo'),undoneReleases=new Set(undos.map(h=>h.releaseId).filter(Boolean));
 for(const [id,r] of Object.entries(secondary.overrides)){
  if(Object.hasOwn(overrides,id)){
   // With no reconciliation history, a verified roster is stronger than a
   // legacy editor snapshot. Never combine player lists from competing bases.
   const q=overrides[id];
   if(primary.meta.generation===0&&r?.futbrSync?.authoritative&&(!q?.futbrSync?.authoritative||Number(r.futbrSync.revision||0)>Number(q.futbrSync.revision||0)))overrides[id]=r;
  }else if(!r?.futbrSync?.authoritative||primary.meta.generation===0||(!undoneReleases.has(r.futbrSync.releaseId)&&(!undos.length||!!r.futbrSync.releaseId)))overrides[id]=r;
 }
 // The pre-transaction localStorage fallback is considered only on a truly
 // untouched database. After an undo an empty snapshot stays empty.
 if(primary.meta.generation===0&&!Object.keys(overrides).length&&v18420Record(fallback))Object.assign(overrides,fallback);
 let undo=primary.undo;
 if(undo&&(undo.generation!==primary.meta.generation||!v18420Record(undo.after)||Object.entries(undo.after).some(([id,expected])=>fingerprint(overrides[id])!==expected)))undo=null;
 return v18420ValidBundle({schemaVersion:1,overrides,meta:primary.meta,undo,migratedFrom:fromWeb?'indexeddb':'native',migratedAt:new Date().toISOString()});
}
"""
UI=r"""
/* FUTBR_ROSTER_PERSISTENCE_18420_UI */
const V18420_ROSTER_BUNDLE='futbr_roster_database_v1';
const v18420OldRead=dbRead,v18420OldWrite=dbWrite;
const v18420Fields=new Map([[V240_ROSTER_OVERRIDE_KEY,'overrides'],[KEY,'meta'],[UNDO,'undo']]);
let v18420NativeCache=null,v18420Migrating=null;
function v18420SetRuntimeRoster(id,record){
 // Older startup paths can materialize rosterCache as a plain object; update
 // the worker's lazy roster proxy as well, including its deletion/cache state.
 if(record!=null){rosterCache[id]=record;if(rosterCache!==BundledRosters)BundledRosters[id]=record;}
 else{delete rosterCache[id];if(rosterCache!==BundledRosters)delete BundledRosters[id];}
}
function v18420AuthorAllowed(){return v548Session?.plan==='author';}
function v18420AuthorGuard(){guard();if(!v18420AuthorAllowed())throw Error('Importação de movimentações disponível somente ao Autor.');}
function v18420Native(){const n=window.FutBRDesktop;if(!n?.available)return null;if(typeof n.read!=='function'||typeof n.commitCheckpoint!=='function')throw Error('O armazenamento do desktop está indisponível. A base anterior foi preservada.');return n;}
async function v18420LegacyWeb(){
 const db=await openDB();
 return new Promise((resolve,reject)=>{
  const tx=db.transaction('saves','readonly'),store=tx.objectStore('saves');
  const a=store.get(V240_ROSTER_OVERRIDE_KEY),b=store.get(KEY),c=store.get(UNDO);
  tx.oncomplete=()=>resolve({overrides:a.result,meta:b.result,undo:c.result});
  tx.onerror=()=>reject(tx.error||Error('Não foi possível ler a base local anterior.'));
  tx.onabort=()=>reject(tx.error||Error('Leitura da base anterior interrompida.'));
 });
}
async function v18420StoreNative(n,value){
 const snapshot=Core.validateRosterBundle(value);
 // One SQLite checkpoint transaction; the previous complete bundle is kept
 // by the existing native command. No saves or other stores are rewritten.
 await n.commitCheckpoint(V18420_ROSTER_BUNDLE,snapshot,{schemaVersion:1,generation:snapshot.meta.generation});
 v18420NativeCache=snapshot;return snapshot;
}
async function v18420MigrateNative(n){
 if(v18420Migrating)return v18420Migrating;
 const work=async()=>{
  const current=await n.read(V18420_ROSTER_BUNDLE);
  if(current!=null)return Core.validateRosterBundle(current);
  const [overrides,meta,undo,web]=await Promise.all([n.read(V240_ROSTER_OVERRIDE_KEY),n.read(KEY),n.read(UNDO),v18420LegacyWeb()]);
  let fallback={};try{fallback=JSON.parse(localStorage.getItem(V240_ROSTER_OVERRIDE_KEY)||'{}');}catch{}
  const merged=Core.mergeLegacyRosters({overrides,meta,undo},web,fallback);
  // Older copies stay untouched, allowing diagnosis of any historical conflict.
  return v18420StoreNative(n,merged);
 };
 v18420Migrating=(navigator.locks?.request?navigator.locks.request(LOCK+':migration',{mode:'exclusive'},work):work());
 try{return await v18420Migrating;}finally{v18420Migrating=null;}
}
async function v18420Snapshot(fresh=false){
 const n=v18420Native();if(!n)throw Error('Armazenamento nativo indisponível.');
 if(!fresh&&v18420NativeCache)return v18420NativeCache;
 const current=await n.read(V18420_ROSTER_BUNDLE);
 const snapshot=current==null?await v18420MigrateNative(n):Core.validateRosterBundle(current);
 v18420NativeCache=snapshot;return snapshot;
}
// All readers (including the older club editor and career bootstrap) and
// writers now resolve exactly the same durable overlay, not split stores.
dbRead=async function(key){
 const field=v18420Fields.get(key);if(!field)return v18420OldRead(key);const n=v18420Native();
 if(!n)return v18420OldRead(key);
 return (await v18420Snapshot(field==='overrides'))[field];
};
dbWrite=async function(key,value){
 const field=v18420Fields.get(key);if(!field)return v18420OldWrite(key,value);const n=v18420Native();
 if(!n)return v18420OldWrite(key,value);
 const previous=await v18420Snapshot(true);
 const next={...previous,[field]:value};
 // Legacy manual-editor edits must not destroy unrelated roster overrides.
 // A changed club can invalidate only the corresponding undo operation.
 if(field==='overrides'&&previous.undo&&Object.entries(previous.undo.after||{}).some(([id,expected])=>Core.fingerprint(value[id])!==expected))next.undo=null;
 return v18420StoreNative(n,next);
};
let v18420CheckingCareerBase=false;
const v18420PreviousPrepare=v53Prepare;
v53Prepare=async function(op,...args){
 if(op==='create'&&v548Session&&window.FutBRDesktop?.available){
  if(v18420CheckingCareerBase||v53Creating||S.busy)return;
  v18420CheckingCareerBase=true;
  try{await v240RestoreRosterOverrides();}
  catch(e){toast('Não foi possível carregar a base de clubes atualizada. A gravação anterior foi preservada. Tente novamente.','warn');return;}
  finally{v18420CheckingCareerBase=false;}
 }
 return v18420PreviousPrepare.call(this,op,...args);
};
async function v18420NativeTransaction(expectedDisk,expectedGeneration,mutate){
 const n=v18420Native(),current=await v18420Snapshot(true);
 if(Core.fingerprint(current.overrides)!==Core.fingerprint(expectedDisk)||current.meta.generation!==Number(expectedGeneration||0))throw Error('A base foi alterada em outra aba. Consulte novamente antes de aplicar.');
 const result=mutate(current.overrides,current.meta);
 await v18420StoreNative(n,{...current,overrides:result.disk,meta:result.meta,undo:result.undo||null});
 return result;
}
"""
def once(s,a,b,label):
 if s.count(a)!=1:raise RuntimeError(f'18.420 {label}: expected one, got {s.count(a)}')
 return s.replace(a,b,1)
def patch_core(s):
 if CORE_MARK in s:raise RuntimeError('Already patched 18.420 core')
 a=s.index('/* FutBR Manager: pure, conservative roster reconciliation.');b=s.index('/* FutBR 18.151: conservative, pure coach reconciliation.',a)
 c=s[a:b]
 c=once(c,'return Object.freeze({validate,buildPlan,stage,norm,date,ageAt,ids,names,fingerprint,canonicalKey,clone,manualTransferPlan,importedTransferFeed});',CORE+'\nreturn Object.freeze({validate,buildPlan,stage,norm,date,ageAt,ids,names,fingerprint,canonicalKey,clone,manualTransferPlan,importedTransferFeed,mergeLegacyRosters:v18420MergeLegacy,validateRosterBundle:v18420ValidBundle});','pure migration')
 return s[:a]+c+s[b:]
def patch(s):
 s=patch_core(s)
 a=s.index('/* FutBR Manager 18.151: one-button club updates, native atomic backup. */');b=s.index('/* FutBR Manager 18.152: ONE palette authority',a)
 u=s[a:b]
 u=once(u,'function check(){if(S.controller?.signal.aborted)',UI+'\nfunction check(){if(S.importing)v18420AuthorGuard();if(S.controller?.signal.aborted)','native adapter and role at each commit check')
 # Native path uses the same atomic checkpoint as the rest of the desktop.
 u=once(u,'async function transaction(expectedDisk,expectedGeneration,mutate){','async function transaction(expectedDisk,expectedGeneration,mutate){\n if(v18420Native())return v18420NativeTransaction(expectedDisk,expectedGeneration,mutate);','transaction routing')
 u=once(u,"if(S.busy)return;S.importing=!!importedFeed;","if(S.busy)return;if(importedFeed)v18420AuthorGuard();S.importing=!!importedFeed;",'guard imported consultations')
 u=once(u,'async function v18419Import(){\n if(S.busy)return;guard();','async function v18419Import(){\n if(S.busy)return;v18420AuthorGuard();','author import action')
 u=once(u,"const payload=JSON.parse(await file.text()),feed=Core.importedTransferFeed(payload,adapter().clubs);","v18420AuthorGuard();const payload=JSON.parse(await file.text()),feed=Core.importedTransferFeed(payload,adapter().clubs);v18420AuthorGuard();",'author recheck after file picker')
 u=once(u,'function v18419Template(){','function v18419Template(){\n v18420AuthorGuard();','author template')
 u=once(u,"for(const key of ['manual','import','template']){const b=root.querySelector('[data-fbrsync=\"'+key+'\"]');if(b)b.disabled=S.busy;}","for(const key of ['manual','import','template']){const b=root.querySelector('[data-fbrsync=\"'+key+'\"]');if(!b)continue;const allowed=key==='manual'||v18420AuthorAllowed();b.hidden=!allowed;b.disabled=S.busy||!allowed||!v548FullAccess();}",'role-based visible controls')
 u=once(u,"v694DataPage=function(){return originalDataPage().replace(","v694DataPage=function(){const html=originalDataPage();if(!v548FullAccess())return html;return html.replace(",'premium and author database actions')
 # Avoid misleading generic premium prompt for an author-only capability.
 u=once(u,"function publicError(e){const x=String(e?.message||'');","function publicError(e){const x=String(e?.message||'');if(x.includes('somente ao Autor'))return x;",'author-only message')
 # Restore the whole current-roster overlay before the engine sees packaged
 # defaults. Use the bundle snapshot in one read on desktop.
 old="S.meta=await dbRead(KEY)||{generation:0,history:[]};S.history=S.meta.history||[];const saved=await dbRead(V240_ROSTER_OVERRIDE_KEY)||{};"
 new="const native=v18420Native()?await v18420Snapshot(true):null;S.meta=native?.meta||await dbRead(KEY)||{generation:0,history:[]};S.history=S.meta.history||[];const saved=native?.overrides||await dbRead(V240_ROSTER_OVERRIDE_KEY)||{};"
 u=once(u,old,new,'restore one coherent snapshot')
 old="for(const[id,r]of Object.entries(saved))if(r?.futbrSync?.authoritative&&Array.isArray(r.players))rosterCache[id]=r;return S.meta;"
 new="for(const[id,r]of Object.entries(saved))if(r?.futbrSync?.authoritative&&Array.isArray(r.players))v18420SetRuntimeRoster(id,r);return S.meta;"
 u=once(u,old,new,'authoritative overlay for both UI and career worker')
 # Update both the visible roster and lazy worker snapshot in the same
 # post-commit path, including native undo of a previously saved transfer.
 u=once(u,"committed=true;for(const[id,r]of Object.entries(changed))rosterCache[id]=r;", "committed=true;for(const[id,r]of Object.entries(changed))v18420SetRuntimeRoster(id,r);",'automatic update runtime coherence')
 u=once(u,"for(const[id,r]of Object.entries(snapshot.before)){const prior=snapshot.memoryBefore?.[id];if(r!==null)rosterCache[id]=r;else if(prior)rosterCache[id]=prior;else delete rosterCache[id];}", "for(const[id,r]of Object.entries(snapshot.before)){const prior=snapshot.memoryBefore?.[id];v18420SetRuntimeRoster(id,r!==null?r:prior);}",'undo runtime coherence')
 # Ensure the last-action label includes a manual transfer.
 u=once(u,"const last=S.history.find(h=>h.type==='apply');","const last=S.history.find(h=>h.type==='apply'||h.type==='manual-transfer');",'manual last action')
 s=s[:a]+u+s[b:]
 s=once(s,"try{const x=await dbRead(V240_ROSTER_OVERRIDE_KEY);return x&&typeof x==='object'&&!Array.isArray(x)?x:{};}catch(e){return {};}","try{const x=await dbRead(V240_ROSTER_OVERRIDE_KEY);return x&&typeof x==='object'&&!Array.isArray(x)?x:{};}catch(e){if(window.FutBRDesktop?.available)throw e;return {};}",'do not overwrite on native read failure')
 # Do not revive stale pre-transaction localStorage when a valid database is
 # intentionally empty. Fail rather than pretending a native editor write worked.
 s=once(s,"try{await dbWrite(V240_ROSTER_OVERRIDE_KEY,small);}catch(e){\n  try{localStorage.setItem(V240_ROSTER_OVERRIDE_KEY,JSON.stringify(small));}catch(_){}","try{await dbWrite(V240_ROSTER_OVERRIDE_KEY,small);}catch(e){\n  if(window.FutBRDesktop?.available)throw e;try{localStorage.setItem(V240_ROSTER_OVERRIDE_KEY,JSON.stringify(small));}catch(_){}",'native editor failure remains visible')
 s=once(s,"let small=await v240ReadRosterOverrides();\n if(!Object.keys(small).length){try{small=JSON.parse(localStorage.getItem(V240_ROSTER_OVERRIDE_KEY)||'{}')||{};}catch(e){small={};}}","let small=await dbRead(V240_ROSTER_OVERRIDE_KEY);\n if(small==null){try{small=JSON.parse(localStorage.getItem(V240_ROSTER_OVERRIDE_KEY)||'{}')||{};}catch(e){small={};}}",'empty override remains empty')
 return s
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=patch(p.read_text(encoding='utf8'));p.write_text(s,encoding='utf8')
 report={'ok':True,'version':VERSION,'authorOnlyImport':True,'desktopAtomicRosterBundle':True,'upgradePreservesLocalOverrides':True,'sourceSha256':hashlib.sha256(s.encode()).hexdigest()}
 (root/'roster-persistence-18420-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()

