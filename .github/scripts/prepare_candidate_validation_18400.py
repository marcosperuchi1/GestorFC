"""Require club update and league audit on the final packaged source."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18399.py').read_text(encoding='utf8')
assert s.count("VERSION='18.399.0'")==1
s=s.replace("VERSION='18.399.0'","VERSION='18.400.0'",1)
old="window.GestorFC.version='18.399.0';window.GestorFC.visualVersion='18.399.0';"
assert s.count(old)==1
s=s.replace(old,old.replace('18.399.0','18.400.0'),1)
anchor=' scripts,skipped=extract_executable_scripts(source)'
assert s.count(anchor)==1
required="""  for name in ('club-update-18400-install.json','club-update-18400-tests.json','desktop-version-18400-install.json'):
   report=json.loads((root/name).read_text(encoding='utf8'))
   if report.get('ok') is not True or report.get('version')!='18.400.0':
    raise RuntimeError('18.400 regression failed: '+name)
  if source.count('FUTBR_CLUB_UPDATE_18400')!=1:raise RuntimeError('Missing 18.400 club update patch')
  report=json.loads((root/'club-update-18400-tests.json').read_text(encoding='utf8'))
  if not all(report.get(x) is True for x in ('calendarExecuted','exactArgentinaVenezuela','sameSaveCalendarLimit','firstTierMovementQuotas','alternateLanguageVerified','playerFailureIndependent','actualSingleClubButton','forcedFreshNetwork','coachMovedExistingIdentity','nationalityCorrected','actualIndexedDBTransaction','actualReloadPreserved','undoPreserved','playersUnmodified','partialNotSuccess','repeatIdempotent','forgedOfficialRejected','realBundledBase','officialExpiry','offlineCoachTransfer','playerDataPreserved','idempotent','forgedObservationRejected')):
   raise RuntimeError('18.400 club update regression incomplete')
"""
s=s.replace(anchor,required+anchor,1)
a="'club-identity-18399-tests.json'):"
assert s.count(a)==1
s=s.replace(a,"'club-identity-18399-tests.json','club-update-18400-tests.json'):")
assert s.count("'clubIdentityAuditVerified':True,")==1
s=s.replace("'clubIdentityAuditVerified':True,","'clubIdentityAuditVerified':True,'clubUpdateVerified':True,",1)
s=s.replace('candidate-validation-18399-tests.json','candidate-validation-18400-tests.json')
f=DIR/'validate_candidate_18400.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
