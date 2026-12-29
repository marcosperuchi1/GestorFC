from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18429.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.429.0'","VERSION='18.430.0'")
replace('from organize_honors_names_cups_18429 import verify_18429_inventory','from fix_sale_inbox_infra_18430 import verify_18430_inventory')
replace("expected=verify_18429_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18430_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.429.0';window.GestorFC.visualVersion='18.429.0';"
replace(old,old.replace('18.429.0','18.430.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('sale-inbox-infra-18430-install.json','desktop-version-18430-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.430.0':raise RuntimeError('18.430 install missing: '+name)\n  report=json.loads((root/'sale-inbox-infra-18430-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','saleInboxFullscreen','individualDecisionsRemainOpen','existingSaleValidationPreserved','annualAIInvestment','manualClubControlPreserved','noPlayerScan','saveFormatUnchanged')):raise RuntimeError('18.430 safety gate missing')\n  report=json.loads((root/'sale-inbox-infra-18430-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.430.0' or not all(report.get(x) is True for x in ('ok', 'fullScreenDesktop', 'fullScreenSmallWindow', 'acceptKeepsOpen', 'rejectKeepsOpen', 'emptyKeepsOpen', 'explicitClose', 'scopePreserved', 'staleBuyerPruned', 'samePlayerOtherOffersRemoved', 'otherPlayersPreserved', 'financialLedger', 'noDebt', 'userControl', 'inactiveExcluded', 'maxLevelFive', 'oncePerSeason', 'noPlayerScan', 'existingLevelsPreserved', 'savedLevelsPreserved', 'nativeEngineHook', 'boundedClubPass')):raise RuntimeError('18.430 sale inbox or facility regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'honors-names-cups-18429-tests.json'):", "'honors-names-cups-18429-tests.json','sale-inbox-infra-18430-tests.json'):")
replace("'honorsNamesCups18429Verified':True,", "'honorsNamesCups18429Verified':True,'saleInboxInfra18430Verified':True,")
replace('candidate-validation-18429-tests.json','candidate-validation-18430-tests.json')
f=DIR/'validate_candidate_18430.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
