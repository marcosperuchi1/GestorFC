#!/usr/bin/env python3
"""Build a marketing-only refresh from the current public Pages deployment.
No changes to authentication, purchases, updater, support, or game files.
"""
from __future__ import annotations
from pathlib import Path
from collections import Counter
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlsplit, unquote
from bs4 import BeautifulSoup
import hashlib, json, re, shutil, zipfile

BASE="https://futbrmanager.com.br/"
ROOT=Path("site-support/dist-marketing")
ORIGINAL=ROOT/"original"
DEPLOY=ROOT/"deploy"
FILES=("index.html","app.js","config.js","styles.css","homologacao.html","homologacao.js","suporte.html","assets/futbr-logo.png")
MARK="FUTBR_MARKETING_20261208"
def digest(data): return hashlib.sha256(data).hexdigest()
def fetch(path):
    req=Request(urljoin(BASE,path),headers={"User-Agent":"FutBR-Pages-Builder/2.0","Cache-Control":"no-cache","Accept-Encoding":"identity"})
    with urlopen(req,timeout=45) as resp:
        if resp.status!=200 or urlsplit(resp.url).hostname!="futbrmanager.com.br": raise RuntimeError(f"Unexpected response: {path} {resp.status}")
        data=resp.read()
        if not data: raise RuntimeError(f"Empty asset: {path}")
        if path.endswith(".html") and b"<!doctype html" not in data[:1000].lower(): raise RuntimeError(f"Invalid HTML: {path}")
        if path.endswith(".js") and b"<html" in data[:500].lower(): raise RuntimeError(f"Invalid JavaScript: {path}")
        if path.endswith(".png") and data[:8]!=b"\x89PNG\r\n\x1a\n": raise RuntimeError(f"Invalid image: {path}")
        return data
def copy_asset(path, sources):
    if path in sources: return
    data=fetch(path)
    for root in (ORIGINAL,DEPLOY):
        target=root/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
    sources[path]=digest(data)
def asset_path(parent, value):
    if not value or value.startswith(("#","data:","blob:","javascript:","mailto:")): return None
    u=urlsplit(urljoin(urljoin(BASE,parent),value))
    if u.hostname!="futbrmanager.com.br" or u.scheme!="https": return None
    path=unquote(u.path).lstrip("/")
    if not path or path.startswith(("cdn-cgi/","api/","downloads/","updates/")) or ".." in Path(path).parts: return None
    if path.lower().endswith((".css",".js",".png",".jpg",".jpeg",".svg",".webp",".ico",".woff",".woff2",".ttf",".json",".webmanifest",".avif",".gif",".mjs")): return path
    return None
def collect_assets(sources):
    scanned=set()
    while True:
        pending=[p for p in sources if p not in scanned and p.endswith((".html",".css"))]
        if not pending: break
        for p in pending:
            scanned.add(p)
            raw=(ORIGINAL/p).read_text(encoding="utf-8")
            refs=[]
            if p.endswith(".html"):
                soup=BeautifulSoup(raw,"html.parser")
                for tag in soup.select("script[src], img[src], source[src], link[href]"):
                    refs.append(tag.get("src") or tag.get("href"))
            else: refs.extend(m.group(1).strip("'\" ") for m in re.finditer(r"url\(([^)]+)\)",raw))
            for ref in refs:
                path=asset_path(p,ref)
                if path: copy_asset(path,sources)
def must(soup,selector):
    t=soup.select_one(selector)
    if t is None: raise RuntimeError("Production structure changed: "+selector)
    return t
def replace_inner(soup,selector,fragment):
    t=must(soup,selector); t.clear()
    for c in list(BeautifulSoup(fragment,"html.parser").contents): t.append(c)
    return t
def add_before(soup,selector,fragment):
    tag=must(soup,selector)
    for c in list(BeautifulSoup(fragment,"html.parser").contents): tag.insert_before(c)
