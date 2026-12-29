from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18425.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.425.0'","VERSION='18.426.0'")
replace('from fix_split_title_history_18425 import verify_18425_inventory','from equalize_league_ranking_18426 import verify_18426_inventory')
replace("expected=verify_18425_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18426_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.425.0';window.GestorFC.visualVersion='18.425.0';"
replace(old,old.replace('18.425.0','18.426.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('balanced-ranking-gallery-18426-install.json','desktop-version-18426-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.426.0':raise RuntimeError('18.426 install missing: '+name)\n  report=json.loads((root/'balanced-ranking-gallery-18426-install.json').read_text(encoding='utf8'))\n  if report.get('newTrophies')!=18 or not all(report.get(k) is True for k in ('exactPredecessorVerified','fixedLeagueSeasonBudget','actualTitleHistoryPreserved','rankOnlyProjection','offlineTrophies')):raise RuntimeError('18.426 safety gate missing')\n  for name,fields in [('balanced-ranking-18426-tests.json',('ok', 'oneLeagueBudget', 'splitWinnersBalanced', 'partialSeasonWeighted', 'historicalSeasonsPreserved', 'independentCupNotLeague', 'threeRankingPathsAgree', 'fractionalColumn', 'archiveAndGalleryPreserved', 'performanceUnchanged', 'fourYearWindow', 'ambiguousClaimsNotDoubleCredited')),('trophy-gallery-18426-tests.json',('ok', 'exactCompetitionArt', 'allNewAssetsDecoded', 'distinctTransparentAssets', 'discreetArtworkNotice', 'previousTrophiesPreserved', 'splitLeagueAliases', 'worldAndNationalTrophiesDistinct', 'assetRendererOnly'))]:\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('version')!='18.426.0' or not all(report.get(x) is True for x in fields):raise RuntimeError('18.426 ranking or artwork regression failed: '+name)\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'split-title-history-18425-tests.json'):", "'split-title-history-18425-tests.json','balanced-ranking-18426-tests.json','trophy-gallery-18426-tests.json'):")
replace("'splitTitleHistory18425Verified':True,", "'splitTitleHistory18425Verified':True,'balancedRankingGallery18426Verified':True,")
replace('candidate-validation-18425-tests.json','candidate-validation-18426-tests.json')
f=DIR/'validate_candidate_18426.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
