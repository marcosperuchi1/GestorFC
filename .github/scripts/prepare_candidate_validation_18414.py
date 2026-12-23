"""Require verified roster/crest regressions on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18413.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.413.0'","VERSION='18.414.0'")
old="window.GestorFC.version='18.413.0';window.GestorFC.visualVersion='18.413.0';"
replace(old,old.replace('18.413.0','18.414.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('club-rosters-crests-18414-install.json','club-rosters-crests-18414-tests.json','desktop-version-18414-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.414.0':
    raise RuntimeError('18.414 regression failed: '+name)
  if source.count('FUTBR_CLUB_ROSTERS_CRESTS_18414')!=1:raise RuntimeError('Missing reviewed rosters and crests marker')
  report=json.loads((root/'club-rosters-crests-18414-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('desktopAndWorkerRosters', 'realPlayersInCareer', 'all20Playable', 'noDuplicateNewIdentities', 'donorTransfersPreserved', 'all20Palettes', 'allRecoveredCrestsTransparent', 'manualOverridesPreserved', 'binaryAndClubIdsUnchanged', 'sourceProvenance', 'noFabricatedNationality','prebuiltRoleDepth','simulatedSupportIdentified')):
   raise RuntimeError('18.414 roster regression incomplete')
"""
replace(anchor,required+anchor)
replace("'northwest-europe-18413-tests.json'):","'northwest-europe-18413-tests.json','club-rosters-crests-18414-tests.json'):")
replace("'northwestEuropeVerified':True,","'northwestEuropeVerified':True,'clubRostersCrestsVerified':True,")
replace('candidate-validation-18413-tests.json','candidate-validation-18414-tests.json')
f=DIR/'validate_candidate_18414.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
