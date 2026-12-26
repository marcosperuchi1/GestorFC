"""Actual extracted engine offer generation and financial validation."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile
from permanent_sale_offers_18417 import CORE,UI
from test_player_loans_18395 import CHECKS
FIXTURE=CHECKS[CHECKS.index("const roles="):CHECKS.index("const originalCount=")]
STUB=r"""
const ROLES=['GOL','ZAG','LAT','VOL','MEI','ATA'];
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n)),overall=p=>Math.round((p.skills.att+p.skills.def+p.skills.pas+p.skills.pace)/4);
const player=(s,id)=>s.players[id],team=(s,id)=>s.teams.find(t=>t.id===id),value=p=>1500000,
 payroll=(s,t)=>t.roster.reduce((n,id)=>n+s.players[id].wage,0),ready=p=>!p.injury&&!p.ban,
 news=(s,...args)=>s.news.push(args),v18395Has=(s,id)=>!!s.v18395Loans?.[id],
 managerSettings18371=s=>({offerPopup:s.offerPopup!==false}),
 squadRolePlan=()=>({starters:{GOL:1,ZAG:2,LAT:2,VOL:1,MEI:2,ATA:3},req:{GOL:2,ZAG:4,LAT:4,VOL:2,MEI:3,ATA:4}});
let advanceDay=s=>{s.day++;return {}},advanceDayAsync=async s=>{s.day++;return {}};
"""
TEST=r"""
const assert=require('node:assert/strict'),E=require('./engine.cjs');
"""+FIXTURE+r"""
(async()=>{
 for(const buyer of [b,c])for(const pid of buyer.roster){const q=s.players[pid];if(q.pos==='ATA')for(const k of Object.keys(q.skills))q.skills[k]=55;}
 for(const k of Object.keys(p.skills))p.skills[k]=78;
 const ample=Math.max(1e8,E.value(p)*3);b.balance=c.balance=ample;
 p.listed=true;p.v622ListedAt={year:s.year,day:s.day};
 assert.equal(E.v18417SalesRound(s),0);
 s.day++;assert(E.v18417SalesRound(s)>=1,'eligible buyers offer after completed round');
 const inbox=E.v18417SalePending(s);assert(inbox.length>0&&inbox.length<=3);
 assert.equal(E.v18417SalesRound(s),0);assert.equal(E.v18417SalePending(s).length,inbox.length);
 assert(inbox.every(o=>o.playerId===p.id&&o.fee>0&&E.v18417SaleValid(s,o)));
 assert(p.marketInterest586.some(x=>x.kind==='oferta formal'));
 assert.equal(a.roster.includes(p.id),true);assert.equal(p.clubId,a.id);
 // A manual-vacation fixture using the actual notification preference
 // must not be interrupted by the very same valid, unseen proposal.
 s.v622Settings={...(s.v622Settings||{}),offerPopup:false};s.offerPopup=false;
 s.vacation={active:true,paused:false};assert(!E.v18417PauseForSale(s));assert(s.vacation.active);
 s.v622Settings.offerPopup=true;s.offerPopup=true;
 s.vacation={active:true,paused:false};assert(E.v18417PauseForSale(s));assert(!s.vacation.active&&s.vacation.paused);
 inbox.forEach(o=>o.seen=true);s.vacation={active:true,paused:false};assert(!E.v18417PauseForSale(s));
 // An insolvent buyer is removed, including after an offer was generated.
 E.v18417SalePending(s).forEach(o=>{s.teams.find(t=>t.id===o.buyerId).balance=0;});
 assert.equal(E.v18417SalePrune(s).length,0);
 b.balance=c.balance=0;s.day++;assert.equal(E.v18417SalesRound(s),0);
 b.balance=c.balance=ample;s.vacation.active=false;s.day++;assert(E.v18417SalesRound(s)>=1);
 p.listed=false;assert.equal(E.v18417SalePrune(s).length,0);assert(a.roster.includes(p.id));
 console.log(JSON.stringify({ok:true,version:'18.417.0',eligibleBuyerOffers:true,noForcedSale:true,duplicatePrevention:true,vacationPause:true,disabledNotificationsDoNotPause:true,seenOffersDoNotPause:true,insolventOffersRemoved:true,noOffersFromBrokeClubs:true,unlistingRemovesOffers:true}));
})().catch(e=>{console.error(e);process.exitCode=1});
"""
INBOX_TEST=r"""
const assert=require('node:assert/strict');
let state={userEmployed:true,vacation:{active:false}},view='vacation',modalKind=null,
 v53Creating=false,v53Sim={active:false,starting:false,syncing:false,patching:false},
 id='career1',calls=0,rows=[{id:'offer',seen:false}];
