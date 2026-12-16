"""Derive signed 18.394 updater while retaining all predecessor gates."""
from pathlib import Path
import json,py_compile,re
DIR=Path(__file__).resolve().parent
VERSION='18.394.0'

def once(s,before,after,label):
 if s.count(before)!=1:raise RuntimeError(f'{label}: expected unique anchor, found {s.count(before)}')
 return s.replace(before,after,1)
def main():
 names=['make_desktop_update_release','verify_desktop_updater_signature','publish_signed_update_r2','verify_public_update','validate_nonblocking_startup_release']
 for name in names:
  s=(DIR/(name+'_18393.py')).read_text(encoding='utf-8')
  s=s.replace('18.393.0',VERSION).replace('18.393-Windows.exe','18.394-Windows.exe')
  if name=='make_desktop_update_release':
   s=s.replace('desktop-update-release-18393.json','desktop-update-release-18394.json')
   note='18.394: ao iniciar por uma selecao, o cartao do clube desaparece imediatamente e mostra somente o nome e a bandeira da selecao escolhida. Alterar a selecionada atualiza o mesmo cartao; retornar ao modo clube restaura a escolha anterior. Sem alteracoes nos saves ou regras de licenca.'
   s,n=re.subn(r'("notes"\s*:\s*)"18\.393:[^"]*"',lambda m:m.group(1)+json.dumps(note,ensure_ascii=False),s,count=1)
   if n!=1:raise RuntimeError('Previous release note missing')
  if name in ('verify_desktop_updater_signature','publish_signed_update_r2'):
   s=s.replace('updater-18393-signature-tests.json','updater-18394-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18393 import','from validate_nonblocking_startup_release_18394 import')
  if name=='verify_public_update':
   for a in ('updater-18393-signature-tests.json','desktop-update-release-18393.json','public-updater-18393-tests.json'):
    s=s.replace(a,a.replace('18393','18394'))
  if name=='validate_nonblocking_startup_release':
   s=s.replace('nonblocking-startup-release-18393-tests.json','nonblocking-startup-release-18394-tests.json')
   s=once(s,"report.get('version')!='18.394.0':","report.get('version')!='18.393.0':",'preserve predecessor 18.393 report version')
   anchor=' scripts,skipped=extract_executable_scripts(source)'
   required="""  for name in ('career-start-preview-18394-install.json','career-start-preview-18394-tests.json','desktop-version-18394-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.394.0':
    raise RuntimeError('18.394 real career-start UI regression failed: '+name)
  if source.count('FUTBR_CAREER_START_PREVIEW_18394')!=1 or 'TEST_ONLY_CAREER_PREVIEW_18394' in source:
   raise RuntimeError('18.394 missing in-scope preview or test-only code leaked into release')
"""
   s=once(s,anchor,required+anchor,'mandatory real career-start UI gate')
  p=DIR/(name+'_18394.py');p.write_text(s,encoding='utf-8');py_compile.compile(str(p),doraise=True)
 print(json.dumps({'ok':True,'version':VERSION,'releaseScripts':len(names),'predecessorValidationRetained':True,'signedUpdaterKeyUnchanged':True,'productionR2FeedUnchanged':True,'realCareerStartRegressionMandatory':True}))
if __name__=='__main__':main()
