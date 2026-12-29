"""Persistent full-screen sale decision inbox and bounded annual AI facilities."""
from pathlib import Path
import hashlib,json,sys
VERSION='18.430.0'
PREDECESSOR='18.429.0'
PUBLISHED_PREDECESSOR_SHA256='51cf719b21860660ed8433e02843190cff0d27eed70c0fd544671f0caac09a00'
MARK='FUTBR_SALE_INBOX_INFRA_18430'
ENGINE=r"""
  /* FUTBR_SALE_INBOX_INFRA_18430 */
  function v18430InvestAI(s){
    const year=Number(s?.year);
    if(!Number.isInteger(year)||s.v18430InfraYear===year||!Array.isArray(s.teams))return 0;
    const types=['training','youth','medical'];let investments=0;
    for(const t of s.teams){
      if(!t||t.v18397Inactive||!t.id||(s.userEmployed!==false&&t.id===s.user)||!Array.isArray(t.ledger))continue;
      const balance=Number(t.balance);if(!Number.isFinite(balance)||balance<1000000)continue;
      // Prioritize the lowest facility. A stable annual rotation breaks ties,
      // so no RNG calls, roster traversal, or extra per-round simulations.
      const start=hash5(String(t.id)+'|'+year+'|infra')%types.length;
      let best=null,bestLevel=6,bestCost=0;
      for(let i=0;i<types.length;i++){
        const type=types[(start+i)%types.length],level=Number(t[type+'Level']);
        if(!Number.isInteger(level)||level<1||level>=5||level>=bestLevel)continue;
        const cost=upgradeCost(t,type);
        if(!Number.isFinite(cost)||cost<=0||cost>balance*.20||balance-cost<1000000)continue;
        best=type;bestLevel=level;bestCost=cost;
      }
      if(!best)continue;
      // The exact manual-upgrade prices and existing financial ledger are
      // authoritative. No free levels and no new worldwide financial records.
      ledger(s,t,'Infraestrutura',-bestCost,best);
      t[best+'Level']=bestLevel+1;investments++;
    }
    s.v18430InfraYear=year;
    return investments;
  }
  const v18430PreviousNextSeason=nextSeason;
  nextSeason=function(s,...args){
    const before=Number(s?.year),out=v18430PreviousNextSeason(s,...args);
    if(Number(s?.year)>before)v18430InvestAI(s);
    return out;
  };
"""
INBOX_START="""function v622OfferModal(playerId=null){
 v622CleanOffers(state);let rows=v622PendingOffers(state,playerId);if(!rows.length){toast('Não há propostas pendentes no momento.','warn');return;}
 rows.forEach(o=>o.seen=true);persist();"""
INBOX_NEW="""let v18430SaleScope=null;
function v18430RefreshSaleInbox(){
 // Render the underlying squad/finances without closing the active inbox:
 // a close would trigger the next-round/loan handoff and lose the batch.
 render();
 if(modalKind==='transfer-offers')v622OfferModal(v18430SaleScope,true);
}
function v622OfferModal(playerId=null,keepOpen=false){
 v622CleanOffers(state);let rows=v622PendingOffers(state,playerId);if(!rows.length&&!keepOpen){toast('Não há propostas pendentes no momento.','warn');return;}
 v18430SaleScope=playerId;
 if(rows.some(o=>o.seen!==true)){rows.forEach(o=>o.seen=true);persist();}"""
INBOX_END=""" modal(modalHead('Propostas recebidas','Jogadores colocados à venda')+`<div class="modal-body">${body}<p class="tiny muted mt16">Recusar uma proposta mantém o jogador à venda. O mesmo clube aguarda algumas jornadas antes de tentar novamente.</p></div><div class="modal-footer">${button('close','Decidir depois','secondary')}</div>`,'transfer-offers','wide');"""
INBOX_END_NEW=""" const html=modalHead('Propostas recebidas',rows.length+' proposta(s) pendente(s) · '+grouped.size+' jogador(es)')+`<div class="modal-body v18430-sale-body"><div class="v18430-sale-content">${body||'<div class="v18430-sale-empty"><h3>Nenhuma proposta pendente</h3><p class="muted">Todas as propostas desta janela foram analisadas.</p></div>'}</div></div><div class="modal-footer">${button('close','Fechar','secondary')}</div>`;
 const panel=keepOpen&&modalKind==='transfer-offers'?document.querySelector('#modal-root .v18430-sale-fullscreen'):null;
 if(panel){
  const scroll=panel.querySelector('.v18430-sale-body')?.scrollTop||0;
  panel.innerHTML=html;
  const next=panel.querySelector('.v18430-sale-body');
  if(next)next.scrollTop=scroll;
  (panel.querySelector('[data-action="v622-accept-offer"]')||panel.querySelector('.modal-footer [data-action="close"]'))?.focus({preventScroll:true});
 }else modal(html,'transfer-offers','v18430-sale-fullscreen');"""
