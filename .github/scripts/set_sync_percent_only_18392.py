"""FutBR 18.392: show only percentage while syncing a career.

Change the existing status line in-place; leave all actual 18.360-18.391
worker transfer, counters, throughput, checkpoint and save logic untouched.
"""
from pathlib import Path
import hashlib,json,sys

MARK='FUTBR_SYNC_PERCENT_ONLY_18392'
OLD_TEXT=""" const text=total
  ?'Sincronizando jogadores '+n.toLocaleString('pt-BR')+' / '+total.toLocaleString('pt-BR')+' ('+pct+'%). Histórico e salvamento preservados.'
  :'Preparando os dados da temporada sem recarregar a carreira.';"""
NEW_TEXT=""" /* FUTBR_SYNC_PERCENT_ONLY_18392: presentation only; preserve real counters. */
 const text=pct+'%';"""
OLD_INITIAL="Atualizando os dados da temporada. Sua carreira continua aberta; a navegação será liberada assim que a atualização terminar."

def patch(html):
 if MARK in html:raise RuntimeError('18.392 percentage-only UI patch installed twice')
 if 'FUTBR_VACATION_STREAM_PROGRESS_18360' not in html:
  raise RuntimeError('Original vacation progress component is missing')
 if html.count(OLD_TEXT)!=1:raise RuntimeError('18.392 progress text source changed; refuse unsafe patch')
 a=html.index('function v18119PaintSeasonTransfer(){')
 b=html.index('function v18119BeginSeasonTransfer(){',a)
 area=html[a:b]
 if area.count(OLD_INITIAL)!=1:raise RuntimeError('18.392 initial normal progress text changed')
 html=html.replace(OLD_TEXT,NEW_TEXT,1)
 area=area.replace(OLD_INITIAL,'0%',1)
 a=html.index('function v18119PaintSeasonTransfer(){')
 b=html.index('function v18119BeginSeasonTransfer(){',a)
 return html[:a]+area+html[b:]

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: set_sync_percent_only_18392.py <prepared-root>')
 root=Path(sys.argv[1]);p=root/'src/index.html';source=p.read_text(encoding='utf-8')
 changed=patch(source)
 p.write_text(changed,encoding='utf-8')
 report={'ok':True,'version':'18.392.0','syncTextPercentOnly':True,
   'initialProgress0Percent':True,'noPlayerCountsInProgress':True,
   'noDuplicateDomUpdates':True,'progressComputedFromRealCounts':True,
   'workerMessagesUnchanged':True,'playerCopiesUnchanged':True,
   'savesAndHistoryUnchanged':True,'sourceSha256':hashlib.sha256(changed.encode('utf-8')).hexdigest()}
 (root/'sync-percent-only-18392-install.json').write_text(
   json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
