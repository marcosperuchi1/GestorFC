"""Require South American split-season engine and interface on the final signed source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18401.py').read_text(encoding='utf8')
assert s.count("VERSION='18.401.0'")==1
s=s.replace("VERSION='18.401.0'","VERSION='18.402.0'",1)
old="window.GestorFC.version='18.401.0';window.GestorFC.visualVersion='18.401.0';"
assert s.count(old)==1
s=s.replace(old,old.replace('18.401.0','18.402.0'),1)
anchor=' scripts,skipped=extract_executable_scripts(source)'
assert s.count(anchor)==1
required="""  for name in ('south-america-formats-18402-install.json','south-america-formats-18402-tests.json','desktop-version-18402-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.402.0':
    raise RuntimeError('18.402 regression failed: '+name)
  for marker in ('FUTBR_VENEZUELA_TOURNAMENTS_18402','FUTBR_SPLIT_LEAGUES_UI_18402'):
   if source.count(marker)!=1:raise RuntimeError('Missing Argentina tournament patch: '+marker)
  report=json.loads((root/'south-america-formats-18402-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('calendar2026', 'calendar2027', 'roundRobin182', 'quadrangular48', 'correctTwoLegKnockout', 'absoluteAggregateWinner', 'championsArchived', 'compactCalendar', 'legacyPreserved', 'packedModel', 'annualRegularOnly', 'continentalChampionPriority', 'actualRegularMatch', 'actualQuadrangularMatch', 'actualTwoLegFinal', 'scorerNoDoubleCount', 'annualPointsPreserved', 'liveSnapshotCompact', 'actualHumanAuditPreserved', 'argentinaMlsHeader', 'bracketSeparated', 'resultsNavigation', 'noDuplicateHeader', 'venezuelaQuadUI', 'annualTableUI')):
   raise RuntimeError('18.402 South American regression incomplete')
"""
s=s.replace(anchor,required+anchor,1)
a="'argentina-tournaments-18401-tests.json'):"
assert s.count(a)==1
s=s.replace(a,"'argentina-tournaments-18401-tests.json','south-america-formats-18402-tests.json'):",1)
assert s.count("'argentinaTournamentsVerified':True,")==1
s=s.replace("'argentinaTournamentsVerified':True,","'argentinaTournamentsVerified':True,'southAmericaFormatsVerified':True,",1)
s=s.replace('candidate-validation-18401-tests.json','candidate-validation-18402-tests.json')
f=DIR/'validate_candidate_18402.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
