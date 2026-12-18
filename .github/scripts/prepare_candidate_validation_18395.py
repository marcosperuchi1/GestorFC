"""Derive candidate-only validation from the entire 18.394 report gate."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_nonblocking_startup_release_18394.py').read_text(encoding='utf8')
s=s.replace("VERSION='18.394.0'","VERSION='18.395.0'",1)
old="window.GestorFC.version='18.394.0';window.GestorFC.visualVersion='18.394.0';"
assert s.count(old)==1
s=s.replace(old,old.replace('18.394.0','18.395.0'),1)
anchor=' scripts,skipped=extract_executable_scripts(source)'
assert s.count(anchor)==1
required="""  for name in ('player-loans-18395-install.json','player-loans-18395-tests.json','player-loans-ui-18395-tests.json','desktop-version-18395-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.395.0':
    raise RuntimeError('18.395 loans regression failed: '+name)
  if source.count('FUTBR_PLAYER_LOANS_18395')!=1 or source.count('FUTBR_PLAYER_LOANS_UI_18395')!=1 or 'window.__loanUI18395=' in source:
   raise RuntimeError('18.395 feature missing or test hook leaked')
  for name,fields in (('player-loans-18395-tests.json',('originalEngineExecuted','salarySplitExact','packedLoanData','noDuplicateOrLostPlayer','automaticReturnAndDismissedManager','offerAcceptReject','borrowFromAI')),
                      ('player-loans-ui-18395-tests.json',('originalClickDispatch','listingAcceptance','borrowing','activeManagerRendered'))):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if not all(report.get(k) is True for k in fields):raise RuntimeError('Loan behavior gate failed: '+name)
"""
s=s.replace(anchor,required+anchor,1)
s=s.replace('nonblocking-startup-release-18394-tests.json','candidate-validation-18395-tests.json')
f=DIR/'validate_candidate_18395.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
