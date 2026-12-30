from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18434.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.434.0'","VERSION='18.435.0'")
replace('from premium_welcome_18434 import verify_18434_inventory','from fast_career_io_18435 import verify_18435_inventory')
replace("expected=verify_18434_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18435_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.434.0';window.GestorFC.visualVersion='18.434.0';"
replace(old,old.replace('18.434.0','18.435.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('fast-career-io-18435-install.json','desktop-version-18435-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.435.0':raise RuntimeError('18.435 install missing: '+name)\n  report=json.loads((root/'fast-career-io-18435-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','sameSaveFormat','fullExactHashes','archiveReuseScopedToSameCareer','noCrossCareerShardSharing','stagedCommitAndCleanup','boundedCopy','legacyFallbackPreserved','losslessPlayerCodec')):raise RuntimeError('18.435 safety gate missing')\n  report=json.loads((root/'fast-career-io-18435-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.435.0' or not all(report.get(x) is True for x in ('ok', 'sameHashBytes', 'rejectsNonJsonReuse', 'legacyFallback', 'fullPackedPlayerRoundTrip', 'samePropertyOrder', 'archiveDeltaReusesOnlySameCareer', 'restoredWorkingKeysIndependent', 'missingPriorFallsBack', 'missingSourceRollsBack', 'failedManifestPreservesPrior', 'boundedKnownCopy', 'unchangedHistories', 'reducedArchiveWrites')):raise RuntimeError('18.435 save/sync regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'premium-welcome-18434-tests.json'):", "'premium-welcome-18434-tests.json','fast-career-io-18435-tests.json'):")
replace("'premiumWelcome18434Verified':True,", "'premiumWelcome18434Verified':True,'fastCareerIO18435Verified':True,")
replace('candidate-validation-18434-tests.json','candidate-validation-18435-tests.json')
f=DIR/'validate_candidate_18435.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
