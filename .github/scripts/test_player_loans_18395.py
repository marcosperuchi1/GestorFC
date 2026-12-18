"""Loan engine contract regression with the actual extracted game engine.
Uses a small deterministic fixture, not a claim of a complete simulated career.
No test code is shipped in the game and no real user saves are modified.
"""
from pathlib import Path
import hashlib, json, subprocess, sys, tempfile

CHECKS=r"""
const assert=require('node:assert/strict'),E=require('./engine.cjs');
const roles=['GOL','ZAG','LAT','VOL','MEI','ATA'];
const s={version:E.VERSION,year:2028,day:2,seed:395,seasonDone:false,live:null,
 user:'a',userEmployed:true,players:{},teams:[],news:[],transfers:[],free:[],coaches:{},competitionStats:{league:{}},allTimeStats:{},
 schedule:Array.from({length:100},(_,i)=>({type:'league',fixtures:[],calendarDate:new Date(Date.UTC(2028,0,1+i*3)).toISOString().slice(0,10)}))};
let seq=0;
function makeClub(id,n=5){
 const t={id,name:'Club '+id,country:'bra',division:1,base:70,balance:1e8,tactics:{formation:'4-3-3'},roster:[],lineup:[],academy:[],proReserve:[],ledger:[]};
 for(const pos of roles)for(let j=0;j<(pos==='GOL'?3:n);j++){
  const id='loan-player-'+ ++seq,p={id,name:id,clubId:t.id,age:20+j,natCode:'BRA',pos,squad:'senior',
   contract:3,wage:1000,skills:{att:67+j,def:67+j,pas:67+j,pace:67+j,gk:67+j},potential:82,
   fitness:100,morale:75,injury:0,ban:0,star:false,listed:false,honors538:[{year:2027,key:'league:bra:1'}]};
  s.players[id]=p;t.roster.push(id);
 }
 t.lineup=t.roster.slice(0,11);s.teams.push(t);return t;
}
const a=makeClub('a'),b=makeClub('b'),c=makeClub('c');
const id=a.roster.find(id=>s.players[id].pos==='ATA'),p=s.players[id];
const originalCount=Object.keys(s.players).length,baseA=E.payroll(s,a),baseB=E.payroll(s,b),honors=JSON.stringify(p.honors538);
s.competitionStats.league[id]={goals:12,assists:4,apps:9,minutes:810,clubs:{a:'Club a'}};
s.allTimeStats[id]={goals:15,assists:6,apps:18,minutes:1500,clubs:{a:'Club a'}};
function consistent(w){
 assert.equal(Object.keys(w.players).length,originalCount,'Player count');
 const seen=new Set();
 for(const t of w.teams)for(const id of t.roster){
  assert(!seen.has(id),'Duplicate registration');seen.add(id);assert.equal(w.players[id].clubId,t.id);
 }
 assert.equal(seen.size,originalCount,'Every athlete remains registered');
}
const rec=E.v18395Start(s,id,a.id,b.id,'half',75);
assert.equal(rec.ownerId,a.id);assert.equal(rec.clubId,b.id);assert.equal(rec.share,75);
assert.equal(p.wage,1000);assert.equal(p.contract,3);assert.equal(JSON.stringify(p.honors538),honors);
assert.equal(s.competitionStats.league[id].byClub.a.goals,12);assert.equal(s.allTimeStats[id].byClub.a.goals,15);
assert.equal(E.payroll(s,a),baseA-750);assert.equal(E.payroll(s,b),baseB+750);
assert.equal(E.payroll(s,a)+E.payroll(s,b),baseA+baseB);
assert.throws(()=>E.executeTransfer(s,id,b,c,1000,2000,3),/emprestado/i);
assert.throws(()=>E.renew(s,id,5),/origem/i);
assert.throws(()=>E.v18395Start(s,id,b.id,c.id,'half',100),/indisponível/i);
assert.equal(s.transfers[0].reason,'Empréstimo');
consistent(s);
// Test the actual serialization path rather than just copying the sparse loan map.
const saved=JSON.parse(E.pack(s)).data;
assert.deepEqual(saved.v18395Loans,s.v18395Loans);
assert.deepEqual(saved.teams[0].v18395LoanOut,[id]);assert.deepEqual(saved.teams[1].v18395LoanIn,[id]);
assert.equal(E.payroll(saved,saved.teams[0]),baseA-750);
saved.day=rec.endDay-1;assert.equal(E.v18395Expire(saved),0);
saved.day=rec.endDay;saved.userEmployed=false;assert.equal(E.v18395Expire(saved),1);
assert(!E.v18395Record(saved,id));assert.equal(saved.players[id].clubId,a.id);
assert.equal(saved.players[id].contract,3);assert.equal(saved.players[id].wage,1000);
assert.equal(E.payroll(saved,saved.teams[0]),baseA);assert.equal(E.payroll(saved,saved.teams[1]),baseB);
assert.equal(saved.transfers[0].reason,'Retorno de empréstimo');consistent(saved);
assert.equal(E.v18395Expire(saved),0,'Return is idempotent');
E.v18395Return(s,id);
const listing=E.v18395List(s,id,'end',50);assert.equal(listing.ownerId,a.id);assert(a.roster.includes(id));
s.day++;E.v18395Round(s,{type:'cup'});let offers=E.v18395Offers(s,id);assert(offers.length>=1);
E.v18395Reject(s,offers[0].id);assert.equal(E.v18395Offers(s,id).length,0);
s.day++;E.v18395Round(s,{type:'cup'});offers=E.v18395Offers(s,id);assert(offers.length>=1);
const accepted=E.v18395Accept(s,offers[0].id);assert.equal(accepted.term,'end');assert.equal(accepted.endDay,null);assert.equal(E.v18395Offers(s,id).length,0);
assert.throws(()=>E.v18395Accept(s,offers[0].id),/venceu/);consistent(s);
s.schedule.push({type:'cup',fixtures:[]});s.day=100;assert.equal(E.v18395Expire(s),0,'End-of-season term survives added stages');
s.seasonDone=true;E.v18395Round(s,{type:'cup'});assert.equal(p.clubId,a.id);consistent(s);
s.seasonDone=false;s.day=1;
const target=b.roster.find(id=>s.players[id].pos==='MEI');
const borrowed=E.v18395Request(s,target,'half',100);assert.equal(borrowed.ownerId,b.id);assert.equal(borrowed.clubId,a.id);
assert.throws(()=>E.v18395List(s,target,'half',50),/indisponível/i);
assert.equal(E.v18395Return(s,target),true);consistent(s);
const legacy=JSON.parse(JSON.stringify(s));delete legacy.v18395Loans;delete legacy.v18395LoanOffers;delete legacy.v18395LoanListings;
for(const t of legacy.teams){delete t.v18395LoanIn;delete t.v18395LoanOut;}
assert.equal(E.v18395Expire(legacy),0);assert.equal(E.v18395Offers(legacy).length,0);assert.equal(E.payroll(legacy,legacy.teams[0]),baseA);
console.log(JSON.stringify({ok:true,version:'18.395.0',originalEngineExecuted:true,ownershipAndRegistration:true,
 salarySplitExact:true,originalContractAndHistory:true,noDuplicateOrLostPlayer:true,permanentTransferAndRenewBlocked:true,
 packedLoanData:true,automaticReturnAndDismissedManager:true,offerAcceptReject:true,seasonEndExtendedSchedule:true,
 borrowFromAI:true,legacyStateWithoutLoans:true,fixturePlayers:originalCount}));
"""
def main():
 root=Path(sys.argv[1]);source=(root/'src/index.html').read_text(encoding='utf8')
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 catalog=json.loads(source.split('const WorldCatalog = ',1)[1].split(';\n',1)[0])
 for mark in ['FUTBR_PLAYER_LOANS_18395','FUTBR_PLAYER_LOANS_UI_18395','v18395Round(s,stage);return stage','v18395Expire(s,true)','v18395-request-confirm','v18395-manager']:
  assert mark in source,mark
 with tempfile.TemporaryDirectory() as d:
  d=Path(d);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(catalog,ensure_ascii=False)+';const BundledRosters={};\n'+source[a:b]+'\nmodule.exports=Engine;',encoding='utf8')
  (d/'test.cjs').write_text(CHECKS,encoding='utf8')
  proc=subprocess.run(['node',str(d/'test.cjs')],capture_output=True,text=True,timeout=60)
  if proc.returncode:raise RuntimeError(proc.stderr[-6000:])
  report=json.loads(proc.stdout.strip().splitlines()[-1])
 # Parse the actual full game script, including the browser UI block.
 start=source.rfind('<script',0,a);start=source.index('>',start)+1;end=source.index('</script>',source.index('let state=null,saved=null'))
 proc=subprocess.run(['node','--check','-'],input=source[start:end],capture_output=True,text=True,timeout=60)
 if proc.returncode:raise RuntimeError(proc.stderr[-3000:])
 report['mainGameScriptSyntax']=True;report['sourceSha256']=hashlib.sha256(source.encode()).hexdigest()
 (root/'player-loans-18395-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
