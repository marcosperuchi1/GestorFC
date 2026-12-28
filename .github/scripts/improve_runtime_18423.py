"""Review-only edits over the exact published 18.422 source.
Keep save format, ownership, player chunks and hash/reuse boundaries.
Batch only already bounded non-player writes, one transaction in flight.
"""
from pathlib import Path
import sys,json,hashlib
from optimize_runtime_18421 import apply_edits
from improve_runtime_18422 import verify_18422_inventory,trophy_helper as previous_trophy_helper
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.423.0'
PREDECESSOR='18.422.0'
PUBLISHED_PREDECESSOR_SHA256='a838315e785f1695e05e3b8b4cafa017ed1d086bfe177b232c5d793bd525038c'
MARK='FUTBR_BOUNDED_WRITE_GALLERY_18423'
OLD_START=' let rootCost=0,readRows=0,written=0,reused=0,maxBatch=0,lastBeat=0;'
NEW_START=OLD_START+r"""
 // FUTBR_BOUNDED_WRITE_GALLERY_18423: amortize native transaction/IPC cost
 // with a single small queue. Existing shard sizes and fingerprints are
 // unchanged; players and exceptional leaves always travel alone.
 const maxWriteCost=1536*1024,maxWriteCount=4;
 let writeQueue=[],queuedCost=0,writeRequests=0,maxWriteBatch=0,maxQueuedCost=0;
 async function drainWrites(){
  if(!writeQueue.length)return;
  const batch=writeQueue;writeQueue=[];queuedCost=0;
  await v18181RawWriteMany(batch);writeRequests++;written+=batch.length;
 }
 async function stageWrite(storageKey,payload,bytes,players){
  // bytes is the existing conservative recursive upper-cost estimate;
  // include the outer object, key, and array overhead. No extra encode or
  // serialization is needed. Never queue a compressed player shard.
  const cost=bytes+storageKey.length*6+128;
  if(players||bytes>v18417Limit||cost>maxWriteCost){
   await drainWrites();
   await v18181RawWriteMany([{key:storageKey,value:payload}]);
   writeRequests++;written++;maxWriteBatch=Math.max(maxWriteBatch,1);return;
  }
  if(writeQueue.length&&(queuedCost+cost>maxWriteCost||writeQueue.length>=maxWriteCount))await drainWrites();
  writeQueue.push({key:storageKey,value:payload});queuedCost+=cost;
  maxWriteBatch=Math.max(maxWriteBatch,writeQueue.length);
  maxQueuedCost=Math.max(maxQueuedCost,queuedCost);
  if(writeQueue.length>=maxWriteCount)await drainWrites();
 }
"""
OLD_WRITE="""    // Exactly one bounded chunk per host-storage request: no object-graph
    // batches or complete-world postMessage calls during the handoff.
    await v18181RawWriteMany([{key:storageKey,value:payload}]);spec.keys.push(storageKey);written++;"""
NEW_WRITE="""    // Stage only pre-existing bounded non-player chunks. Player writes stay
    // isolated. A failed transaction throws before the manifest is committed.
    await stageWrite(storageKey,payload,bytes,players);spec.keys.push(storageKey);"""
OLD_END='  await flush();collections[key]=spec;notify(Math.min(48,Math.floor(48*(ki+1)/keys.length)),{written,reused});'
NEW_END='  await flush();await drainWrites();collections[key]=spec;notify(Math.min(48,Math.floor(48*(ki+1)/keys.length)),{written,reused});'
OLD_RECEIPT="storage:'checkpoint local 18.417',written,reused,readRows,maxBatch};"
NEW_RECEIPT="storage:'checkpoint local 18.417',written,reused,readRows,maxBatch,writeRequests,maxWriteBatch,maxQueuedCost};"
NATIONAL_ANCHOR='<section class="panel v737-national-profile-roster">'
NATIONAL_HTML='${v18423NationalGallery(t)}'+NATIONAL_ANCHOR
def asset_map():
 data={}
 for f in sorted(Path(__file__).parent.glob('trophy_assets_18423_*.json')):
  part=json.loads(f.read_text(encoding='utf8'))
  assert not set(data)&set(part),f
  data.update(part)
 assert len(data)>=20
 assert {'national:world','national:euro','national:copa_america','national:afcon','national:asian_cup','national:gold_cup','national:ofc'}<=set(data)
 for key,entry in data.items():
  assert entry['src'].startswith('data:image/webp;base64,') and len(entry['src'])<60000
  assert entry['credit'] and entry['license'] and entry['file'] and entry['licenseURL'].startswith('https://')
 return data
