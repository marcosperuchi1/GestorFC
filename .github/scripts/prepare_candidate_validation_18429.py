from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18428.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.428.0'","VERSION='18.429.0'")
replace('from add_supercups_18428 import verify_18428_inventory','from organize_honors_names_cups_18429 import verify_18429_inventory')
replace("expected=verify_18428_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18429_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.428.0';window.GestorFC.visualVersion='18.428.0';"
replace(old,old.replace('18.428.0','18.429.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('honors-names-cups-18429-install.json','desktop-version-18429-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.429.0':raise RuntimeError('18.429 install missing: '+name)\n  report=json.loads((root/'honors-names-cups-18429-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','threeLeagueCups','boundedCalendar','groupedHonors','baseNamesRepairedOnDecode','stablePlayerIds','previousSavesPreserved')):raise RuntimeError('18.429 safety gate missing')\n  report=json.loads((root/'honors-names-cups-18429-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.429.0' or not all(report.get(x) is True for x in ('ok', 'organizedHonors', 'nameMigration', 'baseDecoder', 'idsAndStatsPreserved', 'threeCups', 'nativeCalendar', 'nativeMatches', 'scottishPenaltyBonus', 'eflTwoLegSemifinals', 'portugalEightClubs', 'noDoubleBooking', 'newSeasonsOnly', 'rankBalanced')):raise RuntimeError('18.429 honors, names or cups regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'supercups-18428-tests.json'):", "'supercups-18428-tests.json','honors-names-cups-18429-tests.json'):")
replace("'supercups18428Verified':True,", "'supercups18428Verified':True,'honorsNamesCups18429Verified':True,")
replace('candidate-validation-18428-tests.json','candidate-validation-18429-tests.json')
f=DIR/'validate_candidate_18429.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
