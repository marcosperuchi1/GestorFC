"""Require all three new league regressions on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18412.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.412.0'","VERSION='18.413.0'")
old="window.GestorFC.version='18.412.0';window.GestorFC.visualVersion='18.412.0';"
replace(old,old.replace('18.412.0','18.413.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('northwest-europe-18413-install.json','northwest-europe-18413-tests.json','desktop-version-18413-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.413.0':
    raise RuntimeError('18.413 regression failed: '+name)
  if source.count('FUTBR_NORTHWEST_EUROPE_18413')!=1:raise RuntimeError('Missing northwest Europe marker')
  report=json.loads((root/'northwest-europe-18413-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('memberships', 'calendar2026And2027', 'scottishSplit38', 'scottishChampionship36', 'splitRankLocked', 'dutchPeriodsAndReserveExclusion', 'belgianPromotionPlayoff', 'scottishPromotionPlayoff', 'dutchPromotionPlayoff', 'balancedMovement', 'noDuplicateFixtures', 'packedSave', 'legacyRulesPreserved', 'newClubIdentityPreserved', 'realMatchEngine', 'newLeagueTabsAndStandings')):
   raise RuntimeError('18.413 league regression incomplete')
"""
replace(anchor,required+anchor)
replace("'portugal-turkey-18412-tests.json'):", "'portugal-turkey-18412-tests.json','northwest-europe-18413-tests.json'):")
replace("'portugalTurkeyVerified':True,","'portugalTurkeyVerified':True,'northwestEuropeVerified':True,")
replace('candidate-validation-18412-tests.json','candidate-validation-18413-tests.json')
f=DIR/'validate_candidate_18413.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
