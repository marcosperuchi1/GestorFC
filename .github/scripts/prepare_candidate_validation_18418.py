"""Validate verified live player roster updates beside all inherited gates."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18417.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.417.0'","VERSION='18.418.0'")
old="window.GestorFC.version='18.417.0';window.GestorFC.visualVersion='18.417.0';"
replace(old,old.replace('18.417.0','18.418.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="  for name in ('player-roster-updates-18418-install.json','desktop-version-18418-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.418.0':raise RuntimeError('18.418 install missing: '+name)\n  if source.count('FUTBR_REAL_PLAYER_ROSTER_UPDATES_18418')!=1:raise RuntimeError('18.418 player updater missing')\n  report=json.loads((root/'player-roster-updates-18418-tests.json').read_text(encoding='utf8'))\n  if report.get('ok') is not True or report.get('version')!='18.418.0' or not all(report.get(x) is True for x in ('mixedColumnLayouts', 'partialPositiveEvidence', 'alternateLanguageRoster', 'numberedCareerMembership', 'datedWikidataMembership', 'conflictsAndPastFutureBlocked', 'nationalityFallback', 'crossLanguageIdentity', 'legacyTransferNoDuplicate', 'sameBirthdayDistinctPlayers', 'similarNamesDistinctVerifiedIds', 'ambiguousLegacyStillBlocked', 'exactIdConflictBlocked', 'existingAttributesPreserved', 'coachIndependent', 'verifiedDeparture', 'absenceNeverDeletes', 'idempotent')):raise RuntimeError('18.418 player updater failed')\n"
replace(anchor,required+anchor)
replace("'disk-first-long-career-18417-tests.json'):", "'disk-first-long-career-18417-tests.json','player-roster-updates-18418-tests.json'):")
replace("'actualDiskReturnVerified':True,","'actualDiskReturnVerified':True,'playerRosterUpdatesVerified':True,")
replace('candidate-validation-18417-tests.json','candidate-validation-18418-tests.json')
f=DIR/'validate_candidate_18418.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
