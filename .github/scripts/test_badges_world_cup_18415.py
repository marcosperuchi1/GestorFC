"""Verify actual patched resolver and bracket in Chromium at desktop viewports."""
from pathlib import Path
import json,sys,re,subprocess,tempfile
from fix_missing_clubs_18409 import obj,sha
from fix_badges_world_cup_18415 import BADGES,VERSION,MARK,patch_bracket,patch_crest_resolver,build_records

FLAGS=('all24OfflineBadges','manualCrestsPreserved','officialCrestsPreserved','fictionalBadgesIdentified','allBadgesTransparent','worldCup32MatchView','worldCupThirdPlaceVisible','worldCupNoClipping','adaptiveCardSizes','resizeAndZoomVerified','officialBracketLinksPreserved','rosterAndClubIdsUnchanged')
def between(source,start,end):
    a=source.index(start);return source[a:source.index(end,a)]
def check_resolver(s,records,earlier):
    # Use the exact live resolver and its actual Proxy enumeration hooks.
    script='const assert=require("node:assert/strict");\n'
    script+='const V300_CREST_INDEX={},V1875_CREST_ALIASES={},V1894_PORTABLE_CREST_INDEX={},v1894PortableCrestDeleted=new Set(),v4CrestCache={};const document={getElementById:()=>null};let v1894PortableCrestLookup=null;\n'
    script+=between(s,'const v300CrestOverrides=Object.create(null)',"\n'use strict';")+'\n'
    script+=between(s,'const v53Stamp=', '\nv4CrestURL=function(t)')+'\n'
    script+='const expected='+json.dumps({id:earlier.get(id,rec)['data'] for id,rec in records.items()})+';\n'
    script+="""
const found=[];
for(const [id,data] of Object.entries(expected)){
 assert.equal(v53Record(id).data,data,id+' display');
 assert.equal(EmbeddedCrests[id].data,data,id+' embedded');
 assert(id in EmbeddedCrests&&Object.keys(EmbeddedCrests).includes(id),id+' proxy membership');
 EmbeddedCrests[id]={data:'legacy generic',synthetic:true,generatedOnce:true};
 v4CrestCache[id]={data:'legacy cache',synthetic:true,generatedOnce:true};
 assert.equal(v53Record(id).data,data,id+' old synthetic cache must not mask image');
 EmbeddedCrests[id]={data:'manual-image',manual:true,checkedAt:'2026-01-01'};
 assert.equal(v53Record(id).data,'manual-image',id+' manual image');
 v4CrestCache[id]={data:'newer-manual',manual:true,checkedAt:'2026-02-01'};
 assert.equal(v53Record(id).data,'newer-manual',id+' newer manual cache');
 delete EmbeddedCrests[id];delete v4CrestCache[id];
 assert(!(id in EmbeddedCrests),id+' manual removal');
 assert(!v53Record(id)?.v18415Fallback&&!v53Record(id)?.v18415Affiliation&&!v53Record(id)?.v18414Recovered,id+' explicit removal persisted');
 found.push(id);
}
console.log(JSON.stringify({ok:true,count:found.length}));
"""
    run=subprocess.run(['node','-'],input=script,text=True,encoding='utf8',capture_output=True,timeout=40)
    if run.returncode:raise RuntimeError(run.stderr[-7000:]+'\n'+run.stdout[-1000:])
    assert json.loads(run.stdout.strip().splitlines()[-1])['count']==24

