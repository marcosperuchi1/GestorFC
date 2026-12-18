"""Present newly received loans in the original round-completion offer flow.

The world engine still generates proposals exactly as before. A sparse read
flag is saved on displayed offers; no new worker, observer or per-player scan.
"""
from pathlib import Path
import hashlib,json,sys
VERSION="18.396.0"
MARK="FUTBR_LOAN_OFFER_ROUND_18396"
UI=r'''
/* FUTBR_LOAN_OFFER_ROUND_18396 */
const V18396_LOAN_MODAL='v18396-round-loan-offers';
let v18396DisplayedLoanIds=[];
function v18396ValidLoanOffers(){
 if(!v18395UserClub())return [];
 return E.v18395Offers(state).filter(o=>E.player(state,o.playerId)&&E.team(state,o.clubId));
}
function v18396MarkLoanOffersSeen(offers){
 let changed=false;
 for(const o of offers)if(o.seen!==true){o.seen=true;changed=true;}
 if(changed)persist();
}
function v18396ShowLoanOfferCards(ids=null){
 v18395Guard();
 const wanted=ids?new Set(ids):null;
 const rows=v18396ValidLoanOffers().filter(o=>!wanted||wanted.has(o.id));
 if(!rows.length)return false;
 const groups=new Map();
 for(const o of rows){const a=groups.get(o.playerId)||[];a.push(o);groups.set(o.playerId,a);}
 const body=[...groups].map(([pid,offers])=>{
  const p=E.player(state,pid);
  return `<section class="v622-offer-player"><div class="flex between"><div><span class="eyebrow">${esc(v5Role(p))} · ${p.age} anos</span><h3>${esc(p.name)}</h3></div><span class="pill warning">${offers.length} PROPOSTA${offers.length>1?'S':''}</span></div><div class="v622-offer-list">${offers.map(o=>{
   const b=E.team(state,o.clubId),wage=Math.round((Number(p.wage)||0)*o.share/100);
   return `<div class="v622-offer-card" data-v18396-loan-offer="${esc(o.id)}"><div class="v622-offer-club">${badge(b,'small')}<div><strong>${esc(b.name)}</strong><small>${esc(countryName(b.country))} · oferta válida até a jornada ${Number(o.expiresDay)+1}</small><small>${esc(v18395LoanDuration(o.term))}</small></div></div><div class="v622-offer-fee"><strong>${o.share}% do salário</strong><small>${cash(wage)} por jornada · pago pelo destino</small></div><div class="v622-offer-actions">${button('v18396-reject-loan','Recusar','small ghost',`data-offer="${esc(o.id)}"`)}${button('v18396-accept-loan','Aceitar','small primary',`data-offer="${esc(o.id)}"`)}</div></div>`;
  }).join('')}</div></section>`;
 }).join('<div class="divider"></div>');
 modal(modalHead('Propostas de empréstimo recebidas','Jogadores disponibilizados para empréstimo')+`<div class="modal-body v18396-loan-offers-body">${body}<p class="tiny muted mt16">Decidir depois mantém a proposta disponível no Mercado → Meus empréstimos até o prazo de validade. Recusar mantém o jogador disponível para empréstimo.</p></div><div class="modal-footer">${button('close','Decidir depois','secondary')}</div>`,V18396_LOAN_MODAL,'wide');
 // Save only the IDs actually rendered, then show only fresh IDs on later rounds.
 if(modalKind!==V18396_LOAN_MODAL)return false;
 v18396DisplayedLoanIds=rows.map(o=>o.id);
 v18396MarkLoanOffersSeen(rows);
 return true;
}
function v18396CanAutoOpenLoanOffers(){
 return !!(state&&view==='squad'&&!modalKind&&v18395UserClub()&&!state.live&&!state.vacation?.active&&
  !v53Creating&&!v53Sim?.active&&!v53Sim?.starting&&!v53Sim?.syncing&&!v53Sim?.patching&&
  v622Settings().offerPopup);
}
function v18396MaybeOpenFreshLoanOffers(){
 if(!v18396CanAutoOpenLoanOffers())return false;
 const fresh=v18396ValidLoanOffers().filter(o=>o.seen!==true);
 if(!fresh.length)return false;
 return v18396ShowLoanOfferCards(fresh.map(o=>o.id));
}
// Use the same completion trigger, manual/fast-round paths, preference,
// and priority as permanent transfer proposals. Do not compete with them.
const v18396BaseMaybeTransferOffers=v622MaybeOpenOffers;
v622MaybeOpenOffers=function(...args){
 const out=v18396BaseMaybeTransferOffers(...args);
 if(!modalKind)v18396MaybeOpenFreshLoanOffers();
 return out;
};
// The original render and modal open run within one JS task, before the
// browser can paint the newly completed squad screen. Keep its timer as a
// fallback for the original simulation handoff; seen flags prevent duplicates.
const v18396BaseOpenSquad=v552OpenSquadAfterRound;
v552OpenSquadAfterRound=function(...args){
 const out=v18396BaseOpenSquad(...args);
 if(state&&view==='squad'&&!modalKind&&!v53Sim?.active&&!v53Sim?.starting&&!v53Sim?.syncing&&!v53Sim?.patching)v622MaybeOpenOffers();
 return out;
};
// If both kinds arrive, let the ordinary offer modal finish first and
// then reveal fresh loans without interrupting an already open window.
const v18396BaseCloseModal=closeModal;
closeModal=function(...args){
 const wasTransfer=modalKind==='transfer-offers',before=state,club=state?.user;
 const out=v18396BaseCloseModal(...args);
 if(wasTransfer&&before&&view==='squad')queueMicrotask(()=>{
   if(state===before&&state?.user===club&&!modalKind)v18396MaybeOpenFreshLoanOffers();
 });
 return out;
};
// Visiting the existing manager is another legitimate way to see proposals.
const v18396BaseLoanManager=v18395LoanManager;
v18395LoanManager=function(...args){
 const out=v18396BaseLoanManager(...args);
 if(modalKind==='v18395-loans')v18396MarkLoanOffersSeen(v18396ValidLoanOffers());
 return out;
};
// Same squad header affordance as ordinary transfers; deferred proposals
// remain accessible here and under Mercado even with automatic popups off.
const v18396BaseSquadPage=squadPage;
squadPage=function(...args){
 const html=v18396BaseSquadPage(...args),n=v18396ValidLoanOffers().length;
 if(!n)return html;
 const box=document.createElement('div');box.innerHTML=html;
 const head=box.querySelector('.v553-squad-head,.panel-head');
 if(head&&!head.querySelector('[data-action="v18396-open-loan-offers"]'))
   head.insertAdjacentHTML('beforeend',button('v18396-open-loan-offers',icon('transfer',13)+' Empréstimos ('+n+')','small secondary'));
 return box.innerHTML;
};
const v18396BaseAct=act;
act=function(el,...args){
 const a=el?.dataset?.action;
 if(!a?.startsWith('v18396-'))return v18396BaseAct(el,...args);
 try{
  v18395Guard();
  if(a==='v18396-open-loan-offers'){
    if(!v18396ShowLoanOfferCards())toast('Não há propostas pendentes no momento.','warn');
    return;
  }
  if(!['v18396-accept-loan','v18396-reject-loan'].includes(a)||modalKind!==V18396_LOAN_MODAL)return;
  const id=el.dataset.offer;
  if(!v18396DisplayedLoanIds.includes(id))throw Error('Esta proposta não está mais disponível.');
  const visible=v18396DisplayedLoanIds.filter(x=>x!==id);
  if(a==='v18396-accept-loan'){
    E.v18395Accept(state,id);toast('Empréstimo confirmado!','success');
  }else{
    E.v18395Reject(state,id);toast('Proposta recusada. O jogador continua disponível para empréstimo.','success');
  }
  // Existing engine acceptance/rejection remains authoritative. The unhandled
  // proposals in this dialog remain available; no new offer is marked seen.
  persist();closeModal();render();
  if(visible.length)v18396ShowLoanOfferCards(visible);
 }catch(error){toast(error?.message||String(error),'warn');}
};
'''
def once(s,old,new,label):
 if s.count(old)!=1:raise RuntimeError('18.396 '+label+' anchor count '+str(s.count(old)))
 return s.replace(old,new,1)

