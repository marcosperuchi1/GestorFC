"""Generate listed-player offers in the authoritative simulation engine,
including dayfast, nextmatch and vacations. Keep the actual sale confirmation,
settings, and loan priority. The UI no longer owns a second offer generator.
"""
from pathlib import Path
import hashlib,json,sys
VERSION='18.417.0'
MARK='FUTBR_PERMANENT_SALE_OFFERS_18417'
CORE=r"""
  /* FUTBR_PERMANENT_SALE_OFFERS_18417 */
  function v18417SaleValid(s,o){
    if(!s||!o||!s.userEmployed||s.v640National?.userTeam||o.status!=='pending'||
       Number(o.year)!==Number(s.year)||!Number.isFinite(Number(o.expiresDay))||Number(o.expiresDay)<Number(s.day)||
       !Number.isFinite(Number(o.fee))||Number(o.fee)<=0)return false;
    const p=player(s,o.playerId),from=team(s,s.user),to=team(s,o.buyerId);
    return !!(p?.listed&&from?.roster?.includes(p.id)&&p.clubId===from.id&&p.squad!=='youth'&&
      !v18395Has(s,p.id)&&to&&to.id!==from.id&&Array.isArray(to.roster)&&
      !to.roster.includes(p.id)&&to.roster.length+(to.v18395LoanOut||[]).length<60&&
      Number.isFinite(Number(to.balance))&&Number(to.balance)>=Number(o.fee)*1.06);
  }
  function v18417SalePending(s,id=null){
    return (Array.isArray(s?.v622TransferOffers)?s.v622TransferOffers:[])
      .filter(o=>v18417SaleValid(s,o)&&(id==null||o.playerId===id));
  }
  function v18417SalePrune(s){
    if(!s)return [];
    const old=s.v622TransferOffers,valid=v18417SalePending(s);
    if(!Array.isArray(old)||valid.length!==old.length)s.v622TransferOffers=valid;
    return valid;
  }
  function v18417SaleHash(text){
    let h=2166136261;for(const c of String(text)){h^=c.charCodeAt(0);h=Math.imul(h,16777619);}return h>>>0;
  }
  function v18417SaleNeeds(s,t){
    // One small roster walk; no scan of the career-wide transfer history.
    const plan=squadRolePlan(s,t),groups=Object.fromEntries(ROLES.map(pos=>[pos,{n:0,ready:0,top:[]}]));
    for(const id of t.roster){const p=player(s,id),g=groups[p?.pos];if(!g)continue;
      g.n++;if(ready(p))g.ready++;const q=overall(p);
      if(g.top.length<2||q>g.top[1]){g.top.push(q);g.top.sort((a,b)=>b-a);g.top.length=Math.min(2,g.top.length);}
    }
    return ROLES.map(pos=>{const g=groups[pos],required=Number(plan.req[pos])||2,starters=Math.max(1,plan.starters[pos]||0),
      hard=pos==='LAT'?4:required,short=Math.max(0,hard-g.n),ideal=Math.max(0,required-g.n)-short,
      availability=Math.max(0,Math.min(hard,starters+1)-g.ready),quality=g.top.length?g.top.slice(0,starters).reduce((a,b)=>a+b,0)/Math.min(g.top.length,starters):35;
      return {pos,quality,critical:short>0||g.ready<starters,need:short*13+Math.max(0,ideal)*2.8+availability*4.5+
        Math.max(0,(Number(t.base)||60)-2-quality)*.72-Math.max(0,g.n-required-1)*.8};
    });
  }
  function v18417SaleQuote(s,p,from,to,needs,wait){
    const q=overall(p),base=Number(to.base)||60,need=needs.find(n=>n.pos===p.pos);
    if(!need)return null;
    const quality=Number(need.quality)||base,upgrade=q-quality,age=Number(p.age)||26,
      potential=Math.max(0,(Number(p.potential)||q)-q),form=clamp((Number(p.lastMatchRating)||6.5)-6.5,-1.5,1.5);
    // A meaningful need OR a genuine quality upgrade, not random buyers.
    if(q<base-11||q>base+24||upgrade<-4&&!need.critical||
       !need.critical&&Number(need.need)<4&&upgrade<2)return null;
    const score=Math.max(0,Number(need.need)||0)*.48+upgrade*1.35+(need.critical?5:0)+
      potential*.12+form*1.6+(age<=24?2:age>=34?-2:0)-Math.max(0,q-base-12)*.35;
    if(score<3)return null;
    const val=Math.max(100000,Number(value(p))||0),balance=Number(to.balance),
      reserve=Math.max(450000,Math.max(0,payroll(s,to))*3),
      budget=Math.min(Math.max(0,balance-reserve),balance*.65,balance/1.06);
    // Listing is a request for real offers, not a guarantee that every buyer
    // will pay the asking price. Patient listings allow reasonable discounts.
    const floor=val*(wait>=8?.50:wait>=4?.68:.80),offerValue=val*clamp(.86+score*.008,.84,1.12);
    if(budget<floor)return null;
    const fee=Math.floor(Math.min(budget,offerValue)/100000)*100000;
    if(fee<100000||fee<floor-100000||balance<fee*1.06)return null;
    return {buyer:to,fee,score};
  }
  function v18417SalesRound(s){
    if(!s||!s.userEmployed||s.v640National?.userTeam||s.seasonDone||s.live)return 0;
    const pending=v18417SalePrune(s),from=team(s,s.user),year=Number(s.year),day=Number(s.day);
    if(!from||!Array.isArray(from.roster)||!Number.isFinite(day)||day<1)return 0;
    const listed=from.roster.map(id=>player(s,id)).filter(p=>p&&p.listed&&p.clubId===from.id&&p.squad!=='youth'&&!v18395Has(s,p.id));
    // No global roster scan when the manager has no listed players.
    if(!listed.length)return 0;
    if(s.v18417SaleRound?.year===year&&s.v18417SaleRound?.day===day&&s.v18417SaleRound?.club===from.id)return 0;
    s.v18417SaleRound={year,day,club:from.id};
    const clubs=s.teams||[],needsCache=new Map();
    let created=0;
    for(const p of listed){
      if(!p.v622ListedAt||Number(p.v622ListedAt.year)!==year||!Number.isFinite(Number(p.v622ListedAt.day)))p.v622ListedAt={year,day:Math.max(0,day-1)};
      const wait=day-Number(p.v622ListedAt.day);
      if(!Number.isFinite(wait)||wait<1)continue;
      const existing=pending.filter(o=>o.playerId===p.id),room=Math.max(0,3-existing.length);
      if(!room)continue;
      const blocked=new Set(existing.map(o=>o.buyerId)),rejected=p.v622RejectedOffers||{},q=overall(p),
        val=Math.max(100000,Number(value(p))||0),pool=[];
      // Cheap financial/level gates before expensive positional evaluation.
      // Rank eligible clubs with a deterministic per-player rotation, then
      // evaluate bounded batches until real eligible offers have been found.
      for(const to of clubs){
        if(!to||to.id===from.id||blocked.has(to.id)||day-Number(rejected[to.id]??-999)<=2||
           !Array.isArray(to.roster)||to.roster.length+(to.v18395LoanOut||[]).length>=60||
           !Number.isFinite(Number(to.balance))||Number(to.balance)<val*(wait>=8?.77:wait>=4?1.05:1.23))continue;
        const base=Number(to.base)||60;
        if(q<base-11||q>base+24)continue;
        const rotate=v18417SaleHash(year+'|'+day+'|'+p.id+'|'+to.id)%100;
        pool.push({to,rank:Math.abs(q-base)-rotate*.055-(to.country===from.country?1:0)});
      }
      pool.sort((a,b)=>a.rank-b.rank||String(a.to.id).localeCompare(String(b.to.id)));
      const candidates=[];
      // Search further if the first band contains no qualified buyers.
      // Do not evaluate all clubs' complete positional needs each journey.
      const limit=Math.min(pool.length,wait>=4?128:64);
      for(let i=0;i<limit;i++){
        const to=pool[i].to;
        let needs=needsCache.get(to.id);if(!needs){needs=v18417SaleNeeds(s,to);needsCache.set(to.id,needs);}
        const c=v18417SaleQuote(s,p,from,to,needs,wait);
        if(c)candidates.push(c);
        if(i>=23&&candidates.length>=Math.max(5,room*2))break;
      }
      candidates.sort((a,b)=>b.score-a.score||b.fee-a.fee);
      // Strong genuine interest produces offers; a listed player with no
      // suitable solvent buyer still receives none. No forced transfer.
      const chosen=candidates.slice(0,room);
      for(const c of chosen){
        const o={id:'o18417-'+year+'-'+day+'-'+p.id+'-'+c.buyer.id,playerId:p.id,buyerId:c.buyer.id,
          fee:c.fee,score:Math.round(c.score*10)/10,year,day,expiresDay:day+5,status:'pending',seen:false};
        if(!v18417SaleValid(s,o))continue;
        s.v622TransferOffers.push(o);created++;
        const history=Array.isArray(p.marketInterest586)?p.marketInterest586:[];
        p.marketInterest586=[{clubId:c.buyer.id,clubName:c.buyer.name,year,day,score:o.score,ask:o.fee,kind:'oferta formal'},
          ...history.filter(x=>x.clubId!==c.buyer.id&&!(x.year===year&&day-Number(x.day||0)>14))].slice(0,6);
      }
      if(chosen.length)news(s,'Propostas por '+p.name,chosen.length+' clube(s) interessados. Abra o Elenco para analisar.','info');
    }
    return created;
  }
  function v18417PauseForSale(s){
    if(!s?.vacation?.active||s.seasonDone||s.live||!s.userEmployed||s.v640National?.userTeam||
       !managerSettings18371(s).offerPopup||!v18417SalePrune(s).some(o=>o.seen!==true))return false;
    s.vacation.active=false;s.vacation.paused=true;
    s.vacation.reason='Proposta de transferência recebida. Decida antes de retomar as férias.';
    return true;
  }
  const v18417BaseSaleDay=advanceDay,v18417BaseSaleDayAsync=advanceDayAsync;
  advanceDay=function(s,...args){const stage=v18417BaseSaleDay(s,...args);v18417SalesRound(s);return stage;};
  advanceDayAsync=async function(s,...args){const stage=await v18417BaseSaleDayAsync(s,...args);v18417SalesRound(s);return stage;};
"""
UI=r"""
/* FUTBR_PERMANENT_SALE_OFFERS_UI_18417 */
let v18417SaleInbox=null;
function v18417TrySaleInbox(){
 if(!v18417SaleInbox||v18417SaleInbox!==v18398OfferIdentity()){v18417SaleInbox=null;return false;}
 if(!state?.userEmployed||state.v640National?.userTeam||state.seasonDone||state.live||state.vacation?.active||!v622Settings().offerPopup){v18417SaleInbox=null;return false;}
 if(v53Creating||v53Sim?.active||v53Sim?.starting||v53Sim?.syncing||v53Sim?.patching||modalKind)return false;
 if(!v622PendingOffers().some(o=>!o.seen)){v18417SaleInbox=null;return false;}
 // The original renderer can open another dialog. Preserve the pending
 // handoff until the sale cards are actually shown (seen by the real inbox).
 if(view!=='squad'){view='squad';render();}
 if(!v622PendingOffers().some(o=>!o.seen)){v18417SaleInbox=null;return true;}
 if(modalKind)return false;
 v622MaybeOpenOffers();
 if(v622PendingOffers().some(o=>!o.seen))return false;
 v18417SaleInbox=null;return true;
}
const v18417BaseSaleVacation=runVacation;
runVacation=async function(...args){
 const id=v18398OfferIdentity(),active=!!state?.vacation?.active;
 const out=await v18417BaseSaleVacation(...args);
 if(active&&id&&id===v18398OfferIdentity()&&state?.vacation?.paused){
  v18417SaleInbox=id;v18417TrySaleInbox();
 }
 return out;
};
const v18417BaseSaleSim=v53StartSimulation;
v53StartSimulation=async function(mode,...args){
 const origin=v18398OfferIdentity();
 const out=await v18417BaseSaleSim(mode,...args);
 // Some vacation controls invoke the original simulation directly. Both
 // dispatch paths must deliver proposals once the durable world is installed.
 if((mode==='nextmatch'||mode==='vacation')&&origin&&origin===v18398OfferIdentity()&&
    state?.userEmployed&&!state.seasonDone&&!state.vacation?.active&&
    v622Settings().offerPopup&&v622PendingOffers().some(o=>!o.seen)){
  v18417SaleInbox=origin;setTimeout(v18417TrySaleInbox,0);
 }
 return out;
};
const v18417BaseSaleClose=closeModal;
closeModal=function(...args){
 const out=v18417BaseSaleClose(...args);
 if(v18417SaleInbox)queueMicrotask(v18417TrySaleInbox);
 return out;
};
const v18417BaseSaleAccept=v622AcceptOffer;
v622AcceptOffer=function(id){
 const old=(state?.v622TransferOffers||[]).some(o=>o.id===id);
 if(old&&!v622PendingOffers(state).some(o=>o.id===id)){
  v622CleanOffers(state);persist();closeModal();render();
  if(v622PendingOffers().length)v622OfferModal();
  toast('A proposta foi retirada porque o comprador não pode mais concluir a transferência.','warn');return;
 }
 return v18417BaseSaleAccept(id);
};
"""
def one(s,a,b,label):
 if s.count(a)!=1:raise RuntimeError('18.417 '+label+' expected one anchor, found '+str(s.count(a)))
 return s.replace(a,b,1)
