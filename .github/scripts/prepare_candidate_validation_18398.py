"""Bind 18.398 engine/browser and visual regressions to the final signed HTML."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18397.py').read_text(encoding='utf8')
assert s.count("VERSION='18.397.0'")==1
s=s.replace("VERSION='18.397.0'","VERSION='18.398.0'",1)
old="window.GestorFC.version='18.397.0';window.GestorFC.visualVersion='18.397.0';"
assert s.count(old)==1
s=s.replace(old,old.replace('18.397.0','18.398.0'),1)
anchor=' scripts,skipped=extract_executable_scripts(source)'
assert s.count(anchor)==1
required="""  for name in ('club-visuals-loan-vacation-18398-install.json','club-visuals-loan-vacation-18398-tests.json','desktop-version-18398-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.398.0':
    raise RuntimeError('18.398 regression failed: '+name)
  for marker in ('FUTBR_CLUB_VISUALS_LOAN_VACATION_18398','FUTBR_CLUB_VISUALS_LOAN_VACATION_UI_18398'):
   if source.count(marker)!=1:raise RuntimeError('Missing 18.398 patch '+marker)
  report=json.loads((root/'club-visuals-loan-vacation-18398-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('actualVacationEngine','affordabilityBoundary','prunesInsolvent','acceptValidRemaining','seenDoesNotInterrupt','settingsRespected','syncAndAsync','dismissalPreserved','all60Palettes','legacyPaletteRepair','manualOverridesPreserved','all60OfflineCrestsDecoded','actualReturnHook','onlyAfterFullReturn','staleCardRemovedOnClick','validOfferAcceptedThroughRealClick','seenPersisted','workerStopConditionVerified')) or report.get('transparentCrests')!=38:
   raise RuntimeError('18.398 visual and vacation regression incomplete')
"""
s=s.replace(anchor,required+anchor,1)
a="'loan-offer-round-18396-tests.json','competition-pyramid-18397-tests.json'):"
assert s.count(a)==1
s=s.replace(a,a.replace("'competition-pyramid-18397-tests.json'","'competition-pyramid-18397-tests.json','club-visuals-loan-vacation-18398-tests.json'"))
assert s.count("'competitionPyramidVerified':True,")==1
s=s.replace("'competitionPyramidVerified':True,","'competitionPyramidVerified':True,'clubVisualAndLoanVacationVerified':True,",1)
s=s.replace('candidate-validation-18397-tests.json','candidate-validation-18398-tests.json')
f=DIR/'validate_candidate_18398.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
