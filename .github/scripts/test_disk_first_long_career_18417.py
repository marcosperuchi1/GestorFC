"""Full-world 2029 manual and automatic vacation returns.

The previous test expected the manual command on journey two even if the
new transfer/loan inbox correctly interrupted vacation on journey one.
Exercise the two modes separately, using the game's existing notification
preference only in the isolated manual fixture. The extra automatic return
must expose an actual, solvent proposal in the original acceptance dialog.
Neither the production behavior nor the 18373 regression is bypassed.
"""
from pathlib import Path
import hashlib,json,sys
import test_long_career_memory_browser_18373 as original

AUTO=r"""
 async checkAutomaticSaleReturn(){
  this.phase='automatic-sale-vacation-1';
  const before=this.identity(),from=E.team(state,state.user);
  const p=from.roster.map(id=>E.player(state,id)).find(p=>p&&p.clubId===from.id&&
   p.squad!=='youth'&&!E.v18395Record(state,p.id)&&Number(E.value(p))>100000);
  if(!p)throw Error('No professional owned player for sale-inbox fixture');
  const buyer=state.teams.find(t=>t.id!==from.id&&Array.isArray(t.roster)&&t.roster.length>11&&
   t.roster.length+(t.v18395LoanOut||[]).length<55&&!t.roster.includes(p.id));
  if(!buyer)throw Error('No active buyer for sale-inbox fixture');
  const pid=p.id,buyerId=buyer.id,fee=Math.max(100000,Math.floor(E.value(p)*.85/100000)*100000),
   id='test-18417-unread-'+before.year+'-'+before.day+'-'+pid;
  // Only inputs. The normal, real sale/loan validation, vacation step,
  // durable return, UI and eventual decision run unchanged.
  p.listed=true;p.v622ListedAt={year:before.year,day:before.day};
  buyer.balance=Math.max(Number(buyer.balance)||0,fee*16+10000000);
  state.v622TransferOffers=[...(state.v622TransferOffers||[]).filter(o=>o.playerId!==pid),
   {id,playerId:pid,buyerId,fee,score:75,year:before.year,day:before.day,
    expiresDay:before.day+5,status:'pending',seen:false}];
  v622Settings(state).offerPopup=true;v18371CommitSettings(state);
  const me=state.coaches[state.userCoachId];
  me.pressure=0;me.jobGames=0;me.recent=[];clubConfidence18417(from);
  if(!E.v18417SalePending(state,pid).some(o=>o.id===id&&!o.seen))throw Error('Invalid controlled unread proposal');
  const completedBefore=window.GestorFC.diskReturn18417.status().completed;
  E.startVacation(state,24,false);
  await runVacation();
  const after=this.identity(),reason=String(state?.vacation?.reason||'');
  if(!state||after.career!==before.career||after.coachId!==before.coachId||after.club!==before.club||
    after.players!==before.players||after.teams!==before.teams||after.day!==before.day+1||
    !after.employed||state.vacation.active||!state.vacation.paused||
    !reason.includes('Proposta de transferência recebida')||
    v53Sim.active||v53Sim.starting||v53Sim.syncing||v53Sim.patching||v53Worker||
    window.GestorFC.diskReturn18417.status().completed!==completedBefore+1)
   throw Error('Automatic sale proposal did not return the actual complete career: '+JSON.stringify({before,after,reason,snapshot:this.snapshot()}));
  const until=Date.now()+3000;
  const card=()=>[...document.querySelectorAll('#modal-root [data-action="v622-accept-offer"]')].find(x=>x.dataset.offer===id);
  while(!card()&&Date.now()<until)await new Promise(r=>setTimeout(r,25));
  const valid=E.v18417SalePending(state,pid).find(o=>o.id===id);
  if(!card()||!valid||valid.seen!==true||E.player(state,pid).clubId!==before.club||E.team(state,buyerId).balance<fee*1.06)
   throw Error('A valid unseen transfer proposal was not shown after automatic vacation return: '+JSON.stringify({reason,valid,modal:modalKind}));
  this.assertHistory('Automatic transfer-offer pause');
  this.transport.saleVacation={ok:true,dayBefore:before.day,dayAfter:after.day,playerId:pid,buyerId,
   exactCareerReturned:true,actualSaleDialog:true,solventOffer:true,historyPreserved:true,reason};
  // The subsequent two MANUAL stops use the existing user preference not to
  // interrupt holidays for transfer/loan offers. Do not mark or fabricate a
  // manual control invocation and do not change the production default.
  v622Settings(state).offerPopup=false;v18371CommitSettings(state);closeModal();
  // Re-enter the old manual scenario outside this test-only notification
  // configuration change, with any props/history/offer retained by the game.
  persist();await v52FlushSave();if(v52SavePromise)await v52SavePromise;
 },
"""
# helper written within test method body rather than in game/global scope
AUTO=AUTO.replace('clubConfidence18417(from);','from.fanPressure=0;from.balance=Math.max(from.balance,1000000);')

