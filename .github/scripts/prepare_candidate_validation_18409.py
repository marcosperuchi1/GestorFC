"""Require missing-club and Italy regression on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18408.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.408.0'","VERSION='18.409.0'")
old="window.GestorFC.version='18.408.0';window.GestorFC.visualVersion='18.408.0';"
replace(old,old.replace('18.408.0','18.409.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('missing-clubs-18409-install.json','missing-clubs-18409-tests.json','desktop-version-18409-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.409.0':
    raise RuntimeError('18.409 regression failed: '+name)
  if source.count('FUTBR_MISSING_CLUBS_18409')!=1:raise RuntimeError('Missing club catalog patch')
  report=json.loads((root/'missing-clubs-18409-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('desktopAndWorkerRosters', 'careerCreation', 'exactTierMembership', 'italy38Rounds', 'abbCupGroup', 'archivedAliasesExcluded', 'existingPlayerMoves', 'oldIdsPreserved', 'binaryUnchanged', 'sourceColors', 'italyThreePromotionPlaces', 'legacySaveCounts')):
   raise RuntimeError('18.409 club and Italy regression incomplete')
"""
replace(anchor,required+anchor)
replace("'mexico-costa-rica-18408-tests.json'):", "'mexico-costa-rica-18408-tests.json','missing-clubs-18409-tests.json'):")
replace("'mexicoCostaRicaVerified':True,","'mexicoCostaRicaVerified':True,'missingClubsVerified':True,")
replace('candidate-validation-18408-tests.json','candidate-validation-18409-tests.json')
f=DIR/'validate_candidate_18409.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
