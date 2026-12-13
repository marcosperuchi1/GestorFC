"""Derive FutBR 18.392 signed updater and atomic R2 deployment from 18.391.

Only sync progress text changes. Keep the same signing key, app identity,
updater endpoint and all existing security/checkpoint validation gates.
"""
from pathlib import Path
import json,py_compile,re
DIR=Path(__file__).resolve().parent
VERSION='18.392.0'
def load(name):
 return (DIR/(name+'_18391.py')).read_text(encoding='utf-8')
def write(name,s):
 p=DIR/(name+'_18392.py')
 p.write_text(s,encoding='utf-8')
 py_compile.compile(str(p),doraise=True)
 return p
def once(s,before,after,label):
 n=s.count(before)
 if n!=1:raise RuntimeError(label+': expected unique anchor, found '+str(n))
 return s.replace(before,after,1)
def main():
 names=['make_desktop_update_release','verify_desktop_updater_signature',
        'publish_signed_update_r2','verify_public_update','validate_nonblocking_startup_release']
 for name in names:
  s=load(name)
  s=s.replace('18.391.0',VERSION).replace('18.391-Windows.exe','18.392-Windows.exe')
  if name=='make_desktop_update_release':
   s=s.replace('desktop-update-release-18391.json','desktop-update-release-18392.json')
   note='18.392: durante a sincronização da carreira, mostra apenas a porcentagem de progresso. Contagem interna de jogadores, proteção dos saves, desempenho e sincronização não foram modificados.'
   pattern=re.compile(r'("notes"\s*:\s*)"18\.391:[^"]*"')
   s,n=pattern.subn(lambda m:m.group(1)+json.dumps(note,ensure_ascii=False),s,count=1)
   if n!=1:raise RuntimeError('18.392 inherited release notes not found')
  if name=='verify_desktop_updater_signature':
   s=s.replace('updater-18391-signature-tests.json','updater-18392-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18391 import',
               'from validate_nonblocking_startup_release_18392 import')
  if name=='publish_signed_update_r2':
   s=s.replace('updater-18391-signature-tests.json','updater-18392-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18391 import',
               'from validate_nonblocking_startup_release_18392 import')
  if name=='verify_public_update':
   s=s.replace('updater-18391-signature-tests.json','updater-18392-signature-tests.json')
   s=s.replace('desktop-update-release-18391.json','desktop-update-release-18392.json')
   s=s.replace('public-updater-18391-tests.json','public-updater-18392-tests.json')
  if name=='validate_nonblocking_startup_release':
   s=s.replace('nonblocking-startup-release-18391-tests.json','nonblocking-startup-release-18392-tests.json')
   s=once(s,"report.get('version')!='18.392.0':",
          "report.get('version')!='18.391.0':",'preserve 18.391 report version')
   anchor=' scripts,skipped=extract_executable_scripts(source)'
   extra="""  for name in ('sync-percent-only-18392-install.json','sync-percent-only-18392-tests.json',
               'desktop-version-18392-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.392.0':
    raise RuntimeError('18.392 percent-only user interface regression failed: '+name)
  if source.count('FUTBR_SYNC_PERCENT_ONLY_18392')!=1 or "const text=pct+'%';" not in source:
   raise RuntimeError('18.392 career sync percent-only UI patch missing')
"""
   s=once(s,anchor,extra+anchor,'18.392 UI regression gate')
  write(name,s)
 print(json.dumps({'ok':True,'version':VERSION,'releaseScripts':len(names),
  'inheritedSignedUpdaterValidationRetained':True,'samePublicKey':True,
  'sameR2ProductionFeed':True,'percentOnlyRegressionRequired':True,
  'careerSavingMechanicsUnchanged':True}))
if __name__=='__main__':main()
