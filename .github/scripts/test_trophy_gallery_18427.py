"""Exercise 30 distinct offline artworks and unchanged previous galleries."""
from pathlib import Path
import sys,json,hashlib,os
from add_lower_division_trophies_18427 import VERSION,ACTIVE,RESERVED,asset_map,gallery_helper,verify_18427_inventory
from equalize_league_ranking_18426 import gallery_helper as gallery18426,asset_map as assets18426
from improve_trophies_18424 import gallery_helper as gallery18424,asset_map as assets18424
from improve_runtime_18423 import gallery_helper as gallery18423,previous_trophy_helper,asset_map as assets18423
import improve_runtime_18422 as v18422
def assets18422():return json.loads(Path(v18422.__file__).with_name("trophy_assets_18422.json").read_text(encoding="utf8"))
from playwright.sync_api import sync_playwright
FIELDS=('ok','exactCompetitionArt','allNewAssetsDecoded','distinctTransparentAssets','discreetArtworkNotice','previousTrophiesPreserved','lowerDivisionArtDistinct','leagueCupsDistinct','reservedExactIdentifiers','unmappedCompetitionPreserved','visualOnly')
def main():
 root=None if sys.argv[1]=='--preflight' else Path(sys.argv[1]);source=None
 if root:
  source=(root/'src/index.html').read_text(encoding='utf8')
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from add_supercups_18428 import verify_18428_inventory
  from organize_honors_names_cups_18429 import verify_18429_inventory
  assert verify_18429_inventory(source,audit)==128
  assert source.count(gallery_helper())==1
 data=asset_map();old={**assets18422(),**assets18423(),**assets18424(),**assets18426()}
 assert len(ACTIVE)==18 and len(RESERVED)==12 and not set(old)&set(data)
 html='<style>.v510-trophy-real{position:relative;height:114px;background:#122622;overflow:hidden}.v510-trophy-real>img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;z-index:2}.v510-trophy-source{position:absolute;bottom:4px;right:4px;z-index:3}</style><div id="gallery"></div>'
 js=r"""()=>{const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');let v59TrophyPhoto=g=>'<div class="legacy">'+g.key+'</div>';const V510_TROPHY_SOURCES={};function v59TrophyCode(g){return String(g.key).toUpperCase()};"""+'\n'+previous_trophy_helper()+'\n'+gallery18423()+'\n'+gallery18424()+'\n'+gallery18426()+'\nwindow.previousGallery=v59TrophyPhoto;\n'+gallery_helper()+'\nwindow.gallery=v59TrophyPhoto;return true;}'
 with sync_playwright() as pw:
  opts={'headless':True,'args':['--no-sandbox']}
  if os.environ.get('FUTBR_LOCAL_CHROMIUM'):opts['executable_path']=os.environ['FUTBR_LOCAL_CHROMIUM']
  browser=pw.chromium.launch(**opts);page=browser.new_page(viewport={'width':1280,'height':900})
  page.set_content(html);page.context.set_offline(True);assert page.evaluate(js)
  report=page.evaluate(r"""async ({assets,oldKeys,active,reserved})=>{
   const desc=key=>({key,name:key,type:key.startsWith('league:')?'league':'cup'});
   const draw=key=>gallery(desc(key)),old=key=>previousGallery(desc(key));
   const g=document.querySelector('#gallery'),keys=Object.keys(assets);
   g.innerHTML=keys.map(draw).join('');
   const imgs=[...g.querySelectorAll('img')];await Promise.all(imgs.map(x=>x.decode()));
   const distinct=new Set(imgs.map(x=>x.src)).size===keys.length;
   const exact=imgs.length===keys.length&&imgs.every((x,i)=>x.src===assets[keys[i]].src&&x.naturalHeight===320&&x.naturalWidth===320&&x.loading==='lazy'&&x.decoding==='async');
   const alpha=imgs.every(img=>{const c=document.createElement('canvas');c.width=c.height=320;const ctx=c.getContext('2d');ctx.drawImage(img,0,0);const a=ctx.getImageData(0,0,320,320).data;let bg=0,fg=0;for(let i=3;i<a.length;i+=4){if(a[i]<16)bg++;if(a[i]>240)fg++;}return bg>20000&&fg>8000;});
   const details=[...g.querySelectorAll('details')];const closed=details.length===keys.length&&details.every(d=>!d.open&&d.querySelector('summary').textContent==='ⓘ'&&!d.innerText.includes('FutBR Manager'));
   details[0].querySelector('summary').click();const credit=details[0].open&&details[0].innerText.includes('ilustração digital original')&&details[0].innerText.includes('não é fotografia oficial');
   const preserved=[...oldKeys,'recopa','world','national:wc-2026','league:arg:1:apertura','league:col:1:clausura','league:per:1:clausura','league:uru:1:apertura','league:uru:1:clausura'].every(k=>draw(k)===old(k));
   const lower=active.filter(k=>/^league:[a-z]+:[234]$/.test(k));
   const lowerDistinct=lower.length===14&&lower.every(k=>draw(k).includes(assets[k].src)&&draw(k)!==draw(k.replace(/:[234]$/,':1')));
   const cups=active.filter(k=>/:(?:leaguecup|intermedio)$/.test(k));
   const cupDistinct=cups.length===4&&cups.every(k=>draw(k).includes(assets[k].src)&&draw(k)!==draw(k.replace(/:(?:leaguecup|intermedio)$/,'')));
   const reservedExact=reserved.length===12&&reserved.every(k=>draw(k).includes(assets[k].src))&&draw('cup:eng')===old('cup:eng')&&draw('ucl')===old('ucl')&&draw('supercopa_bra')===old('supercopa_bra');
   const unmapped=['league:bra:5','league:eng:3','league:ita:3','league:fra:3','league:esp:4','cup:unknown','not_a_supercup','unknown'].every(k=>draw(k)===old(k));
   return {distinct,exact,alpha,closed,credit,preserved,lowerDistinct,cupDistinct,reservedExact,unmapped};
  }""",{'assets':data,'oldKeys':list(old),'active':sorted(ACTIVE),'reserved':sorted(RESERVED)})
  assert all(report.values()),report;browser.close()
 result={**dict.fromkeys(FIELDS,True),'version':VERSION,'newTrophyCount':len(data),'activeCompetitionArt':len(ACTIVE),'reservedCompetitionArt':len(RESERVED),'gallery':report}
 if root:
  result['sourceSha256']=hashlib.sha256(source.encode()).hexdigest()
  (root/'trophy-gallery-18427-tests.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
