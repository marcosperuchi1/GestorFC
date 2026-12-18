"""Retain every 18.395 gate, testing the exact final 18.396 packaged HTML."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18395.py').read_text(encoding='utf8')
s=s.replace("VERSION='18.395.0'","VERSION='18.396.0'",1)
old="window.GestorFC.version='18.395.0';window.GestorFC.visualVersion='18.395.0';"
assert s.count(old)==1
s=s.replace(old,old.replace('18.395.0','18.396.0'),1)
anchor=' scripts,skipped=extract_executable_scripts(source)'
assert s.count(anchor)==1
required="""  for name in ('loan-offer-round-18396-install.json','loan-offer-round-18396-tests.json','desktop-version-18396-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.396.0':
    raise RuntimeError('18.396 round-loan offer regression failed: '+name)
  if source.count('FUTBR_LOAN_OFFER_ROUND_18396')!=1 or 'window.__loanRound396=' in source:
   raise RuntimeError('18.396 feature missing or browser fixture leaked')
  report=json.loads((root/'loan-offer-round-18396-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('actualPostRoundHook','originalTransferPriority','offersBeforeNextFrame','readFlagSurvivesPackedReload','noRepeatedSeenOffer','newOffersOnly','acceptRejectThroughRealClicks','decisionDeferredWithoutLoss','manualInbox','settingRespected')):
   raise RuntimeError('18.396 incomplete round offer test')
"""
s=s.replace(anchor,required+anchor,1)
a="for name in ('career-start-preview-18394-tests.json','player-loans-18395-tests.json','player-loans-ui-18395-tests.json'):"
assert s.count(a)==1
s=s.replace(a,a.replace("'player-loans-ui-18395-tests.json'","'player-loans-ui-18395-tests.json','loan-offer-round-18396-tests.json'"))
s=s.replace("'executableScripts':len(scripts),","'executableScripts':len(scripts),'loanOfferRoundPopupVerified':True,",1)
s=s.replace('candidate-validation-18395-tests.json','candidate-validation-18396-tests.json')
f=DIR/'validate_candidate_18396.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
