#!/usr/bin/env python3
"""Browser layout, offline-safe checkout gate, and asset integrity validation."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import hashlib,json
ROOT=Path("site-support/dist-marketing")
deploy=ROOT/"deploy"
out=ROOT/"validation"
out.mkdir(exist_ok=True)
manifest=json.loads((ROOT/"manifest.json").read_text())
for name,sha in manifest["original_assets"].items():
    if name not in manifest["changed"]:
        assert hashlib.sha256((deploy/name).read_bytes()).hexdigest()==sha,name
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(deploy)))
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
results=[]
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--disable-dev-shm-usage"])
        for width,height in [(1440,1000),(1024,768),(390,844),(360,800)]:
            page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1)
            # Do not contact payment/auth APIs or create orders during a layout test.
            page.route("**/*",lambda route: route.continue_() if route.request.url.startswith(base+"/") and not route.request.url.endswith("/app.js") else route.abort())
            page.goto(base+"/",wait_until="domcontentloaded")
            page.locator("#hero-title").wait_for()
            assert page.get_by_text("5.628",exact=True).is_visible()
            assert page.locator("#buy-button").is_disabled()
            assert page.locator("#account-button").is_visible()
            assert page.locator("#planos").get_by_text("Não permite iniciar em uma seleção").is_visible()
            assert page.locator("#planos .plan-card.premium").get_by_text("Inicie em uma seleção",exact=False).is_visible()
            assert page.locator(".fm-comparison").is_visible()
            assert page.locator(".hero-logo").evaluate("(img)=>img.complete && img.naturalWidth>0")
            overflow=page.evaluate("Math.max(document.documentElement.scrollWidth,document.body.scrollWidth)-innerWidth")
            assert overflow<=2, f"Horizontal overflow {width}: {overflow}"
            page.screenshot(path=str(out/f"homepage-{width}.png"),full_page=True,animations="disabled")
            page.locator("#planos").scroll_into_view_if_needed()
            page.screenshot(path=str(out/f"plans-{width}.png"),animations="disabled")
            results.append({"width":width,"height":height,"horizontalOverflow":overflow,"checkoutDisabledWithoutRuntime":True,"logoLoaded":True})
            page.close()
        browser.close()
finally: server.shutdown()
(out/"browser-results.json").write_text(json.dumps({"ok":True,"mode":"layout-only, original runtime assets verified by SHA-256; no real transactions attempted","viewports":results},indent=2))
print(json.dumps(results))
