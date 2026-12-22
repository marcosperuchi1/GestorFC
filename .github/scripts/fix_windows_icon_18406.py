"""Reuse the original FutBR artwork, enlarging its visible area at every Windows resolution."""
from pathlib import Path
import hashlib,json,struct,sys,io
from PIL import Image
VERSION='18.406.0'
FRAMES={
 '16x16.png':(16,'b1ad94d038acff3762d83c6dbad084009ab4edc251061e246ab8d74705109dd1'),
 '32x32.png':(32,'86d68413ecb329650ebdb0b3273727b426cd53c441da85a29ac4d11aca5bdb2f'),
 '48x48.png':(48,'47fb535f17c8a23c7371740156079aad618d7e23d4e15eaec6ca8e5ec08b4bd1'),
 '64x64.png':(64,'e350519d09319510a15b5a1cc660573abb4457ac69b3459747769c649eceac6e'),
 '128x128.png':(128,'8ac5ada0fd8fe1fc3d72ffab3d3cd16e67d7b62bad42d5a86e4a87189cd44e91'),
 '128x128@2x.png':(256,'75592d224138bbcc907e93fd6024698fcee4054ff8631fb05ae78bc0cd436eee')}
ICO_SHA='860239855f77a2853d5226fee172a663d4fedbf654fa4c67e831c60934c1ef8d'
OLD={
 '32x32.png':'0fc677be1f7817a652c6bd0d8f75ac83a2530774e895e9b459627c1978715d26',
 '128x128.png':'c2196b239ca43a58ba3b1e8e00513d10450523e896aae635ad6fd6d663ab416a',
 '128x128@2x.png':'d9f5c11fd282481685581d7c154cd498677e4054c91ece5390362f529ec43f81',
 'icon.ico':'e4be3ed078b5363b50a30113efcd8b3c7891abd1ac33b6316af69e78b7470b58'}
def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,msg):
 if not ok:raise RuntimeError(msg)
def effective_width(im):
 return (lambda box:box[2]-box[0])(im.convert('RGBA').getchannel('A').point(lambda a:255 if a>=96 else 0).getbbox())
def frames():
 folder=Path(__file__).resolve().parent.parent/'assets/icons/18406'
 for name,(size,digest) in FRAMES.items():
  data=(folder/name).read_bytes()
  check(sha(data)==digest,'Icon asset digest mismatch: '+name)
  im=Image.open(io.BytesIO(data));im.load()
  check(im.mode=='RGBA' and im.size==(size,size) and effective_width(im)>=size*.85,'New icon is not legible: '+name)
  yield name,size,data
def main(root):
 cfg=json.loads((root/'src-tauri/tauri.conf.json').read_text(encoding='utf-8-sig'))
 icons=root/'src-tauri/icons'
 check(cfg['bundle']['icon']==['icons/32x32.png','icons/128x128.png','icons/128x128@2x.png','icons/icon.ico'],'Unexpected native icon configuration')
 check(cfg['bundle']['windows']['nsis']['installerIcon']=='icons/icon.ico','Unexpected installer icon path')
 for name,digest in OLD.items():check(sha((icons/name).read_bytes())==digest,'Original artwork differs: '+name)
 old=effective_width(Image.open(icons/'128x128@2x.png'))
 source=list(frames());offset=6+16*len(source);head=struct.pack('<HHH',0,1,len(source));payload=[]
 for name,size,data in source:
  head+=struct.pack('<BBBBHHII',size%256,size%256,0,0,1,32,len(data),offset);offset+=len(data);payload.append(data)
 ico=head+b''.join(payload);check(sha(ico)==ICO_SHA,'Windows ICO assembly mismatch')
 new=effective_width(Image.open(io.BytesIO(source[-1][2])))
 check(new/old>=1.5,'Artwork not sufficiently enlarged')
 for name,_,data in source:
  if name in OLD:(icons/name).write_bytes(data)
 (icons/'icon.ico').write_bytes(ico)
 check(Image.open(icons/'icon.ico').ico.sizes()=={(s,s) for _,s,_ in source},'ICO resolution inventory')
 report={'ok':True,'version':VERSION,'originalArtworkVerified':True,'sixNativeResolutions':True,'visibleWidthBefore':old,'visibleWidthAfter':new,'icoSha256':ICO_SHA,'nativeIdentityPreserved':True}
 (root/'windows-icon-18406-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main(Path(sys.argv[1]))
