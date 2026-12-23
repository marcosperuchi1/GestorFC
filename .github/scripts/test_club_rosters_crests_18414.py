"""Validate every curated roster and decoded, transparent crest in final source."""
from pathlib import Path
import json,sys,base64,hashlib,re
from collections import Counter
from fix_club_rosters_crests_18414 import TARGETS,DEFS,CRESTS,PALETTES,VERSION,missing_roles,squad
from fix_missing_clubs_18409 import obj,sha,norm
from test_crest_resolver_preflight_18414 import validate_runtime,validate_palette_runtime
FLAGS=('desktopAndWorkerRosters','realPlayersInCareer','all20Playable','noDuplicateNewIdentities','donorTransfersPreserved','all20Palettes','allRecoveredCrestsTransparent','manualOverridesPreserved','binaryAndClubIdsUnchanged','sourceProvenance','noFabricatedNationality','prebuiltRoleDepth','simulatedSupportIdentified')
def main():
 root=Path(sys.argv[1]).resolve();s=(root/'src/index.html').read_text(encoding='utf8')
 r=json.loads((root/'club-rosters-crests-18414-install.json').read_text(encoding='utf8'))
 e=json.loads((root/'club-rosters-crests-18414-engine.json').read_text(encoding='utf8'))
 assert r['ok'] and e['ok'] and r['version']==e['version']==VERSION
 cat,*_=obj(s,'const WorldCatalog = ');by={t['id']:t for t in cat['clubs']}
 assert sha('\n'.join(sorted(by)).encode())==r['catalogIdsSha256']
 assert sha((root/'src/assets/data/rosters.v310.bin').read_bytes())==r['rosterBinarySha256']
 boot,*_=obj(s,'const V310_BOOTSTRAP_ROSTERS=')
 palettes,*_=obj(s,'const V18414_CLUB_PALETTES=')
 crests,*_=obj(s,'const V18414_REAL_CRESTS=')
 assert set(TARGETS)==set(r['rosterCounts']) and set(crests)==set(CRESTS)
 assert len(palettes)==31 and len(crests)==22 and len(r['replacedSyntheticCrests'])==11
 assert s.count('FUTBR_CLUB_ROSTERS_CRESTS_18414')==1
 assert 'explicit(t)||asPalette(V18414_CLUB_PALETTES' in s
 validate_runtime(s,next(iter(crests)))
 known=next(iter(palettes));validate_palette_runtime(s,known,palettes[known])
 names=set();ids=set();support_ids=set()
 for id,(k,reserve,base) in TARGETS.items():
  t=by[id];rr=boot[id];rows=rr['_p'];confirmed={norm(p[0]):p for p in DEFS[k]['players']}
  assert len(rows)==r['totalRosterCounts'][id] and rr['v18414RealCount']==r['rosterCounts'][id]>=18
  assert not missing_roles(rows) and not missing_roles(rows,True),id
  assert all(squad(p)=='senior' for p in rows)
  assert sum(p[12].get('real') is True for p in rows)==r['rosterCounts'][id]
  assert t['clubPalette']==t['clubPalette1864']==palettes[id]==PALETTES[k] and t['color']==palettes[id][0]
  assert t['v18414Roster'] and rr['prebuiltInitial'] and rr['source']==DEFS[k]['source']
  for p in rows:
   n=norm(p[0])
   if p[12].get('v18414Support'):
    assert p[12]['real'] is False and p[12]['supportFictional'] and p[12]['initialFiller']
    assert p[8].startswith('v18414-support:') and p[8] not in support_ids and n not in confirmed
    assert any(x['identity']==p[8] and x['position']==p[1] and x['player']==p[0] for x in r['supportPlayers'][id])
    support_ids.add(p[8]);continue
   assert n in confirmed and n not in names and p[8] and p[8] not in ids and p[12]['real'] and not p[12].get('supportFictional')
   names.add(n);ids.add(p[8])
   if p[8].startswith('v18414:') and not p[12].get('v18414ReusedIdentity'):
    assert p[3]==(confirmed[n][3] or 'UNK')
    if confirmed[n][2] is None:assert p[5]&2
 assert len(ids)==r['realPlayers']>=400
 assert len(support_ids)==sum(map(len,r['supportPlayers'].values()))
 for donor in r['donorOverrides']:
  dr=boot[donor]
  if dr.get('prebuiltInitial'):assert not missing_roles(dr['_p']) and not missing_roles(dr['_p'],True),donor
 from playwright.sync_api import sync_playwright
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,args=['--disable-gpu'])
  page=browser.new_page()
  result=page.evaluate('''async records=>{
    const results=[];
    for(const [id,r] of Object.entries(records)){
      const im=new Image();im.src=r.data;await im.decode();
      const canvas=document.createElement('canvas');canvas.width=im.width;canvas.height=im.height;const ctx=canvas.getContext('2d');ctx.drawImage(im,0,0);
      const d=ctx.getImageData(0,0,im.width,im.height).data;let alpha=0,opaque=0;
      for(let i=3;i<d.length;i+=4){if(d[i]<245)alpha++;if(d[i]>245)opaque++;}
      results.push({id,alpha,opaque,w:im.width,h:im.height});
    }
    return results;
  }''',crests)
  browser.close()
 assert len(result)==22 and all(x['alpha']>0 and x['opaque']>0 and x['w']<=144 and x['h']<=144 for x in result),result
 for id,c in crests.items():
  assert c['data']==CRESTS[id]['data'] and c['verified'] and c['source']==CRESTS[id]['source'] and not c['synthetic']
  assert by[id]['crestVerified'] and not by[id].get('v18397Inactive')
 result={**e,'all20Palettes':True,'allRecoveredCrestsTransparent':True,'manualOverridesPreserved':True,'binaryAndClubIdsUnchanged':True,'sourceProvenance':True,'noFabricatedNationality':True,'sourceSha256':sha(s.encode()),'realPlayers':r['realPlayers'],'rosterCounts':r['rosterCounts'],'supportPlayerCount':len(support_ids),'recoveredCrests':len(crests),'replacedGenericCrests':len(r['replacedSyntheticCrests']),'unknownNationality':r['unknownNationality'],'estimatedAge':r['estimatedAge']}
 assert all(result.get(k) is True for k in FLAGS)
 (root/'club-rosters-crests-18414-tests.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
