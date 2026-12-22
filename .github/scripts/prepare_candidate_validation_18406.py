"""Require both Andean league regressions on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18405.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.405.0'","VERSION='18.406.0'")
old="window.GestorFC.version='18.405.0';window.GestorFC.visualVersion='18.405.0';"
replace(old,old.replace('18.405.0','18.406.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('andean-leagues-18406-install.json','andean-leagues-18406-tests.json','desktop-version-18406-install.json','windows-icon-18406-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.406.0':
    raise RuntimeError('18.406 regression failed: '+name)
  if source.count('FUTBR_ANDEAN_LEAGUES_18406')!=1:raise RuntimeError('Missing Peru and Ecuador leagues')
  report=json.loads((root/'andean-leagues-18406-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('calendar2026', 'calendar2027', 'peru34Rounds', 'peruTitleSeedCases', 'peruDirectChampion', 'ecuador2026ThreeGroups', 'ecuador2027Repechage', 'ecuador2027LeagueCup', 'seededDrawAdvancement', 'continentalSlots', 'championsArchived', 'legacySchedulePreserved', 'packedModel', 'workerSnapshotCompact', 'groupRelegationOrder', 'realMatchEngine', 'aggregateWinner', 'scorersNotDuplicated', 'annualPointsPreserved', 'actualAuditStable', 'sharedCupCards', 'independentTournaments', 'ecuadorGroupsUI', 'annualTableUI', 'resultsNavigation')):
   raise RuntimeError('18.406 Andean leagues regression incomplete')
  icon=json.loads((root/'windows-icon-18406-install.json').read_text(encoding='utf8'))
  if not all(icon.get(x) is True for x in ('originalArtworkVerified','sixNativeResolutions','nativeIdentityPreserved')) or icon.get('visibleWidthAfter',0)<224:raise RuntimeError('18.406 icon verification incomplete')
"""
replace(anchor,required+anchor)
replace("'rio-plata-leagues-18405-tests.json'):", "'rio-plata-leagues-18405-tests.json','andean-leagues-18406-tests.json'):")
replace("'rioPlataLeaguesVerified':True,","'rioPlataLeaguesVerified':True,'andeanLeaguesVerified':True,'enlargedNativeIconSourceVerified':True,")
replace('candidate-validation-18405-tests.json','candidate-validation-18406-tests.json')
f=DIR/'validate_candidate_18406.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
