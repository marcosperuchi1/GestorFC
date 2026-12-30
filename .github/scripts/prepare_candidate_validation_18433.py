from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18432.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.432.0'","VERSION='18.433.0'")
replace('from tactics_bounded_io_18432 import verify_18432_inventory','from history_scroll_fast_codec_18433 import verify_18433_inventory')
replace("expected=verify_18432_inventory(source,preview_install.get('scriptRetirementAudit',{}))","expected=verify_18433_inventory(source,preview_install.get('scriptRetirementAudit',{}))")
old="window.GestorFC.version='18.432.0';window.GestorFC.visualVersion='18.432.0';"
replace(old,old.replace('18.432.0','18.433.0'))
replace(' scripts,skipped=extract_executable_scripts(source)',"  for name in ('history-scroll-fast-codec-18433-install.json','desktop-version-18433-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.433.0':raise RuntimeError('18.433 install missing: '+name)\n  report=json.loads((root/'history-scroll-fast-codec-18433-install.json').read_text(encoding='utf8'))\n  if not all(report.get(k) is True for k in ('exactPredecessorVerified','boundedCareerScroll','historyTabsScrollable','scrollRetention','nativeBase64FastPath','legacyBase64Fallback','sameSaveFormat')):raise RuntimeError('18.433 safety gate missing')\n  report=json.loads((root/'history-scroll-fast-codec-18433-tests.json').read_text(encoding='utf8'))\n  if report.get('version')!='18.433.0' or not all(report.get(x) is True for x in ('ok', 'careerHeaderFixed', 'allCareerYearsReachable', 'scrollPositionRetained', 'unemployedNoticeFits', 'compactWindowReachable', 'otherHistoriesReachable', 'standaloneTableReachable', 'nativeCodecExercised', 'codecBytesIdentical', 'legacyCodecCompatible', 'invalidBase64Rejected', 'compressedPlayersIdentical', 'mixedPlayerFieldsPreserved')):raise RuntimeError('18.433 history or codec regression failed')\n"+' scripts,skipped=extract_executable_scripts(source)')
replace("'tactics-bounded-io-18432-tests.json'):", "'tactics-bounded-io-18432-tests.json','history-scroll-fast-codec-18433-tests.json'):")
replace("'tacticsBoundedIO18432Verified':True,", "'tacticsBoundedIO18432Verified':True,'historyScrollFastCodec18433Verified':True,")
replace('candidate-validation-18432-tests.json','candidate-validation-18433-tests.json')
f=DIR/'validate_candidate_18433.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