def patch(s):
 if MARK in s:raise RuntimeError('already installed')
 for m in ['FUTBR_PLAYER_LOANS_UI_18395','FUTBR_CLUB_VISUALS_LOAN_VACATION_18398','FUTBR_LOAN_OFFER_ROUND_18396']:
  if m not in s:raise RuntimeError('missing '+m)
 a=s.index('const Engine = (() => {');b=s.index("if(typeof module!=='undefined'&&module.exports)module.exports=Engine;",a);e=s.rfind('return {',a,b)
 if 'v18395Record,' not in s[e:b]:raise RuntimeError('Engine export missing')
 s=s[:e]+CORE+'\n  '+s[e:].replace('return {v18395Record,','return {v18395Record,v18417SalesRound,v18417SalePending,v18417SalePrune,v18417SaleValid,v18417PauseForSale,',1)
 old='v18398PauseForLoanOffer(s);'
 if s.count(old)!=2:raise RuntimeError('Expected two vacation paths')
 # Sale takes precedence over loan, as the existing UI expects.
 s=s.replace(old,'if(!v18417PauseForSale(s))v18398PauseForLoanOffer(s);')
 # Replace UI validity, prune and generation with the authoritatively shared implementation.
 for start,end,repl in [
 ('function v622PendingOffers(s=state,playerId=null){','function v622CleanOffers(s){',
  'function v622PendingOffers(s=state,playerId=null){return E.v18417SalePending(s,playerId);}\n'),
 ('function v622CleanOffers(s){','function v622HashPct(',
  'function v622CleanOffers(s){return E.v18417SalePrune(s);}\n'),
 ('function v622GenerateTransferOffers(s){','function v622BoardRenewals(',
  'function v622GenerateTransferOffers(s){return E.v18417SalesRound(s);}\n')]:
  x=s.index(start);y=s.index(end,x+1);s=s[:x]+repl+s[y:]
 # Compact/manual-day Worker returns must include the sparse inbox and the
 # per-day idempotence marker. This is a tiny addition, not a player scan.
 a=s.index('async function v126PublishVacationLive(');b=s.index('function v171PostRows(',a)
 w=s[a:b]
 w=one(w,'v172LastRoundPerf:world.v172LastRoundPerf||null',
       'v622TransferOffers:world.v622TransferOffers||[],v18417SaleRound:world.v18417SaleRound||null,v172LastRoundPerf:world.v172LastRoundPerf||null','live return root')
 s=s[:a]+w+s[b:]
 # Original live root applies selected keys individually; explicitly apply
 # only this small inbox from current-session live messages.
 a=s.rindex('v53DrainPatches=function(){');b=s.index('async function v722CatchUpAfterFocus(){',a)
 d=s[a:b]
 anchor="if(m.kind==='vac-live'){"
 d=one(d,anchor,anchor+"\n    if(state&&Array.isArray(m.root?.v622TransferOffers)){state.v622TransferOffers=m.root.v622TransferOffers;state.v18417SaleRound=m.root.v18417SaleRound||null;}",'live inbox application')
 s=s[:a]+d+s[b:]
 a=s.index('let state=null,saved=null');b=s.index('</script>',a);e=s.rfind('})();',a,b)
 s=s[:e]+UI+'\n'+s[e:]
 return s
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';out=patch(p.read_text(encoding='utf8'));p.write_text(out,encoding='utf8')
 r={'ok':True,'version':VERSION,'authoritativeEngine':True,'transferOffersDuringVacations':True,'financialRevalidation':True}
 (root/'permanent-sale-offers-18417-install.json').write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps(r),flush=True)
if __name__=='__main__':main()
