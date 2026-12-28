"""Reviewed, reversible source changes on top of the published 18.421.
Keep checkpoint format, bounded IPC, ownership, transactions and history exact."""
from pathlib import Path
import sys,json,hashlib
from optimize_runtime_18421 import verify_optimized_inventory,apply_edits
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.422.0'
PREDECESSOR='18.421.0'
PUBLISHED_PREDECESSOR_SHA256='6178b7a69a9351d59129fcfee052e22647555bd724def2c8f58af59d338e4dc0'
MARK='FUTBR_DRAG_TROPHIES_FAST_SYNC_18422'
OLD_YIELD=' const yieldUI=()=>new Promise(resolve=>setTimeout(resolve,0));'
# A genuine event-loop task per bounded storage operation, never a pile of
# resolved microtasks, never overlapping shard reads or writes. Close the
# ports after the task so no handles leak.
NEW_YIELD=r""" /* FUTBR_DRAG_TROPHIES_FAST_SYNC_18422: yield without nested timer clamping. */
 const yieldUI=()=>{
  if(typeof globalThis.scheduler?.yield==='function'){
   try{return globalThis.scheduler.yield();}catch(e){}
  }
  if(typeof MessageChannel==='function'){
   return new Promise(resolve=>{
    let channel=null;
    try{
     channel=new MessageChannel();
     channel.port1.onmessage=()=>{channel.port1.close();channel.port2.close();resolve();};
     channel.port2.postMessage(0);
    }catch(e){channel?.port1.close();channel?.port2.close();setTimeout(resolve,0);}
   });
  }
  return new Promise(resolve=>setTimeout(resolve,0));
 };"""
WORKER_ANCHOR='async function v18417WriteCheckpoint(s,point,notify=()=>{}){'
WORKER_YIELD=NEW_YIELD.replace(' /* FUTBR_DRAG_TROPHIES_FAST_SYNC_18422: yield without nested timer clamping. */',' /* Cooperative yield within the single simulation Worker. */').replace('const yieldUI=','const v18422WorkerYield=')
OLD_WORKER_YIELD='if(index%8===0)await new Promise(r=>setTimeout(r,0));'
NEW_WORKER_YIELD='if(index%8===0)await v18422WorkerYield();'
OLD_PAINT="""function v18417Paint(pct){
 v18416Heartbeat();
 const el=document.getElementById('v18119-season-sync')?.querySelector('.v18119-sync-dialog p');
 const text=Math.max(0,Math.min(99,Math.floor(pct)))+'%';if(el&&el.textContent!==text)el.textContent=text;
}"""
NEW_PAINT="""function v18417Paint(pct){
 v18416Heartbeat();
 const text=Math.max(0,Math.min(99,Math.floor(pct)))+'%',ctx=v18417Disk;
 // Cache only one live DOM element for the active return. Still deliver every
 // heartbeat and re-resolve if the sync dialog was replaced or removed.
 let el=ctx?.paintElement;
 if(!el?.isConnected){
  el=document.getElementById('v18119-season-sync')?.querySelector('.v18119-sync-dialog p');
  if(ctx)ctx.paintElement=el;
 }
 if(el&&el.textContent!==text)el.textContent=text;
}"""
OLD_DRAG="""e.dataTransfer.setData('text/plain',JSON.stringify(v5Drag));v5MarkSelection();"""
NEW_DRAG="""e.dataTransfer.setData('text/plain',JSON.stringify(v5Drag));v18422SetDragImage(e,el);v5MarkSelection();"""
DRAG_ANCHOR="document.addEventListener('dragstart',e=>{const el=e.target.closest('[data-v5-player]');"
DRAG_HELPER=r"""// Native drag image for reserves/non-related players. Use the SAME card
// markup and pitch CSS, without touching the drag source, slot or drop logic.
function v18422SetDragImage(event,source){
 if(!source?.classList.contains('v5-reserve')||typeof event.dataTransfer?.setDragImage!=='function')return;
 let preview=null;
 try{
  const ctx=source.dataset.v5Context,region=source.closest('.v600-tactics-page,.v526-own-tactics')||document;
  const board=Array.from(region.querySelectorAll('[data-v5-board]')).find(b=>b.dataset.v5Board===ctx&&b.getBoundingClientRect().width>0);
  if(!board)return;
  const sample=board.querySelector('.v5-footballer:not(.v18422-drag-image)');
  preview=source.cloneNode(true);
  preview.classList.remove('v5-reserve','selected','chosen','unavailable');preview.classList.add('v5-footballer','v18422-drag-image');
  preview.querySelector('.v5-condition')?.remove();
  for(const name of ['data-v5-player','data-v5-context','data-v5-slot','id','title','aria-label','aria-pressed'])preview.removeAttribute(name);
  preview.setAttribute('aria-hidden','true');preview.draggable=false;preview.tabIndex=-1;
  for(const [name,value] of Object.entries({position:'absolute',left:'50%',top:'50%',transform:'translate(-50%,-50%)',pointerEvents:'none',zIndex:'2147483647',opacity:'1',transition:'none',animation:'none'}))preview.style.setProperty(name.replace(/[A-Z]/g,c=>'-'+c.toLowerCase()),value,'important');
  if(sample){const r=sample.getBoundingClientRect(),cs=getComputedStyle(sample);if(r.width&&r.height){
   // Pitch CSS may vary by zoom, national/live context and resolution.
   for(const name of ['width','height','min-width','max-width','min-height','max-height'])preview.style.setProperty(name,cs.getPropertyValue(name),'important');
  }}
  board.appendChild(preview);
  const box=preview.getBoundingClientRect();if(box.width&&box.height)event.dataTransfer.setDragImage(preview,Math.round(box.width/2),Math.round(box.height/2));
  const cleanup=()=>preview?.remove();
  requestAnimationFrame(cleanup);setTimeout(cleanup,120);
 }catch(e){preview?.remove();} // native drag still works even if preview fails
}
"""
TROPHY_ANCHOR="const v511BaseTrophyCode=v59TrophyCode;v59TrophyCode=function(g){const k=String(g.key||'').toLowerCase();if(k==='recopa')return 'RECOPA';if(k==='supercopa_bra')return 'SUPERCOPA';return v511BaseTrophyCode(g);};"
def trophy_helper():
 data=json.loads(Path(__file__).with_name('trophy_assets_18422.json').read_text(encoding='utf8'))
 assert set(data)=={'lib','cup:bra','sud','league:bra:1'}
 for key,entry in data.items():
  assert entry['src'].startswith('data:image/webp;base64,') and len(entry['src'])<60000
  assert entry['credit'] and entry['license'] and entry['file']
 return """
// Locally packaged, compact isolated trophy reproductions. Always override
// these precise competitions, never a generic Copa or league, never an old
// cached museum photo. Existing Recopa and World Club Cup remain untouched.
const v18422TrophyAssets="""+json.dumps(data,ensure_ascii=False,separators=(',',':'))+r""";
const v18422BaseTrophyPhoto=v59TrophyPhoto;
v59TrophyPhoto=function(g){
 const key=String(g.key||'').toLowerCase();
 const entry=Object.hasOwn(v18422TrophyAssets,key)?v18422TrophyAssets[key]:null;
 if(!entry)return v18422BaseTrophyPhoto(g);
 const title=entry.credit+' · '+entry.license+' · '+entry.change;
 const source='https://commons.wikimedia.org/wiki/File:'+encodeURIComponent(entry.file).replace(/%20/g,'_');
 return `<div class="v59-trophy-photo v510-trophy-real ${esc(g.type||'other')}" title="${esc(title)}"><img src="${entry.src}" alt="Réplica visual da taça ${esc(g.name)}" loading="lazy" decoding="async"><span style="position:absolute;left:5px;bottom:4px;z-index:4;font-size:7px;background:#0009;padding:2px 4px;border-radius:4px"><a href="${esc(source)}" target="_blank" rel="noopener" style="color:#ffffffb0" title="${esc(title)}">Commons</a> · <a href="${esc(entry.licenseURL)}" target="_blank" rel="noopener" style="color:#ffffffb0" title="${esc(title)}">${esc(entry.license)}</a></span><span class="v510-trophy-source">RÉPLICA</span></div>`;
};
"""
# Use only the current runtime's exact yield definition, not the dozens of
# historic scripts. No unexpected edits allowed.
def patch(s,reverse=False):
 a=s.index('/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN');b=s.index('/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */',a)
 s=s[:a]+apply_edits(s[a:b],[(OLD_YIELD,NEW_YIELD,'cooperative bounded storage yield')],reverse)+s[b:]
 return apply_edits(s,[(WORKER_ANCHOR,WORKER_YIELD+'\n'+WORKER_ANCHOR,'cooperative worker checkpoint yield'),(OLD_WORKER_YIELD,NEW_WORKER_YIELD,'worker yield call'),(OLD_PAINT,NEW_PAINT,'sync progress DOM cache'),(DRAG_ANCHOR,DRAG_HELPER+DRAG_ANCHOR,'drag preview helper'),(OLD_DRAG,NEW_DRAG,'native drag image only'),(TROPHY_ANCHOR,TROPHY_ANCHOR+trophy_helper(),'competition-specific trophy artwork')],reverse)
