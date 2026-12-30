from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18430.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.430.0'","VERSION='18.431.0'")
replace('from fix_sale_inbox_infra_18430 import verify_18430_inventory','from match_center_fast_saves_18431 import verify_18431_inventory')
replace("expected=verify_18430_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18431_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.430.0';window.GestorFC.visualVersion='18.430.0';"
replace(old,old.replace('18.430.0','18.431.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('match-center-fast-saves-18431-install.json','desktop-version-18431-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.431.0':raise RuntimeError('18.431 install missing: '+name)\n  report=json.loads((root/'match-center-fast-saves-18431-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','fixtureSpecificCompetition','neutralScoreColors','modernResponsiveCenter','incrementalMatchPaint','canonicalUIWorkerPaths','boundedNativeWrites','fullContentHashes','saveFormatUnchanged','serializedPlayerChunkOnce')):raise RuntimeError('18.431 safety gate missing')\n  report=json.loads((root/'match-center-fast-saves-18431-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.431.0' or not all(report.get(x) is True for x in ('ok', 'argentineCupCorrect', 'brazilCupCorrect', 'leagueCupCorrect', 'continentalCorrect', 'nationalCorrect', 'splitLeagueCorrect', 'neutralScores', 'incrementalDOM', 'fullWidthResponsive', 'matchControlsPreserved', 'canonicalWorkerUiReuse', 'identicalHistoryRestored', 'changedHistoryPersisted', 'legacyReaderCompatible', 'previousSavePreservedOnFailure', 'boundedSingleFlight', 'unknownLargeCollectionSharded', 'serializedPlayerOnce')):raise RuntimeError('18.431 match or save regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'sale-inbox-infra-18430-tests.json'):", "'sale-inbox-infra-18430-tests.json','match-center-fast-saves-18431-tests.json'):")
replace("'saleInboxInfra18430Verified':True,", "'saleInboxInfra18430Verified':True,'matchCenterFastSaves18431Verified':True,")
replace('candidate-validation-18430-tests.json','candidate-validation-18431-tests.json')
f=DIR/'validate_candidate_18431.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
