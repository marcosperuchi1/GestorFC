from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18421.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.421.0'","VERSION='18.422.0'")
replace('from optimize_runtime_18421 import verify_optimized_inventory','from improve_runtime_18422 import verify_18422_inventory')
replace("expected=verify_optimized_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18422_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.421.0';window.GestorFC.visualVersion='18.421.0';"
replace(old,old.replace('18.421.0','18.422.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('runtime-visual-18422-install.json','desktop-version-18422-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.422.0':raise RuntimeError('18.422 install missing: '+name)\n  report=json.loads((root/'runtime-visual-18422-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','sameShardBoundaries','sameCheckpointOwnership','sameSaveFormat','newDragImageOnly','offlineTrophies')):raise RuntimeError('18.422 safety gate missing')\n  report=json.loads((root/'runtime-visual-18422-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.422.0' or not all(report.get(x) is True for x in ('ok', 'sameSquareDragCard', 'originalDragSourceUnchanged', 'previewCleanup', 'offlineTrophyImagesDecoded', 'trophyCreditsAndExistingImagesPreserved', 'boundedCooperativeYield', 'fallbackYieldTested')):raise RuntimeError('18.422 visual/performance regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'runtime-optimization-18421-tests.json'):", "'runtime-optimization-18421-tests.json','runtime-visual-18422-tests.json'):")
replace("'runtimeOptimizationVerified':True,", "'runtimeOptimizationVerified':True,'runtimeVisual18422Verified':True,")
replace('candidate-validation-18421-tests.json','candidate-validation-18422-tests.json')
f=DIR/'validate_candidate_18422.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
