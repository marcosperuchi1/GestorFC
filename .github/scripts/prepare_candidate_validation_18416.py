"""Validate recovery tests and all previous signed release gates."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18415.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.415.0'","VERSION='18.416.0'")
old="window.GestorFC.version='18.415.0';window.GestorFC.visualVersion='18.415.0';"
replace(old,old.replace('18.415.0','18.416.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('sync-recovery-18416-install.json','sync-recovery-18416-tests.json','desktop-version-18416-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.416.0':
    raise RuntimeError('18.416 regression failed: '+name)
  if source.count('FUTBR_SYNC_RECOVERY_18416')!=1:raise RuntimeError('Missing 18.416 synchronization marker')
  report=json.loads((root/'sync-recovery-18416-tests.json').read_text(encoding='utf8'))
  if report.get('players')!=225343 or report.get('simulatedFailurePercent')!=46 or not all(report.get(x) is True for x in ('allFieldsAndHistoryPreserved', 'watchdogRecovered', 'lastSaveUntouched', 'previousSameCareerOnly', 'destructiveRetryBlocked', 'noWorkerCloneOnRecovery', 'invalidBatchRejected', 'completeStreamVerified', 'partialStateDiscarded')):
   raise RuntimeError('18.416 lossless sync or failure simulation failed')
  long=json.loads((root/'long-career-memory-browser-18373-tests.json').read_text(encoding='utf8'))
  if not all(long.get(x) is True for x in ('ok','fullOriginalWorldIn2029','threeHistoricalSeasonsPreserved','twoRealDismissalsAndOffers','zeroFullWorldVacationTransfers','canonicalPlayerCheckpoints','completeWorldReturnedWithoutRecovery','actualNamedReloadPreservesCollections')):
   raise RuntimeError('18.416 full-game long-career regression incomplete')
"""
replace(anchor,required+anchor)
replace("'badges-world-cup-18415-tests.json'):", "'badges-world-cup-18415-tests.json','sync-recovery-18416-tests.json'):")
replace("'badgesWorldCupVerified':True,", "'badgesWorldCupVerified':True,'syncRecoveryVerified':True,")
replace('candidate-validation-18415-tests.json','candidate-validation-18416-tests.json')
f=DIR/'validate_candidate_18416.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
