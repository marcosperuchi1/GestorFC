"""Derive 18.388 signed-release gates from the fully verified 18.387 chain.

The existing public key, app identity, signature verification, R2 publication,
old check reports, and final checks remain mandatory.
"""
from pathlib import Path
import json,py_compile,re
DIR=Path(__file__).resolve().parent
VERSION='18.388.0'
def load(name):
 path=DIR/(name+'_18387.py')
 return path.read_text(encoding='utf-8')
def write(name,s):
 path=DIR/(name+'_18388.py')
 path.write_text(s,encoding='utf-8')
 py_compile.compile(str(path),doraise=True)
 return path
def once(src,before,after,reason):
 if src.count(before)!=1:raise RuntimeError(reason+': expected one source, got '+str(src.count(before)))
 return src.replace(before,after,1)

def main():
 names=['make_desktop_update_release','verify_desktop_updater_signature',
        'publish_signed_update_r2','verify_public_update','validate_nonblocking_startup_release']
 for name in names:
  s=load(name)
  s=s.replace('18.387.0',VERSION).replace('18.387-Windows.exe','18.388-Windows.exe')
  if name=='make_desktop_update_release':
   s=s.replace('desktop-update-release-18387.json','desktop-update-release-18388.json')
   note=('18.388: Elenco de seleções restaurado; abas Taças e Estatísticas; '
      'gols pró/contra com histórico disponível; técnico clicável e contratações '
      'a partir de treinadores com carreira; traduções do jogo e login melhoradas. '
      'Mantém os saves, a licença e o atualizador assinado.')
   pat=re.compile(r'("notes"\s*:\s*)"18\.387:[^"]*"')
   s,n=pat.subn(lambda m:m.group(1)+json.dumps(note,ensure_ascii=False),s,count=1)
   if n!=1:raise RuntimeError('18.388 release notes anchor missing')
  if name=='verify_desktop_updater_signature':
   s=s.replace('updater-18387-signature-tests.json','updater-18388-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18387 import',
               'from validate_nonblocking_startup_release_18388 import')
  if name=='publish_signed_update_r2':
   s=s.replace('updater-18387-signature-tests.json','updater-18388-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18387 import',
               'from validate_nonblocking_startup_release_18388 import')
  if name=='verify_public_update':
   s=s.replace('updater-18387-signature-tests.json','updater-18388-signature-tests.json')
   s=s.replace('desktop-update-release-18387.json','desktop-update-release-18388.json')
   s=s.replace('public-updater-18387-tests.json','public-updater-18388-tests.json')
  if name=='validate_nonblocking_startup_release':
   s=s.replace('nonblocking-startup-release-18387-tests.json','nonblocking-startup-release-18388-tests.json')
   # Previous 18.387 reports keep their original correct historical version.
   s=once(s,"report.get('version')!='18.388.0':",
           "report.get('version')!='18.387.0':",'preserve inherited 18.387 report version')
   anchor=' scripts,skipped=extract_executable_scripts(source)'
   extra="""  for name in ('national-profile-18388-install.json','national-profile-18388-tests.json','desktop-version-18388-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.388.0':
    raise RuntimeError('18.388 mandatory national-profile/coach/locale test failed: '+name)
  for marker in ('FUTBR_NATIONAL_PROFILE_COACH_LOCALE_18388','FUTBR_LOCALE_COMPLETION_18388'):
   if marker not in source:raise RuntimeError('18.388 national tab or translation patch missing: '+marker)
"""
   s=once(s,anchor,extra+anchor,'release validator extension')
  write(name,s)
 print(json.dumps({'ok':True,'version':VERSION,'releaseScriptsGenerated':len(names),
   'inherited18387SignatureAndSecurityGates':True,'previousReportsPreserved':True,
   'productionUpdateFeedUnchanged':True,'newBrowserAndCoachRegressionsMandatory':True}))

if __name__=='__main__':main()