NAMES=['Alemanha','Japão','Senegal','Arábia Saudita','África do Sul','Suíça','Suécia','Escócia','Colômbia','Gana','Espanha','Argentina','Estados Unidos','Áustria','Nova Zelândia','Brasil','Marrocos','Tunísia','Costa do Marfim','França','Tchéquia','Equador','Inglaterra','RD Congo','Argélia','Uruguai','Paraguai','Bélgica','Catar','Irã','Portugal','México']
def fixture():
    phases=['R32','R16','QF','SF','F'];ko={};fixtures=[]
    ids=['N'+str(i) for i in range(32)];last=[]
    for i,phase in enumerate(phases):
        nodes=[]
        if i==0:
            pairs=[(ids[j],ids[j+1],[]) for j in range(0,len(ids),2)]
        else:
            # Reverse explicit sources on one pair: no reliance on list index alone.
            pairs=[(last[j+1]['winner'],last[j]['winner'],[j+1,j]) for j in range(0,len(last),2)]
        for j,(a,b,source) in enumerate(pairs):
            win=a if j%2==0 else b
            tie=dict(home=a,away=b,winner=win,loser=b if win==a else a,source=source)
            nodes.append(tie)
            fixtures.append(dict(competition='wc-2026',phase=phase,tieIndex=j,home=a,away=b,result=dict(home=2 if win==a else 1,away=1 if win==a else 2,winner=win,pens=[5,4] if j%3==1 else None)))
        ko[phase]=nodes;last=nodes
    a,b=[x['loser'] for x in ko['SF']]
    fixtures.append(dict(competition='wc-2026',phase='3P',tieIndex=0,home=a,away=b,result=dict(home=2,away=1,winner=a,pens=None)))
    return {'id':'wc-2026','year':2026,'firstKO':32,'third':True,'ko':ko,'champion':ko['F'][0]['winner']},fixtures

def extract_style(s,id):
    m=re.search(r'<style id="'+re.escape(id)+r'">[\s\S]*?</style>',s)
    assert m,id
    return m.group(0)
def build_test_page(s):
    comp,fixtures=fixture()
    # Shared historic CSS is used intact; the outer page fixture reproduces
    # the extra tab/header row and bounded .main from the user's screenshot.
    styles=''.join(extract_style(s,id) for id in ['v189-national-live-results-style','v187-national-tournament-brackets-style','v191-national-compact-bracket-style','v192-national-bracket-name-fix','futbr-18415-bracket-fit'])
    source=between(s,'function v189NationalName(code){','/* FUTBR_BADGES_WORLD_CUP_18415 */')
    mount='<script>'+between(s,'/* FUTBR_BADGES_WORLD_CUP_18415 */','/* end 18.415 mount */')+'</script>'
    common='''<style>*{box-sizing:border-box}body{margin:0;background:#50120f;color:white;font:14px Arial;--line:#b78578;--gold:#e9c779;--accent:#f25766;--dim:#ded7d5;--text:#fff}.main{position:absolute;left:14%;right:0;top:66px;width:auto!important}.v728-head{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line)}.v186-national-toolbar{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--line)}.v728-standings-panel{border:1px solid var(--line);border-radius:10px}.v728-national-strip{display:flex;gap:5px;align-items:center;padding:3px;border:1px solid #9e6d60;border-radius:6px;background:#ad1439}.v640-flag{display:inline-block;width:22px;height:15px;background:linear-gradient(#fff 0 33%,#124691 33% 66%,#f20d30 66%);border-radius:1px}.nav{height:46px;display:flex;align-items:center;gap:8px}.nav button{height:32px}.v728-standings-body{min-height:0}.v187-bracket-team{display:grid}.v187-bracket-pens{position:absolute}</style>'''
    stub='''const state={year:2026,schedule:[{nationalFixtures:FIX}]},names=NAM;
function v640Team(s,c){return {name:names[Number(c.slice(1))]||c}};function v640Flag(c){return '<span class="v640-flag"></span>'}
function esc(s){return String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;')}
function v650NationalPalette(c){return {primary:['#214979','#2c6b45','#b71836','#d5a923'][Number(c.slice(1))%4],on:'#fff'}}
function v728NationalStaticStrip(c){return '<div class="v728-national-strip">'+v640Flag(c)+'<b>'+esc(v189NationalName(c))+'</b></div>'}
function icon(){return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M7 3h10v6a5 5 0 0 1-10 0V3ZM7 5H3v2a5 5 0 0 0 5 5M17 5h4v2a5 5 0 0 1-5 5M12 14v5m-5 2h10"/></svg>'}
'''.replace('FIX',json.dumps(fixtures,ensure_ascii=False)).replace('NAM',json.dumps(NAMES,ensure_ascii=False))
    # A flex panel nested after two navigation rows was the old overflow case.
    html='''<!doctype html><html><head><meta charset="utf-8">'''+common+styles+'''<style>body:has(.v18415-fit-shell) .main{width:auto!important}</style></head><body><div class="main"><div id="v555-page"><div><nav class="nav"><button>Seleções</button><button>Histórico de títulos</button></nav><div class="v728-national-page v189-national-full v189-tab-phase2"><section class="panel v728-standings-panel"><div class="v728-head"><h1>Seleções</h1><select><option>Copa do Mundo FIFA</option></select></div><div class="v186-national-toolbar">Edição em exibição: 2026 <span>1ª fase · 2ª fase · Resultados</span></div><div class="v728-standings-body"></div></section></div></div></div></div><script>'''+stub+source+'\nwindow.draw=(c)=>{document.querySelector(".v728-standings-body").innerHTML=v189NationalBracket(c)};window.comp='+json.dumps(comp,ensure_ascii=False)+';draw(comp);</script>'+mount+'</body></html>'
    return html

