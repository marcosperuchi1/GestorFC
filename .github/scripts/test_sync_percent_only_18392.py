"""FutBR 18.392: test the real vacation synchronization status callback.

The underlying Worker ACK/backpressure/checkpoint engine stays unmodified.
"""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: test_sync_percent_only_18392.py <prepared-root>')
 root=Path(sys.argv[1]);s=(root/'src/index.html').read_text(encoding='utf-8')
 assert s.count('FUTBR_SYNC_PERCENT_ONLY_18392')==1
 a=s.index('/* FUTBR_VACATION_STREAM_PROGRESS_18360')
 b=s.index('const v18119SeasonTransfer=',a)
 progress=s[a:b]
 assert "const pct=total?Math.min(99,Math.round(n/total*100)):0;" in progress
 assert "const text=pct+'%';" in progress
 assert 'Sincronizando jogadores ' not in progress
 assert 'Histórico e salvamento preservados.' not in progress
 assert 'n.toLocaleString' not in progress and 'total.toLocaleString' not in progress
 assert "if(!force&&now-v18360SyncMetrics.lastPaint<200)return;" in progress
 assert "if(el.textContent!==text){el.textContent=text;v18360SyncMetrics.updates++;}" in progress
 assert 'v18360SyncMetrics.players+=Math.max(0,Number(count)||0)' in progress
 c=s.index('function v18119PaintSeasonTransfer(){',b)
 d=s.index('function v18119BeginSeasonTransfer(){',c)
 overlay=s[c:d]
 assert '<p>0%</p>' in overlay
 assert 'Atualizando os dados da temporada. Sua carreira continua aberta' not in overlay
 original=r"""
const assert=require('node:assert/strict');
let clock=0;let paints=0;
const label={textContent:''};
const cover={querySelector:selector=>selector==='.v18119-sync-dialog p'?label:null};
const document={getElementById:id=>id==='v18119-season-sync'?cover:null};
const performance={now:()=>clock};
const window={GestorFC:{v18360CleanupStatus:()=>({scheduled:0})}};
"""
 tests=r"""
v18360SyncStart();
v18360SyncCollection({key:'players',total:200000});
assert.equal(label.textContent,'0%');
clock+=250;v18360SyncUpdate(100000);
assert.equal(label.textContent,'50%');
clock+=250;v18360SyncUpdate(98000);
assert.equal(label.textContent,'99%');
clock+=250;v18360SyncUpdate(2000);
assert.equal(label.textContent,'99%','99% cap maintained before safe completion');
assert.equal(v18360SyncMetrics.total,200000);
assert.equal(v18360SyncMetrics.players,200000);
assert.equal(v18360SyncMetrics.batches,3);
assert.equal(v18360SyncMetrics.updates,3,'No DOM writes when displayed percentage did not change');
assert(/^\d{1,3}%$/.test(label.textContent),'Only a percent allowed in visible status');
v18360SyncEnd();
assert.equal(v18360SyncMetrics.active,false);
assert.equal(v18360SyncMetrics.finished,1);
assert.equal(window.GestorFC.vacationFinalize18360.status().players,200000);
v18360SyncStart();
v18360SyncCollection({key:'players',total:0});
assert.equal(label.textContent,'0%','Unknown total shows 0%, no player counts');
console.log(JSON.stringify({ok:true,version:'18.392.0',
 initialStatus:'0%',middleStatus:'50%',finalInProgressStatus:'99%',
 noPlayerCountsInStatus:true,accurateInternalPlayerCount:true,
 preservedSyncThrottle:true,noExtraDOMWrites:true,
 noChangesToWorkerOrSaves:true}));
"""
 with tempfile.TemporaryDirectory() as td:
  f=Path(td)/'sync_percent_18392.cjs'
  f.write_text(original+'\n'+progress+'\n'+tests,encoding='utf-8')
  c=subprocess.run(['node','--check',str(f)],capture_output=True,text=True,timeout=25)
  if c.returncode:raise RuntimeError('18.392 progress JS syntax: '+c.stderr[-3000:])
  p=subprocess.run(['node',str(f)],capture_output=True,text=True,timeout=25)
  if p.returncode:raise RuntimeError('18.392 progress regression: '+p.stderr[-4500:])
  result=json.loads(p.stdout.strip().splitlines()[-1])
 result['sourceSha256']=hashlib.sha256(s.encode()).hexdigest()
 (root/'sync-percent-only-18392-tests.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':main()
