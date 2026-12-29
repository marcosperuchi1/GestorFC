"""Real browser offline gallery regression over the exact final runtime."""
from pathlib import Path
import sys,json,hashlib,os
from improve_trophies_18424 import VERSION,asset_map,gallery_helper,verify_18424_inventory,restore_predecessor_18424
from improve_runtime_18423 import gallery_helper as old_gallery,previous_trophy_helper,asset_map as old_assets
from playwright.sync_api import sync_playwright
def main():
 root=None if sys.argv[1]=='--preflight' else Path(sys.argv[1]);source=None
 if root:
  source=(root/'src/index.html').read_text(encoding='utf8')
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from fix_split_title_history_18425 import verify_18425_inventory
  from add_lower_division_trophies_18427 import verify_18427_inventory
  assert verify_18427_inventory(source,audit)==128
  assert source.count(gallery_helper())==1
 data=asset_map();old=old_assets()
 html='<style>.v510-trophy-real{position:relative;height:114px;background:#122622;overflow:hidden}.v510-trophy-real>img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;z-index:2}.v510-trophy-source{position:absolute;bottom:4px;right:4px;z-index:3}</style><div id="gallery"></div>'
 js=r"""()=>{const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');let v59TrophyPhoto=g=>'<div class="legacy">'+g.key+'</div>';const V510_TROPHY_SOURCES={};function v59TrophyCode(g){return String(g.key).toUpperCase()};"""+'\n'+previous_trophy_helper()+'\n'+old_gallery()+'\nwindow.previousGallery=v59TrophyPhoto;\n'+gallery_helper()+'\nwindow.gallery=v59TrophyPhoto;return true;}'
 with sync_playwright() as pw:
  opts={'headless':True,'args':['--no-sandbox']}
  if os.environ.get('FUTBR_LOCAL_CHROMIUM'):opts['executable_path']=os.environ['FUTBR_LOCAL_CHROMIUM']
  browser=pw.chromium.launch(**opts);page=browser.new_page(viewport={'width':1200,'height':900})
  page.set_content(html);page.context.set_offline(True)
  assert page.evaluate(js)
  report=page.evaluate(r"""async ({assets,oldKeys})=>{
   const desc=key=>({key,name:key,type:key.startsWith('league:')?'league':'cup'});
   const draw=key=>gallery(desc(key));
   const g=document.querySelector('#gallery'),keys=Object.keys(assets);
   g.innerHTML=keys.map(draw).join('');
   const imgs=[...g.querySelectorAll('img')];await Promise.all(imgs.map(x=>x.decode()));
   const distinct=new Set(imgs.map(x=>x.src)).size===keys.length;
   const exact=imgs.length===keys.length&&imgs.every((x,i)=>x.src===assets[keys[i]].src&&x.naturalHeight===320&&x.naturalWidth===320&&x.loading==='lazy'&&x.decoding==='async');
   const alpha=imgs.every(img=>{const c=document.createElement('canvas');c.width=c.height=320;const ctx=c.getContext('2d');ctx.drawImage(img,0,0);const a=ctx.getImageData(0,0,320,320).data;let bg=0,fg=0;for(let i=3;i<a.length;i+=4){if(a[i]<16)bg++;if(a[i]>240)fg++;}return bg>20000&&fg>8000;});
   const details=[...g.querySelectorAll('details')];
   const closed=details.length===keys.length&&details.every(d=>!d.open&&d.querySelector('summary').textContent==='ⓘ'&&!d.innerText.includes('FutBR Manager'));
   details[0].querySelector('summary').click();
   const credit=details[0].open&&details[0].innerText.includes('ilustração digital original')&&details[0].innerText.includes('não é fotografia oficial');
   const preserved=[...oldKeys,'lib','cup:bra','sud','league:bra:1','recopa','world','league:fra:2','league:uru:1:intermedio','league:uru:1:leaguecup','unknown'].every(k=>draw(k)===previousGallery(desc(k)));
   const aliases=['apertura','finalizacion'].every(k=>draw('league:col:1:'+k).includes(assets['league:col:1'].src));
   const worlds=draw('cwc').includes(assets.cwc.src)&&draw('icup').includes(assets.icup.src)&&draw('national:wc-2026')===previousGallery(desc('national:wc-2026'))&&!draw('national:wc-2026').includes(assets.cwc.src);
   return {exact,distinct,alpha,closed,credit,preserved,aliases,worlds};
  }""",{'assets':data,'oldKeys':list(old)})
  assert all(report.values()),report
  browser.close()
 result={'ok':True,'version':VERSION,'exactCompetitionArt':True,'allNewAssetsDecoded':True,'distinctTransparentAssets':True,'discreetArtworkNotice':True,'previousTrophiesPreserved':True,'splitLeagueAliases':True,'worldAndNationalTrophiesDistinct':True,'visualOnly':True,'newTrophyCount':len(data),'gallery':report}
 if root:
  result['sourceSha256']=hashlib.sha256(source.encode()).hexdigest()
  (root/'trophy-gallery-18424-tests.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