def markup_check(s):
    page=build_test_page(s)
    script=page.split('<script>',1)[1].split('window.draw=',1)[0]
    comp,_=fixture()
    script+='\nconst c='+json.dumps(comp,ensure_ascii=False)+';const html=v189NationalBracket(c);const assert=require("node:assert/strict");\n'
    script+="""
 const nodes=[...html.matchAll(/data-v189-node="([^"]+)"/g)].map(x=>x[1]);
 assert.equal(nodes.length,32);assert.equal(new Set(nodes).size,32);
 assert(nodes.includes('3P-0')&&nodes.includes('R32-15')&&nodes.includes('F-0'));
 assert.equal((html.match(/<path class="v187-bracket-link/g)||[]).length,30);
 assert(html.includes('viewBox="0 0 1000 1000"')&&html.includes('--v18415-rows:8'));
 console.log('32 matches and 30 source-aware connectors in normalized knockout');
 """
    run=subprocess.run(['node','-'],input=script,text=True,encoding='utf8',capture_output=True,timeout=30)
    if run.returncode:raise RuntimeError(run.stderr[-4000:])
    print(run.stdout.strip(),flush=True)

def preflight(browser=True):
    from fix_club_rosters_crests_18414 import patch_crest_lookup,CRESTS
    from test_crest_resolver_preflight_18414 import FIXTURE
    earlier={id:dict(data=r['data'],source=r['source'],verified=True,synthetic=False,autoDownloaded=True,manual=False,status='offline',v18414Recovered=True,affiliation=r['affiliation']) for id,r in CRESTS.items()}
    clubs=[dict(id=id,name=b['identity'],country=b['country'],clubPalette=b['palette'],v18413Club=id.startswith('v18413_'),v18409Club=id.startswith('v18409_')) for id,b in BADGES.items()]
    clubs.extend(dict(id=x,country='bel') for x in ('x_bel_0','x_bel_1'))
    records,kinds=build_records({'clubs':clubs},earlier,{id:id for id in BADGES if id.startswith('v18409_')})
    for initial in ("if(Object.prototype.hasOwnProperty.call(v300CrestOverrides,id)&&v300CrestOverrides[id]?.data)return v300CrestOverrides[id];","const record=v300CrestOverrides[id]; if(record?.data||record?.url)return record;"):
        source=patch_crest_resolver(patch_crest_lookup(FIXTURE.replace('FIRST',initial),earlier),records)
        check_resolver(source,records,earlier)
    source=patch_bracket(Path(__file__).with_name('fixture_badges_world_cup_18415.html').read_text(encoding='utf8'))
    markup_check(source)
    if browser:print(json.dumps(browser_checks(source,records,earlier),ensure_ascii=False),flush=True)
    print('24 clubs; 32 matches; preflight passed',flush=True)

