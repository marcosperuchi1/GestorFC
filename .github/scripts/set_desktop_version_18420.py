"""Version 18.420 signed-updater bridge; preserve the verified 18.386 signer."""
from __future__ import annotations
import base64,json,os,re,sys
from pathlib import Path

VERSION='18.420.0'
def signer_id(encoded):
 source=base64.b64decode(encoded.strip(),validate=True).decode('utf-8')
 lines=[x.strip() for x in source.splitlines() if re.fullmatch(r'RW[A-Za-z0-9+/=]+',x.strip())]
 if len(lines)!=1:raise RuntimeError('Expected one original Minisign public key')
 decoded=base64.b64decode(lines[0],validate=True)
 if len(decoded)!=42:raise RuntimeError('Malformed Minisign public key')
 return decoded[2:10]

def set_runtime_version(html):
 # The original bridge is inside the main game script. Some older metadata
 # scripts which run later still assign their historical version number.
 # Capture the intended build there, then restore it at the end of the final
 # existing executable script. No extra script tag is introduced.
 old="window.GestorFC.version='18.419.0';window.GestorFC.visualVersion='18.419.0';"
 new="window.GestorFC.version='18.420.0';window.GestorFC.visualVersion='18.420.0';"
 if html.count(old)!=1:raise RuntimeError('Expected updater version bridge once')
 html=html.replace(old,new+"document.documentElement.dataset.futbrBuildEdition=window.GestorFC.version;",1)
 matches=list(re.finditer(r'<script\b([^>]*)>(.*?)</script\s*>',html,re.IGNORECASE|re.DOTALL))
 executable=[]
 for m in matches:
  attrs=m.group(1)
  if re.search(r'\bsrc\s*=',attrs,re.I):continue
  t=re.search(r'\btype\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))',attrs,re.I)
  typ=next((v for v in t.groups() if v is not None),'').lower() if t else ''
  if typ in ('','text/javascript','application/javascript','text/ecmascript','application/ecmascript'):executable.append(m)
 if not executable:raise RuntimeError('No final executable script for runtime version')
 last=executable[-1]
 if last.end(2)<html.index(new):raise RuntimeError('Final runtime script unexpectedly precedes updater bridge')
 restore=r"""
;(()=>{
 const edition=document.documentElement.dataset.futbrBuildEdition;
 if(!edition)return;
 const restoreEdition=()=>{if(window.GestorFC){window.GestorFC.version=edition;window.GestorFC.visualVersion=edition;}};
 restoreEdition();
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',restoreEdition,{once:true});
 window.addEventListener('load',restoreEdition,{once:true});
})();
"""
 return html[:last.end(2)]+restore+html[last.end(2):]

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: set_desktop_version_18420.py <prepared-project>')
 root=Path(sys.argv[1]).resolve()
 cfgfile=root/'src-tauri/tauri.conf.json'
 cfg=json.loads(cfgfile.read_text(encoding='utf-8-sig'))
 if cfg.get('version')!='18.419.0':
  raise RuntimeError('Expected verified 18.419 installer source')
 if cfg.get('identifier')!='com.futbrmanager.desktop':raise RuntimeError('Native app data identity changed')
 pub=os.environ.get('FUTBR_UPDATER_PUBLIC_KEY','').strip()
 if not pub:raise RuntimeError('Derived signer public key missing')
 updater=cfg.get('plugins',{}).get('updater',{})
 if signer_id(pub)!=signer_id(updater.get('pubkey','')):
  raise RuntimeError('Updater public key mismatch')
 if updater.get('endpoints')!=['https://download.futbrmanager.com.br/updates/latest.json']:
  raise RuntimeError('Cannot change production update feed')
 if cfg.get('bundle',{}).get('createUpdaterArtifacts') is not True:
  raise RuntimeError('Signed Windows updater artifact required')
 src=root/'src/index.html'
 html=src.read_text(encoding='utf-8')
 for mark in ('FUTBR_LATERALS_18420','FUTBR_ROSTER_PERSISTENCE_18420_CORE','FUTBR_ROSTER_PERSISTENCE_18420_UI','FUTBR_MANUAL_TRANSFERS_18419_CORE','FUTBR_MANUAL_TRANSFERS_18419_UI','FUTBR_REAL_PLAYER_ROSTER_UPDATES_18418','FUTBR_DISK_FIRST_RETURN_18417','FUTBR_PERMANENT_SALE_OFFERS_18417','FUTBR_SYNC_RECOVERY_18416','FUTBR_BADGES_WORLD_CUP_18415','FUTBR_CLUB_ROSTERS_CRESTS_18414','FUTBR_NORTHWEST_EUROPE_18413','FUTBR_PORTUGAL_TURKEY_18412','FUTBR_GROUP_PROGRESS_18411','FUTBR_EUROPE_STANDINGS_18410','FUTBR_EUROPE_STANDINGS_UI_18410','FUTBR_MISSING_CLUBS_18409','FUTBR_MEXICO_COSTA_RICA_18408','FUTBR_MEXICO_COSTA_RICA_UI_18408','FUTBR_BOLIVIA_CHILE_18407','FUTBR_BOLIVIA_CHILE_UI_18407','FUTBR_ANDEAN_LEAGUES_18406','FUTBR_ANDEAN_LEAGUES_UI_18406','FUTBR_RIO_PLATA_LEAGUES_18405','FUTBR_RIO_PLATA_LEAGUES_UI_18405','FUTBR_COLOMBIA_TOURNAMENTS_18404','FUTBR_COLOMBIA_TOURNAMENTS_UI_18404','FUTBR_SPLIT_CUP_BRACKET_18403','FUTBR_VENEZUELA_TOURNAMENTS_18402','FUTBR_SPLIT_LEAGUES_UI_18402','FUTBR_ARGENTINA_TOURNAMENTS_18401','FUTBR_ARGENTINA_TOURNAMENTS_UI_18401','FUTBR_CLUB_UPDATE_18400','FUTBR_CLUB_IDENTITY_18399','FUTBR_CLUB_VISUALS_LOAN_VACATION_18398','FUTBR_CLUB_VISUALS_LOAN_VACATION_UI_18398','FUTBR_COMPETITION_PYRAMID_18397','FUTBR_LOAN_OFFER_ROUND_18396','FUTBR_PLAYER_LOANS_18395','FUTBR_PLAYER_LOANS_UI_18395','FUTBR_CAREER_START_PREVIEW_18394','FUTBR_COACH_CAREER_CHRONOLOGY_18393','FUTBR_SYNC_PERCENT_ONLY_18392','FUTBR_COACH_NATIONALITY_PLAYER_NAMES_18391','FUTBR_ACADEMY_HUMAN_NAMES_18391','FUTBR_IDENTITY_SAVE_REPAIR_18391','FUTBR_NATIONAL_COACH_VACANCIES_18390','FUTBR_NATIONAL_COACH_CHAIN_UI_18390','FUTBR_NATIONAL_GOALS_LAYOUT_18390','FUTBR_AI_COACH_MERIT_18389','FUTBR_AI_COACH_MERIT_UI_18389','FUTBR_NATIONAL_PROFILE_COACH_LOCALE_18388','FUTBR_NATION_CUPS_RETIRED_STARS_18387','FUTBR_RETIRED_STAR_SCORERS_18387',
              'FUTBR_NONBLOCKING_STARTUP_18386','FUTBR_PLAYER_TROPHIES_GROUPED_18384'):
  if mark not in html:raise RuntimeError('Missing updated game source '+mark)
 if html.count("const EDITION='18.419.0';")!=1:
  raise RuntimeError('Expected edition label of 18.419')
 html=html.replace("const EDITION='18.419.0';","const EDITION='18.420.0';",1)
 html=set_runtime_version(html)
 cfg['version']=VERSION
 src.write_text(html,encoding='utf-8')
 cfgfile.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf-8')
 report={'ok':True,'version':VERSION,'previousVersion18419Verified':True,
    'signedUpdaterTrustPreserved':True,'updaterEndpointUnchanged':True,
    'nativeAppIdentityUnchanged':True,'localRosterIdentityUnchanged':True,'savesAndHistoryUntouched':True}
 (root/'desktop-version-18420-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()

