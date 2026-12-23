"""Check new memberships, source provenance, retained roster data, and real-engine regression."""
from pathlib import Path
import json,sys
from fix_missing_clubs_18409 import obj,sha,DEFS,VERSION,CRC,BOL,ITA_A,ITA_B
def main():
 root=Path(sys.argv[1]);s=(root/'src/index.html').read_text(encoding='utf8')
 r=json.loads((root/'missing-clubs-18409-install.json').read_text(encoding='utf8'))
 e=json.loads((root/'missing-clubs-18409-engine.json').read_text(encoding='utf8'))
 assert e['ok'] and e['version']==VERSION and r['ok'] and r['version']==VERSION
 assert s.count('FUTBR_MISSING_CLUBS_18409')==1
 cat,*_=obj(s,'const WorldCatalog = ');by={t['id']:t for t in cat['clubs']}
 extra=root/'northwest-europe-18413-install.json'
 extra=json.loads(extra.read_text(encoding='utf8')) if extra.exists() else {}
 added=set(extra.get('newClubIds',[]))
 assert len(by)==len(cat['clubs'])==r['totalClubs']+len(added)
 assert sha('\n'.join(sorted(set(by)-set(r['newClubIds'])-added)).encode())==r['legacyIdsSha256']
 assert sha((root/'src/assets/data/rosters.v310.bin').read_bytes())==r['rosterBinarySha256']
 bootstrap,*_=obj(s,'const V310_BOOTSTRAP_ROSTERS=')
 assert set(r['targetIds'])==set(DEFS) and len(set(r['targetIds'].values()))==4
 identities=set()
 for k,c in DEFS.items():
  id=r['targetIds'][k];t=by[id]
  assert t['country']==c['country'] and t['division']==c['division'] and not t.get('v18397Inactive')
  assert t['clubPalette']==c['palette'] and t['color']==c['palette'][0] and t['v18409Club']
  rows=bootstrap[id]['_p'];assert len(rows)==r['rosterCounts'][id]>=20
  assert bootstrap[id]['prebuiltInitial'] and bootstrap[id]['source'].startswith('https://')
  for row in rows:
   assert row[12]['real'] and row[8] and row[8] not in identities
   identities.add(row[8])
 for ct,d,expected,key in [('crc',1,CRC,'crc'),('bol',1,BOL,'bol'),('ita',1,ITA_A,'serieA'),('ita',2,ITA_B,'serieB')]:
  ids={t['id'] for t in by.values() if t['country']==ct and t['division']==d and not t.get('v18397Inactive')}
  assert ids==set(r[key])=={r['targetIds'].get(i,i) for i in expected}
 for id,canonical in r['archivedAliases'].items():
  if id in by:assert by[id]['v18397Inactive'] and by[id]['country']==by[canonical]['country']
 assert "ita:{'1:2:20:20':3}" in s
 assert "WorldCatalog.clubs.length,WorldCatalog.clubs.filter(t=>!t.v18397Inactive).length" in s
 flags=('desktopAndWorkerRosters','careerCreation','exactTierMembership','italy38Rounds','abbCupGroup','archivedAliasesExcluded','existingPlayerMoves')
 assert all(e.get(x) is True for x in flags)
 output={**e,'oldIdsPreserved':True,'binaryUnchanged':True,'sourceColors':True,'italyThreePromotionPlaces':True,'legacySaveCounts':True,'sourceSha256':sha(s.encode('utf8')),'rosterCounts':r['rosterCounts'],'newClubIds':r['newClubIds'],'deferredPlayerIdentities':r['deferredPlayerIdentities']}
 (root/'missing-clubs-18409-tests.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(output,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
