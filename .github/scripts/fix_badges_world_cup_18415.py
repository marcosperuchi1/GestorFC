"""Offline new-club badge fallback and viewport-fitted national knockout bracket.
Only visual/catalog metadata changes; no simulation, roster or save mutations.
"""
from pathlib import Path
import json,sys,hashlib
from fix_missing_clubs_18409 import obj,put,rep,norm,sha

HERE=Path(__file__).resolve().parent
VERSION='18.415.0'
MARK='FUTBR_BADGES_WORLD_CUP_18415'
BADGES=json.loads((HERE/'club_badges_18415.json').read_text(encoding='utf8'))

def patch_crest_resolver(s,records):
    js=lambda v:json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    # Wrap the existing 18.414 function without depending on its body.
    # A local real/verified asset or any manual override takes precedence.
    prefix='const V18415_CLUB_CRESTS='+js(records)+';\n'
    prefix+='''function v18414PreferRecovered(id,current){
 const selected=v18415PreviousRecovered(id,current),next=V18415_CLUB_CRESTS[id];
 if(!Object.prototype.hasOwnProperty.call(V18415_CLUB_CRESTS,id)||v1894PortableCrestDeleted.has(id))return selected;
 if(selected?.manual&&(selected.data||selected.url))return selected;
 if(selected&&!selected.synthetic&&(selected.data||(selected.url&&/^assets\\//i.test(selected.url))))return selected;
 return next;
}
function v18415PreviousRecovered(id,current){'''
    s=rep(s,'function v18414PreferRecovered(id,current){',prefix)
    s=rep(s,'Object.prototype.hasOwnProperty.call(V18414_REAL_CRESTS,p)||','Object.prototype.hasOwnProperty.call(V18415_CLUB_CRESTS,p)||Object.prototype.hasOwnProperty.call(V18414_REAL_CRESTS,p)||',2)
    s=rep(s,'...Object.keys(V18414_REAL_CRESTS),...Object.keys(v18397SeasonCrests),','...Object.keys(V18415_CLUB_CRESTS),...Object.keys(V18414_REAL_CRESTS),...Object.keys(v18397SeasonCrests),')
    return s

