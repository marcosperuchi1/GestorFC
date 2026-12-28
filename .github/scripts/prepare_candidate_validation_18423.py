from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18422.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.422.0'","VERSION='18.423.0'")
replace('from improve_runtime_18422 import verify_18422_inventory','from improve_runtime_18423 import verify_18423_inventory')
replace("expected=verify_18422_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18423_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.422.0';window.GestorFC.visualVersion='18.422.0';"
replace(old,old.replace('18.422.0','18.423.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('runtime-gallery-18423-install.json','desktop-version-18423-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.423.0':raise RuntimeError('18.423 install missing: '+name)\n  report=json.loads((root/'runtime-gallery-18423-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','sameShardBoundaries','sameCheckpointOwnership','sameSaveFormat','boundedSingleFlightWrites','offlineTrophies','discreetCompleteCredits','nationalTrophyGallery')):raise RuntimeError('18.423 safety gate missing')\n  report=json.loads((root/'runtime-gallery-18423-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.423.0' or not all(report.get(x) is True for x in ('ok', 'fewerNativeRequests', 'boundedNonPlayerWrites', 'playersStillIsolated', 'noParallelTransactions', 'sameShardBoundaries', 'failedGroupedWritePreserved', 'completeHistoryRoundTrip', 'offlineTrophies', 'hiddenCreditsAccessible', 'recopaMundialPreserved', 'nationalTabAndTitleHistoryPreserved', 'splitSeasonArtAliases')):raise RuntimeError('18.423 gallery and storage regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'runtime-visual-18422-tests.json'):", "'runtime-visual-18422-tests.json','runtime-gallery-18423-tests.json'):")
replace("'runtimeVisual18422Verified':True,", "'runtimeVisual18422Verified':True,'runtimeGallery18423Verified':True,")
replace('candidate-validation-18422-tests.json','candidate-validation-18423-tests.json')
f=DIR/'validate_candidate_18423.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
