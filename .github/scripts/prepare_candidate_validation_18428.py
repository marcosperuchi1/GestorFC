from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18427.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.427.0'","VERSION='18.428.0'")
replace('from add_lower_division_trophies_18427 import verify_18427_inventory','from add_supercups_18428 import verify_18428_inventory')
replace("expected=verify_18427_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18428_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.427.0';window.GestorFC.visualVersion='18.427.0';"
replace(old,old.replace('18.427.0','18.428.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('supercups-18428-install.json','desktop-version-18428-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.428.0':raise RuntimeError('18.428 install missing: '+name)\n  report=json.loads((root/'supercups-18428-install.json').read_text(encoding='utf8'))\n  if report.get('tenCompetitions')!=10 or not all(report.get(k) is True for k in ('exactPredecessorVerified','nativeEngine','sharedPreseason','preservedAssets','noRetroactiveMigration','titleOnlyRankPoints')):raise RuntimeError('18.428 safety gate missing')\n  report=json.loads((root/'supercups-18428-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.428.0' or not all(report.get(x) is True for x in ('ok', 'tenCompetitions', 'firstSeasonPreserved', 'qualifiedFromPriorResults', 'doubleWinnerRules', 'fourTeamRules', 'noInventedQualifiers', 'sharedDates', 'noDoubleBookings', 'correctSemifinalWinners', 'uniqueFixtures', 'savedStagesPreserved', 'actualNativeMatchEngine', 'actualNativeCalendar', 'rankWeights', 'allTenTrophyIds', 'previousCalendarUnchanged')):raise RuntimeError('18.428 supercup regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'trophy-gallery-18427-tests.json'):", "'trophy-gallery-18427-tests.json','supercups-18428-tests.json'):")
replace("'lowerDivisionTrophyGallery18427Verified':True,", "'lowerDivisionTrophyGallery18427Verified':True,'supercups18428Verified':True,")
replace('candidate-validation-18427-tests.json','candidate-validation-18428-tests.json')
f=DIR/'validate_candidate_18428.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