def gallery_helper():
 data=asset_map()
 return """
// Locally packaged artwork, selected by an exact competition identifier.
// No remote requests, and no broad country/division fallback to a wrong cup.
const v18423TrophyAssets="""+json.dumps(data,ensure_ascii=False,separators=(',',':'))+r""";
const v18423PreviousPhoto=v59TrophyPhoto;
const v18423NationalKeys={wc:'world',euro:'euro',copa:'copa_america',afcon:'afcon',asian:'asian_cup',gold:'gold_cup',ofc:'ofc',nations:'nations_league'};
function v18423TrophyKey(g){
 const key=String(g.key||'').toLowerCase(),match=key.match(/^national:([a-z_]+)(?:-\d{4})?$/);
 if(match){
  const normalized=v18423NationalKeys[match[1]]||match[1];
  return 'national:'+normalized;
 }
 // The continental engine uses the exact keys below; no guessing from labels.
 return key;
}
function v18423Credit(entry){
 const source='https://commons.wikimedia.org/wiki/File:'+encodeURIComponent(entry.file).replace(/%20/g,'_');
 const license=entry.licenseURL?'<a href="'+esc(entry.licenseURL)+'" target="_blank" rel="noopener" style="color:inherit">'+esc(entry.license)+'</a>':esc(entry.license);
 // Closed by default, text appears only if the player explicitly opens it.
 // Keep source, author, license and change notice available with keyboard.
 return `<details class="v18423-image-credit" style="position:absolute;z-index:5;left:6px;top:5px;max-width:calc(100% - 12px);font-size:10px;text-align:left;color:white"><summary aria-label="Créditos da imagem" title="Créditos da imagem" style="cursor:pointer;list-style:none;display:grid;place-items:center;width:18px;height:18px;border-radius:50%;background:#0008;color:#fff9;font-weight:700">ⓘ</summary><div style="margin-top:3px;max-height:76px;overflow:auto;max-width:250px;background:#101c18f5;padding:6px;border-radius:6px;line-height:1.35"><strong>${esc(entry.credit)}</strong> · ${license}<br><a href="${esc(source)}" target="_blank" rel="noopener" style="color:#cce9ff">Fonte / Wikimedia Commons</a><br>${esc(entry.change||'Imagem original; consulte os créditos e licença na fonte.')}</div></details>`;
}
v59TrophyPhoto=function(g){
 const key=v18423TrophyKey(g);
 const entry=Object.hasOwn(v18423TrophyAssets,key)?v18423TrophyAssets[key]:Object.hasOwn(v18422TrophyAssets,key)?v18422TrophyAssets[key]:null;
 if(entry)return `<div class="v59-trophy-photo v510-trophy-real ${esc(g.type||'other')}"><img src="${entry.src}" alt="Réplica visual da taça ${esc(g.name)}" loading="lazy" decoding="async">${v18423Credit(entry)}<span class="v510-trophy-source">RÉPLICA</span></div>`;
 // Preserve the old Recopa/Mundial and all other unmodified photo and
 // fallback paths, replacing only the legacy visible credit link.
 const original=v18423PreviousPhoto(g);
 if(typeof V510_TROPHY_SOURCES==='undefined')return original;
 const code=v59TrophyCode(g),legacy=V510_TROPHY_SOURCES[code];
 if(!legacy)return original;
 const clone={...legacy,change:'Imagem de referência; consulte os créditos e licença na fonte.'};
 const match=String(legacy.license||'').match(/^CC BY(-SA)? (\d\.\d)$/);
 if(match)clone.licenseURL='https://creativecommons.org/licenses/by'+(match[1]?'-sa':'')+'/'+match[2]+'/';
 return original.replace(/<a class="v510-trophy-credit"[^>]*>Commons<\/a>/,()=>v18423Credit(clone));
};
function v18423NationalGallery(team){
 if(!team)return '';
 const groups=new Map(),seen=new Set();
 for(const record of team.titles||[]){
  if(!record)continue;
  const year=Number(record.year);if(!Number.isFinite(year)||year<1900)continue;
  const id=String(record.id||record.key||'').replace(/^national:/,'');if(!id)continue;
  const key=v18423TrophyKey({key:'national:'+id}),signature=key+'|'+year;
  if(seen.has(signature))continue;seen.add(signature);
  if(!groups.has(key))groups.set(key,{key,name:record.name||record.label||id,type:'continental',years:[]});
  groups.get(key).years.push(year);
 }
 const cards=Array.from(groups.values(),g=>`<article class="v51-trophy-card">${v59TrophyPhoto(g)}<div class="flex between"><span class="v51-cup">${icon('trophy',21)}</span><strong class="v51-trophy-count">${g.years.length}<span class="tiny muted">x</span></strong></div><h3>${esc(g.name)}</h3><div class="tiny muted">${g.years.sort((a,b)=>a-b).join(' · ')}</div></article>`);
 return `<details class="panel v18423-national-trophies" style="flex:0 0 auto;max-height:45%;overflow:auto"><summary style="cursor:pointer;padding:8px 12px;font-weight:700">Taças da seleção <span class="muted" style="font-size:11px">(${seen.size})</span></summary><div style="padding:8px 12px">${cards.length?'<div class="v51-trophy-grid">'+cards.join('')+'</div>':'<p class="subtext">Nenhum título registrado nesta carreira.</p>'}</div></details>`;
}
"""
def worker_patch(s,reverse=False):
 return apply_edits(s,[(OLD_START,NEW_START,'bounded single-in-flight checkpoint queue'),(OLD_WRITE,NEW_WRITE,'stage non-player chunks'),(OLD_END,NEW_END,'drain before collection and manifest commit'),(OLD_RECEIPT,NEW_RECEIPT,'bounded request metrics')],reverse)
