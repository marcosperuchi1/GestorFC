"""Require Argentina split-season engine and interface on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18400.py').read_text(encoding='utf8')
assert s.count("VERSION='18.400.0'")==1
s=s.replace("VERSION='18.400.0'","VERSION='18.401.0'",1)
old="window.GestorFC.version='18.400.0';window.GestorFC.visualVersion='18.400.0';"
assert s.count(old)==1
s=s.replace(old,old.replace('18.400.0','18.401.0'),1)
anchor=' scripts,skipped=extract_executable_scripts(source)'
assert s.count(anchor)==1
required="""  for name in ('argentina-tournaments-18401-install.json','argentina-tournaments-18401-tests.json','desktop-version-18401-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.401.0':
    raise RuntimeError('18.401 regression failed: '+name)
  for marker in ('FUTBR_ARGENTINA_TOURNAMENTS_18401','FUTBR_ARGENTINA_TOURNAMENTS_UI_18401'):
   if source.count(marker)!=1:raise RuntimeError('Missing Argentina tournament patch: '+marker)
  report=json.loads((root/'argentina-tournaments-18401-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('fullCalendar2026', 'officialGroupMembership', 'officialInterzonalPairs', 'continentalChampionsReserved', 'bothZoneChampionships', 'annualTable', 'exactKnockoutBracket', 'balancedHomeAway', 'legacyCalendarPreserved', 'oldRepairDoesNotPollute', 'packedModelPreserved', 'announcedCalendar2027', 'noCalendarOverflow', 'actualMatchEngine', 'actualKnockoutEngine', 'playoffsDoNotAddAnnualPoints', 'scorerBucketsNoDoubleCount', 'userLeagueAuditPreserved', 'actualLeagueRenderer', 'phaseButtonsClicked', 'annualTableUi', 'finalScoreUi', 'distinctHistoricalLabels', 'compactWorkerSnapshot')):
   raise RuntimeError('18.401 Argentina regression incomplete')
"""
s=s.replace(anchor,required+anchor,1)
a="'club-update-18400-tests.json'):"
assert s.count(a)==1
s=s.replace(a,"'club-update-18400-tests.json','argentina-tournaments-18401-tests.json'):",1)
assert s.count("'clubUpdateVerified':True,")==1
s=s.replace("'clubUpdateVerified':True,","'clubUpdateVerified':True,'argentinaTournamentsVerified':True,",1)
s=s.replace('candidate-validation-18400-tests.json','candidate-validation-18401-tests.json')
f=DIR/'validate_candidate_18401.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
