"""Extend final validation without dropping any verified 18.418 gates."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18418.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.418.0'","VERSION='18.419.0'")
old="window.GestorFC.version='18.418.0';window.GestorFC.visualVersion='18.418.0';"
replace(old,old.replace('18.418.0','18.419.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="  for name in ('manual-transfers-18419-install.json','desktop-version-18419-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.419.0':raise RuntimeError('18.419 install missing: '+name)\n  if any(source.count(mark)!=1 for mark in ('FUTBR_MANUAL_TRANSFERS_18419_CORE','FUTBR_MANUAL_TRANSFERS_18419_UI')):raise RuntimeError('18.419 feature missing')\n  report=json.loads((root/'manual-transfers-18419-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.419.0' or not all(report.get(x) is True for x in ('ok', 'atomicTwoClubPlan', 'attributesPreserved', 'duplicateAndStaleSelectionRejected', 'licenseRequired', 'datedManualProtection', 'incrementalMovement', 'incrementalIdempotent', 'unknownIdentityNotAdded', 'actualManualButton', 'actualManualIndexedDB', 'actualManualReload', 'actualManualUndo', 'actualImportFile')):raise RuntimeError('18.419 tests failed')\n"
replace(anchor,required+anchor)
replace("'player-roster-updates-18418-tests.json'):", "'player-roster-updates-18418-tests.json','manual-transfers-18419-tests.json'):")
replace("'playerRosterUpdatesVerified':True,", "'playerRosterUpdatesVerified':True,'manualTransfersVerified':True,")
replace('candidate-validation-18418-tests.json','candidate-validation-18419-tests.json')
f=DIR/'validate_candidate_18419.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
