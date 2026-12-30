"""Bump approved 18.432 desktop metadata without changing identity or save data."""
from pathlib import Path
import json,os,sys
from set_desktop_version_18420 import signer_id
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.433.0'
PREVIOUS='18.432.0'
def once(s,a,b):
 if s.count(a)!=1:raise RuntimeError('Expected one version anchor: '+a)
 return s.replace(a,b,1)
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';c=root/'src-tauri/tauri.conf.json'
 cfg=json.loads(c.read_text(encoding='utf-8-sig'))
 if cfg.get('version')!=PREVIOUS or cfg.get('identifier')!='com.futbrmanager.desktop':raise RuntimeError('Expected original 18.432 application identity')
 up=cfg['plugins']['updater']
 if signer_id(up['pubkey'])!=signer_id(os.environ['FUTBR_UPDATER_PUBLIC_KEY']):raise RuntimeError('Signer changed')
 if up['endpoints']!=['https://download.futbrmanager.com.br/updates/latest.json'] or cfg['bundle']['createUpdaterArtifacts'] is not True:raise RuntimeError('Updater settings changed')
 s=p.read_text(encoding='utf8')
 inventory=executable_inventory(s)
 for mark in ('FUTBR_HISTORY_SCROLL_FAST_CODEC_18433','FUTBR_ROSTER_PERSISTENCE_18420_UI','FUTBR_LATERALS_18420','const publicApi=window.GestorFC,edition=publicApi.version;'):
  if mark not in s:raise RuntimeError('Missing '+mark)
 s=once(s,"const EDITION='18.432.0';","const EDITION='18.433.0';")
 s=once(s,"window.GestorFC.version='18.432.0';window.GestorFC.visualVersion='18.432.0';","window.GestorFC.version='18.433.0';window.GestorFC.visualVersion='18.433.0';")
 if executable_inventory(s)!=inventory:raise RuntimeError('Version bump changed preserved executable scripts')
 p.write_text(s,encoding='utf8');cfg['version']=VERSION;c.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf8')
 report={'ok':True,'version':VERSION,'signedUpdaterTrustPreserved':True,'updaterEndpointUnchanged':True,'nativeAppIdentityUnchanged':True,'localRosterIdentityUnchanged':True,'savesAndHistoryUntouched':True}
 (root/'desktop-version-18433-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
