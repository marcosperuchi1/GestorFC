"""Require final-source badge coverage and viewport validation."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18414.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.414.0'","VERSION='18.415.0'")
old="window.GestorFC.version='18.414.0';window.GestorFC.visualVersion='18.414.0';"
replace(old,old.replace('18.414.0','18.415.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('badges-world-cup-18415-install.json','badges-world-cup-18415-tests.json','desktop-version-18415-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.415.0':
    raise RuntimeError('18.415 regression failed: '+name)
  if source.count('FUTBR_BADGES_WORLD_CUP_18415')!=1:raise RuntimeError('Missing 18.415 badge and bracket marker')
  report=json.loads((root/'badges-world-cup-18415-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('all24OfflineBadges', 'manualCrestsPreserved', 'officialCrestsPreserved', 'fictionalBadgesIdentified', 'allBadgesTransparent', 'worldCup32MatchView', 'worldCupThirdPlaceVisible', 'worldCupNoClipping', 'adaptiveCardSizes', 'resizeAndZoomVerified', 'officialBracketLinksPreserved', 'rosterAndClubIdsUnchanged')):
   raise RuntimeError('18.415 regression incomplete')
"""
replace(anchor,required+anchor)
replace("'club-rosters-crests-18414-tests.json'):","'club-rosters-crests-18414-tests.json','badges-world-cup-18415-tests.json'):")
replace("'clubRostersCrestsVerified':True,","'clubRostersCrestsVerified':True,'badgesWorldCupVerified':True,")
replace('candidate-validation-18414-tests.json','candidate-validation-18415-tests.json')
f=DIR/'validate_candidate_18415.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
