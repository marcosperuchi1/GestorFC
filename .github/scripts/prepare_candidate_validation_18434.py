from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18433.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.433.0'","VERSION='18.434.0'")
replace('from history_scroll_fast_codec_18433 import verify_18433_inventory','from premium_welcome_18434 import verify_18434_inventory')
replace("expected=verify_18433_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18434_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.433.0';window.GestorFC.visualVersion='18.433.0';"
replace(old,old.replace('18.433.0','18.434.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('premium-welcome-18434-install.json','desktop-version-18434-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.434.0':raise RuntimeError('18.434 install missing: '+name)\n  report=json.loads((root/'premium-welcome-18434-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','freeOnlyOffer','existingOfficialPurchase','sameAuthenticatedLicenseValidator','noLocalPaymentGrant','noGameplayOrSaveChanges')):raise RuntimeError('18.434 safety gate missing')\n  report=json.loads((root/'premium-welcome-18434-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.434.0' or not all(report.get(x) is True for x in ('ok', 'visibleForFreeOnly', 'correctPrice', 'allFourBenefits', 'purchaseUsesOfficialSite', 'secureNativePurchase', 'noClientPlanGrant', 'verifiedLicenseUnlocks', 'pendingAndDeniedStayFree', 'expiredAndSwitchedAccountsProtected', 'noDuplicateOffers', 'preservesCareerControls', 'compactWindowScroll', 'localizedOffer')):raise RuntimeError('18.434 premium welcome regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'history-scroll-fast-codec-18433-tests.json'):", "'history-scroll-fast-codec-18433-tests.json','premium-welcome-18434-tests.json'):")
replace("'historyScrollFastCodec18433Verified':True,", "'historyScrollFastCodec18433Verified':True,'premiumWelcome18434Verified':True,")
replace('candidate-validation-18433-tests.json','candidate-validation-18434-tests.json')
f=DIR/'validate_candidate_18434.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
