"""Require the late-season safety-stop regression on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18410.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.410.0'","VERSION='18.411.0'")
old="window.GestorFC.version='18.410.0';window.GestorFC.visualVersion='18.410.0';"
replace(old,old.replace('18.410.0','18.411.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('group-progress-18411-install.json','group-progress-18411-tests.json','desktop-version-18411-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.411.0':
    raise RuntimeError('18.411 regression failed: '+name)
  if source.count('FUTBR_GROUP_PROGRESS_18411')!=1:raise RuntimeError('Missing group-recovery marker')
  eu=json.loads((root/'europe-standings-18410-tests.json').read_text(encoding='utf8'))
  if not all(eu.get(x) is True for x in ('calendarDatesReused','calendarBudget2026And2027')):
   raise RuntimeError('18.411 European calendar integration regression incomplete')
  report=json.loads((root/'group-progress-18411-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('staleCounterRecovered', 'deduplicatedLedger', 'playedScoresPreserved', 'pendingGamesRescheduled', 'noDuplicateKnockout', 'freshGroupCounts', 'saveResumeAt140', 'conflictingScoreRejected', 'annualRecovered', 'realVacationAdvance', 'authoritativeManualSync')):
   raise RuntimeError('18.411 group progression regression incomplete')
"""
replace(anchor,required+anchor)
replace("'europe-standings-18410-tests.json'):", "'europe-standings-18410-tests.json','group-progress-18411-tests.json'):")
replace("'europeStandingsVerified':True,","'europeStandingsVerified':True,'groupProgressVerified':True,")
replace('candidate-validation-18410-tests.json','candidate-validation-18411-tests.json')
f=DIR/'validate_candidate_18411.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
