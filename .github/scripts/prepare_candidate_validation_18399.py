"""Require 18.399 catalog/engine validation in addition to the inherited release gates."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18398.py').read_text(encoding='utf8')
assert s.count("VERSION='18.398.0'")==1
s=s.replace("VERSION='18.398.0'","VERSION='18.399.0'",1)
old="window.GestorFC.version='18.398.0';window.GestorFC.visualVersion='18.398.0';"
assert s.count(old)==1
s=s.replace(old,old.replace('18.398.0','18.399.0'),1)
anchor=' scripts,skipped=extract_executable_scripts(source)'
assert s.count(anchor)==1
required="""  for name in ('club-identity-18399-install.json','club-identity-18399-tests.json','desktop-version-18399-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.399.0':
    raise RuntimeError('18.399 regression failed: '+name)
  if source.count('FUTBR_CLUB_IDENTITY_18399')!=1:raise RuntimeError('Missing 18.399 catalog audit patch')
  report=json.loads((root/'club-identity-18399-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('realCalendarExecuted','noArchivedFixtures','exactFirstTierMembership','oldSaveCountsAccepted','closedMlsPreserved','promotionCounts','allIdsPreserved','explicitReviewedPairs','noNewFabricatedClubs','existingRosterReused','untouchedRosterBinary','unresolvedIdentityPairsPreserved')) or report.get('activeClubs')!=5532 or report.get('duplicates')!=139 or report.get('nonclubs')!=6:
   raise RuntimeError('18.399 international catalog regression incomplete')
"""
s=s.replace(anchor,required+anchor,1)
a="'competition-pyramid-18397-tests.json','club-visuals-loan-vacation-18398-tests.json'):"
assert s.count(a)==1
s=s.replace(a,a.replace("'club-visuals-loan-vacation-18398-tests.json'","'club-visuals-loan-vacation-18398-tests.json','club-identity-18399-tests.json'"))
assert s.count("'clubVisualAndLoanVacationVerified':True,")==1
s=s.replace("'clubVisualAndLoanVacationVerified':True,","'clubVisualAndLoanVacationVerified':True,'clubIdentityAuditVerified':True,",1)
s=s.replace('candidate-validation-18398-tests.json','candidate-validation-18399-tests.json')
f=DIR/'validate_candidate_18399.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