def browser_checks(s,records,earlier,output=None):
    from playwright.sync_api import sync_playwright
    import os
    launch={'headless':True,'args':['--disable-gpu','--no-sandbox']}
    if os.environ.get('FUTBR_TEST_CHROMIUM'):launch['executable_path']=os.environ['FUTBR_TEST_CHROMIUM']
    with sync_playwright() as p:
        browser=p.chromium.launch(**launch)
        page=browser.new_page(viewport={'width':1920,'height':1080})
        page.set_content(build_test_page(s),wait_until='load')
        sizes=[]
        for w,h,scale in [(1920,1080,1),(1600,900,1),(1366,768,1),(1280,720,1),(1366,768,1.15)]:
            page.set_viewport_size({'width':w,'height':h})
            page.evaluate('(z)=>{document.body.style.zoom=String(z)}',scale)
            page.wait_for_function("document.querySelector('.v189-national-full').style.getPropertyValue('--v18415-available')!==''")
            page.wait_for_timeout(175)
            metrics=page.evaluate("""()=>{
 const canvas=document.querySelector('.v18415-fit-canvas'),play=document.querySelector('.v18415-bracket-play'),root=document.querySelector('.v189-national-full'),main=root.closest('.main'),c=canvas.getBoundingClientRect(),p=play.getBoundingClientRect(),r=root.getBoundingClientRect();
 const nodes=Array.from(play.querySelectorAll('.v18415-match-slot'));
 const errors=[];const contains=(a,b)=>b.left>=a.left-1.1&&b.right<=a.right+1.1&&b.top>=a.top-1.1&&b.bottom<=a.bottom+1.1;
 for(const el of nodes){const box=el.getBoundingClientRect(),card=el.querySelector('article'),br=card.getBoundingClientRect();if(!contains(p,box)||!contains(box,br))errors.push('slot '+card.dataset.v189Node);
 for(const row of card.querySelectorAll('.v187-bracket-team')){const b=row.getBoundingClientRect();if(!contains(br,b)||b.height<=5)errors.push('team row '+card.dataset.v189Node);}
 const pens=card.querySelector('.v187-bracket-pens');if(pens&&!contains(br,pens.getBoundingClientRect()))errors.push('pens '+card.dataset.v189Node);
 }
 for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){const a=nodes[i].getBoundingClientRect(),b=nodes[j].getBoundingClientRect();if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1)errors.push('overlapping '+nodes[i].querySelector('article').dataset.v189Node+' '+nodes[j].querySelector('article').dataset.v189Node);}
 const honors=play.querySelector('.v18415-center-honors').getBoundingClientRect(),third=play.querySelector('.v18415-third-label').getBoundingClientRect(),final=play.querySelector('.v18415-final').getBoundingClientRect();
 if(!contains(p,honors)||!contains(p,third)||honors.top<final.bottom-1||honors.bottom>third.top+1)errors.push('center overlap');
 if(r.bottom>Math.min(innerHeight,main.getBoundingClientRect().bottom)+1||c.bottom>r.bottom+1)errors.push('bottom clipped');
 if(r.right>innerWidth+1||c.right>r.right+1)errors.push('right clipped');
 if(canvas.scrollWidth>canvas.clientWidth+1||canvas.scrollHeight>canvas.clientHeight+1)errors.push('canvas scroll');
 return {nodes:nodes.length,third:!!play.querySelector('[data-v189-node="3P-0"]'),links:play.querySelectorAll('path.v187-bracket-link').length,headers:canvas.querySelectorAll('.v189-mirror-head,.v189-center-final-head').length,cardHeight:nodes[0].getBoundingClientRect().height,cardWidth:nodes[0].getBoundingClientRect().width,textSize:parseFloat(getComputedStyle(nodes[0].querySelector('.name')).fontSize),playH:p.height,bottom:r.bottom,errors};
}""")
            assert metrics['nodes']==32 and metrics['third'] and metrics['links']==30 and metrics['headers']==9,metrics
            assert not metrics['errors'],(w,h,scale,metrics)
            assert metrics['cardHeight']>=30 and metrics['textSize']>=7,(w,h,scale,metrics)
            if w==1920:assert metrics['cardHeight']>=72 and metrics['textSize']>=10,metrics
            sizes.append(dict(viewport=[w,h],zoom=scale,**metrics))
            if output and w==1920:
                output.parent.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(output))
        # Select groups, then re-enter bracket and resize, ensuring the
        # measured height comes from the actually mounted phase.
        page.evaluate("""()=>{const root=document.querySelector('.v189-national-full');root.className='v189-national-full v189-tab-phase1';root.querySelector('.v728-standings-body').innerHTML='<div style="height:1400px">Groups</div>';root.style.removeProperty('--v18415-available')}""")
        page.wait_for_timeout(50)
        page.evaluate("""()=>{document.querySelector('.v189-national-full').className='v189-national-full v189-tab-phase2';draw(comp)}""")
        page.wait_for_function("document.querySelector('.v189-national-full').style.getPropertyValue('--v18415-available')!==''")
        page.wait_for_timeout(100)
        assert page.evaluate("""()=>{const r=document.querySelector('.v189-national-full').getBoundingClientRect();return r.bottom<=innerHeight+1}""")
        # Offline decoded graphics, alpha corners, and visible content on
        # matching-color cards. No web requests needed.
        assets=[dict(id=id,data=r['data']) for id,r in records.items()]
        assets.extend(dict(id=id+'-prior',data=earlier[id]['data']) for id in records if id in earlier)
        result=page.evaluate("""async list=>{
 const out=[];for(const r of list){
  const im=new Image();im.src=r.data;await im.decode();
  const c=document.createElement('canvas');c.width=im.width;c.height=im.height;
  const ctx=c.getContext('2d');ctx.drawImage(im,0,0);const d=ctx.getImageData(0,0,im.width,im.height).data;let transparent=0,opaque=0;
  for(let i=3;i<d.length;i+=4){if(d[i]<245)transparent++;if(d[i]>245)opaque++}
  out.push({id:r.id,w:im.width,h:im.height,transparent,opaque});
 }return out;
}""",assets)
        assert len(result)==35 and all(x['transparent']>0 and x['opaque']>0 and x['w']<=144 and x['h']<=144 for x in result),result
        browser.close()
    return sizes

