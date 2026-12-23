"""Require the European and standings regressions on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18409.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.409.0'","VERSION='18.410.0'")
old="window.GestorFC.version='18.409.0';window.GestorFC.visualVersion='18.409.0';"
replace(old,old.replace('18.409.0','18.410.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('europe-standings-18410-install.json','europe-standings-18410-tests.json','desktop-version-18410-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.410.0':
    raise RuntimeError('18.410 regression failed: '+name)
  for marker in ('FUTBR_EUROPE_STANDINGS_18410','FUTBR_EUROPE_STANDINGS_UI_18410','futbr-standings-layout-18410'):
   if source.count(marker)!=1:raise RuntimeError('Missing 18.410 marker '+marker)
  report=json.loads((root/'europe-standings-18410-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('fiveLeagues', 'regularRounds', 'englandSevenFixtures', 'germanBarrages', 'franceLadder', 'spainPlayoff', 'italyPlayoff', 'balancedMovement', 'packedSave', 'legacyUntouched', 'noSameDayDuplicate', 'realMatchEngine', 'regularStatsPreserved', 'separatePlayoffScorers', 'singleTableProportion', 'twoGroupProportion', 'headerAlignment', 'mobileInternalScroll', 'brazilMlsUnchanged', 'europePlayoffTab')):
   raise RuntimeError('18.410 European and table regression incomplete')
"""
replace(anchor,required+anchor)
replace("'missing-clubs-18409-tests.json'):", "'missing-clubs-18409-tests.json','europe-standings-18410-tests.json'):")
replace("'missingClubsVerified':True,","'missingClubsVerified':True,'europeStandingsVerified':True,")
replace('candidate-validation-18409-tests.json','candidate-validation-18410-tests.json')
f=DIR/'validate_candidate_18410.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
