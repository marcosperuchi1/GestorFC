"""Require Mexico and Costa Rica regression on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18407.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.407.0'","VERSION='18.408.0'")
old="window.GestorFC.version='18.407.0';window.GestorFC.visualVersion='18.407.0';"
replace(old,old.replace('18.407.0','18.408.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('mexico-costa-rica-18408-install.json','mexico-costa-rica-18408-tests.json','desktop-version-18408-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.408.0':
    raise RuntimeError('18.408 regression failed: '+name)
  if source.count('FUTBR_MEXICO_COSTA_RICA_18408')!=1:raise RuntimeError('Missing Mexico and Costa Rica leagues')
  report=json.loads((root/'mexico-costa-rica-18408-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('calendar2026', 'calendar2027', 'atlanteTopTier', 'mexico17Rounds', 'noPlayIn', 'mexicoReseeding', 'seededAggregateTie', 'crc18Rounds', 'crcDirectTitle', 'crcGrandFinal', 'annualOnlyRegularPoints', 'movementQuotas', 'mexicoSixContinentalSlots', 'crcQualificationPriority', 'fourTitlesArchived', 'noGenericCup', 'legacySchedulePreserved', 'packedModel', 'workerSnapshotCompact', 'realMatchEngine', 'aggregateWinner', 'scorersNotDuplicated', 'annualPointsPreserved', 'actualAuditStable', 'sharedCupCards', 'independentTournaments', 'grandFinalUI', 'annualTableUI', 'resultsNavigation')):
   raise RuntimeError('18.408 Mexico and Costa Rica regression incomplete')
"""
replace(anchor,required+anchor)
replace("'bolivia-chile-18407-tests.json'):", "'bolivia-chile-18407-tests.json','mexico-costa-rica-18408-tests.json'):")
replace("'boliviaChileVerified':True,","'boliviaChileVerified':True,'mexicoCostaRicaVerified':True,")
replace('candidate-validation-18407-tests.json','candidate-validation-18408-tests.json')
f=DIR/'validate_candidate_18408.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
