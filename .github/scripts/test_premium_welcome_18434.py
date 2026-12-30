"""Exercise exact welcome helper, roles, layout, purchase route and server-only activation."""
from pathlib import Path
import os,sys,json,hashlib
from playwright.sync_api import sync_playwright
from premium_welcome_18434 import *
FIELDS=('ok','visibleForFreeOnly','correctPrice','allFourBenefits','purchaseUsesOfficialSite','secureNativePurchase','noClientPlanGrant','verifiedLicenseUnlocks','pendingAndDeniedStayFree','expiredAndSwitchedAccountsProtected','noDuplicateOffers','preservesCareerControls','compactWindowScroll','localizedOffer')
LEGACY=r"""
*{box-sizing:border-box}
body{margin:0;background:#071c12;color:#f0f7f2;font:14px system-ui}
.welcome{height:100dvh;padding:16px 24px;display:flex;flex-direction:column}
.welcome-top{display:flex;justify-content:space-between;align-items:center;height:44px;flex:none}
.welcome-grid{min-height:0;flex:1;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px;padding-top:12px}
.welcome-copy{display:flex;align-items:center;justify-content:center;background:#0c2016}
.setup-card{height:100%;padding:18px;display:flex;flex-direction:column;overflow:hidden;border:1px solid #335944;border-radius:16px;background:#10281b}
.setup-card>.flex.between{display:flex;align-items:center;gap:8px;flex:none}.setup-card h2{font-size:18px;flex:1;margin:0}
.setup-card .intro{margin:5px 0 9px;font-size:11px}
.setup-card label{display:block;font-size:11px;margin-top:9px}.setup-card input,.setup-card select{display:block;width:100%;background:#0c2017;border:1px solid #456c51;border-radius:6px;color:#eee;min-height:36px;margin-top:4px}
.setup-card>.field,.setup-card>.flex.between,.setup-card>.intro,.setup-card>.mt24{flex:none}
.club-preview{flex:0 0 88px;}
.setup-card .mt24 button{width:100%;min-height:38px;background:#61ce84;border:0;border-radius:8px;color:#092316}
.futbr147-load-saves{background:#123922;color:#dfffe8;padding:8px;border:1px solid #398658;border-radius:6px;white-space:nowrap}
@media(max-width:850px){.welcome-grid{grid-template-columns:minmax(0,1fr)}.welcome-copy{display:none}.welcome{padding:9px}.setup-card{padding:10px}}
"""
MARKUP='''<main class="welcome v570-career-start"><div class="welcome-top"><strong>FutBR Manager</strong><div class="v548-account-tools"><span class="v548-plan-badge free">Gratuito</span></div></div><div class="welcome-grid"><div class="welcome-copy"><div class="v658-career-hero"><div class="futbr125-hero-inner">FutBR Manager</div></div></div><section class="setup-card v648-stable-card"><div class="flex between"><h2>Carreira</h2><span class="pill">NOVA CARREIRA</span></div><p class="intro">Nova carreira</p><div class="field"><label>Nome do treinador<input value="Treinador"></label></div><div class="field"><label>País<select><option>Brasil</option></select></label></div><div class="field"><label>Divisão<select><option>4ª divisão</option></select></label></div><div class="field"><label>Clube<select><option>Clube A</option></select></label></div><div class="club-preview"></div><div class="v548-free-notice">Plano gratuito.</div><div class="field"><label>Modelo financeiro<select><option>Equilibrado</option></select></label></div><div class="mt24"><button data-action="new-career">Começar minha carreira</button></div></section></div></main>'''
def helper(source):
 if source:
  a=source.index("const V18434_PREMIUM_URL=");b=source.index('const oldWelcome=renderWelcome;',a)
  return source[a:b]
 return JS+'''
function decorateWelcome(){
 const root=document.querySelector('.welcome.v570-career-start'),card=root?.querySelector('.setup-card');if(!card)return;
 const bar=card.querySelector(':scope > .flex.between');if(!bar.querySelector('.futbr147-load-saves'))bar.insertAdjacentHTML('beforeend','<button class="futbr147-load-saves">Carregar save <span class="futbr147-load-count">3</span></button>');
 v18434DecoratePremium(root,card);
}
'''
def fixture(page,source):
 page.goto('about:blank');page.set_content('<style>'+LEGACY+CSS+'</style>'+MARKUP)
 page.add_script_tag(content=r"""
let state=null,locale='pt-BR',v548Session={plan:'free',userId:'test',serverValidated:true};
let auth={access_token:'test-token',expiresAt:Date.now()+600000,user:{id:'test'}};
let result={plan:'free',allowed:true},calls=0,writes=0,opens=[],toastMessage='',pendingResolve=null;
const v548FullAccess=()=>['premium','author'].includes(v548Session?.plan);
const v580GetRemoteSession=()=>auth;
const v580SaveRemoteSession=x=>{writes++;auth=x};
const v580ValidateLicense=async()=>{calls++;if(result==='wait')return new Promise(resolve=>pendingResolve=resolve);if(result==='error')throw Error('offline');return result};
const cleanOldContinue=()=>{},sorted=()=>[1,2,3],toast=t=>toastMessage=t,logo='';
window.FutBRLocale={get:()=>locale};
window.FutBRDesktop={openUrl:async u=>{opens.push(u)}};
const renderWelcome=()=>decorateWelcome();
"""+helper(source)+r"""
window.T={
 render:()=>decorateWelcome(),
 changeRole:plan=>{v548Session=plan?{plan,userId:'test',serverValidated:true}:null;decorateWelcome()},
 changeLang:lang=>{locale=lang;window.dispatchEvent(new CustomEvent('futbr:languagechange'))},
 get:()=>({plan:v548Session?.plan,calls,writes,opens,toastMessage}),
 setResult:x=>result=x,expire:()=>auth.expiresAt=Date.now()-1,
 renew:()=>auth={access_token:'test-token',expiresAt:Date.now()+600000,user:{id:'test'}},
 resolve:x=>pendingResolve?.(x),switchAccount:()=>{v548Session={plan:'free',userId:'other',serverValidated:true};auth={access_token:'new-token',expiresAt:Date.now()+600000,user:{id:'other'}};decorateWelcome()}
};
T.render();
""")
def test(page,source):
 fixture(page,source)
 o=page.locator('.v18434-premium-offer')
 assert o.count()==1 and o.is_visible()
 assert 'Plano atual: Gratuito' in o.inner_text() and 'R$ 19,90' in o.inner_text() and 'pagamento único' in o.inner_text()
 assert o.locator('li').count()==4
 assert page.locator('.v18434-buy').get_attribute('href')=='https://futbrmanager.com.br/#planos'
 assert page.locator('.v18434-buy').get_attribute('rel')=='noopener noreferrer'
 assert page.locator('.futbr147-load-count').inner_text()=='3'
 for _ in range(4):page.evaluate('T.render()')
 assert o.count()==1
 page.locator('.v18434-buy').click()
 assert page.evaluate('T.get()')['opens']==['https://futbrmanager.com.br/#planos']
 assert page.evaluate('T.get()')['plan']=='free' and page.evaluate('T.get()')['calls']==0
 for w,h in ((1920,1080),(1366,768),(1024,600),(780,600)):
  page.set_viewport_size({'width':w,'height':h})
  assert o.is_visible()
  card=page.locator('.setup-card')
  assert card.evaluate('(c)=>getComputedStyle(c).overflowY==="auto"')
  cta=page.locator('[data-action="new-career"]')
  cta.scroll_into_view_if_needed()
  assert cta.evaluate('(e)=>{let r=e.getBoundingClientRect(),c=e.closest(".setup-card").getBoundingClientRect();return r.bottom<=c.bottom+1&&r.bottom<=innerHeight+1&&r.top>=c.top-1}')
  o.scroll_into_view_if_needed()
  assert page.locator('.v18434-buy').is_visible()
 for role in ('premium','author',None):
  page.evaluate('r=>T.changeRole(r)',role);assert o.count()==0
  assert page.locator('[data-action="new-career"]').count()==1
 page.evaluate('T.changeRole("free")')
 for lang,label in [('en','Get Premium'),('es','Quiero Premium'),('pt-PT','Quero ser Premium'),('pt-BR','Quero ser Premium')]:
  page.evaluate('l=>T.changeLang(l)',lang);assert label in page.locator('.v18434-buy').inner_text() and o.count()==1
 def verify(result,status):
  page.evaluate('r=>T.setResult(r)',result);page.locator('.v18434-verify').click();page.wait_for_function('(s)=>document.querySelector(".v18434-status")?.innerText.includes(s)',arg=status)
 verify({'plan':'free','allowed':True},'ainda está no plano')
 verify({'plan':'premium','allowed':False},'ainda está no plano')
 assert page.evaluate('T.get()')['plan']=='free' and page.evaluate('T.get()')['writes']==0
 verify('error','Não foi possível')
 page.evaluate('T.expire()');before=page.evaluate('T.get()')['calls']
 page.locator('.v18434-verify').click()
 assert 'Entre novamente' in o.inner_text() and page.evaluate('T.get()')['calls']==before
 page.evaluate('T.renew();T.setResult("wait")')
 page.locator('.v18434-verify').click();assert page.locator('.v18434-verify').is_disabled()
 page.evaluate('T.switchAccount();T.resolve({plan:"premium",allowed:true})')
 page.wait_for_function('!document.querySelector(".v18434-verify").disabled')
 assert page.evaluate('T.get()')['plan']=='free' and page.evaluate('T.get()')['writes']==0
 page.evaluate('T.changeRole("free");T.renew();T.setResult({plan:"premium",allowed:true})')
 page.locator('.v18434-verify').click();page.wait_for_function('T.get().plan==="premium"')
 assert o.count()==0 and page.evaluate('T.get()')['writes']==1
 assert page.locator('[data-action="new-career"]').count()==1
 assert page.locator('.futbr147-load-count').inner_text()=='3'
 return dict.fromkeys(FIELDS,True)
def main():
 root=None if sys.argv[1]=='--preflight' else Path(sys.argv[1]);source=None
 if root:
  source=(root/'src/index.html').read_text(encoding='utf8');audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from fast_career_io_18435 import verify_18435_inventory
  assert verify_18435_inventory(source,audit)==128
 with sync_playwright() as pw:
  kwargs={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
  if os.getenv('FUTBR_PREFLIGHT_CHROMIUM'):kwargs['executable_path']=os.environ['FUTBR_PREFLIGHT_CHROMIUM']
  b=pw.chromium.launch(**kwargs);page=b.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  report={'version':VERSION,**test(page,source)};b.close();assert not errors,errors
 assert all(report.get(x) is True for x in FIELDS)
 if root:
  report['sourceSha256']=hashlib.sha256(source.encode()).hexdigest();(root/'premium-welcome-18434-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
