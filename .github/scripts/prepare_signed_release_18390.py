"""Derive secure 18.390 Windows updater and R2 gates from validated 18.389.

Keeps all historical release regression gates, public-key continuity and
the original production update endpoint; never publish before verification.
"""
from pathlib import Path
import json,py_compile,re
DIR=Path(__file__).resolve().parent
VERSION='18.390.0'
def load(name):
 return (DIR/(name+'_18389.py')).read_text(encoding='utf-8')
def write(name,s):
 p=DIR/(name+'_18390.py')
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
  s=s.replace('18.389.0',VERSION).replace('18.389-Windows.exe','18.390-Windows.exe')
  if name=='make_desktop_update_release':
   s=s.replace('desktop-update-release-18389.json','desktop-update-release-18390.json')
   note=('18.390: reposição imediata de técnicos após convocações para seleções, '
     'com promoções por mérito, efeito em cadeia e interinos somente quando '
     'necessário. Recupera gols de partidas antigas com placares preservados, '
     'mantém contagem futura sem duplicações, amplia o quadro de elenco com '
     'rolagem interna e mostra a bandeira da nacionalidade do treinador. '
     'Preserva saves e histórico e mantém o atualizador assinado.')
   pattern=re.compile(r'("notes"\s*:\s*)"18\.389:[^"]*"')
   s,n=pattern.subn(lambda m:m.group(1)+json.dumps(note,ensure_ascii=False),s,count=1)
   if n!=1:raise RuntimeError('18.390 inherited release note not found')
  if name=='verify_desktop_updater_signature':
   s=s.replace('updater-18389-signature-tests.json','updater-18390-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18389 import',
               'from validate_nonblocking_startup_release_18390 import')
  if name=='publish_signed_update_r2':
   s=s.replace('updater-18389-signature-tests.json','updater-18390-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18389 import',
               'from validate_nonblocking_startup_release_18390 import')
  if name=='verify_public_update':
   s=s.replace('updater-18389-signature-tests.json','updater-18390-signature-tests.json')
   s=s.replace('desktop-update-release-18389.json','desktop-update-release-18390.json')
   s=s.replace('public-updater-18389-tests.json','public-updater-18390-tests.json')
  if name=='validate_nonblocking_startup_release':
   s=s.replace('nonblocking-startup-release-18389-tests.json','nonblocking-startup-release-18390-tests.json')
   s=once(s,"report.get('version')!='18.390.0':",
          "report.get('version')!='18.389.0':",'inherited 18.389 reports must retain previous version')
   anchor=' scripts,skipped=extract_executable_scripts(source)'
   extras="""  for name in ('national-coach-vacancies-18390-install.json','national-coach-vacancies-18390-tests.json',
               'national-goals-layout-18390-install.json','national-goals-layout-18390-tests.json',
               'desktop-version-18390-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.390.0':
    raise RuntimeError('18.390 national club succession, scores or layout test failed: '+name)
  for marker in ('FUTBR_NATIONAL_COACH_VACANCIES_18390','FUTBR_NATIONAL_COACH_CHAIN_UI_18390','FUTBR_NATIONAL_GOALS_LAYOUT_18390'):
   if marker not in source:raise RuntimeError('Missing 18.390 club succession / goals and UI fix: '+marker)
"""
   s=once(s,anchor,extras+anchor,'18.390 mandatory release test append')
  write(name,s)
 print(json.dumps({'ok':True,'version':VERSION,'generatedReleaseScripts':len(names),
  'inherited18389AndEarlierSecurityGates':True,'signedUpdaterPublicKeyUnchanged':True,
  'atomicR2FeedPublicationRetained':True,'nationalSuccessionsMandatory':True,
  'nationalGoalsAndFlagMandatory':True}))
if __name__=='__main__':main()
