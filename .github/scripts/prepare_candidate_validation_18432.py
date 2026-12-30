from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18431.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.431.0'","VERSION='18.432.0'")
replace('from match_center_fast_saves_18431 import verify_18431_inventory','from tactics_bounded_io_18432 import verify_18432_inventory')
replace("expected=verify_18431_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18432_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.431.0';window.GestorFC.visualVersion='18.431.0';"
replace(old,old.replace('18.431.0','18.432.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('tactics-bounded-io-18432-install.json','desktop-version-18432-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.432.0':raise RuntimeError('18.432 install missing: '+name)\n  report=json.loads((root/'tactics-bounded-io-18432-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','fullWidthReadonlyBench','sameSaveFormat','sameHashes','boundedCompressedPlayerWrites','singleFlightWrites','workerBatchedReads','legacyFallback')):raise RuntimeError('18.432 safety gate missing')\n  report=json.loads((root/'tactics-bounded-io-18432-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.432.0' or not all(report.get(x) is True for x in ('ok', 'fullWidthBench', 'sameCardColumns', 'readOnlyPreserved', 'allReserveCardsReachable', 'compressedWriteGroups', 'storedBytesBounded', 'exactHashReuse', 'workerReadGroups', 'noConcurrentBatches', 'legacyReadCompatible', 'oversizeAlone', 'missingShardRejected', 'atomicFailureRecovery', 'completeCareerRoundTrip', 'nativeBridgeValidated')):raise RuntimeError('18.432 tactic or storage regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'match-center-fast-saves-18431-tests.json'):", "'match-center-fast-saves-18431-tests.json','tactics-bounded-io-18432-tests.json'):")
replace("'matchCenterFastSaves18431Verified':True,", "'matchCenterFastSaves18431Verified':True,'tacticsBoundedIO18432Verified':True,")
replace('candidate-validation-18431-tests.json','candidate-validation-18432-tests.json')
f=DIR/'validate_candidate_18432.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
