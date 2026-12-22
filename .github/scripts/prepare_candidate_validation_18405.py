"""Require both Rio Plata league regressions on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18404.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.404.0'","VERSION='18.405.0'")
old="window.GestorFC.version='18.404.0';window.GestorFC.visualVersion='18.404.0';"
replace(old,old.replace('18.404.0','18.405.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('rio-plata-leagues-18405-install.json','rio-plata-leagues-18405-tests.json','desktop-version-18405-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.405.0':
    raise RuntimeError('18.405 regression failed: '+name)
  if source.count('FUTBR_RIO_PLATA_LEAGUES_18405')!=1:raise RuntimeError('Missing Uruguay and Paraguay leagues')
  report=json.loads((root/'rio-plata-leagues-18405-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('calendar2026', 'calendar2027', 'paraguay44Rounds', 'uruguay37RegularRounds', 'homeAwayReversed', 'groups2026', 'groups2027', 'titleTieBreak', 'directTitle', 'continentalSlots', 'sixTitlesArchived', 'noFakeAnnualTitle', 'rollingRelegation', 'legacySchedulePreserved', 'packedModel', 'workerSnapshotCompact', 'headToHead', 'realMatchEngine', 'aggregateWinner', 'scorersNotDuplicated', 'regularOnlyForRelegation', 'actualAuditStable', 'sharedCupCards', 'independentTournaments', 'uruguayGroupsUI', 'annualTableUI', 'resultsNavigation')):
   raise RuntimeError('18.405 Rio Plata leagues regression incomplete')
"""
replace(anchor,required+anchor)
replace("'colombia-tournaments-18404-tests.json'):", "'colombia-tournaments-18404-tests.json','rio-plata-leagues-18405-tests.json'):")
replace("'colombiaTournamentsVerified':True,","'colombiaTournamentsVerified':True,'rioPlataLeaguesVerified':True,")
replace('candidate-validation-18404-tests.json','candidate-validation-18405-tests.json')
f=DIR/'validate_candidate_18405.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
