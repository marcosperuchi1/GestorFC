from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18423.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.423.0'","VERSION='18.424.0'")
replace('from improve_runtime_18423 import verify_18423_inventory','from improve_trophies_18424 import verify_18424_inventory')
replace("expected=verify_18423_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18424_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.423.0';window.GestorFC.visualVersion='18.423.0';"
replace(old,old.replace('18.423.0','18.424.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('trophy-gallery-18424-install.json','desktop-version-18424-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.424.0':raise RuntimeError('18.424 install missing: '+name)\n  report=json.loads((root/'trophy-gallery-18424-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','visualOnly','allPreviousAssetsPreserved','offlineTrophies')) or report.get('newTrophies')!=18:raise RuntimeError('18.424 safety gate missing')\n  report=json.loads((root/'trophy-gallery-18424-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.424.0' or not all(report.get(x) is True for x in ('ok', 'exactCompetitionArt', 'allNewAssetsDecoded', 'distinctTransparentAssets', 'discreetArtworkNotice', 'previousTrophiesPreserved', 'splitLeagueAliases', 'worldAndNationalTrophiesDistinct', 'visualOnly')) or report.get('newTrophyCount')!=18:raise RuntimeError('18.424 gallery regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'runtime-gallery-18423-tests.json'):", "'runtime-gallery-18423-tests.json','trophy-gallery-18424-tests.json'):")
replace("'runtimeGallery18423Verified':True,", "'runtimeGallery18423Verified':True,'trophyGallery18424Verified':True,")
replace('candidate-validation-18423-tests.json','candidate-validation-18424-tests.json')
f=DIR/'validate_candidate_18424.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
