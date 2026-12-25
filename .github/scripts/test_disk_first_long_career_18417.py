"""Require actual game trips through disk-first return in old full-world test."""
from pathlib import Path
import hashlib,json,sys
import test_long_career_memory_browser_18373 as original
def main():
 root=Path(sys.argv[1]).resolve()
 anchor="    if(m?.kind==='vac-dismissed')"
 assert original.HOOK.count(anchor)==1
 original.HOOK=original.HOOK.replace(anchor,"""    if(m?.kind==='vac-sync-disk-start'||m?.kind==='vac-sync-disk-ready'){
     test.transport.diskReturns??=[];
     test.transport.diskReturns.push({worker:id,kind:m.kind,bytes:JSON.stringify(m).length,hasWorld:!!(m.root||m.rows||m.players||m.state),session:m.session});
    }
"""+anchor,1)
 original.main()
 previous=json.loads((root/'long-career-memory-browser-18373-tests.json').read_text(encoding='utf8'))
 messages=previous['transport'].get('diskReturns',[])
 starts=[m for m in messages if m['kind']=='vac-sync-disk-start']
 ready=[m for m in messages if m['kind']=='vac-sync-disk-ready']
 assert len(starts)>=2 and len(starts)==len(ready),messages
 assert all(not m['hasWorld'] and m['bytes']<8192 for m in messages),messages
 assert sorted((m['worker'],m['session']) for m in starts)==sorted((m['worker'],m['session']) for m in ready)
 assert previous['ok'] and previous['withinMeasuredMemoryBudget'] and previous['actualNamedReloadPreservesCollections']
 report={'ok':True,'version':'18.417.0','actualWorkerDiskReturn':True,'metadataOnly':True,'namedCareersAndHistoryPreserved':True,'withinMeasuredMemoryBudget':True,'completedReturns':len(ready),'sourceSha256':hashlib.sha256((root/'src/index.html').read_text(encoding='utf8').encode()).hexdigest()}
 (root/'disk-first-long-career-18417-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
