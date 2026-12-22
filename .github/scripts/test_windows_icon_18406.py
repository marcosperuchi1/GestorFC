"""Verify the enlarged art is present in the compiled Windows application."""
from pathlib import Path
import io,json,sys
from PIL import Image
import pefile
from fix_windows_icon_18406 import FRAMES,ICO_SHA,sha,check,effective_width,VERSION

def main(root):
 icons=root/'src-tauri/icons';ico=icons/'icon.ico'
 check(sha(ico.read_bytes())==ICO_SHA,'Final source icon was replaced')
 expected={}
 with Image.open(ico) as img:
  for _,(size,digest) in FRAMES.items():
   im=img.ico.getimage((size,size)).convert('RGBA')
   check(effective_width(im)>=size*.85,'Visible logo area too small')
   expected[size]=sha(im.tobytes())
 matches=[]
 for exe in (root/'src-tauri/target/release').glob('*.exe'):
  pe=pefile.PE(str(exe),fast_load=True)
  try:
   pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_RESOURCE']])
   found=set()
   for typ in getattr(pe,'DIRECTORY_ENTRY_RESOURCE',None).entries if hasattr(pe,'DIRECTORY_ENTRY_RESOURCE') else []:
    if typ.id!=3:continue # RT_ICON
    for item in typ.directory.entries:
     for language in item.directory.entries:
      data=language.data.struct;raw=pe.get_data(data.OffsetToData,data.Size)
      if raw[:8]!=b'\x89PNG\r\n\x1a\n':continue
      im=Image.open(io.BytesIO(raw)).convert('RGBA');size=im.width
      if im.height==size and size in expected and sha(im.tobytes())==expected[size]:found.add(size)
   if found==set(expected):matches.append(exe.name)
  finally:pe.close()
 check(len(matches)==1,'Exactly one compiled app must include all six enlarged icon resources: '+str(matches))
 report={'ok':True,'version':VERSION,'compiledNativeIconVerified':True,'sixNativeResolutions':True,'icoSha256':ICO_SHA,'application':matches[0]}
 (root/'windows-icon-18406-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main(Path(sys.argv[1]))
