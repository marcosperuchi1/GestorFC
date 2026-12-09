"""Derive 18.389 secure signing/publishing gates from all verified 18.388 steps."""
from pathlib import Path
import json,py_compile,re
DIR=Path(__file__).resolve().parent
VERSION='18.389.0'
def load(name):
 return (DIR/(name+'_18388.py')).read_text(encoding='utf-8')
def write(name,s):
 path=DIR/(name+'_18389.py')
 path.write_text(s,encoding='utf-8')
 py_compile.compile(str(path),doraise=True)
 return path
def once(s,old,new,label):
 if s.count(old)!=1:raise RuntimeError(label+': expected unique anchor, found '+str(s.count(old)))
 return s.replace(old,new,1)
def main():
 names=['make_desktop_update_release','verify_desktop_updater_signature',
        'publish_signed_update_r2','verify_public_update','validate_nonblocking_startup_release']
 for name in names:
  s=load(name)
  s=s.replace('18.388.0','18.389.0').replace('18.388-Windows.exe','18.389-Windows.exe')
  if name=='make_desktop_update_release':
   s=s.replace('desktop-update-release-18388.json','desktop-update-release-18389.json')
   note=('18.389: técnicos da IA só avançam por mérito e campanhas consistentes. '
    'Demissões e resultados ruins limitam propostas a clubes de nível semelhante '
    'ou inferior; gigantes exigem currículo compatível. A ficha mostra os critérios. '
    'Inclui também elencos, Taças e Estatísticas das seleções, técnicos clicáveis '
    'e traduções da versão 18.388. Saves preservados e atualizador assinado.')
   pat=re.compile(r'("notes"\s*:\s*)"18\.388:[^"]*"')
   s,n=pat.subn(lambda m:m.group(1)+json.dumps(note,ensure_ascii=False),s,count=1)
   if n!=1:raise RuntimeError('18.389 inherited release notes not found')
  if name=='verify_desktop_updater_signature':
   s=s.replace('updater-18388-signature-tests.json','updater-18389-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18388 import',
               'from validate_nonblocking_startup_release_18389 import')
  if name=='publish_signed_update_r2':
   s=s.replace('updater-18388-signature-tests.json','updater-18389-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18388 import',
               'from validate_nonblocking_startup_release_18389 import')
  if name=='verify_public_update':
   s=s.replace('updater-18388-signature-tests.json','updater-18389-signature-tests.json')
   s=s.replace('desktop-update-release-18388.json','desktop-update-release-18389.json')
   s=s.replace('public-updater-18388-tests.json','public-updater-18389-tests.json')
  if name=='validate_nonblocking_startup_release':
   s=s.replace('nonblocking-startup-release-18388-tests.json','nonblocking-startup-release-18389-tests.json')
   s=once(s,"report.get('version')!='18.389.0':",
          "report.get('version')!='18.388.0':",'preserve 18.388 inherited reports')
   anchor=' scripts,skipped=extract_executable_scripts(source)'
   extra="""  for name in ('ai-coach-merit-18389-install.json','ai-coach-merit-18389-tests.json','desktop-version-18389-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.389.0':
    raise RuntimeError('18.389 mandatory AI coach market/merit test failed: '+name)
  for marker in ('FUTBR_AI_COACH_MERIT_18389','FUTBR_AI_COACH_MERIT_UI_18389','FUTBR_AI_COACH_MERIT_LOCALES_18389'):
   if marker not in source:raise RuntimeError('18.389 AI coaching merit or translation missing: '+marker)
"""
   s=once(s,anchor,extra+anchor,'18.389 release check append')
  write(name,s)
 print(json.dumps({'ok':True,'version':VERSION,'generatedReleaseChecks':len(names),
  'inherited18_388AndOlderRegressionChecksPreserved':True,
  'updaterPublicKeyUnchanged':True,'atomicR2LatestJsonRemainsLast':True,
  'AIClubManagerMeritMandatory':True}))
if __name__=='__main__':main()
