"""Require the Colombia tournament regression on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18403.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.403.0'","VERSION='18.404.0'")
old="window.GestorFC.version='18.403.0';window.GestorFC.visualVersion='18.403.0';"
replace(old,old.replace('18.403.0','18.404.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('colombia-tournaments-18404-install.json','colombia-tournaments-18404-tests.json','desktop-version-18404-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.404.0':
    raise RuntimeError('18.404 regression failed: '+name)
  if source.count('FUTBR_COLOMBIA_TOURNAMENTS_18404')!=1:raise RuntimeError('Missing Colombia tournaments')
  report=json.loads((root/'colombia-tournaments-18404-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('calendar2026', 'calendar2027', 'colombiaDatesRetained', 'legacyTrimPreserved', 'reversedHomeAway', 'derbyRound', 'seededKnockout', 'quadrangularGroups', 'groupHeadHomeLast', 'aggregateWinner', 'reclassificationAllPhases', 'twoChampionsArchived', 'noFakeAnnualTitle', 'rollingRelegation', 'legacySchedulePreserved', 'packedModel', 'continentalChampions', 'continentalSlotsAndCupPriority', 'seasonContinuationWithHistory', 'realMatchEngine', 'scorersNotDuplicated', 'regularOnlyForRelegation', 'workerSnapshotCompact', 'actualAuditStable', 'sharedCupBracket', 'independentSemesters', 'quadrangularUI', 'annualTableUI', 'resultsNavigation')):
   raise RuntimeError('18.404 Colombia regression incomplete')
"""
replace(anchor,required+anchor)
replace("'split-bracket-18403-tests.json'):","'split-bracket-18403-tests.json','colombia-tournaments-18404-tests.json'):")
replace("'splitCupBracketVerified':True,","'splitCupBracketVerified':True,'colombiaTournamentsVerified':True,")
replace('candidate-validation-18403-tests.json','candidate-validation-18404-tests.json')
f=DIR/'validate_candidate_18404.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
