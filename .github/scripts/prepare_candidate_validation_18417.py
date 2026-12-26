"""Validate disk-first checkpoint and sale offer behavior beside all inherited gates."""
from pathlib import Path
import py_compile
DIR=Path(__file__).resolve().parent
s=(DIR/'validate_candidate_18416.py').read_text(encoding='utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
replace("VERSION='18.416.0'","VERSION='18.417.0'")
old="window.GestorFC.version='18.416.0';window.GestorFC.visualVersion='18.416.0';"
replace(old,old.replace('18.416.0','18.417.0'))
anchor=' scripts,skipped=extract_executable_scripts(source)'
required="  for name in ('disk-first-return-18417-install.json','permanent-sale-offers-18417-install.json','desktop-version-18417-install.json'):\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.417.0':raise RuntimeError('18.417 install missing: '+name)\n  for marker in ('FUTBR_DISK_FIRST_RETURN_18417','FUTBR_PERMANENT_SALE_OFFERS_18417'):\n   if marker not in source:raise RuntimeError('18.417 source missing: '+marker)\n  for name,fields in {'disk-first-return-18417-tests.json': ('allFieldsAndHistoryPreserved', 'metadataOnlyReturn', 'boundedWrites', 'atomicPreviousCheckpoint', 'actualArchiveDecoder', 'previousSavePreservedOnIoFailure', 'hashReuse', 'workerGraphReleased'), 'permanent-sale-offers-18417-tests.json': ('eligibleBuyerOffers', 'noForcedSale', 'duplicatePrevention', 'vacationPause', 'seenOffersDoNotPause', 'insolventOffersRemoved', 'noOffersFromBrokeClubs', 'unlistingRemovesOffers'), 'disk-player-reuse-18417-tests.json': ('realCodec', 'byteAndRowBoundsAligned', 'completeDataPreserved', 'changedShardPersisted', 'previousCheckpointPreserved'), 'disk-first-long-career-18417-tests.json': ('actualWorkerDiskReturn', 'metadataOnly', 'namedCareersAndHistoryPreserved', 'withinMeasuredMemoryBudget')}.items():\n   report=json.loads((root/name).read_text(encoding='utf8'))\n   if report.get('ok') is not True or report.get('version')!='18.417.0' or not all(report.get(x) is True for x in fields):raise RuntimeError('18.417 regression failed: '+name)\n  report=json.loads((root/'disk-first-return-18417-tests.json').read_text(encoding='utf8'))\n  if report.get('players')!=225343:raise RuntimeError('18.417 full-sized checkpoint regression incomplete')\n"
replace(anchor,required+anchor)
replace("'sync-recovery-18416-tests.json'):", "'sync-recovery-18416-tests.json','disk-first-return-18417-tests.json','permanent-sale-offers-18417-tests.json','disk-player-reuse-18417-tests.json','disk-first-long-career-18417-tests.json'):")
replace("'syncRecoveryVerified':True,","'syncRecoveryVerified':True,'diskFirstReturnVerified':True,'permanentSaleOffersVerified':True,'actualDiskReturnVerified':True,")
replace('candidate-validation-18416-tests.json','candidate-validation-18417-tests.json')
f=DIR/'validate_candidate_18417.py';f.write_text(s,encoding='utf8');py_compile.compile(str(f),doraise=True)
