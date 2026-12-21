"""Require the real cup-style bracket regression on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18402.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.402.0'","VERSION='18.403.0'")
old="window.GestorFC.version='18.402.0';window.GestorFC.visualVersion='18.402.0';"
replace(old,old.replace('18.402.0','18.403.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="""  for name in ('split-bracket-18403-install.json','split-bracket-18403-tests.json','desktop-version-18403-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.403.0':
    raise RuntimeError('18.403 regression failed: '+name)
  if source.count('FUTBR_SPLIT_CUP_BRACKET_18403')!=1:raise RuntimeError('Missing cup bracket adapter')
  report=json.loads((root/'split-bracket-18403-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('sameCupRenderer','fullPlaceholderTree','connectedMirroredGeometry','singleLegScores','actualTieDetailsScope','fixedEngineCrossovers','periodIsolation','readOnlyModel','venezuelaTwoLegBracket','oldCupPreserved')):
   raise RuntimeError('18.403 cup bracket regression incomplete')
"""
replace(anchor,required+anchor)
replace("'south-america-formats-18402-tests.json'):","'south-america-formats-18402-tests.json','split-bracket-18403-tests.json'):")
replace("'southAmericaFormatsVerified':True,","'southAmericaFormatsVerified':True,'splitCupBracketVerified':True,")
replace('candidate-validation-18402-tests.json','candidate-validation-18403-tests.json')
f=DIR/'validate_candidate_18403.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