def add_inside(soup,selector,fragment):
    tag=must(soup,selector)
    for c in list(BeautifulSoup(fragment,"html.parser").contents): tag.append(c)
def identity(soup):
    return Counter((t.name,t["id"]) for t in soup.find_all(id=True))
def hooks(soup):
    return Counter((t.name,k,str(v)) for t in soup.find_all(True) for k,v in t.attrs.items() if k.startswith("data-") or k.startswith("on"))
def refresh():
    if ROOT.exists(): shutil.rmtree(ROOT)
    sources={}
    for p in FILES: copy_asset(p,sources)
    collect_assets(sources)
    raw=(ORIGINAL/"index.html").read_text(encoding="utf-8")
    original=BeautifulSoup(raw,"html.parser")
    soup=BeautifulSoup(raw,"html.parser")
    for selector in ("#account-button","#game-download-link","#buy-button","#premium-price","#premium-subtitle","#support-link","#info-content","#hero-title","#planos","#sobre","#duvidas"):
        must(soup,selector)
    assert "store-create-checkout" in (ORIGINAL/"app.js").read_text(encoding="utf-8")
    assert "store-reconcile" in (ORIGINAL/"app.js").read_text(encoding="utf-8")
    assert "support_tickets" in (ORIGINAL/"suporte.html").read_text(encoding="utf-8")
    # Marketing only. Keep all existing IDs, controls, form markup and script tags.
    soup.title.string="FutBR Manager | Jogo de gestão de futebol – conquiste o mundo"
    desc="Construa sua carreira como treinador em um universo com mais de 5.600 clubes, elencos atualizáveis, campeonatos nacionais e internacionais. Jogue grátis ou desbloqueie o Premium vitalício."
    m=soup.find("meta",attrs={"name":"description"})
    if m: m["content"]=desc
    for prop,val in [("og:title","FutBR Manager | Sua carreira. Seu legado."),("og:description",desc),("og:type","website"),("og:url",BASE),("og:image",urljoin(BASE,"assets/futbr-logo.png"))]:
        t=soup.find("meta",attrs={"property":prop})
        if t: t["content"]=val
        else:
            t=soup.new_tag("meta",attrs={"property":prop,"content":val}); soup.head.append(t)
    replace_inner(soup,".hero .eyebrow","<span class='eyebrow-line'></span> SIMULADOR DE GESTÃO DE FUTEBOL")
    replace_inner(soup,"#hero-title","Sua carreira.<br/><span>Seu legado.</span>")
    replace_inner(soup,".hero-lead","Da quarta divisão ao topo do mundo. Monte elencos, defina estratégias, conquiste títulos e construa a sua história como treinador em um universo de futebol inspirado na vida real.")
    replace_inner(soup,".hero-buttons [data-open-auth='signup']","Jogar grátis <span aria-hidden='true'>→</span>")
    replace_inner(soup,"#game-download-link","Baixar para Windows <span aria-hidden='true'>↓</span>")
    replace_inner(soup,".hero-proof strong","Comece sem pagar. Evolua no seu ritmo.")
    replace_inner(soup,".hero-proof small","Premium vitalício: escolha qualquer clube ou seleção disponível desde o início.")
    replace_inner(soup,".hero-corner-top","<span class='sparkle'>★</span> SEU MUNDO. SUAS DECISÕES.")
    replace_inner(soup,".hero-corner-bottom","<span class='mini-ball'>⚽</span><span><strong>DO BRASIL PARA O MUNDO</strong><small>Um novo desafio a cada temporada</small></span>")
    replace_inner(soup,".stats-grid",'''<div><strong>5.628</strong><span>clubes no catálogo</span></div><div><strong>202.693</strong><span>jogadores na base inicial</span></div><div><strong>137</strong><span>associações nacionais</span></div><div><strong>6.500+</strong><span>recursos de escudos</span></div>''')
    add_inside(soup,".stats-band","<p class='fm-data-note page-width'>Dados do catálogo validado na versão 18.386 (25/11/2026). A base inclui atletas gerados para a simulação; números podem evoluir com as atualizações.</p>")
    replace_inner(soup,"#sobre .section-kicker","O UNIVERSO FUTBR")
    replace_inner(soup,"#sobre .section-heading h2","Viva o futebol. Comande cada detalhe.")
    replace_inner(soup,"#sobre .section-heading p","Sua jornada começa com uma escolha. O que você faz a partir dela define a sua carreira.")
    features=must(soup,".features-grid")
    cards=features.select("article")
    if len(cards)!=3: raise RuntimeError("Unexpected feature cards")
    for card, title, para in zip(cards,("Sua estratégia, dentro de campo.","Construa uma carreira vencedora.","O mundo do futebol ao seu alcance."),("Escolha o esquema tático, organize titulares e reservas, ajuste instruções e acompanhe cada partida.","Ganhe reputação, receba propostas, negocie transferências e contratos e evolua temporada após temporada.","Dispute campeonatos nacionais, copas continentais e torneios de seleções. Explore calendários, tabelas, artilharias e históricos.")):
        card.h3.string=title; card.p.string=para
    add_inside(soup,"#sobre .features-grid",'''<article class="feature fm-extra-feature"><span class="feature-number">04 / ELENCOS</span><div class="fm-feature-icon" aria-hidden="true">↔</div><h3>Monte seu projeto esportivo.</h3><p>Analise atletas, use o mercado de transferências e acompanhe a evolução do seu elenco.</p></article><article class="feature fm-extra-feature"><span class="feature-number">05 / IMERSÃO</span><div class="fm-feature-icon" aria-hidden="true">◈</div><h3>Identidade de cada clube.</h3><p>Escudos e identidades reais de clubes representados na base, com informações para acompanhar sua história.</p></article><article class="feature fm-extra-feature"><span class="feature-number">06 / HISTÓRIA</span><div class="fm-feature-icon" aria-hidden="true">★</div><h3>Deixe sua marca.</h3><p>Reviva títulos, recordes, artilharias e as trajetórias dos jogadores e treinadores do seu universo.</p></article>''')
    replace_inner(soup,".database-premium-copy h3","Seu banco de dados acompanha o futebol.")
    replace_inner(soup,".database-premium-copy p","No <strong>Premium</strong>, atualize os elencos automaticamente pela área <strong>Banco de Dados</strong>. Busque as atualizações disponibilizadas pelo jogo sem substituir arquivos manualmente. A cobertura depende das fontes e da revisão publicada.")
    add_inside(soup,".database-premium-copy","<a class='btn btn-gold fm-db-cta' href='#planos'>Desbloquear o atualizador →</a>")
    add_before(soup,"#planos",'''<section class="fm-world page-width" aria-labelledby="fm-world-title"><div class="fm-world-head"><div><span class="section-kicker">DO ESTADUAL AO MUNDIAL</span><h2>O futebol tem fronteiras. <span>A sua carreira, não.</span></h2></div><p>Conheça o desafio de diferentes países, ligas e seleções. Enfrente formatos inspirados nos regulamentos reais, da primeira fase ao jogo decisivo.</p></div><div class="fm-world-grid"><article><span class="fm-world-index">01 — BRASIL</span><h3>Do acesso à glória.</h3><p>Brasileirão, divisões de acesso e Copa do Brasil. Suba de divisão e conquiste seu espaço.</p><div class="fm-world-tags"><span>Série A</span><span>Série B</span><span>Série C</span><span>Série D</span></div></article><article><span class="fm-world-index">02 — CLUBES</span><h3>Desafios continentais.</h3><p>Dispute competições como Libertadores e Sul-Americana, com grupos e mata-matas conforme o formato implementado.</p><div class="fm-world-tags"><span>Ligas</span><span>Copas</span><span>Playoffs</span></div></article><article><span class="fm-world-index">03 — SELEÇÕES</span><h3>Leve uma nação ao topo.</h3><p>Convoque jogadores, monte seu elenco e encare torneios internacionais, incluindo a Copa do Mundo.</p><div class="fm-world-tags"><span>Convocações</span><span>Mundial</span><span>Eliminatórias</span></div></article></div><p class="fm-world-foot">Competições nacionais e internacionais, temporadas dinâmicas, escudos reais quando disponíveis e um universo que evolui com as suas decisões.</p></section>''')
    # Give the added heading an ID only after validating the original IDs remain intact.
    must(soup,".fm-world h2")["id"]="fm-world-title"
    replace_inner(soup,".plans-heading h2","Escolha como sua história começa.")
    replace_inner(soup,".plans-heading p","Jogue gratuitamente ou desbloqueie a liberdade de escolher seu ponto de partida com um único pagamento.")
    replace_inner(soup,".plan-card.free .plan-type","DA BASE À ELITE")
    replace_inner(soup,".plan-card.free .plan-desc","Comece na 4ª divisão, conquiste acessos e construa seu nome no futebol.")
    replace_inner(soup,".plan-card.free .checks","<li>Comece a carreira em clubes da 4ª divisão</li><li>Gestão de elenco, táticas e transferências</li><li>Evolução de carreira e propostas de clubes</li><li class='fm-limit'>Sem escolha livre de clubes na carreira inicial</li><li class='fm-limit'>Não permite iniciar em uma seleção</li><li class='fm-limit'>Sem atualizador automático de elencos</li>")
    replace_inner(soup,".plan-card.premium .plan-type","LIBERDADE TOTAL")
    replace_inner(soup,".plan-card.premium .plan-desc","Comece no seu clube favorito, em qualquer divisão disponível, ou assuma uma seleção. Sem mensalidades.")
    replace_inner(soup,".plan-card.premium .checks","<li>Tudo o que o modo gratuito oferece</li><li><strong>Escolha qualquer clube disponível</strong> para iniciar a carreira</li><li><strong>Inicie em uma seleção</strong> nacional disponível</li><li>Atualizador automático de elencos na área Banco de Dados</li><li>Ativação automática após pagamento confirmado</li><li>Licença vitalícia, até 2 dispositivos conforme a licença</li>")
    replace_inner(soup,".plan-card.free .btn-plan","Começar gratuitamente <span aria-hidden='true'>→</span>")
    # Keep checkout disabled until the unchanged production JS verifies readiness.
    replace_inner(soup,"#buy-button","Verificando disponibilidade… <span aria-hidden='true'>→</span>")
    add_inside(soup,"#planos > .page-width",'''<div class="fm-comparison"><h3>Gratuito x Premium: o que muda?</h3><table><caption>Comparação dos recursos e das opções iniciais de carreira</caption><thead><tr><th scope="col">Recurso</th><th scope="col">Gratuito</th><th scope="col">Premium</th></tr></thead><tbody><tr><th scope="row">Gestão, táticas e transferências</th><td>✓</td><td>✓</td></tr><tr><th scope="row">Começar em clubes da 4ª divisão</th><td>✓</td><td>✓</td></tr><tr><th scope="row">Escolher livremente o clube inicial</th><td>Não</td><td>✓</td></tr><tr><th scope="row">Iniciar em uma seleção</th><td>Não</td><td>✓</td></tr><tr><th scope="row">Atualizador automático de elencos</th><td>Não</td><td>✓</td></tr><tr><th scope="row">Mensalidade</th><td>R$ 0</td><td>Sem mensalidade</td></tr></tbody></table><p>O Premium é vinculado à sua conta. O preço e a disponibilidade são confirmados antes da compra.</p></div>''')
    replace_inner(soup,"#como-funciona .section-heading h2","Entre em campo em três passos.")
    replace_inner(soup,"#como-funciona .section-heading p","O cadastro é gratuito. Comprar Premium é opcional.")
    steps=must(soup,"#como-funciona .steps").select("article")
    if len(steps)!=3: raise RuntimeError("Unexpected steps")
    for card,title,p in zip(steps,("Crie a sua conta","Baixe o jogo","Comece sua carreira"),("Use seu e-mail para criar uma conta gratuita ou entre com a conta que já possui.","Baixe o instalador oficial do Windows, instale o FutBR Manager e entre com a mesma conta.","Escolha um clube da 4ª divisão no gratuito ou desbloqueie a escolha livre de clubes e seleções com o Premium.")):
        card.h3.string=title; card.p.string=p
    add_inside(soup,".faq-list",'''<details><summary>O que muda no plano gratuito?<span>+</span></summary><p>Você pode iniciar a carreira em clubes da 4ª divisão e evoluir como treinador. A escolha livre do clube inicial, o início por seleções e o atualizador automático de elencos são recursos Premium.</p></details><details><summary>Preciso comprar para começar a jogar?<span>+</span></summary><p>Não. Crie sua conta gratuitamente e comece pela 4ª divisão. Se quiser escolher outro ponto de partida, você pode adquirir o Premium na mesma conta.</p></details>''')
    replace_inner(soup,".closing h2","A próxima lenda pode ser você.")
    replace_inner(soup,".closing p","Comece de graça. Faça história. Conquiste o mundo.")
    replace_inner(soup,".closing [data-open-auth='signup']","Jogar grátis <span aria-hidden='true'>↗</span>")
    # Static fallback: no false preparation claims. JS still sets runtime state.
    for node in soup.find_all(string=lambda x: x and "Site oficial em preparação" in x):
        node.replace_with(str(node).replace("Site oficial em preparação","Jogo independente de gestão de futebol"))
    # Keep all original script content and runtime hooks. New markup must not replace IDs.
    assert not (identity(original)-identity(soup)), "Original element ID removed"
    assert not (hooks(original)-hooks(soup)), "Original JS hook removed"
    assert [(t.get("src"),t.get_text()) for t in soup.find_all("script")]==[(t.get("src"),t.get_text()) for t in original.find_all("script")], "Script tags changed"
    assert all(n==1 for n in identity(soup).values()), "Duplicate IDs"
    assert must(soup,"#buy-button").has_attr("disabled")==must(original,"#buy-button").has_attr("disabled"),"Checkout safety changed"
    soup.body["class"]=(soup.body.get("class") or [])+["fm-marketing"]
    css=(Path("site-support/marketing.css").read_text(encoding="utf-8"))
    (DEPLOY/"styles.css").write_text((ORIGINAL/"styles.css").read_text(encoding="utf-8")+"\n/* "+MARK+" */\n"+css,encoding="utf-8")
    (DEPLOY/"index.html").write_text(str(soup),encoding="utf-8")
    for path,sha in sources.items():
        if path not in ("index.html","styles.css"):
            assert digest((DEPLOY/path).read_bytes())==sha, "Runtime asset changed: "+path
    package=ROOT/"FutBR_Manager_SITE_20261208.zip"
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for f in sorted(DEPLOY.rglob("*")):
            if f.is_file(): z.write(f,f.relative_to(DEPLOY).as_posix())
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None and set(FILES).issubset(z.namelist())
    (ROOT/"manifest.json").write_text(json.dumps({"changed":["index.html","styles.css"],"original_assets":sources,"zip_sha256":digest(package.read_bytes()),"catalog_verified":{"version":"18.386","run":45604617695,"clubs":5628,"initial_player_base":202693,"associations":137,"crest_assets":6507},"production_deployed":False},ensure_ascii=False,indent=2),encoding="utf-8")
    print("PASS: all original controls, runtime hooks and scripts preserved; ZIP ready for Pages Direct Upload.")
if __name__=="__main__": refresh()