def restore_predecessor(source):
 # The version bump is the only permitted edit outside the patch.
 previous=patch(source,True)
 for old,new in [("const EDITION='18.421.0';","const EDITION='18.422.0';"),("window.GestorFC.version='18.421.0';window.GestorFC.visualVersion='18.421.0';","window.GestorFC.version='18.422.0';window.GestorFC.visualVersion='18.422.0';")]:
  if new in previous:previous=apply_edits(previous,[(old,new,'desktop version')],True)
 return previous
def verify_18422_inventory(source,audit,expected=PUBLISHED_PREDECESSOR_SHA256):
 if source.count(MARK)!=1:raise RuntimeError('18.422 patch marker missing')
 previous=restore_predecessor(source)
 if hashlib.sha256(previous.encode('utf8')).hexdigest()!=expected:raise RuntimeError('Source does not match exact published 18.421')
 count=verify_optimized_inventory(previous,audit)
 roundtrip=patch(previous)
 if "const EDITION='18.422.0';" in source:
  roundtrip=roundtrip.replace("const EDITION='18.421.0';","const EDITION='18.422.0';",1).replace("window.GestorFC.version='18.421.0';window.GestorFC.visualVersion='18.421.0';","window.GestorFC.version='18.422.0';window.GestorFC.visualVersion='18.422.0';",1)
 if roundtrip!=source:raise RuntimeError('18.422 authorized edit roundtrip differs')
 before,after=executable_inventory(previous),executable_inventory(source)
 if [(x['attrs'],x['id'],x['main']) for x in before]!=[(x['attrs'],x['id'],x['main']) for x in after] or len(after)!=count:raise RuntimeError('Executable inventory changed')
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 if hashlib.sha256(s.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Not exact published 18.421 source')
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s)
 assert patch(result,True)==s
 assert verify_18422_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'sameShardBoundaries':True,'sameCheckpointOwnership':True,'sameSaveFormat':True,'newDragImageOnly':True,'offlineTrophies':True,'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'runtime-visual-18422-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
