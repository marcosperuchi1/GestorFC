"""FutBR 18.395 candidate: temporary registrations, not permanent transfers.
The actual engine closure is also serialized into the vacation Web Worker.
Loans are sparse career data; no new player, full-world copy or new database.
"""
from pathlib import Path
import json, hashlib, re, sys
VERSION='18.395.0'
MARK='FUTBR_PLAYER_LOANS_18395'
CORE=r'''
  /* FUTBR_PLAYER_LOANS_18395 */
  const V18395_MAX_ACTIVE=160,V18395_MAX_CLUB=4,V18395_MAX_LISTED=8;
  const v18395Record=(s,id)=>s?.v18395Loans?.[id]||null;
  const v18395Ids=(t,key)=>Array.isArray(t?.[key])?t[key]:[];
  const v18395Has=(s,id)=>!!v18395Record(s,id);
  const v18395Terms=(term,share)=>['half','end'].includes(term)&&[25,50,75,100].includes(Number(share));
  function v18395Hash(v){
    let h=2166136261;for(const c of String(v)){h^=c.charCodeAt(0);h=Math.imul(h,16777619);}return h>>>0;
  }
  function v18395Date(s,term){
    const days=s.schedule||[],len=days.length,day=Number(s.day)||0;
    let end=len;
    if(term==='half'){
      // Six calendar months when dates exist, otherwise half the season's jornadas;
      // every first-release loan is capped by the current season's ending.
      const d=days[day]?.calendarDate;
      if(/^\d{4}-\d{2}-\d{2}$/.test(d||'')){
        const target=new Date(d+'T00:00:00Z');target.setUTCMonth(target.getUTCMonth()+6);
        const iso=target.toISOString().slice(0,10);
        const i=days.findIndex((x,j)=>j>day&&x.calendarDate>=iso);
        if(i>=0)end=i;
      }else end=Math.min(len,day+Math.ceil(len/2));
    }
    return {year:Number(s.year),day:term==='end'||end===len?null:end,date:days[Math.min(end,len-1)]?.calendarDate||'',term};
  }
  function v18395OwnFloor(s,t,p){
    if(!p||!t?.roster?.includes(p.id))return false;
    const ids=t.roster.filter(id=>id!==p.id&&!v18395Has(s,id));
    const floor={GOL:2,LAT:3,ZAG:3,VOL:2,MEI:3,ATA:3};
    return ids.length>=18&&ids.filter(id=>player(s,id)?.pos===p.pos).length>=(floor[p.pos]||2);
  }
  function v18395CanLend(s,p,from){
    if(!s||s.seasonDone||s.live||!p||!from||p.clubId!==from.id||!from.roster?.includes(p.id)||
       p.squad==='youth'||p.proReserve||p.injury||p.v579ManualRetire||v18395Has(s,p.id))return 'Atleta indisponível para empréstimo.';
    if(Number(p.contract)<2)return 'O contrato precisa permanecer válido após o retorno.';
    if(v18395Ids(from,'v18395LoanOut').length>=V18395_MAX_CLUB)return 'Limite de quatro atletas cedidos por clube.';
    if(!v18395OwnFloor(s,from,p))return 'O clube precisa preservar seu elenco permanente e a reposição por posição.';
    if((s.schedule?.length||0)-(Number(s.day)||0)<3)return 'A temporada está próxima do encerramento.';
    if(Object.keys(s.v18395Loans||{}).length>=V18395_MAX_ACTIVE)return 'Limite de empréstimos simultâneos nesta carreira.';
    return '';
  }
  function v18395SportFit(s,p,from,to,share,aiOwner){
    const reason=v18395CanLend(s,p,from);if(reason)return reason;
    if(!to||from.id===to.id||to.roster.includes(p.id))return 'Clube de destino inválido.';
    if(v18395Ids(to,'v18395LoanIn').length>=V18395_MAX_CLUB||
       to.roster.length+v18395Ids(to,'v18395LoanOut').length>=60)return 'O clube de destino não tem vaga para o empréstimo.';
    const q=overall(p),age=Number(p.age)||25,base=Number(to.base)||50,origin=Number(from.base)||50;
    if(q-base>16||(p.star&&q-base>9)||origin-base>26)return 'O atleta prefere um projeto esportivo compatível com sua carreira.';
    if(aiOwner){
      if(p.star)return 'O clube não deseja ceder um dos seus jogadores de destaque.';
      const better=from.roster.filter(id=>id!==p.id&&!v18395Has(s,id)&&player(s,id)?.pos===p.pos&&overall(player(s,id))>=q).length;
      if(!p.listed&&better<2&&age>20)return 'O clube considera o atleta importante para o elenco.';
    }
    const portion=Math.round((Number(p.wage)||0)*Number(share)/100);
    if(to.balance<portion*4)return 'O destino não possui caixa para assumir sua parte dos salários.';
    return '';
  }
  function v18395TransferLog(s,p,from,to,reason){
    s.transfers??=[];s.transfers.unshift({year:s.year,day:s.day,id:p.id,name:p.name,natCode:p.natCode||'UNK',
      pos:p.pos,ovr:overall(p),star:!!p.star,from:from.id,fromName:from.name,to:to.id,toName:to.name,fee:0,reason});
    if(s.transfers.length>1400)s.transfers.length=1400;
  }
  function v18395Move(s,p,from,to){
    // Existing per-club statistic splitter isolates the old club before moving.
    v18116SplitTransferredPlayer(s,p.id,from.id);
    from.roster=from.roster.filter(id=>id!==p.id);
    if(!to.roster.includes(p.id))to.roster.push(p.id);
    p.clubId=to.id;p.squad='senior';p.listed=false;p.lastTransfer={year:s.year,day:s.day};
    delete p.v622ListedAt;p.marketInterest586=[];
    p.ban=banFor(p,eligibilityKey(s,to));p.cardCount=disciplineRecord(p,eligibilityKey(s,to)).accumulated;
    // A legal registration must survive secondary lineup repairs even on an imported save.
    try{repairLineup(s,from);repairLineup(s,to);}catch(e){}
    try{strength(s,from);strength(s,to);}catch(e){}
    invalidateMarket(s);
  }
  function v18395CleanListing(s,id){
    if(s.v18395LoanListings)delete s.v18395LoanListings[id];
    if(Array.isArray(s.v18395LoanOffers))s.v18395LoanOffers=s.v18395LoanOffers.filter(o=>o.playerId!==id);
  }
  function v18395Start(s,id,fromId,toId,term,share,aiOwner=false){
    const p=player(s,id),from=team(s,fromId),to=team(s,toId);
    if(!v18395Terms(term,share))throw Error('Condições de empréstimo inválidas.');
    const reason=v18395SportFit(s,p,from,to,share,aiOwner);if(reason)throw Error(reason);
    const expiry=v18395Date(s,term);
    const rec={playerId:id,ownerId:from.id,clubId:to.id,year:Number(s.year),startDay:Number(s.day)||0,
      endYear:expiry.year,endDay:expiry.day,endDate:expiry.date,term,share:Number(share)};
    // Contract length, full wage, identity, age and all stats are untouched.
    (s.v18395Loans??={})[id]=rec;(from.v18395LoanOut??=[]).push(id);(to.v18395LoanIn??=[]).push(id);
    v18395Move(s,p,from,to);v18395CleanListing(s,id);
    if(Array.isArray(s.v622TransferOffers))s.v622TransferOffers=s.v622TransferOffers.filter(o=>o.playerId!==id);
    v18395TransferLog(s,p,from,to,'Empréstimo');
    if([from.id,to.id].includes(s.user))news(s,'Empréstimo confirmado',p.name+' foi emprestado para '+to.name+'.','good');
    return rec;
  }
  function v18395Return(s,id){
    const rec=v18395Record(s,id);if(!rec)return false;
    const p=player(s,id),from=team(s,rec.clubId),to=team(s,rec.ownerId);
    // A malformed foreign save is not allowed to silently delete or duplicate an identity.
    if(!p||!from||!to||p.clubId!==from.id||!from.roster.includes(id))return false;
    from.v18395LoanIn=v18395Ids(from,'v18395LoanIn').filter(x=>x!==id);
    to.v18395LoanOut=v18395Ids(to,'v18395LoanOut').filter(x=>x!==id);
    delete s.v18395Loans[id];
    v18395Move(s,p,from,to);v18395TransferLog(s,p,from,to,'Retorno de empréstimo');
    if([from.id,to.id].includes(s.user))news(s,'Fim do empréstimo',p.name+' retornou ao '+to.name+'.','info');
    return true;
  }
  function v18395Expire(s,force=false){
    if(!s?.v18395Loans)return 0;let n=0;
    for(const [id,r] of Object.entries(s.v18395Loans)){
      // The cap extends no contract into the next season.
      if(force||Number(s.year)>r.endYear||(Number(s.year)===r.endYear&&(s.seasonDone||(r.endDay!==null&&Number(s.day)>=r.endDay)))){
        if(v18395Return(s,id))n++;
      }
    }return n;
  }
  function v18395List(s,id,term,share){
    const p=player(s,id),t=team(s,s.user);
    if(!s.userEmployed||s.v640National?.userTeam||!v18395Terms(term,share))throw Error('Condições de empréstimo inválidas.');
    const reason=v18395CanLend(s,p,t);if(reason)throw Error(reason);
    const list=s.v18395LoanListings??={};
    if(!list[id]&&Object.keys(list).length>=V18395_MAX_LISTED)throw Error('Limite de oito anúncios de empréstimo.');
    p.listed=false;delete p.v622ListedAt;
    if(Array.isArray(s.v622TransferOffers))s.v622TransferOffers=s.v622TransferOffers.filter(o=>o.playerId!==id);
    v18395CleanListing(s,id);
    list[id]={playerId:id,ownerId:t.id,year:Number(s.year),day:Number(s.day)||0,term,share:Number(share)};
    invalidateMarket(s);return list[id];
  }
  function v18395Withdraw(s,id){
    if(s?.v18395LoanListings?.[id]?.ownerId!==s.user)throw Error('Anúncio indisponível.');
    v18395CleanListing(s,id);return true;
  }
  function v18395Offers(s,id){
    return (s?.v18395LoanOffers||[]).filter(o=>o.ownerId===s.user&&o.year===Number(s.year)&&
      o.expiresDay>=Number(s.day)&&(id==null||o.playerId===id)&&s.v18395LoanListings?.[o.playerId]);
  }
  function v18395Accept(s,offerId){
    if(!s.userEmployed||s.v640National?.userTeam)throw Error('Assuma um clube antes de negociar.');
    const o=v18395Offers(s).find(x=>x.id===offerId);
    if(!o)throw Error('Esta proposta venceu.');
    return v18395Start(s,o.playerId,o.ownerId,o.clubId,o.term,o.share,false);
  }
  function v18395Reject(s,offerId){
    if(!v18395Offers(s).some(o=>o.id===offerId))throw Error('Proposta indisponível.');
    s.v18395LoanOffers=s.v18395LoanOffers.filter(o=>o.id!==offerId);
  }
  function v18395Request(s,id,term,share){
    if(!s?.userEmployed||s.v640National?.userTeam)throw Error('Assuma um clube antes de negociar.');
    const p=player(s,id);
    if(!p?.clubId||p.clubId===s.user)throw Error('Este atleta não pertence a outro clube.');
    return v18395Start(s,id,p.clubId,s.user,term,share,true);
  }
  function v18395Round(s,stage){
    if(!s)return;
    v18395Expire(s);if(s.seasonDone){s.v18395LoanListings={};s.v18395LoanOffers=[];return;}
    const day=Number(s.day)||0,year=Number(s.year)||0,clubs=s.teams||[],n=clubs.length;
    if(!n||s.v18395Pulse===year+'|'+day)return;
    s.v18395Pulse=year+'|'+day;
    const listings=s.v18395LoanListings||{};
    for(const [id,l] of Object.entries(listings)){
      if(l.year!==year||l.ownerId!==s.user||!s.userEmployed||player(s,id)?.clubId!==l.ownerId||v18395Has(s,id)||player(s,id)?.listed)v18395CleanListing(s,id);
    }
    if(s.v18395LoanOffers)s.v18395LoanOffers=s.v18395LoanOffers.filter(o=>o.year===year&&o.expiresDay>=day&&listings[o.playerId]);
    if(s.userEmployed){
      for(const [id,l] of Object.entries(listings)){
        if(l.ownerId!==s.user||day<=l.day)continue;
        const p=player(s,id),from=team(s,l.ownerId);if(v18395CanLend(s,p,from))continue;
        const existing=v18395Offers(s,id);if(existing.length>=3)continue;
        const start=v18395Hash(year+'|'+day+'|'+id)%n;
        // Bounded rotating sample: no world-wide roster walk for each listing.
        for(let j=0;j<Math.min(36,n);j++){
          const to=clubs[(start+j)%n];if(to.id===from.id||existing.some(o=>o.clubId===to.id))continue;
          if(v18395SportFit(s,p,from,to,l.share,false))continue;
          const count=to.roster.filter(x=>player(s,x)?.pos===p.pos).length;
          if(count>=(p.pos==='GOL'?4:7)||to.roster.length>32)continue;
          (s.v18395LoanOffers??=[]).push({id:'loan-'+year+'-'+day+'-'+id+'-'+to.id,playerId:id,
           ownerId:from.id,clubId:to.id,year,expiresDay:day+5,term:l.term,share:l.share});
          break;
        }
      }
    }
    // Small, deterministic AI-to-AI pilot: no random changes to match simulation.
    if(stage?.type!=='league'||day%5!==0||n<2||((s.schedule?.length||0)-day)<8)return;
    const start=v18395Hash(year+'|'+day+'|ai-loan')%n;
    for(let i=0;i<Math.min(n,8);i++){
      const seller=clubs[(start+i)%n];
      if(seller.id===s.user||seller.roster.length<24)continue;
      const pool=seller.roster.map(id=>player(s,id)).filter(p=>p&&!p.star&&Number(p.age)<=24&&!v18395CanLend(s,p,seller))
       .sort((a,b)=>overall(a)-overall(b)).slice(0,3);
      for(const p of pool)for(let j=1;j<=Math.min(12,n-1);j++){
        const buyer=clubs[(start+i+j*17)%n];
        if(buyer.id===s.user||buyer.country!==seller.country||buyer.roster.length>28||
           v18395SportFit(s,p,seller,buyer,75,true))continue;
        if(buyer.roster.filter(id=>player(s,id)?.pos===p.pos).length>=(p.pos==='GOL'?3:5))continue;
        try{v18395Start(s,p.id,seller.id,buyer.id,'half',75,true);}catch(e){return;}
        return;
      }
    }
  }
  // Each club only looks at its own sparse loan vectors when summing salaries.
  const v18395BasePayroll=payroll;
  payroll=function(s,t){
    let total=v18395BasePayroll(s,t);
    for(const id of v18395Ids(t,'v18395LoanIn')){
      const r=v18395Record(s,id),p=player(s,id);if(r&&p&&r.clubId===t.id)total-=p.wage-Math.round(p.wage*r.share/100);
    }
    for(const id of v18395Ids(t,'v18395LoanOut')){
      const r=v18395Record(s,id),p=player(s,id);if(r&&p&&r.ownerId===t.id)total+=p.wage-Math.round(p.wage*r.share/100);
    }
    return total;
  };
  const v18395BaseCanSell=canSell;
  canSell=function(s,t,id){
    if(v18395Has(s,id))return 'Atleta emprestado: o vínculo pertence ao clube de origem.';
    if(v18395Ids(t,'v18395LoanIn').length&&!v18395OwnFloor(s,t,player(s,id)))
      return 'O clube precisa manter o elenco mínimo permanente após os retornos.';
    return v18395BaseCanSell(s,t,id);
  };
  const v18395BaseExecute=executeTransfer;
  executeTransfer=function(s,id,from,to,...args){
    const reason=v18395Has(s,id)?'Atleta emprestado não pode ser vendido.':
      to&&v18395Ids(to,'v18395LoanOut').length&&to.roster.length+v18395Ids(to,'v18395LoanOut').length>=60?
        'O destino deve reservar vagas para atletas emprestados.':
        from&&v18395Ids(from,'v18395LoanIn').length&&!v18395OwnFloor(s,from,player(s,id))?
        'O elenco permanente seria insuficiente após os retornos.':'';
    if(reason){if(s.currentTradeReason&&!String(s.currentTradeReason).startsWith('Reequilíbrio de posições'))return false;throw Error(reason);}
    const out=v18395BaseExecute(s,id,from,to,...args);
    if(out!==false)v18395CleanListing(s,id);
    return out;
  };
  const v18395BaseRenew=renew;
  renew=function(s,id,...args){if(v18395Has(s,id))throw Error('A renovação é responsabilidade do clube de origem.');return v18395BaseRenew(s,id,...args);};
  const v18395BaseNormalize=normalizeClubSquad;
  normalizeClubSquad=function(s,t,initial=false){
    // Preserve active loan registrations from legacy trimming/demotion rules.
    if(!initial&&v18395Ids(t,'v18395LoanIn').length)return t;
    return v18395BaseNormalize(s,t,initial);
  };
  const v18395BaseDay=advanceDay,v18395BaseAsyncDay=advanceDayAsync,v18395BaseSeason=nextSeason;
  advanceDay=function(s,...args){const stage=v18395BaseDay(s,...args);v18395Round(s,stage);return stage;};
  advanceDayAsync=async function(s,...args){const stage=await v18395BaseAsyncDay(s,...args);v18395Round(s,stage);return stage;};
  nextSeason=function(s,...args){if(s?.seasonDone&&!s.live)v18395Expire(s,true);return v18395BaseSeason(s,...args);};
'''
EXPORTS='v18395Record,v18395CanLend,v18395SportFit,v18395Start,v18395Return,v18395Expire,v18395List,v18395Withdraw,v18395Offers,v18395Accept,v18395Reject,v18395Request,v18395Round,v18395Date,'
UI=r'''
/* FUTBR_PLAYER_LOANS_UI_18395 */
function v18395UserClub(){return state?.userEmployed&&!state?.v640National?.userTeam?E.team(state,state.user):null;}
function v18395Guard(){guardManage();if(v53Sim?.active||v53Sim?.starting||v53Sim?.syncing||v53Sim?.patching||v53Creating)throw Error('Aguarde a conclusão da jornada.');if(!v18395UserClub())throw Error('Assuma um clube antes de negociar.');}
function v18395LoanDateText(r){return r.endDay===null?'Fim da temporada '+r.endYear:r.endDate?String(r.endDate).split('-').reverse().join('/'):'jornada '+(Number(r.endDay)+1)+' de '+r.endYear;}
function v18395LoanDuration(t){return t==='half'?'Até seis meses (limitado ao fim da temporada)':'Até o fim da temporada';}
function v18395LoanManager(){
 v18395Guard();const t=v18395UserClub();if(!t)throw Error('Assuma um clube antes de negociar.');
 const records=Object.values(state.v18395Loans||{}).filter(r=>r.ownerId===t.id||r.clubId===t.id);
 const listings=Object.values(state.v18395LoanListings||{}).filter(l=>l.ownerId===t.id);
 const offers=E.v18395Offers(state);
 const names=id=>E.team(state,id)?.name||'Clube';
 const playerName=id=>E.player(state,id)?.name||'Atleta';
 const rows=records.map(r=>`<tr><td>${button('player',esc(playerName(r.playerId)),'link',`data-player="${esc(r.playerId)}"`)}</td><td>${r.ownerId===t.id?'Cedido':'Recebido'}</td><td>${esc(names(r.ownerId===t.id?r.clubId:r.ownerId))}</td><td>${esc(v18395LoanDateText(r))}</td><td>${r.ownerId===t.id?100-r.share:r.share}%</td></tr>`).join('');
 const ads=listings.map(l=>`<div class="panel-body flex between wrap"><span><b>${esc(playerName(l.playerId))}</b> · ${esc(v18395LoanDuration(l.term))} · ${l.share}% para o destino</span>${button('v18395-withdraw','Retirar anúncio','secondary',`data-player="${esc(l.playerId)}"`)}</div>`).join('');
 const proposals=offers.map(o=>`<div class="panel-body"><div><b>${esc(playerName(o.playerId))}</b> · ${esc(names(o.clubId))}</div><p class="subtext">${esc(v18395LoanDuration(o.term))} · clube de destino paga ${o.share}% do salário.</p><div class="flex wrap">${button('v18395-accept','Aceitar empréstimo','primary',`data-offer="${esc(o.id)}"`)}${button('v18395-reject','Recusar','secondary',`data-offer="${esc(o.id)}"`)}</div></div>`).join('');
 modal(modalHead('Empréstimos','Vínculos temporários e propostas')+`<div class="modal-body v18395-loan-body"><section class="panel"><div class="panel-head"><h3>Empréstimos ativos (${records.length})</h3></div>${rows?`<div class="table-scroll"><table><thead><tr><th>Jogador</th><th>Tipo</th><th>Outro clube</th><th>Retorno</th><th>Salário do seu clube</th></tr></thead><tbody>${rows}</tbody></table></div>`:'<div class="panel-body muted">Nenhum empréstimo ativo.</div>'}</section><section class="panel mt16"><div class="panel-head"><h3>Propostas recebidas (${offers.length})</h3></div>${proposals||'<div class="panel-body muted">Anuncie um profissional na ficha e avance as jornadas para receber propostas.</div>'}</section><section class="panel mt16"><div class="panel-head"><h3>Disponíveis para empréstimo (${listings.length})</h3></div>${ads||'<div class="panel-body muted">Nenhum atleta anunciado.</div>'}</section><p class="subtext mt12">Para contratar por empréstimo, abra a ficha de um jogador de outro clube pelo mercado.</p></div><div class="modal-footer">${button('close','Fechar','secondary')}</div>`,'v18395-loans');
}
function v18395LoanForm(id,listing){
 v18395Guard();const p=E.player(state,id),t=v18395UserClub(),from=p&&E.team(state,p.clubId);
 if(!p||!t||!from)throw Error('Atleta indisponível.');
 if(listing){const reason=E.v18395CanLend(state,p,from);if(reason)throw Error(reason);}
 const title=listing?'Disponibilizar para empréstimo':'Negociar empréstimo';
 modal(modalHead(title,esc(p.name)+' · '+esc(from.name))+`<div class="modal-body"><p class="subtext">O contrato e o salário integral permanecem no clube de origem. O atleta retorna automaticamente no fim do prazo.</p><div class="field mt16"><label for="v18395-term">Prazo</label><select id="v18395-term"><option value="half">Até seis meses (máximo: fim da temporada)</option><option value="end">Até o fim da temporada</option></select></div><div class="field mt16"><label for="v18395-share">Percentual salarial pago pelo clube de destino</label><select id="v18395-share">${[25,50,75,100].map(n=>`<option value="${n}" ${n===75?'selected':''}>${n}% · ${cash(Math.round(p.wage*n/100))} por jornada</option>`).join('')}</select></div><p class="subtext mt12">Sem taxa de transferência nesta modalidade. ${listing?'As propostas chegam nas próximas jornadas; nenhuma saída será confirmada sem sua aceitação.':'A diretoria de origem avalia a importância do atleta e a capacidade do destino.'}</p></div><div class="modal-footer">${button('close','Cancelar','secondary')}${button(listing?'v18395-list-confirm':'v18395-request-confirm',listing?'Anunciar':'Enviar proposta','primary',`data-player="${esc(id)}"`)}</div>`,'v18395-form');
}
const v18395PreviousProfile=showPlayer;
showPlayer=function(id,...args){
 const result=v18395PreviousProfile(id,...args),p=state&&E.player(state,id),t=v18395UserClub();
 if(!p)return result;
 const root=document.querySelector('#modal-root'),footer=root?.querySelector('.modal-footer'),body=root?.querySelector('.modal-body');
 if(!root||!body)return result;
 const rec=E.v18395Record(state,id);
 if(rec){
   root.querySelectorAll('[data-action="v622-toggle-sale"],[data-action="v622-immediate-sale"],[data-action="sell-modal"],[data-action="buy-modal"],[data-action="renew-modal"],[data-action="v4-demote"],[data-action="toggle-list"],[data-action="v52-list"],[data-action="v622-open-offers"],[data-action="v579-retire"]').forEach(el=>el.remove());
   const parent=E.team(state,rec.ownerId);
   const info='Emprestado · Vínculo: '+(parent?.name||'Clube de origem')+' · Retorno: '+v18395LoanDateText(rec)+' · Destino paga '+rec.share+'% do salário.';
   const subtitle=root.querySelector('.modal-subtitle');
   if(subtitle)subtitle.textContent=info;else body.insertAdjacentHTML('afterbegin',`<p class="subtext">${esc(info)}</p>`);
   return result;
 }
 if(!t||!footer||!p.clubId||p.squad==='youth'||p.proReserve||state.live||state.seasonDone)return result;
 if(p.clubId===t.id){
   const listed=state.v18395LoanListings?.[id];
   footer.insertAdjacentHTML('beforeend',button(listed?'v18395-withdraw':'v18395-list',listed?'Retirar empréstimo':'Disponibilizar para empréstimo','secondary',`data-player="${esc(id)}"`));
   if(listed&&E.v18395Offers(state,id).length)footer.insertAdjacentHTML('beforeend',button('v18395-manager','Ver propostas de empréstimo','primary'));
 }else footer.insertAdjacentHTML('beforeend',button('v18395-request','Contratar por empréstimo','secondary',`data-player="${esc(id)}"`));
 return result;
};
const v18395PreviousMarket=marketPage;
marketPage=function(...args){
 const result=v18395PreviousMarket(...args);
 if(!v18395UserClub())return result;
 const n=E.v18395Offers(state).length;
 return `<section class="panel mb16"><div class="panel-body flex between wrap"><div><b>Empréstimos</b><p class="subtext">Gerencie os atletas cedidos, recebidos e as propostas.</p></div>${button('v18395-manager','Meus empréstimos'+(n?' ('+n+' propostas)':''),'secondary')}</div></section>`+result;
};
const v18395PreviousAct=act;
act=function(el,...args){
 const a=el?.dataset?.action,id=el?.dataset?.player;
 if(!a?.startsWith('v18395-'))return v18395PreviousAct(el,...args);
 try{
  v18395Guard();
  if(a==='v18395-manager')return v18395LoanManager();
  if(a==='v18395-list')return v18395LoanForm(id,true);
  if(a==='v18395-request')return v18395LoanForm(id,false);
  if(a==='v18395-list-confirm'){
    E.v18395List(state,id,$('#v18395-term').value,Number($('#v18395-share').value));toast('Jogador anunciado para empréstimo.','success');
  }else if(a==='v18395-request-confirm'){
    E.v18395Request(state,id,$('#v18395-term').value,Number($('#v18395-share').value));toast('Empréstimo confirmado!','success');
  }else if(a==='v18395-withdraw'){E.v18395Withdraw(state,id);toast('Anúncio retirado.','success');}
  else if(a==='v18395-accept'){E.v18395Accept(state,el.dataset.offer);toast('Empréstimo confirmado!','success');}
  else if(a==='v18395-reject'){E.v18395Reject(state,el.dataset.offer);}
  else return;
  persist();closeModal();render();
  v18395LoanManager();
 }catch(error){toast(error?.message||String(error),'warn');}
};
'''
def install(s):
 if MARK in s:raise RuntimeError('duplicate loans')
 # Main Engine is exported to the original Worker with the other game functions.
 a=s.index('const Engine = (() => {')
 b=s.index("if(typeof module!=='undefined'&&module.exports)module.exports=Engine;",a)
 end=s.rfind('return {',a,b)
 if end<0 or 'executeTransfer,' not in s[end:b]:raise RuntimeError('Engine export anchor missing')
 # Insert before export rather than creating a second object or app-level simulation.
 s=s[:end]+CORE+'\n  return {'+EXPORTS+s[end+len('return {'):]
 # The actual browser AI market must not submit a permanent sale of a loaned player.
 old='function v586CanSellContracted(s,seller,p){'
 if s.count(old)!=1:raise RuntimeError('AI sale guard missing')
 s=s.replace(old,old+'if(p&&s.v18395Loans?.[p.id])return false;',1)
 # Prevent the 18.384 balancing pass from listing an active loan as a permanent sale.
 old='p&&p.pos===pos&&!p.star&&!p.injury&&'
 if 'FUTBR_AI_ROLE_BALANCE_18384' in s:
  a=s.index('/* FUTBR_AI_ROLE_BALANCE_18384');b=s.index('  function aiMarket(s){',a)
  block=s[a:b]
  if block.count(old)!=1:raise RuntimeError('AI role supply guard missing')
  block=block.replace(old,old+'!s.v18395Loans?.[p.id]&&',1)
  old2='if(!p||p.clubId!==seller.id||seller.id===buyer.id)continue;'
  if block.count(old2)!=1:raise RuntimeError('AI role buyer guard missing')
  block=block.replace(old2,old2+"""
     if(s.v18395Loans?.[p.id]||buyer.roster.length+(buyer.v18395LoanOut||[]).length>=60)continue;
     if((seller.v18395LoanIn||[]).length&&typeof v18395OwnFloor==='function'&&!v18395OwnFloor(s,seller,p))continue;""",1)
  s=s[:a]+block+s[b:]
 # UI installs at the end of the original closure after all legacy wrappers.
 a=s.index('let state=null,saved=null');b=s.index('</script>',a);end=s.rfind('})();',a,b)
 if end<0:raise RuntimeError('UI closure missing')
 s=s[:end]+UI+'\n'+s[end:]
 return s
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf-8')
 final=install(s);p.write_text(final,encoding='utf-8')
 (root/'player-loans-18395-install.json').write_text(json.dumps({'ok':True,'version':VERSION,'workerEngine':True,'sparse':True,'sourceSha256':hashlib.sha256(final.encode()).hexdigest()},indent=2),encoding='utf-8')
if __name__=='__main__':main()
