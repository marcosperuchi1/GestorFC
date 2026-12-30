"""Validate the candidate against the immutable signed 18.432 installer.
Runs on Linux before starting expensive Windows packaging. The normal
Windows pipeline still independently materializes and audits all 128 scripts.
"""
import ctypes as C
import hashlib, lzma, struct, sys
from pathlib import Path
from history_scroll_fast_codec_18433 import (
    PUBLISHED_PREDECESSOR_SHA256, patch, restore_predecessor_18433,
    executable_inventory, version,
)
INSTALLER_SHA256='eb0878ce77bec4c68a2b1f139c5ae3a0a91b6462bd5b491011407b23c3d57570'
# Exact offsets are checked against the pinned installer digest. NSIS uses
# a solid LZMA stream containing the application PE; Tauri embeds Brotli assets.
def recover(installer):
    b=Path(installer).read_bytes()
    assert hashlib.sha256(b).hexdigest()==INSTALLER_SHA256,'Unexpected predecessor installer'
    start=0x2901c
    assert b[start-24:start-4]==b'\xef\xbe\xad\xdeNullsoftInst'+struct.pack('<I',0x12dfc)
    prop=b[start];dic=struct.unpack_from('<I',b,start+1)[0]
    decoder=lzma.LZMADecompressor(format=lzma.FORMAT_RAW,filters=[{'id':lzma.FILTER_LZMA1,'dict_size':dic,'lc':prop%9,'lp':(prop//9)%5,'pb':prop//45}])
    raw=decoder.decompress(b[start+5:],max_length=150_000_000)
    assert decoder.eof,'Truncated predecessor installer'
    off=0x2cd9e;size=struct.unpack_from('<I',raw,off-4)[0]
    assert raw[off:off+2]==b'MZ' and size==63578112
    exe=raw[off:off+size];asset=0xed7dac
    assert exe[asset-11:asset]==b'/index.html'
    # Use the Linux system Brotli decoder to consume exactly one asset.
    lib=C.CDLL('libbrotlidec.so.1')
    lib.BrotliDecoderCreateInstance.argtypes=[C.c_void_p]*3
    lib.BrotliDecoderCreateInstance.restype=C.c_void_p
    lib.BrotliDecoderDecompressStream.argtypes=[C.c_void_p,C.POINTER(C.c_size_t),C.POINTER(C.c_void_p),C.POINTER(C.c_size_t),C.POINTER(C.c_void_p),C.POINTER(C.c_size_t)]
    lib.BrotliDecoderDestroyInstance.argtypes=[C.c_void_p]
    state=lib.BrotliDecoderCreateInstance(None,None,None)
    assert state
    src=C.create_string_buffer(exe[asset:]);out=C.create_string_buffer(32_000_000)
    available=C.c_size_t(len(exe)-asset);remaining=C.c_size_t(len(out))
    src_p=C.c_void_p(C.addressof(src));out_p=C.c_void_p(C.addressof(out));total=C.c_size_t()
    try:
        status=lib.BrotliDecoderDecompressStream(state,C.byref(available),C.byref(src_p),C.byref(remaining),C.byref(out_p),C.byref(total))
        assert status==1,'Incomplete predecessor HTML asset'
        source=out.raw[:total.value].decode('utf8').replace('\r\n','\n')
    finally: lib.BrotliDecoderDestroyInstance(state)
    assert hashlib.sha256(source.encode()).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Published HTML mismatch'
    return source
def main():
    s=recover(sys.argv[1])
    candidate=version(patch(s))
    assert restore_predecessor_18433(candidate)==s
    before,after=executable_inventory(s),executable_inventory(candidate)
    assert len(before)==len(after)==128
    assert [(r['attrs'],r['id'],r['main']) for r in before]==[(r['attrs'],r['id'],r['main']) for r in after]
    print('Exact published 18.432 SHA-256 confirmed; 18.433 round trip preserves all 128 executable scripts.',flush=True)
    if '--extract-only' in sys.argv:
        Path('/tmp/futbr-18433-validated.html').write_text(candidate,encoding='utf8')
        return
    from playwright.sync_api import sync_playwright
    from test_history_scroll_fast_codec_18433 import visual,codecs
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
        page=browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        print(visual(page,candidate),flush=True)
        page.goto('about:blank')
        print(codecs(page,candidate),flush=True)
        browser.close()
        assert not errors,errors
    print('Actual published-source rendering and lossless codec checks passed.',flush=True)
if __name__=='__main__':main()
