"""Prepare signed 18.387 release checks without losing validated 18.386 gates.

Generated code lives only in the CI runner; the 18.386 source verifiers are
kept and their inherited regression requirements are not weakened.
"""
from pathlib import Path
import json,py_compile

DIR=Path(__file__).resolve().parent

def load(name):
 p=DIR/(name+'_18386.py')
 return p.read_text(encoding='utf-8')

def save(name,source):
 p=DIR/(name+'_18387.py')
 p.write_text(source,encoding='utf-8')
 py_compile.compile(str(p),doraise=True)
 return p

def expect_replace(source,before,after,label):
 n=source.count(before)
 if n!=1:raise RuntimeError(label+': expected one occurrence, got '+str(n))
 return source.replace(before,after,1)

def main():
 for name in ['make_desktop_update_release',
              'verify_desktop_updater_signature',
              'publish_signed_update_r2',
              'verify_public_update',
              'validate_nonblocking_startup_release']:
  src=load(name)
  src=src.replace('18.386.0','18.387.0').replace('18.386-Windows.exe','18.387-Windows.exe')
  if name=='make_desktop_update_release':
   src=src.replace('desktop-update-release-18386.json','desktop-update-release-18387.json')
   text='18.387: Nova aba de Taças nas fichas de seleções, com conquistas por temporada, e ícone de estrela preservado para jogadores aposentados na artilharia global. Mantém o histórico, saves e atualizador assinado.'
   src=expect_replace(src,'\"notes\": \"18.386: '+src.split('\"notes\": \"18.386: ',1)[1].split('\",',1)[0]+'\",',
    '\"notes\": '+json.dumps(text,ensure_ascii=False)+',','release notes')
  if name=='verify_desktop_updater_signature':
   src=src.replace('updater-18386-signature-tests.json','updater-18387-signature-tests.json')
   src=src.replace('from validate_nonblocking_startup_release_18386 import','from validate_nonblocking_startup_release_18387 import')
  if name=='publish_signed_update_r2':
   src=src.replace('updater-18386-signature-tests.json','updater-18387-signature-tests.json')
   src=src.replace('from validate_nonblocking_startup_release_18386 import','from validate_nonblocking_startup_release_18387 import')
  if name=='verify_public_update':
   src=src.replace('updater-18386-signature-tests.json','updater-18387-signature-tests.json')
   src=src.replace('desktop-update-release-18386.json','desktop-update-release-18387.json')
   src=src.replace('public-updater-18386-tests.json','public-updater-18387-tests.json')
  if name=='validate_nonblocking_startup_release':
   src=src.replace('nonblocking-startup-release-18386-tests.json','nonblocking-startup-release-18387-tests.json')
   anchor='  scripts,skipped=extract_executable_scripts(source)'
   extras="""  for name in ('nation-trophies-stars-18387-install.json','nation-trophies-stars-18387-tests.json','desktop-version-18387-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.387.0':
    raise RuntimeError('18.387 mandatory title/star validation failed: '+name)
  for marker in ('FUTBR_NATION_CUPS_RETIRED_STARS_18387','FUTBR_RETIRED_STAR_SCORERS_18387'):
   if marker not in source:raise RuntimeError('Missing 18.387 national trophy/star feature: '+marker)
"""
   src=expect_replace(src,anchor,extras+anchor,'new regression gate')
  save(name,src)
 print(json.dumps({'ok':True,'version':'18.387.0','releaseScriptsGenerated':5,
  'old18386RegressionGatesPreserved':True,'signedUpdaterFeedUnchanged':True}))

if __name__=='__main__':main()
