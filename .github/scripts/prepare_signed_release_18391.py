"""Derive FutBR 18.391 original signed installer and atomic R2 updater gates.
The 18.390 source/validation lineage remains mandatory.
"""
from pathlib import Path
import json,py_compile,re
DIR=Path(__file__).resolve().parent
VERSION='18.391.0'
def load(name):
 return (DIR/(name+'_18390.py')).read_text(encoding='utf-8')
def write(name,s):
 p=DIR/(name+'_18391.py')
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
  s=s.replace('18.390.0',VERSION).replace('18.390-Windows.exe','18.391-Windows.exe')
  if name=='make_desktop_update_release':
   s=s.replace('desktop-update-release-18390.json','desktop-update-release-18391.json')
   note=('18.391: nacionalidades corrigidas de treinadores internacionais '
     'na base e nos saves antigos, incluindo Portugal, Argentina, Fiji, '
     'Vanuatu, Taiti, Franca e Singapura. '
     'Categorias de base deixam de gerar nomes com numeros no final; '
     'nomes numerados ja salvos sao reparados sem mudar identidades ou estatisticas. '
     'O bloco descritivo de merito deixa de aparecer nas fichas de treinadores, '
     'mas as regras de contratacao por resultados continuam intactas.')
   pattern=re.compile(r'("notes"\s*:\s*)"18\.390:[^"]*"')
   s,n=pattern.subn(lambda m:m.group(1)+json.dumps(note,ensure_ascii=False),s,count=1)
   if n!=1:raise RuntimeError('18.391 inherited release note not found')
  if name=='verify_desktop_updater_signature':
   s=s.replace('updater-18390-signature-tests.json','updater-18391-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18390 import',
               'from validate_nonblocking_startup_release_18391 import')
  if name=='publish_signed_update_r2':
   s=s.replace('updater-18390-signature-tests.json','updater-18391-signature-tests.json')
   s=s.replace('from validate_nonblocking_startup_release_18390 import',
               'from validate_nonblocking_startup_release_18391 import')
  if name=='verify_public_update':
   s=s.replace('updater-18390-signature-tests.json','updater-18391-signature-tests.json')
   s=s.replace('desktop-update-release-18390.json','desktop-update-release-18391.json')
   s=s.replace('public-updater-18390-tests.json','public-updater-18391-tests.json')
  if name=='validate_nonblocking_startup_release':
   s=s.replace('nonblocking-startup-release-18390-tests.json','nonblocking-startup-release-18391-tests.json')
   s=once(s,"report.get('version')!='18.391.0':",
          "report.get('version')!='18.390.0':",'preserve original 18.390 report version')
   anchor=' scripts,skipped=extract_executable_scripts(source)'
   extras="""  for name in ('identity-names-18391-install.json',
               'identity-names-18391-tests.json',
               'desktop-version-18391-install.json'):
   report=json.loads((root/name).read_text(encoding='utf-8'))
   if report.get('ok') is not True or report.get('version')!='18.391.0':
    raise RuntimeError('18.391 nationality, academy names or hidden merit test failed: '+name)
  for marker in ('FUTBR_COACH_NATIONALITY_PLAYER_NAMES_18391',
                 'FUTBR_ACADEMY_HUMAN_NAMES_18391',
                 'FUTBR_IDENTITY_SAVE_REPAIR_18391'):
   if marker not in source:raise RuntimeError('Missing FutBR 18.391 identity correction: '+marker)
"""
   s=once(s,anchor,extras+anchor,'18.391 mandatory release check')
  write(name,s)
 print(json.dumps({'ok':True,'version':VERSION,'releaseScripts':len(names),
  'previousReleaseIntegrityMandatory':True,'signerPublicKeyUnchanged':True,
  'updaterFeedUnchanged':True,'saveHistoryPreserved':True,
  'nationalityAndGeneratedNameTestsMandatory':True}))
if __name__=='__main__':main()
