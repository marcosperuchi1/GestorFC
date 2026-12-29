from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18424.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.424.0'","VERSION='18.425.0'")
replace('from improve_trophies_18424 import verify_18424_inventory','from fix_split_title_history_18425 import verify_18425_inventory')
replace("expected=verify_18424_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18425_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.424.0';window.GestorFC.visualVersion='18.424.0';"
replace(old,old.replace('18.424.0','18.425.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('split-title-history-18425-install.json','desktop-version-18425-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.425.0':raise RuntimeError('18.425 install missing: '+name)\n  report=json.loads((root/'split-title-history-18425-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','phaseIdentityVerified','summaryNotTitle','originalArchivesPreserved','falseCoachAwardsAuditRetained','schedulesAndResultsUntouched')):raise RuntimeError('18.425 safety gate missing')\n  report=json.loads((root/'split-title-history-18425-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.425.0' or not all(report.get(x) is True for x in ('ok', 'correctArgentinaThreeTitles', 'phaseLabelsDistinct', 'noFalseAnnualTitles', 'legacyAnnualPreserved', 'realFinalsPreserved', 'singleEditionDedup', 'allSourcesConsistent', 'coachAuditAndBonusCorrected', 'existingArchivesUntouched', 'playerHonorsCorrected', 'authoritativeWinnerPreserved', 'unfinishedFinalNotAwarded')):raise RuntimeError('18.425 split title regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'trophy-gallery-18424-tests.json'):", "'trophy-gallery-18424-tests.json','split-title-history-18425-tests.json'):")
replace("'trophyGallery18424Verified':True,", "'trophyGallery18424Verified':True,'splitTitleHistory18425Verified':True,")
replace('candidate-validation-18424-tests.json','candidate-validation-18425-tests.json')
f=DIR/'validate_candidate_18425.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
