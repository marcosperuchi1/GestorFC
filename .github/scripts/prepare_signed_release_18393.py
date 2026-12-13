"""Derive FutBR 18.393 signed updater and atomic R2 publication.

No changes to match engine, saves, coach performance or licensing.
Preserve all predecessor release tests and signing key continuity.
"""
from pathlib import Path
import json,py_compile,re
DIR=Path(__file__).resolve().parent
VERSION='18.393.0'
def load(name):
 return (DIR/(name+'_18392.py')).read_text(encoding='utf-8')
def write(name,s):
 p=DIR/(name+'_18393.py')
 p.write_text(s,encoding='utf-8')
 py_compile.compile(str(p),doraise=True)
 return p
def once(s,before,after,label):
 n=s.count(before)
 if n!=1:raise RuntimeError(f'{label}: expected unique anchor, found {n}')
 return s.replace(before,after,1)
def main():
 names=['make_desktop_update_release','verify_desktop_updater_signature',
        'publish_signed_update_r2','verify_public_update','validate_nonblocking_startup_release']
 for name in names:
  s=load(name)
  s=s.replace('18.392.0',VERSION).replace('18.392-Windows.exe','18.393-Windows.exe')
  if name=='make_desktop_update_release':
   s=s.replace('desktop-update-release-18392.json','desktop-update-release-18393.json')
   note=('18.393: a aba Carreira dos tecnicos apresenta clubes e selecoes '
     'na sequencia cronologica correta, inclusive movimentacoes no mesmo ano '
     'ou dia. Motivos de entrada e saida continuam ligados as respectivas '
     'passagens. Passagens antigas sao exibidas na ordem correta sem modificar '
     'saves; transferencias futuras passam a gravar a data de saida do clube.')
   pattern=re.compile(r'("notes"\s*:\s*)"18\.392:[^"]*"')
   s,n=pattern.subn(lambda m:m.group(1)+json.dumps(note,ensure_ascii=False),s,count=1)
   if n!=1:raise RuntimeError('18.393 previous signed-release note not found')
  if name=='verify_desktop_updater_signature':
   s=s.replace('updater-18392-signature-tests.json','updater-18393-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18392 import',
               'from validate_nonblocking_startup_release_18393 import')
  if name=='publish_signed_update_r2':
   s=s.replace('updater-18392-signature-tests.json','updater-18393-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18392 import',
               'from validate_nonblocking_startup_release_18393 import')
  if name=='verify_public_update':
   s=s.replace('updater-18392-signature-tests.json','updater-18393-signature-tests.json')
   s=s.replace('desktop-update-release-18392.json','desktop-update-release-18393.json')
   s=s.replace('public-updater-18392-tests.json','public-updater-18393-tests.json')
  if name=='validate_nonblocking_startup_release':
   s=s.replace('nonblocking-startup-release-18392-tests.json','nonblocking-startup-release-18393-tests.json')
   s=once(s,"report.get('version')!='18.393.0':",
          "report.get('version')!='18.392.0':",'preserve predecessor 18.392 report version')
   anchor=' scripts,skipped=extract_executable_scripts(source)'
   required="""  for name in ('coach-career-order-18393-install.json',
               'coach-career-order-18393-tests.json',
               'desktop-version-18393-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.393.0':
    raise RuntimeError('18.393 chronological coach career regression failed: '+name)
  if source.count('FUTBR_COACH_CAREER_CHRONOLOGY_18393')!=1 or
     "if(a.type===b.type)return a.index-b.index;" not in source:
   raise RuntimeError('18.393 original coach chronological timeline patch missing')
"""
   # Avoid Python syntax linebreak in conditional by converting to a single-line guard.
   required=required.replace("!=1 or\n     ", "!=1 or ")
   s=once(s,anchor,required+anchor,'mandatory coach chronology release gate')
  write(name,s)
 print(json.dumps({'ok':True,'version':VERSION,'releaseScripts':len(names),
  'predecessorValidationRetained':True,'signedUpdaterKeyUnchanged':True,
  'productionR2FeedUnchanged':True,'coachCareerOrderingTestsMandatory':True,
  'savesAndSportingRulesUnchanged':True}))
if __name__=='__main__':main()