def patch(s,reverse=False):
 anchor=previous_trophy_helper()
 return _patch(s,reverse,anchor)
def _patch(s,reverse,anchor):
 edits=[(anchor,anchor+gallery_helper(),'offline trophy catalogue and discreet credits'),(NATIONAL_ANCHOR,NATIONAL_HTML,'national title gallery')]
 # Reverse the HTML insertion before reversing the worker block.
 if reverse:return worker_patch(apply_edits(s,edits,True),True)
 return apply_edits(worker_patch(s),edits)
def set_version(s,reverse=False):
 for old,new in [("const EDITION='18.422.0';","const EDITION='18.423.0';"),("window.GestorFC.version='18.422.0';window.GestorFC.visualVersion='18.422.0';","window.GestorFC.version='18.423.0';window.GestorFC.visualVersion='18.423.0';")]:
  if (new if reverse else old) in s:s=apply_edits(s,[(old,new,'desktop version')],reverse)
 return s
def restore_predecessor_18423(source):return set_version(patch(source,True),True)
def verify_18423_inventory(source,audit):
 if source.count(MARK)!=1:raise RuntimeError('18.423 patch marker missing')
 previous=restore_predecessor_18423(source)
 if hashlib.sha256(previous.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Source does not match exact published 18.422')
 count=verify_18422_inventory(previous,audit)
 roundtrip=patch(previous)
 if "const EDITION='18.423.0';" in source:roundtrip=set_version(roundtrip)
 if roundtrip!=source:raise RuntimeError('18.423 authorized edit roundtrip differs')
 before,after=executable_inventory(previous),executable_inventory(source)
 if [(x['attrs'],x['id'],x['main']) for x in before]!=[(x['attrs'],x['id'],x['main']) for x in after] or len(after)!=count:raise RuntimeError('Executable inventory changed')
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 if hashlib.sha256(s.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Not exact published 18.422 source')
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s
 assert verify_18423_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'sameShardBoundaries':True,'sameCheckpointOwnership':True,'sameSaveFormat':True,'boundedSingleFlightWrites':True,'offlineTrophies':True,'discreetCompleteCredits':True,'nationalTrophyGallery':True,'newTrophies':len(asset_map()),'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'runtime-gallery-18423-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