const v18398OfferIdentity=()=>id,v622Settings=()=>({offerPopup:true}),
 v622PendingOffers=()=>rows,render=()=>{modalKind='other-dialog';},
 v622MaybeOpenOffers=()=>{calls++;modalKind='transfer-offers';rows.forEach(o=>o.seen=true)};
"""
INBOX_ASSERT=r"""
v18417SaleInbox=id;assert(!v18417TrySaleInbox());assert.equal(v18417SaleInbox,id);assert.equal(calls,0);
modalKind=null;assert(v18417TrySaleInbox());assert.equal(calls,1);assert.equal(v18417SaleInbox,null);
assert(rows[0].seen);modalKind=null;assert(!v18417TrySaleInbox());assert.equal(calls,1);
rows=[{id:'old',seen:false}];v18417SaleInbox=id;id='career2';assert(!v18417TrySaleInbox());
assert.equal(v18417SaleInbox,null);assert.equal(calls,1);
console.log(JSON.stringify({inboxRetainedUntilRendered:true,salePopupNotDuplicated:true,oldCareerInboxDiscarded:true}));
"""
def main():
 pre=sys.argv[1]=='--preflight';root=None if pre else Path(sys.argv[1])
 if pre:
  ui=UI
  engine=STUB+CORE+'\nmodule.exports={VERSION:"18.417.0",value,v18417SaleValid,v18417SalePending,v18417SalePrune,v18417SalesRound,v18417PauseForSale};'
 else:
  source=(root/'src/index.html').read_text(encoding='utf8')
  a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
  catalog=source.split('const WorldCatalog = ',1)[1].split(';\n',1)[0]
  engine='const WorldCatalog='+catalog+';const BundledRosters={};\n'+source[a:b]+'\nmodule.exports=Engine;'
  assert source.count('if(!v18417PauseForSale(s))v18398PauseForLoanOffer(s);')==2
  assert 'v622TransferOffers:world.v622TransferOffers||[]' in source
  assert 'state.v622TransferOffers=m.root.v622TransferOffers' in source
  assert "mode==='nextmatch'||mode==='vacation'" in source
  ui=source[source.index('/* FUTBR_PERMANENT_SALE_OFFERS_UI_18417 */'):source.index('const v18417BaseSaleVacation=runVacation;')]
 with tempfile.TemporaryDirectory() as d:
  d=Path(d);(d/'engine.cjs').write_text(engine,encoding='utf8');(d/'test.cjs').write_text(TEST,encoding='utf8')
  r=subprocess.run(['node',str(d/'test.cjs')],capture_output=True,text=True,timeout=90)
  if r.returncode:raise RuntimeError(r.stderr[-6000:])
  report=json.loads(r.stdout.strip().splitlines()[-1])
  helper=ui[ui.index('let v18417SaleInbox=null;'):]
  helper=helper.split('const v18417BaseSaleVacation=runVacation;',1)[0]
  (d/'inbox.cjs').write_text(INBOX_TEST+helper+INBOX_ASSERT,encoding='utf8')
  r=subprocess.run(['node',str(d/'inbox.cjs')],capture_output=True,text=True,timeout=30)
  if r.returncode:raise RuntimeError(r.stderr[-4000:])
  report.update(json.loads(r.stdout.strip().splitlines()[-1]))
 if root:report['sourceSha256']=hashlib.sha256(source.encode()).hexdigest()
 print(json.dumps(report),flush=True)
 if root:(root/'permanent-sale-offers-18417-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':main()
