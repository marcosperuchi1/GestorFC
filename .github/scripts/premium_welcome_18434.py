"""Show a free-account offer in the authoritative welcome renderer.
No save, price, payment, authentication or access-rule changes.
"""
from pathlib import Path
import sys,json,hashlib
from history_scroll_fast_codec_18433 import apply_edits,verify_18433_inventory
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.434.0'
PUBLISHED_PREDECESSOR_SHA256='f6e5456857f3eda0295535d2ad204adc140a6cbb96925ace7b858ad74f7a6b5c'
MARK='FUTBR_PREMIUM_WELCOME_18434'
STYLE='<style id="futbr-player-honors-grouped-18384">'
CSS=r"""
/* FUTBR_PREMIUM_WELCOME_18434: commercial offer, not a license grant. */
.welcome.v570-career-start .setup-card:has(.v18434-premium-offer){overflow-y:auto!important;overflow-x:hidden!important;min-height:0!important;scrollbar-gutter:stable;overscroll-behavior:contain}
.welcome.v570-career-start .setup-card:has(.v18434-premium-offer) .v548-free-notice,
.welcome.v570-career-start:has(.v18434-premium-offer) #v18178-buy-premium{display:none!important}
.welcome.v570-career-start .v18434-premium-offer{
 flex:0 0 auto!important;margin:6px 0 13px;padding:clamp(10px,1.15vw,17px);
 border:1px solid #caa95a99;border-radius:13px;box-sizing:border-box;
 background:linear-gradient(115deg,#25301a 0%,#17291f 55%,#10251a 100%);
 color:#f7f6e9;box-shadow:inset 0 1px 0 #f4d27c14,0 5px 18px #0002;
 display:grid;gap:10px;text-align:left;line-height:1.35
}
.v18434-premium-offer .v18434-offer-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;min-width:0;flex-wrap:wrap}
.v18434-premium-offer .v18434-plan{display:inline-flex;align-items:center;gap:6px;padding:3px 8px;margin-bottom:6px;border:1px solid #b7cfb14d;border-radius:999px;background:#bcc7b112;color:#d1e8cc;font-size:10px;font-weight:750}
.v18434-premium-offer .v18434-plan:before{content:'';width:6px;height:6px;border-radius:50%;background:#a3b6a5}
.v18434-premium-offer .v18434-title{font-size:clamp(15px,1.25vw,21px);font-weight:850;letter-spacing:-.025em;color:#ffe3a0;line-height:1.17}
.v18434-premium-offer .v18434-subtitle{margin:4px 0 0;color:#c8d5c7;font-size:11px;line-height:1.4}
.v18434-premium-offer .v18434-price{text-align:right;flex:0 0 auto;align-self:center;white-space:nowrap}
.v18434-premium-offer .v18434-price strong{display:block;color:#ffda80;font-size:clamp(21px,1.9vw,29px);font-weight:900;line-height:1.07;font-variant-numeric:tabular-nums}
.v18434-premium-offer .v18434-price small{display:block;color:#d6d1b3;font-size:10px;margin-top:4px}
.v18434-premium-offer .v18434-benefits{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:6px 14px;padding:0;margin:0;list-style:none}
.v18434-premium-offer .v18434-benefits li{display:flex;align-items:flex-start;gap:6px;color:#ecf5e8;font-size:11px;font-weight:600;min-width:0}
.v18434-premium-offer .v18434-benefits li:before{content:'✓';color:#f2d285;font-weight:900;flex:none}
.v18434-premium-offer .v18434-actions{display:flex;align-items:stretch;gap:8px;flex-wrap:wrap}
.v18434-premium-offer .v18434-buy,.v18434-premium-offer .v18434-verify{border-radius:8px;text-decoration:none!important;display:inline-flex;align-items:center;justify-content:center;min-height:35px;padding:7px 13px;cursor:pointer;font-size:11px;font-weight:800;line-height:1.25;white-space:normal;text-align:center}
.v18434-premium-offer .v18434-buy{flex:1 1 150px;background:linear-gradient(100deg,#f6d477,#edb746)!important;color:#21190a!important;border:1px solid #ffe2a6!important;box-shadow:0 2px 9px #0003}
.v18434-premium-offer .v18434-buy:hover{filter:brightness(1.08)}
.v18434-premium-offer .v18434-verify{flex:0 1 auto;background:#ffffff08;color:#dce9d9;border:1px solid #a9c5a15c;font-family:inherit}
.v18434-premium-offer .v18434-verify:disabled{opacity:.65;cursor:wait}
.v18434-premium-offer :is(a,button):focus-visible{outline:2px solid #fff1c3;outline-offset:2px}
.v18434-premium-offer .v18434-note{color:#c6d0be;font-size:10px;margin:0;line-height:1.4}
.v18434-premium-offer .v18434-status{margin:0;color:#ffe09a;font-size:11px}
.v18434-premium-offer .v18434-status:empty{display:none}
@media(max-width:1200px),(max-height:850px){
 .welcome.v570-career-start .v18434-premium-offer{gap:7px;padding:10px 12px;margin:4px 0 9px}
 .v18434-premium-offer .v18434-subtitle,.v18434-premium-offer .v18434-benefits li{font-size:10px}
 .v18434-premium-offer .v18434-plan{margin-bottom:3px}
}
@media(max-width:550px){
 .v18434-premium-offer .v18434-benefits{grid-template-columns:minmax(0,1fr)}
 .v18434-premium-offer .v18434-price{text-align:left}
 .v18434-premium-offer .v18434-verify{flex:1 1 140px}
}
"""
ANCHOR='function decorateWelcome(){'
JS=r"""
const V18434_PREMIUM_URL='https://futbrmanager.com.br/#planos';
const V18434_PREMIUM_COPY={
 'pt-BR':{plan:'Plano atual: Gratuito',title:'Sua carreira, sem limites de escolha',subtitle:'No Gratuito, você começa na 4ª divisão. Com o Premium, escolha seu próximo desafio.',price:'R$ 19,90',payment:'Vitalício · pagamento único',benefits:['Qualquer clube e divisão disponível','Comece também por uma seleção','Atualização de elencos e transferências manuais','Resultado direto, férias e olheiro avançado'],buy:'Quero ser Premium',verify:'Já comprei · verificar',note:'Sem mensalidade. Use no site o mesmo e-mail da sua conta no jogo.',busy:'Consultando sua licença…',pending:'Sua conta ainda está no plano Gratuito. Se já pagou, aguarde a confirmação e verifique novamente.',success:'Premium confirmado! Os recursos estão liberados.',login:'Entre novamente com o mesmo e-mail para verificar sua licença.',error:'Não foi possível verificar agora. Tente de novo em instantes.',buyError:'Acesse futbrmanager.com.br para adquirir o Premium.'},
 'pt-PT':{plan:'Plano atual: Gratuito',title:'A sua carreira, sem limites de escolha',subtitle:'No plano Gratuito, começa na 4.ª divisão. Com o Premium, escolha o seu próximo desafio.',price:'R$ 19,90',payment:'Vitalício · pagamento único',benefits:['Qualquer clube e divisão disponível','Comece também por uma seleção','Atualização de plantéis e transferências manuais','Resultado direto, férias e observação avançada'],buy:'Quero ser Premium',verify:'Já comprei · verificar',note:'Sem mensalidade. Use no site o mesmo e-mail da sua conta no jogo.',busy:'A consultar a sua licença…',pending:'A sua conta ainda está no plano Gratuito. Aguarde a confirmação e verifique novamente.',success:'Premium confirmado! Os recursos estão disponíveis.',login:'Inicie sessão novamente com o mesmo e-mail para verificar a sua licença.',error:'Não foi possível verificar agora. Tente novamente.',buyError:'Aceda a futbrmanager.com.br para adquirir o Premium.'},
 en:{plan:'Current plan: Free',title:'Your career, your choice',subtitle:'Free careers start in the fourth tier. With Premium, choose your next challenge.',price:'R$ 19.90',payment:'Lifetime · one-time payment',benefits:['Any available club and division','Start with a national team','Squad updates and manual transfers','Instant results, holidays and advanced scouting'],buy:'Get Premium',verify:'Already bought · check access',note:'No subscription. Use the same email address as your game account on the website.',busy:'Checking your licence…',pending:'Your account is still on the Free plan. If you have paid, wait for confirmation and check again.',success:'Premium confirmed! Your features are unlocked.',login:'Sign in again with the same email to check your licence.',error:'Could not verify right now. Please try again shortly.',buyError:'Visit futbrmanager.com.br to get Premium.'},
 es:{plan:'Plan actual: Gratuito',title:'Tu carrera, sin límites de elección',subtitle:'En el plan Gratuito empiezas en cuarta división. Con Premium, elige tu próximo desafío.',price:'R$ 19,90',payment:'De por vida · pago único',benefits:['Cualquier club y división disponible','Empieza también con una selección','Actualización de plantillas y traspasos manuales','Resultado directo, vacaciones y ojeador avanzado'],buy:'Quiero Premium',verify:'Ya compré · verificar',note:'Sin mensualidad. Usa en la web el mismo correo electrónico de tu cuenta del juego.',busy:'Consultando tu licencia…',pending:'Tu cuenta sigue en el plan Gratuito. Si ya pagaste, espera la confirmación y vuelve a verificar.',success:'¡Premium confirmado! Las funciones están disponibles.',login:'Inicia sesión de nuevo con el mismo correo para verificar tu licencia.',error:'No se pudo verificar ahora. Inténtalo de nuevo en unos instantes.',buyError:'Visita futbrmanager.com.br para adquirir Premium.'}
};
let v18434LicenseBusy=false;
function v18434Locale(){return window.FutBRLocale?.get?.()||'pt-BR';}
function v18434Copy(){return V18434_PREMIUM_COPY[v18434Locale()]||V18434_PREMIUM_COPY['pt-BR'];}
function v18434FreeWelcome(){return !state&&v548Session?.plan==='free'&&!v548FullAccess();}
function v18434Status(key){
 const panel=document.querySelector('.welcome .v18434-premium-offer');
 if(panel){const status=panel.querySelector('.v18434-status');if(status)status.textContent=v18434Copy()[key]||'';}
}
async function v18434OpenPremium(event){
 if(!window.FutBRDesktop?.openUrl)return; // ordinary browser uses the secure anchor.
 event.preventDefault();
 try{await window.FutBRDesktop.openUrl(V18434_PREMIUM_URL);}
 catch(e){try{window.open(V18434_PREMIUM_URL,'_blank','noopener,noreferrer');}catch(_){v18434Status('buyError');}}
}
async function v18434RefreshLicense(){
 if(v18434LicenseBusy||!v18434FreeWelcome())return;
 const original=v548Session,savedAuth=v580GetRemoteSession();
 if(!savedAuth?.access_token||!savedAuth.user?.id||savedAuth.user.id!==original.userId||Number(savedAuth.expiresAt||0)<=Date.now()){v18434Status('login');return;}
 v18434LicenseBusy=true;
 let button=document.querySelector('.welcome .v18434-verify');if(button)button.disabled=true;
 v18434Status('busy');
 try{
  // This is the existing Supabase license validator. Do not grant access
  // based on a link click, local data, or a client-side payment callback.
  const license=await v580ValidateLicense({access_token:savedAuth.access_token});
  const current=v580GetRemoteSession();
  if(v548Session!==original||state||(typeof v53Creating!=='undefined'&&v53Creating)||(typeof v560CareerLaunch!=='undefined'&&v560CareerLaunch)||!document.querySelector('.welcome.v570-career-start .v18434-premium-offer')||current?.access_token!==savedAuth.access_token||current?.user?.id!==original.userId)return;
  if((license.plan==='premium'||license.plan==='author')&&license.allowed===true){
   v580SaveRemoteSession({...current,license});
   original.plan=license.plan;original.serverValidated=true;
   renderWelcome();toast(v18434Copy().success,'success');
  }else v18434Status('pending');
 }catch(e){if(v548Session===original&&!state)v18434Status('error');}
 finally{v18434LicenseBusy=false;button=document.querySelector('.welcome .v18434-verify');if(button)button.disabled=false;}
}
function v18434DecoratePremium(root,card){
 if(!root||!card)return;
 const existing=card.querySelector('.v18434-premium-offer');
 if(!v18434FreeWelcome()){existing?.remove();return;}
 const locale=v18434Locale();
 if(existing?.dataset.locale===locale)return;
 existing?.remove();
 const t=v18434Copy(),panel=document.createElement('section');
 panel.className='v18434-premium-offer';panel.dataset.locale=locale;panel.setAttribute('data-fbr-no-translate','');panel.setAttribute('aria-label',t.title);
 panel.innerHTML=`<div class="v18434-offer-head"><div><span class="v18434-plan">${t.plan}</span><div class="v18434-title">${t.title}</div><p class="v18434-subtitle">${t.subtitle}</p></div><div class="v18434-price"><strong>${t.price}</strong><small>${t.payment}</small></div></div><ul class="v18434-benefits">${t.benefits.map(x=>'<li>'+x+'</li>').join('')}</ul><div class="v18434-actions"><a class="v18434-buy" href="${V18434_PREMIUM_URL}" target="_blank" rel="noopener noreferrer">${t.buy} ↗</a><button type="button" class="v18434-verify">${t.verify}</button></div><p class="v18434-note">${t.note}</p><p class="v18434-status" role="status" aria-live="polite"></p>`;
 const intro=card.querySelector(':scope > .intro');if(intro)intro.insertAdjacentElement('afterend',panel);else card.prepend(panel);
 panel.querySelector('.v18434-buy').addEventListener('click',v18434OpenPremium);
 const verify=panel.querySelector('.v18434-verify');verify.disabled=v18434LicenseBusy;verify.addEventListener('click',v18434RefreshLicense);
}
window.addEventListener('futbr:languagechange',()=>{
 const root=document.querySelector('.welcome.v570-career-start'),card=root?.querySelector('.setup-card');
 if(card)v18434DecoratePremium(root,card);
});
"""
OLD="""  load.title=n?'Abrir lista de carreiras salvas':'Nenhum save ainda. Você pode iniciar uma nova carreira.';
 }
}
const oldWelcome=renderWelcome;"""
NEW=OLD.replace('\n}\nconst oldWelcome','\n v18434DecoratePremium(root,card);\n}\nconst oldWelcome')
def patch(s,reverse=False):
 return apply_edits(s,[(STYLE,STYLE+'\n'+CSS,'welcome premium styling'),(ANCHOR,JS+'\n'+ANCHOR,'authoritative welcome premium offer'),(OLD,NEW,'attach offer after existing welcome decoration')],reverse)
def version(s,reverse=False):
 edits=[("const EDITION='18.433.0';","const EDITION='18.434.0';"),("window.GestorFC.version='18.433.0';window.GestorFC.visualVersion='18.433.0';","window.GestorFC.version='18.434.0';window.GestorFC.visualVersion='18.434.0';")]
 for a,b in edits:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'desktop version')],reverse)
 return s
def restore_predecessor_18434(s):return version(patch(s,True),True)
def verify_18434_inventory(source,audit):
 assert source.count(MARK)==1
 previous=restore_predecessor_18434(source)
 assert hashlib.sha256(previous.encode()).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published 18.433'
 count=verify_18433_inventory(previous,audit);again=patch(previous)
 if "const EDITION='18.434.0';" in source:again=version(again)
 assert again==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode()).hexdigest()==PUBLISHED_PREDECESSOR_SHA256
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18434_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'freeOnlyOffer':True,'existingOfficialPurchase':True,'sameAuthenticatedLicenseValidator':True,'noLocalPaymentGrant':True,'noGameplayOrSaveChanges':True,'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'premium-welcome-18434-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
