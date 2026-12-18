"""Retain all prior validation gates and bind 18.397 checks to packaged HTML."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18396.py').read_text(encoding='utf8')
assert s.count("VERSION='18.396.0'")==1
s=s.replace("VERSION='18.396.0'","VERSION='18.397.0'",1)
old="window.GestorFC.version='18.396.0';window.GestorFC.visualVersion='18.396.0';"
assert s.count(old)==1
s=s.replace(old,old.replace('18.396.0','18.397.0'),1)
anchor=' scripts,skipped=extract_executable_scripts(source)'
assert s.count(anchor)==1
required="""  for name in ('competition-pyramid-18397-install.json','competition-pyramid-18397-tests.json','desktop-version-18397-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.397.0':
    raise RuntimeError('18.397 competition regression failed: '+name)
  if source.count('FUTBR_COMPETITION_PYRAMID_18397')!=1:
   raise RuntimeError('18.397 competition patch missing')
  report=json.loads((root/'competition-pyramid-18397-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('completeCatalogCalendar','actualRoundRobin','exactBrazilGroups','originalIdsPreserved','smallLeagueProgression','closedMlsMovement','legacySingletonAtSeasonSetup','actualNewCalendar','seasonRostersPrebuilt','crestsOffline')):
   raise RuntimeError('18.397 competition validation incomplete')
"""
s=s.replace(anchor,required+anchor,1)
a="for name in ('career-start-preview-18394-tests.json','player-loans-18395-tests.json','player-loans-ui-18395-tests.json','loan-offer-round-18396-tests.json'):"
assert s.count(a)==1
s=s.replace(a,a.replace("'loan-offer-round-18396-tests.json'","'loan-offer-round-18396-tests.json','competition-pyramid-18397-tests.json'"))
s=s.replace("'loanOfferRoundPopupVerified':True,","'loanOfferRoundPopupVerified':True,'competitionPyramidVerified':True,",1)
s=s.replace('candidate-validation-18396-tests.json','candidate-validation-18397-tests.json')
f=DIR/'validate_candidate_18397.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
