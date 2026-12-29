from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18426.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.426.0'","VERSION='18.427.0'")
replace('from equalize_league_ranking_18426 import verify_18426_inventory','from add_lower_division_trophies_18427 import verify_18427_inventory')
replace("expected=verify_18426_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18427_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.426.0';window.GestorFC.visualVersion='18.426.0';"
replace(old,old.replace('18.426.0','18.427.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('trophy-gallery-18427-install.json','desktop-version-18427-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.427.0':raise RuntimeError('18.427 install missing: '+name)\n  report=json.loads((root/'trophy-gallery-18427-install.json').read_text(encoding='utf8'))\n  if report.get('newTrophies')!=30 or report.get('activeCompetitionArt')!=18 or report.get('reservedCompetitionArt')!=12 or not all(report.get(k) is True for k in ('exactPredecessorVerified','visualOnly','allPreviousAssetsPreserved','offlineTrophies')):raise RuntimeError('18.427 safety gate missing')\n  report=json.loads((root/'trophy-gallery-18427-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.427.0' or not all(report.get(x) is True for x in ('ok', 'exactCompetitionArt', 'allNewAssetsDecoded', 'distinctTransparentAssets', 'discreetArtworkNotice', 'previousTrophiesPreserved', 'lowerDivisionArtDistinct', 'leagueCupsDistinct', 'reservedExactIdentifiers', 'unmappedCompetitionPreserved', 'visualOnly')):raise RuntimeError('18.427 artwork regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'trophy-gallery-18426-tests.json'):", "'trophy-gallery-18426-tests.json','trophy-gallery-18427-tests.json'):")
replace("'balancedRankingGallery18426Verified':True,", "'balancedRankingGallery18426Verified':True,'lowerDivisionTrophyGallery18427Verified':True,")
replace('candidate-validation-18426-tests.json','candidate-validation-18427-tests.json')
f=DIR/'validate_candidate_18427.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
