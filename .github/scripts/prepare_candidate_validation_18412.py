"""Require both new league regressions on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18411.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.411.0'","VERSION='18.412.0'")
old="window.GestorFC.version='18.411.0';window.GestorFC.visualVersion='18.411.0';"
replace(old,old.replace('18.411.0','18.412.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('portugal-turkey-18412-install.json','portugal-turkey-18412-tests.json','desktop-version-18412-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.412.0':
    raise RuntimeError('18.412 regression failed: '+name)
  if source.count('FUTBR_PORTUGAL_TURKEY_18412')!=1:raise RuntimeError('Missing league-rule marker')
  report=json.loads((root/'portugal-turkey-18412-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('portugal18x18', 'turkey18x20', 'portugueseReserveExcluded', 'portuguesePlayoffHomeAway', 'portuguesePromotionAndRetention', 'turkishTopFivePlayoff', 'turkishHigherSeedSecondLeg', 'turkishNeutralFinal', 'turkishFourRelegations', 'sameCalendarBudget', 'packRoundTrip', 'oldModelPreserved', 'actualPromotionMatches', 'ordinaryTableUnaffected', 'portugalPlayoffTab', 'portugueseReserveZones', 'turkeyPlayoffTab', 'turkeyQualificationZones')):
   raise RuntimeError('18.412 league regression incomplete')
"""
replace(anchor,required+anchor)
replace("'group-progress-18411-tests.json'):", "'group-progress-18411-tests.json','portugal-turkey-18412-tests.json'):")
replace("'groupProgressVerified':True,","'groupProgressVerified':True,'portugalTurkeyVerified':True,")
replace('candidate-validation-18411-tests.json','candidate-validation-18412-tests.json')
f=DIR/'validate_candidate_18412.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