# Layout is expressed in percentages of the actual mounted play area.
# All positions, connector endpoints and headers have the same coordinate system.
GEOMETRY=r"""
 // 18.415: no pre-render measurement from another tab. Use a common normalized
 // coordinate system inside the mounted, viewport-fitted play area.
 const width=1000,height=1000,sideCount=Math.max(1,stages.length),outer=3,gap=5,centerW=118;
 const colW=(width-centerW-2*outer-2*gap*sideCount)/(2*sideCount),centerX=(width-centerW)/2;
 const maxSide=Math.max(1,...stages.flatMap((s,si)=>['L','R'].map(side=>s.nodes.filter(n=>branchMaps[si].get(n.index)===side).length)));
 const positions=new Map(),placed=[];
 const percent=n=>(n/10).toFixed(4)+'%';
 const sideX=(si,side)=>side==='L'?outer+si*(colW+gap):width-outer-colW-si*(colW+gap);
 for(let si=0;si<stages.length;si++)for(const side of ['L','R']){
  const list=displayOrders[si]?.filter(n=>branchMaps[si].get(n.index)===side)||[];
  list.forEach((node,i)=>{const p={node,x:sideX(si,side),y:(i+.5)*height/list.length,side,si};positions.set(node.phase+':'+node.index,p);placed.push(p);});
 }
 const finalW=centerW-8,hasThird=!!c.third,finalY=hasThird?270:350;
 const finalPos={node:finalNode,x:centerX+4,y:finalY,side:'C',si:stages.length};
 const edges=[];
 for(const p of placed){
  // Prefer explicit source relationships, including matches whose winner is pending.
  let target=null;
  if(p.si<stages.length-1){const next=v189FindNextTarget(stages[p.si+1],p.node);if(next)target=positions.get(next.phase+':'+next.index);}
  else if(finalNode&&(p.node.winner&&(finalNode.home===p.node.winner||finalNode.away===p.node.winner)||finalNode.source?.some(i=>Number(i)===p.node.index)))target=finalPos;
  if(!target)continue;
  const left=p.side==='L',x1=left?p.x+colW:p.x,y1=p.y,x2=target.side==='C'?(left?target.x:target.x+finalW):(left?target.x:target.x+colW),y2=target.y,bend=(x1+x2)/2;
  edges.push(`<path class="v187-bracket-link ${p.node.winner?'decided':''}" vector-effect="non-scaling-stroke" d="M ${x1} ${y1} H ${bend} V ${y2} H ${x2}"/>`);
 }
 const headers=[];
 for(let si=0;si<stages.length;si++)for(const side of ['L','R']){
  const title=esc(v189NationalStageTitle(stages[si].phase));
  headers.push(`<div class="v189-mirror-head" style="left:${percent(sideX(si,side))};width:${percent(colW)}"><b>${title}</b></div>`);
 }
 headers.push(`<div class="v189-center-final-head" style="left:${percent(finalPos.x)};width:${percent(finalW)};right:auto">Final</div>`);
 const nodeSlot=(node,x,y,w,extra='')=>`<div class="v189-mirror-slot v18415-match-slot ${extra}" style="left:${percent(x)};top:${percent(y)};width:${percent(w)}">${v189NationalNodeHTML(node,node.index)} </div>`;
 const slots=placed.map(p=>nodeSlot(p.node,p.x,p.y,colW,p.side==='R'?'right':'')).join('');
 const champBox=c.champion?`<div class="v18415-champion"><span>CAMPEÃO</span>${v728NationalStaticStrip(c.champion)}</div>`:'<div class="v18415-champion pending"><span>CAMPEÃO</span><b>A definir</b></div>';
 const trophy=`<div class="v18415-center-honors" style="left:${percent(centerX+3)};width:${percent(centerW-6)};top:${hasThird?'54%':'67%'}">${typeof icon==='function'?icon('trophy',42):'🏆'}<small>${Number(c.year)||Number(state?.year)||''}</small>${champBox}</div>`;
 let third='';
 if(hasThird){
  const refs=v189NationalFixtureRefs(c.id,'3P',0),last=refs[refs.length-1]?.f,losers=(c.ko?.SF||[]).map(x=>x?.loser).filter(Boolean);
  const tie=(c.ko?.['3P']||[])[0]||last||{home:losers[0],away:losers[1]};
  const node=v189NationalNode(c,'3P',tie,0);
  third=`<div class="v189-mirror-slot v18415-match-slot v18415-third" style="left:${percent(finalPos.x)};top:86%;width:${percent(finalW)}"><div class="v18415-third-label">3º lugar</div>${v189NationalNodeHTML(node,0)}</div>`;
 }
 return `<div class="v189-mirror-shell v18415-fit-shell"><div class="v189-mirror-canvas v18415-fit-canvas" style="--v18415-rows:${maxSide}">${headers.join('')}<div class="v18415-bracket-play"><svg class="v189-mirror-links" viewBox="0 0 1000 1000" preserveAspectRatio="none" aria-hidden="true">${edges.join('')}</svg>${slots}${nodeSlot(finalNode,finalPos.x,finalPos.y,finalW,'v18415-final')}${trophy}${third}</div></div></div>`;
}
"""
CSS=r"""
<style id="futbr-18415-bracket-fit">
/* Fit the visible root after mounting, not the old tab's stale clientHeight. */
.v189-national-full.v189-tab-phase2:has(.v18415-fit-shell){
 height:var(--v18415-available,calc(100dvh - 170px))!important;
 max-height:var(--v18415-available,calc(100dvh - 170px))!important;
 min-height:0!important;display:flex!important;flex-direction:column!important;
 overflow:hidden!important;box-sizing:border-box!important;
}
.v189-national-full.v189-tab-phase2:has(.v18415-fit-shell)>.v728-standings-panel{
 height:100%!important;min-height:0!important;max-height:100%!important;
 flex:1 1 0!important;margin:0!important;box-sizing:border-box!important;
}
.v189-national-full.v189-tab-phase2:has(.v18415-fit-shell) .v728-standings-body{
 display:flex!important;flex-direction:column!important;flex:1 1 0!important;
 min-height:0!important;height:auto!important;max-height:none!important;
 padding:0 4px 3px!important;overflow:hidden!important;scrollbar-gutter:auto!important;box-sizing:border-box!important;
}
.v18415-fit-shell{flex:1 1 0!important;height:auto!important;min-height:0!important;overflow:hidden!important;width:100%!important}
.v18415-fit-canvas{
 container-type:size;position:relative;width:100%!important;height:100%!important;
 min-width:0!important;min-height:0!important;overflow:hidden!important;
 --v18415-head:clamp(20px,3.8cqh,30px);
 --v18415-card-h: min(90px,calc((100cqh - var(--v18415-head) - 8px) / var(--v18415-rows) - clamp(3px,1cqh,8px)));
 --v18415-text:clamp(7px,min(1.75cqh,1.0cqw),12px);
 --v18415-flag:clamp(12px,1.7cqw,25px);
}
.v18415-fit-canvas .v189-mirror-head,.v18415-fit-canvas .v189-center-final-head{
 top:2px!important;height:calc(var(--v18415-head) - 4px)!important;min-height:0!important;
 box-sizing:border-box!important;padding:0 2px!important;overflow:hidden!important;border-radius:6px!important;
 font-size:clamp(6px,min(1.45cqh,.83cqw),10px)!important;line-height:1!important;
}
.v18415-fit-canvas .v189-mirror-head b{font-size:inherit!important;letter-spacing:.15px!important;line-height:1.05!important}
.v18415-bracket-play{position:absolute;top:var(--v18415-head);left:0;right:0;bottom:5px;min-height:0;overflow:hidden}
.v18415-bracket-play>.v189-mirror-links{width:100%!important;height:100%!important;overflow:hidden!important}
.v18415-bracket-play>.v18415-match-slot{
 height:var(--v18415-card-h)!important;min-height:0!important;max-height:none!important;
 transform:translateY(-50%);box-sizing:border-box!important;
}
.v18415-fit-shell .v18415-match-slot>.v189-mirror-card{
 display:grid!important;grid-template-rows:minmax(0,1fr) minmax(0,1fr)!important;
 gap:2px!important;padding:2px!important;margin:0!important;box-sizing:border-box!important;
 height:100%!important;min-height:0!important;max-height:none!important;overflow:hidden!important;
 box-shadow:none!important;border-radius:7px!important;
}
.v18415-fit-shell .v18415-match-slot .v187-bracket-team{
 height:auto!important;min-height:0!important;max-height:none!important;width:100%!important;
 margin:0!important;padding:0 clamp(2px,.4cqw,6px)!important;box-sizing:border-box!important;
 grid-template-columns:var(--v18415-flag) minmax(0,1fr) clamp(11px,1.6cqw,22px)!important;
 gap:clamp(2px,.32cqw,5px)!important;font-size:var(--v18415-text)!important;line-height:1.12!important;
}
.v18415-fit-shell .v18415-match-slot .v187-bracket-team .name{font-size:inherit!important;font-weight:800!important;line-height:1.12!important}
.v18415-fit-shell .v18415-match-slot .v187-bracket-team .score{font-size:clamp(8px,1.9cqh,14px)!important;min-width:0!important;width:auto!important}
.v18415-fit-shell .v18415-match-slot .v187-bracket-team .flag{width:var(--v18415-flag)!important;min-width:0!important;max-width:100%!important;font-size:var(--v18415-flag)!important;overflow:hidden!important}
.v18415-fit-shell .v18415-match-slot .v187-bracket-team .flag .v640-flag{width:100%!important;min-width:0!important;max-width:100%!important;flex:0 1 auto!important;height:auto!important;max-height:calc(var(--v18415-card-h)/2 - 6px)!important;object-fit:contain}
.v18415-fit-shell .v18415-match-slot>.v189-mirror-card:has(.v187-bracket-pens){grid-template-rows:minmax(0,1fr) minmax(0,1fr) auto!important;gap:1px!important}
.v18415-fit-shell .v18415-match-slot .v187-bracket-pens{
 position:static!important;justify-self:end;align-self:center;font-size:clamp(5px,1cqh,8px)!important;
 line-height:1!important;padding:0 3px!important;margin:0!important;white-space:nowrap;
}
.v18415-center-honors{
 position:absolute;z-index:4;transform:translateY(-50%);display:flex;flex-direction:column;
 align-items:center;gap:clamp(2px,.5cqh,5px);text-align:center;color:var(--gold,#e9c779);
 min-width:0;overflow:hidden;box-sizing:border-box;
}
.v18415-center-honors>svg{height:clamp(19px,5.4cqh,42px)!important;width:clamp(19px,5.4cqh,42px)!important;flex:none}
.v18415-center-honors>small{font-size:clamp(7px,1.25cqh,11px);line-height:1;color:var(--dim)}
.v18415-champion{display:flex;flex-direction:column;align-items:center;gap:3px;max-width:100%;width:100%;font-size:var(--v18415-text)}
.v18415-champion>span,.v18415-third-label{color:var(--gold,#e9c779);font-weight:900;font-size:clamp(6px,1.25cqh,10px);text-transform:uppercase;line-height:1;white-space:nowrap}
.v18415-champion .v728-national-strip{width:100%!important;min-width:0!important;max-width:100%!important;min-height:0!important;height:clamp(22px,4.8cqh,36px)!important;justify-content:center;font-size:var(--v18415-text)!important;box-sizing:border-box!important}
.v18415-third-label{position:absolute;bottom:calc(100% + 4px);left:0;right:0;text-align:center}
</style>
"""
MOUNT=r"""
/* FUTBR_BADGES_WORLD_CUP_18415 */
(()=>{
 let active=null,frame=0;
 const schedule=()=>{if(!frame)frame=requestAnimationFrame(fit);};
 const resize=new ResizeObserver(schedule);
 function fit(){
  frame=0;
  const root=document.querySelector('.v189-national-full.v189-tab-phase2:has(.v18415-fit-shell)');
  if(root!==active){
   resize.disconnect();active=root;
   if(root){resize.observe(root);const m=root.closest('.main');if(m)resize.observe(m);}
  }
  if(!root)return;
  const r=root.getBoundingClientRect(),m=root.closest('.main'),mr=m?.getBoundingClientRect();
  const scale=r.width/Math.max(1,root.offsetWidth)||1;
  const bottom=Math.min(window.innerHeight,mr?.bottom??window.innerHeight)-5;
  const px=Math.max(0,Math.floor((bottom-r.top)/scale));
  if(px>0){
   const value=px+'px';
   if(root.style.getPropertyValue('--v18415-available')!==value)root.style.setProperty('--v18415-available',value);
  }
 }
 const observer=new MutationObserver(changes=>{
  if(active){schedule();return;}
  for(const change of changes)for(const el of change.addedNodes){
   if(el.nodeType===1&&(el.matches?.('.v18415-fit-shell')||el.querySelector?.('.v18415-fit-shell'))){schedule();return;}
  }
 });
 const boot=()=>{observer.observe(document.body,{childList:true,subtree:true});window.addEventListener('resize',schedule,{passive:true});schedule();};
 if(document.body)boot();else document.addEventListener('DOMContentLoaded',boot,{once:true});
})();
/* end 18.415 mount */
"""
def patch_bracket(s):
    start=s.index('function v189NationalBracket(c){')
    end=s.index('function v189NationalRoundPhases(c){',start)
    current=s[start:end]
    a=current.index(' const oldBody=')
    assert 'const panelH=' in current[a:] and 'const branchMaps=' in current[:a]
    s=s[:start]+current[:a]+GEOMETRY+'\n'+MOUNT+'\n'+s[end:]
    return rep(s,'</body>',CSS+'\n</body>')