def main():
    root=Path(sys.argv[1]).resolve()
    s=(root/'src/index.html').read_text(encoding='utf8');r=json.loads((root/'badges-world-cup-18415-install.json').read_text(encoding='utf8'))
    catalog,*_=obj(s,'const WorldCatalog = ');records,*_=obj(s,'const V18415_CLUB_CRESTS=');earlier,*_=obj(s,'const V18414_REAL_CRESTS=')
    by={t['id']:t for t in catalog['clubs']};assert r['ok'] and r['version']==VERSION and s.count(MARK)==1
    assert sha('\n'.join(sorted(by)).encode())==r['catalogIdsSha256']
    assert sha((root/'src/assets/data/rosters.v310.bin').read_bytes())==r['rosterBinarySha256']
    assert len(records)==24 and set(records)==set(r['badgeIds'])
    assert r['fallbacks']==11 and r['affiliations']==2 and r['previousReal']==11
    for id,record in records.items():
        assert by[id]['v18415HasOfflineBadge']
        if r['badgeKinds'][id]=='affiliation':assert record['v18415Affiliation'] and record['verified'] and not record['synthetic']
        else:assert record['v18415Fallback'] and record['synthetic'] and not record['verified'] and not record['manual']
    check_resolver(s,records,earlier)
    markup_check(s)
    sizes=browser_checks(s,records,earlier,root/'artifacts/world-cup-18415.png')
    out={'ok':True,'version':VERSION,**{k:True for k in FLAGS},'badgeCount':len(records),'badgeKinds':r['badgeKinds'],'viewports':sizes,'sourceSha256':sha(s.encode())}
    (root/'badges-world-cup-18415-tests.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(out,ensure_ascii=False),flush=True)
if __name__=='__main__':
    if '--preflight' in sys.argv:preflight()
    elif '--preflight-no-browser' in sys.argv:preflight(False)
    else:main()
