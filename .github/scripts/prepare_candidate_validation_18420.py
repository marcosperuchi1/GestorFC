"""Extend final validation without dropping verified 18.419 tests."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18419.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.419.0'","VERSION='18.420.0'")
old="window.GestorFC.version='18.419.0';window.GestorFC.visualVersion='18.419.0';"
replace(old,old.replace('18.419.0','18.420.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="  for name in ('roster-persistence-18420-install.json','laterals-18420-install.json','desktop-version-18420-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.420.0':raise RuntimeError('18.420 install missing: '+name)\n  if any(source.count(mark)!=1 for mark in ('FUTBR_ROSTER_PERSISTENCE_18420_CORE','FUTBR_ROSTER_PERSISTENCE_18420_UI','FUTBR_LATERALS_18420')):raise RuntimeError('18.420 feature missing')\n  report=json.loads((root/'roster-persistence-18420-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.420.0' or not all(report.get(x) is True for x in ('ok', 'legacyMigrationPreservesOverrides', 'newestCompleteTransactionWins', 'undoDoesNotResurrect', 'oldEditorFallbackPreserved', 'invalidBundleRejected', 'premiumUpdateAndManual', 'authorOnlyImportAndTemplate', 'freeBlocked', 'legacyIndexedDBMigratedToNative', 'versionChangePreservedRoster', 'packagedBaseCannotOverride', 'nativeCheckpointFailurePreserved', 'nativeUndoAndReload')):raise RuntimeError('18.420 tests failed')\n"
required+="  report=json.loads((root/'laterals-18420-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.420.0' or not all(report.get(x) is True for x in ('ok', 'legacyAliases', 'bothSidesFullFit', 'sameRoleQuality', 'formationGeometry', 'manualDrag', 'automaticLineup', 'generatedPlayers', 'oldSaveMigration', 'compactRosterDecoder', 'profileDisplay', 'manualTransfer', 'importedTransfer', 'otherPositionsPreserved')):raise RuntimeError('18.420 lateral regression failed')\n"
replace(anchor,required+anchor)
replace("'manual-transfers-18419-tests.json'):", "'manual-transfers-18419-tests.json','roster-persistence-18420-tests.json','laterals-18420-tests.json'):")
replace("'manualTransfersVerified':True,", "'manualTransfersVerified':True,'rosterPersistenceVerified':True,'uniformLateralsVerified':True,")
replace('candidate-validation-18419-tests.json','candidate-validation-18420-tests.json')
f=DIR/'validate_candidate_18420.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
