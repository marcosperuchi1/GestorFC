"""Require Bolivia and Chile regression on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18406.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.406.0'","VERSION='18.407.0'")
old="window.GestorFC.version='18.406.0';window.GestorFC.visualVersion='18.406.0';"
replace(old,old.replace('18.406.0','18.407.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('bolivia-chile-18407-install.json','bolivia-chile-18407-tests.json','desktop-version-18407-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.407.0':
    raise RuntimeError('18.407 regression failed: '+name)
  if source.count('FUTBR_BOLIVIA_CHILE_18407')!=1:raise RuntimeError('Missing Bolivia and Chile leagues')
  report=json.loads((root/'bolivia-chile-18407-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('calendar2026', 'calendar2027', 'annual30Rounds', 'boliviaInterseries', 'boliviaKnockout', 'boliviaRetention', 'chile2026Semifinals', 'chile2027Quarterfinals', 'chileTitlePlayoff', 'chileContinentalPlayoff', 'continentalSlots', 'championsArchived', 'legacySchedulePreserved', 'packedModel', 'workerSnapshotCompact', 'realMatchEngine', 'aggregateWinner', 'scorersNotDuplicated', 'annualPointsPreserved', 'actualAuditStable', 'sharedCupCards', 'independentTournaments', 'cupGroupsUI', 'annualTableUI', 'resultsNavigation')):
   raise RuntimeError('18.407 Bolivia and Chile regression incomplete')
"""
replace(anchor,required+anchor)
replace("'andean-leagues-18406-tests.json'):", "'andean-leagues-18406-tests.json','bolivia-chile-18407-tests.json'):")
replace("'enlargedNativeIconSourceVerified':True,","'enlargedNativeIconSourceVerified':True,'boliviaChileVerified':True,")
replace('candidate-validation-18406-tests.json','candidate-validation-18407-tests.json')
f=DIR/'validate_candidate_18407.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