def build_records(catalog,earlier,targets409):
    by={t['id']:t for t in catalog['clubs']}
    records={};kinds={}
    actual={t['id'] for t in by.values() if (t.get('v18413Club') or t.get('v18409Club')) and not t.get('v18397Inactive')}
    for base,b in BADGES.items():
        id=targets409.get(base,base);t=by[id]
        assert id in actual and t['country']==b['country'] and (norm(t['name'])==norm(b['identity']) or base in targets409)
        assert t.get('clubPalette')==b['palette'],(id,t.get('clubPalette'),b['palette'])
        assert b['fallback'].startswith('data:image/webp;base64,')
        if b.get('affiliated'):
            parent=by[b['parentId']]
            assert parent['country']==t['country']
            records[id]={'data':b['affiliated'],'source':b['source'],'verified':True,'synthetic':False,'manual':False,'autoDownloaded':True,'status':'offline','affiliation':True,'v18415Affiliation':True}
            t.update(crestVerified=True,crestSource=b['source'],v18415AffiliationBadge=True)
            kinds[id]='affiliation'
        else:
            records[id]={'data':b['fallback'],'source':'FutBR Manager — escudo provisório fictício, não oficial','verified':False,'synthetic':True,'generatedOnce':True,'manual':False,'autoDownloaded':True,'status':'offline','v18415Fallback':True}
            kinds[id]='recovered-18414' if id in earlier else 'fictional'
        t.update(v18415HasOfflineBadge=True,v18415BadgeKind=kinds[id])
    assert set(records)==actual and len(records)==24
    return records,kinds

