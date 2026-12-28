"""Extend rather than bypass the signed 18.420 and older validation gates."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18420.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.420.0'","VERSION='18.421.0'")
replace('from fix_career_start_preview_18394 import verify_preview_script_survivors',
        'from optimize_runtime_18421 import verify_optimized_inventory')
replace("expected=verify_preview_script_survivors(source,preview_install.get('scriptRetirementAudit',{}))",
        "expected=verify_optimized_inventory(source,preview_install.get('scriptRetirementAudit',{}))")

old="window.GestorFC.version='18.420.0';window.GestorFC.visualVersion='18.420.0';"
replace(old,old.replace('18.420.0','18.421.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
fields=('ok','identicalChunkBoundariesAndHashes','allHistoryAndPlayerFieldsPreserved','unchangedShardsReused','previousDataSurvivesFailure','packedOncePerChangedPlayer','packedDecodeEquivalent','paletteChangesNeverStale','paletteResultIsolated','palettePriorityPreserved','exactOptimizationInventoryVerified')
required="  for name in ('runtime-optimization-18421-install.json','desktop-version-18421-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.421.0':raise RuntimeError('18.421 install missing: '+name)\n"
required+="  if not all(json.loads((root/'runtime-optimization-18421-install.json').read_text(encoding='utf8')).get(k) is True for k in ('exactOptimizationInventoryVerified','paletteAuthorityPreserved')):raise RuntimeError('18.421 authorized executable edits were not verified')\n"
required+="  if source.count('FUTBR_RUNTIME_OPTIMIZATION_18421')!=1:raise RuntimeError('Missing optimization')\n"
required+="  report=json.loads((root/'runtime-optimization-18421-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.421.0' or not all(report.get(x) is True for x in "+repr(fields)+"):raise RuntimeError('18.421 preservation regression failed')\n"
replace(anchor,required+anchor)
replace("'laterals-18420-tests.json'):", "'laterals-18420-tests.json','runtime-optimization-18421-tests.json'):")
replace("'uniformLateralsVerified':True,", "'uniformLateralsVerified':True,'runtimeOptimizationVerified':True,")
replace('candidate-validation-18420-tests.json','candidate-validation-18421-tests.json')
f=DIR/'validate_candidate_18421.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