def install(s):
 if MARK in s:raise RuntimeError("18.396 already installed")
 for m in ("FUTBR_PLAYER_LOANS_18395","FUTBR_PLAYER_LOANS_UI_18395","FUTBR_CAREER_START_PREVIEW_18394"):
  if m not in s:raise RuntimeError("18.396 predecessor missing: "+m)
 # New proposals start unread; existing saved offers without this flag remain valid.
 s=once(s,"ownerId:from.id,clubId:to.id,year,expiresDay:day+5,term:l.term,share:l.share});",
           "ownerId:from.id,clubId:to.id,year,expiresDay:day+5,term:l.term,share:l.share,seen:false});","unread proposal")
 # Mirror the permanent transfer's two-jornada rejection cooldown, per listing.
 old="""    if(!v18395Offers(s).some(o=>o.id===offerId))throw Error('Proposta indisponível.');
    s.v18395LoanOffers=s.v18395LoanOffers.filter(o=>o.id!==offerId);"""
 new="""    const o=v18395Offers(s).find(o=>o.id===offerId);
    if(!o)throw Error('Proposta indisponível.');
    const l=s.v18395LoanListings?.[o.playerId];
    if(l){l.rejected??={};l.rejected[o.clubId]=Number(s.day)||0;}
    s.v18395LoanOffers=s.v18395LoanOffers.filter(o=>o.id!==offerId);"""
 s=once(s,old,new,"rejection cooldown")
 old="const to=clubs[(start+j)%n];if(to.id===from.id||existing.some(o=>o.clubId===to.id))continue;"
 new="const to=clubs[(start+j)%n];if(to.id===from.id||existing.some(o=>o.clubId===to.id)||day-Number(l.rejected?.[to.id]??-99)<=2)continue;"
 s=once(s,old,new,"respect rejected-club cooldown")
 start=s.index('let state=null,saved=null');end=s.index('</script>',start);anchor=s.rfind('})();',start,end)
 if not start<s.index('function v622MaybeOpenOffers()')<s.index('/* FUTBR_PLAYER_LOANS_UI_18395 */')<anchor<end:
  raise RuntimeError("Original offer dispatch is not in the protected game scope")
 return s[:anchor]+UI+'\n'+s[anchor:]

def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';src=p.read_text(encoding='utf-8')
 final=install(src);p.write_text(final,encoding='utf-8')
 report={'ok':True,'version':VERSION,'samePostRoundTransferHook':True,'unreadFlagsInExistingSparseOffers':True,
    'transferOffersPriority':True,'manualDeferredInbox':True,'rejectionCooldown':True,'originalWorkerAndSaveFormatUnchanged':True,
    'sourceSha256':hashlib.sha256(final.encode()).hexdigest()}
 (root/'loan-offer-round-18396-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