ACCEPT_OLD="E.sell(state,q);state.v622TransferOffers=(state.v622TransferOffers||[]).filter(x=>x.playerId!==p.id);persist();closeModal();render();toast(p.name+' vendido ao '+to.name+' por '+cash(o.fee)+'.','success');"
ACCEPT_NEW=ACCEPT_OLD.replace('persist();closeModal();render();','v622CleanOffers(state);persist();v18430RefreshSaleInbox();')
REJECT_OLD="state.v622TransferOffers=(state.v622TransferOffers||[]).filter(x=>x.id!==id);persist();const left=v622PendingOffers(state);if(left.length)v622OfferModal();else{closeModal();render();toast('Proposta recusada. O jogador continua à venda.');}"
REJECT_NEW="state.v622TransferOffers=(state.v622TransferOffers||[]).filter(x=>x.id!==id);v622CleanOffers(state);persist();v18430RefreshSaleInbox();toast('Proposta recusada. O jogador continua à venda.');"
STALE_OLD="""v622CleanOffers(state);persist();closeModal();render();
  if(v622PendingOffers().length)v622OfferModal();
  toast('A proposta foi retirada porque o comprador não pode mais concluir a transferência.','warn');return;"""
STALE_NEW="""v622CleanOffers(state);persist();v18430RefreshSaleInbox();
  toast('A proposta foi retirada porque o comprador não pode mais concluir a transferência.','warn');return;"""
CSS=r"""
/* FUTBR_SALE_INBOX_FULLSCREEN_18430 */
#modal-root>.overlay:has(>.v18430-sale-fullscreen){padding:0!important;align-items:stretch!important;justify-content:stretch!important;overflow:hidden!important}
#modal-root .modal.v18430-sale-fullscreen{position:relative!important;width:100vw!important;max-width:none!important;height:100vh!important;height:100dvh!important;max-height:none!important;margin:0!important;border-radius:0!important;display:flex!important;flex-direction:column!important;overflow:hidden!important}
#modal-root .v18430-sale-fullscreen>.modal-header,#modal-root .v18430-sale-fullscreen>.modal-footer{flex:0 0 auto!important}
#modal-root .v18430-sale-fullscreen>.v18430-sale-body{flex:1 1 auto!important;min-height:0!important;overflow:auto!important;overscroll-behavior:contain;padding:20px 24px!important}
.v18430-sale-content{width:100%;max-width:1660px;margin:0 auto;display:flex;flex-direction:column;gap:14px}
.v18430-sale-content .v622-offer-player{padding:14px;border:1px solid var(--line);border-radius:12px}
.v18430-sale-content .divider{display:none}
.v18430-sale-empty{padding:48px 16px;text-align:center}
@media(max-width:760px){
 #modal-root .v18430-sale-fullscreen>.v18430-sale-body{padding:12px!important}
 .v18430-sale-content .v622-offer-player{padding:10px}
 .v18430-sale-content .v622-offer-card{grid-template-columns:1fr!important;gap:9px}
 .v18430-sale-content .v622-offer-actions{justify-content:flex-end;flex-wrap:wrap}
}
"""
def edits():
 return [
 ('return {v18395Record,',ENGINE+'\n  return {v18395Record,','annual club investment in shared engine'),
 (INBOX_START,INBOX_NEW,'sale inbox scope and empty refresh'),
 (INBOX_END,INBOX_END_NEW,'full-screen panel and in-place redraw'),
 (ACCEPT_OLD,ACCEPT_NEW,'keep pending sales after acceptance'),
 (REJECT_OLD,REJECT_NEW,'keep pending sales after rejection'),
 (STALE_OLD,STALE_NEW,'keep pending sales after insolvency pruning'),
 ('Treino ${t.trainingLevel||1} · Base ${t.youthLevel||1} · Médico ${t.medicalLevel||1}','Treino ${t.trainingLevel||1}/5 · Base ${t.youthLevel||1}/5 · Médico ${t.medicalLevel||1}/5','display actual capped facility levels'),
 ('<style id="futbr-player-honors-grouped-18384">','<style id="futbr-player-honors-grouped-18384">\n'+CSS,'full-screen style')]
def patch(s,reverse=False):
 from optimize_runtime_18421 import apply_edits
 return apply_edits(s,edits(),reverse)
def set_version(s,reverse=False):
 from optimize_runtime_18421 import apply_edits
 for a,b in [("const EDITION='18.429.0';","const EDITION='18.430.0';"),("window.GestorFC.version='18.429.0';window.GestorFC.visualVersion='18.429.0';","window.GestorFC.version='18.430.0';window.GestorFC.visualVersion='18.430.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'version')],reverse)
 return s
def restore_predecessor_18430(source):
 return set_version(patch(source,True),True)
def verify_18430_inventory(source,audit):
 from organize_honors_names_cups_18429 import verify_18429_inventory
 from fix_career_start_preview_18394 import executable_inventory
 assert source.count(MARK)==1
 previous=restore_predecessor_18430(source)
 assert hashlib.sha256(previous.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published 18.429'
 count=verify_18429_inventory(previous,audit)
 again=patch(previous)
 if "const EDITION='18.430.0';" in source:again=set_version(again)
 assert again==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18430_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'saleInboxFullscreen':True,'individualDecisionsRemainOpen':True,'existingSaleValidationPreserved':True,'annualAIInvestment':True,'manualClubControlPreserved':True,'noPlayerScan':True,'saveFormatUnchanged':True,'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'sale-inbox-infra-18430-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