def main():
    root=Path(sys.argv[1]).resolve();path=root/'src/index.html';s=path.read_text(encoding='utf8')
    assert 'FUTBR_CLUB_ROSTERS_CRESTS_18414' in s and MARK not in s
    cat,*_=obj(s,'const WorldCatalog = ');earlier,*_=obj(s,'const V18414_REAL_CRESTS=')
    initial_ids=sorted(t['id'] for t in cat['clubs'])
    targets409=json.loads((root/'missing-clubs-18409-install.json').read_text(encoding='utf8'))['targetIds']
    records,kinds=build_records(cat,earlier,targets409)
    s=put(s,'const WorldCatalog = ',cat);s=patch_crest_resolver(s,records);s=patch_bracket(s)
    assert sorted(t['id'] for t in cat['clubs'])==initial_ids
    path.write_text(s,encoding='utf8')
    report={'ok':True,'version':VERSION,'badgeIds':sorted(records),'badgeKinds':kinds,'fallbacks':sum(v=='fictional' for v in kinds.values()),'affiliations':sum(v=='affiliation' for v in kinds.values()),'previousReal':sum(v=='recovered-18414' for v in kinds.values()),'catalogIdsSha256':sha('\n'.join(initial_ids).encode()),'rosterBinarySha256':sha((root/'src/assets/data/rosters.v310.bin').read_bytes()),'sourceSha256':sha(s.encode())}
    (root/'badges-world-cup-18415-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