def once(source,a,b):
 if source.count(a)!=1:raise RuntimeError('18.417 test anchor not unique: '+a)
 return source.replace(a,b,1)

def configured_hook():
 h=original.HOOK
 # The first dismissal scenario should run without an unrelated transfer
 # pop-up. Track the real stop reason (also for unexpected early returns).
 h=once(h,"v622Settings(state).renewals='board';v18371CommitSettings(state);",
  "v622Settings(state).renewals='board';v622Settings(state).offerPopup=false;v18371CommitSettings(state);")
 h=once(h,"named:window.__namedMemory373.snapshot(),notices:this.notices.slice(-5)};",
  "named:window.__namedMemory373.snapshot(),vacation:state?.vacation?{active:!!state.vacation.active,paused:!!state.vacation.paused,remaining:state.vacation.remaining,reason:state.vacation.reason}:null,notices:this.notices.slice(-5)};")
 anchor="    if(m?.kind==='vac-dismissed')"
 h=once(h,anchor,"""    if(m?.kind==='vac-sync-disk-start'||m?.kind==='vac-sync-disk-ready'){
     test.transport.diskReturns??=[];
     test.transport.diskReturns.push({worker:id,kind:m.kind,bytes:JSON.stringify(m).length,hasWorld:!!(m.root||m.rows||m.players||m.state),session:m.session,phase:test.phase});
    }
    if(m?.kind==='vac-day'&&m.reason){
     test.transport.vacationReasons??=[];
     test.transport.vacationReasons.push({worker:id,phase:test.phase,day:m.day,reason:m.reason});
    }
"""+anchor)
 h=once(h," startVacationExit(cycle,offer){",AUTO+" startVacationExit(cycle,offer){")
 h=once(h,"    await v52FlushSave();if(v52SavePromise)await v52SavePromise;\n    const before=this.identity();this.phase='manual-vacation-'+cycle;",
 """    if(cycle===1)await this.checkAutomaticSaleReturn();
    if(v622Settings(state).offerPopup!==false)throw Error('Manual vacation test preference was not persisted');
    await v52FlushSave();if(v52SavePromise)await v52SavePromise;
    const before=this.identity();this.phase='manual-vacation-'+cycle;""")
 h=once(h,"     throw Error('Original manual vacation end did not return a complete employed career');",
 """     throw Error('Original manual vacation end did not return a complete employed career: '+JSON.stringify({manualCommandSent:stopped,before,after:this.identity(),reason:state?.vacation?.reason,remaining:state?.vacation?.remaining}));""")
 return h

def main():
 root=Path(sys.argv[1]).resolve()
 original.HOOK=configured_hook()
 original.main(expected_vacation_boots=5)
 previous=json.loads((root/'long-career-memory-browser-18373-tests.json').read_text(encoding='utf8'))
 messages=previous['transport'].get('diskReturns',[])
 starts=[m for m in messages if m['kind']=='vac-sync-disk-start']
 ready=[m for m in messages if m['kind']=='vac-sync-disk-ready']
 assert len(starts)>=5 and len(starts)==len(ready),messages
 assert all(not m['hasWorld'] and m['bytes']<8192 for m in messages),messages
 assert sorted((m['worker'],m['session']) for m in starts)==sorted((m['worker'],m['session']) for m in ready),messages
 assert sum(m['phase']=='automatic-sale-vacation-1' for m in ready)==1,messages
 sale=previous['transport']['saleVacation']
 assert sale['ok'] and sale['actualSaleDialog'] and sale['solventOffer'] and sale['exactCareerReturned'] and sale['historyPreserved'],sale
 assert previous['ok'] and previous['withinMeasuredMemoryBudget'] and previous['actualNamedReloadPreservesCollections']
 assert previous['manualVacationStopThenRealSaveExit'] and len(previous['cycles'])==2
 report={'ok':True,'version':'18.417.0','actualWorkerDiskReturn':True,'metadataOnly':True,
  'namedCareersAndHistoryPreserved':True,'withinMeasuredMemoryBudget':True,
  'automaticSaleVacationDialog':True,'twoActualManualVacationStops':True,'completedReturns':len(ready),
  'sourceSha256':hashlib.sha256((root/'src/index.html').read_text(encoding='utf8').encode()).hexdigest()}
 (root/'disk-first-long-career-18417-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
