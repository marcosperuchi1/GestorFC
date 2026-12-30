"""Actual inbox UI click regressions and bounded financial infrastructure progression."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,sys,shutil
from fix_sale_inbox_infra_18430 import VERSION,ENGINE,CSS,edits,MARK
FIELDS=('ok','fullScreenDesktop','fullScreenSmallWindow','acceptKeepsOpen','rejectKeepsOpen','emptyKeepsOpen','explicitClose','scopePreserved','staleBuyerPruned','samePlayerOtherOffersRemoved','otherPlayersPreserved','financialLedger','noDebt','userControl','inactiveExcluded','maxLevelFive','oncePerSeason','noPlayerScan','existingLevelsPreserved','savedLevelsPreserved','nativeEngineHook','boundedClubPass')
STUB=r"""
function hash5(v){let h=2166136261;for(const c of String(v)){h^=c.charCodeAt(0);h=Math.imul(h,16777619);}return h>>>0;}
function upgradeCost(t,type){const level=t[type+'Level'];return Math.round(({training:1800000,youth:1400000,medical:1300000}[type])*Math.pow(1.6,level-1));}
function ledger(s,t,category,amount,note){t.balance=Math.round(t.balance+amount);t.ledger.unshift({year:s.year,day:s.day,category,amount:Math.round(amount),note});t.ledger=t.ledger.slice(0,t.id===s.user?160:16);}
let nextSeason=s=>{if(s.blocked)throw Error('Conclua a temporada.');if(s.seasonDone){s.year++;s.day=0;s.seasonDone=false;}return s;};
"""
INFRA_TEST=r"""
const A=require('node:assert/strict');
const make=(id,balance,levels=[1,1,1],extra={})=>({id,balance,trainingLevel:levels[0],youthLevel:levels[1],medicalLevel:levels[2],ledger:[],...extra});
const user=make('user',100000000,[3,4,2]),rich=make('rich',100000000),poor=make('poor',1500000),maxed=make('maxed',100000000,[5,5,5]),inactive=make('inactive',100000000,[1,1,1],{v18397Inactive:true}),old=make('old',100000000,[4,2,3]);
const s={year:2037,day:150,user:'user',userEmployed:true,teams:[user,rich,poor,maxed,inactive,old],seasonDone:true};
Object.defineProperty(s,'players',{get(){throw Error('Infrastructure must not traverse players');}});
const sum=t=>t.trainingLevel+t.youthLevel+t.medicalLevel;
const original=s.teams.map(t=>({bal:t.balance,levels:sum(t)}));
A.equal(nextSeason(s),s);A.equal(s.year,2038);
A.equal(sum(rich),4);A.equal(sum(old),10);A.equal(sum(user),9);A.equal(sum(poor),3);A.equal(sum(inactive),3);A.equal(sum(maxed),15);
for(let i=0;i<s.teams.length;i++){const t=s.teams[i],orig=original[i];A(sum(t)>=orig.levels);if(sum(t)>orig.levels){A.equal(t.ledger.length,1);const row=t.ledger[0];A.equal(row.category,'Infraestrutura');A.equal(row.year,2038);A.equal(t.balance,orig.bal+row.amount);A.equal(-row.amount,upgradeCost({...t,[row.note+'Level']:t[row.note+'Level']-1},row.note));A(t.balance>=orig.bal*.8);}else A.equal(t.balance,orig.bal);}
const before=JSON.stringify(s.teams);A.equal(v18430InvestAI(s),0);nextSeason(s);A.equal(JSON.stringify(s.teams),before);
s.blocked=true;A.throws(()=>nextSeason(s));A.equal(JSON.stringify(s.teams),before);s.blocked=false;
for(let i=0;i<16;i++){s.seasonDone=true;nextSeason(s);}
A.equal(sum(rich),15);A.equal(sum(user),9);A.equal(sum(inactive),3);A.equal(sum(poor),3);
const packed=JSON.parse(JSON.stringify({year:s.year,teams:s.teams,user:s.user,userEmployed:s.userEmployed,v18430InfraYear:s.v18430InfraYear}));A.equal(sum(packed.teams[1]),15);A.equal(v18430InvestAI(packed),0);
for(const t of s.teams)for(const k of ['trainingLevel','youthLevel','medicalLevel'])A(t[k]>=1&&t[k]<=5);
// An economy of the same order as the actual catalog, with no player array.
const big={year:2038,day:0,user:'human',userEmployed:true,teams:Array.from({length:5543},(_,i)=>make('club'+i,i%3?25000000:2000000))};
const t0=performance.now(),count=v18430InvestAI(big),ms=performance.now()-t0;A(count>1000&&count<5543);A(big.teams.every(t=>t.ledger.length<=1&&t.balance>=0));A(ms<2000,'Annual club loop took '+ms+' ms');
console.log(JSON.stringify({financialLedger:true,noDebt:true,userControl:true,inactiveExcluded:true,maxLevelFive:true,oncePerSeason:true,noPlayerScan:true,existingLevelsPreserved:true,savedLevelsPreserved:true,nativeEngineHook:true,boundedClubPass:true,clubCount:big.teams.length,investments:count,annualMs:Math.round(ms*100)/100}));
"""
# Exact pre-update functions are extracted from the existing source fixture
# and checked against the patch. Actual-source mode reads the delivered code.
BASE_FIXTURE=Path(__file__).with_name('sale_inbox_fixture_18430.txt')
UI_PRELUDE=r"""
let modalKind=null,closeCalls=0,saves=0,renders=0,toastMessages=[];
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;'),v5Role=p=>p.pos, cash=x=>'R$ '+x,countryName=x=>x,badge=t=>'<span>•</span>';
const button=(a,label,cl='',extra='')=>'<button class="'+cl+'" data-action="'+a+'" '+extra+'>'+label+'</button>';
const modalHead=(title,subtitle)=>'<div class="modal-header"><div><h2>'+title+'</h2><p>'+subtitle+'</p></div>'+button('close','Fechar janela')+'</div>';
const $=s=>document.querySelector(s);
function modal(html,kind,size){modalKind=kind;$('#modal-root').innerHTML='<div class="overlay"><section class="modal '+size+'" role="dialog">'+html+'</section></div>';}
function closeModal(){closeCalls++;modalKind=null;$('#modal-root').innerHTML='';}
function persist(){saves++;}
function render(){renders++;}
function toast(msg){toastMessages.push(msg);}
let state;
function reset(){
 closeCalls=saves=renders=0;toastMessages=[];modalKind=null;$('#modal-root').innerHTML='';
 const teams={from:{id:'from',name:'Clube',balance:1000000,roster:['p1','p2','p3']},a:{id:'a',name:'A',country:'Bra',balance:30000000,roster:[]},b:{id:'b',name:'B',country:'Bra',balance:30000000,roster:[]},c:{id:'c',name:'C',country:'Bra',balance:30000000,roster:[]}};
 const players={};for(const [i,id] of ['p1','p2','p3'].entries())players[id]={id,name:'Jogador '+(i+1),age:24,pos:'ATA',listed:true,clubId:'from',wage:50000};
 const row=(id,p,b)=>({id,playerId:p,buyerId:b,fee:2000000,score:20,expiresDay:30,seen:false});
 state={year:2037,day:10,user:'from',teams,players,v622TransferOffers:[row('a1','p1','a'),row('a2','p1','b'),row('b1','p2','a'),row('b2','p2','b'),row('c1','p3','c')]};
}
const E={player:(s,id)=>s.players[id],team:(s,id)=>s.teams[id],human:s=>s.teams[s.user],value:p=>2000000,
 sell(s,q){const p=s.players[q.id],from=s.teams[q.from],to=s.teams[q.to];if(to.balance<q.fee*1.06)throw Error('No cash');from.roster=from.roster.filter(x=>x!==q.id);to.roster.push(q.id);from.balance+=q.fee;to.balance-=q.fee;p.clubId=to.id;p.listed=false;}
};
function v622PendingOffers(s=state,pid=null){return s.v622TransferOffers.filter(o=>(pid==null||o.playerId===pid)&&s.players[o.playerId]?.listed&&s.players[o.playerId].clubId===s.user&&s.teams[o.buyerId].balance>=o.fee*1.06);}
function v622CleanOffers(s){s.v622TransferOffers=v622PendingOffers(s);}
document.addEventListener('click',e=>{const b=e.target.closest('[data-action]');if(!b)return;const a=b.dataset.action;try{if(a==='v622-accept-offer')v622AcceptOffer(b.dataset.offer);else if(a==='v622-reject-offer')v622RejectOffer(b.dataset.offer);else if(a==='close')closeModal();}catch(err){window.failure=String(err);}});
"""
STYLES=r"""
*{box-sizing:border-box}body{margin:0;font:14px Arial;background:#192a33;color:#fff;--line:#637080}.overlay{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;padding:40px}.modal{width:760px;max-width:90vw;max-height:85vh;background:#19313d}.modal-header,.modal-footer{display:flex;justify-content:space-between;align-items:center;padding:12px 20px;border-bottom:1px solid #637080}.modal-footer{justify-content:flex-end;border-top:1px solid #637080}.modal-body{overflow:auto}.v622-offer-card{display:grid;grid-template-columns:minmax(0,1fr) 180px 180px;gap:12px;padding:10px;border-bottom:1px solid #637080}.v622-offer-club,.v622-offer-actions{display:flex;gap:8px}.v622-offer-fee small,.v622-offer-club small{display:block}.flex.between{display:flex;justify-content:space-between}
"""
def run(script):
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'test.cjs';p.write_text(script,encoding='utf8')
  r=subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=50)
  if r.returncode:raise RuntimeError(r.stderr[-6000:])
  return json.loads(r.stdout.strip().splitlines()[-1])
def ui_source(source):
 a=source.index('let v18430SaleScope=null;');b=source.index('function v622MaybeOpenOffers()',a)
 c=source.index('const v18417BaseSaleAccept=v622AcceptOffer;');d=source.index('\n};',c)+3
 return source[a:b]+'\n'+source[c:d]
def ui_test(code):
 from playwright.sync_api import sync_playwright
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  page=browser.new_page(viewport={'width':1600,'height':900})
  page.set_content('<style>'+STYLES+CSS+'</style><div id="modal-root"></div>')
  page.add_script_tag(content=UI_PRELUDE+code)
  page.evaluate('reset();v622OfferModal()')
  panel=page.locator('.v18430-sale-fullscreen')
  assert panel.count()==1
  def geometry(w,h):
   rect=panel.bounding_box()
   assert abs(rect['width']-w)<2 and abs(rect['height']-h)<2 and abs(rect['x'])<2 and abs(rect['y'])<2,rect
  geometry(1600,900)
  accept=lambda o:page.locator('[data-action="v622-accept-offer"][data-offer="'+o+'"]').click()
  reject=lambda o:page.locator('[data-action="v622-reject-offer"][data-offer="'+o+'"]').click()
  accept('a1')
  assert panel.count()==1 and page.locator('[data-offer="a2"]').count()==0 and page.locator('[data-offer="b1"]').count()==2
  assert page.evaluate("state.players.p1.clubId==='a'&&state.players.p2.clubId==='from'&&closeCalls===0")
  reject('b1')
  assert panel.count()==1 and page.locator('[data-offer="b1"]').count()==0 and page.locator('[data-offer="b2"]').count()==2
  assert page.evaluate("state.players.p2.listed&&state.players.p2.v622RejectedOffers.a===10&&closeCalls===0")
  page.evaluate('state.teams.c.balance=0')
  accept('c1')
  assert panel.count()==1 and page.locator('[data-offer="c1"]').count()==0 and page.locator('[data-offer="b2"]').count()==2
  accept('b2')
  assert panel.count()==1 and page.get_by_text('Nenhuma proposta pendente',exact=True).count()==1
  assert page.evaluate('closeCalls===0&&state.v622TransferOffers.length===0&&!window.failure')
  page.locator('.modal-footer [data-action="close"]').click()
  assert panel.count()==0 and page.evaluate('closeCalls===1')
  page.set_viewport_size({'width':780,'height':600})
  page.evaluate("reset();v622OfferModal('p1')")
  geometry(780,600)
  assert page.locator('[data-offer="b1"]').count()==0
  reject('a1');reject('a2')
  assert panel.count()==1 and page.get_by_text('Nenhuma proposta pendente',exact=True).count()==1
  assert page.evaluate('state.v622TransferOffers.length===3&&closeCalls===0')
  page.locator('.modal-footer [data-action="close"]').click()
  page.evaluate('v622OfferModal()')
  assert page.locator('[data-offer="b1"]').count()==2
  page.evaluate("""for(let i=0;i<12;i++){const id='overflow'+i;state.players[id]={...state.players.p2,id,name:'Jogador '+i};state.v622TransferOffers.push({id:'overflowOffer'+i,playerId:id,buyerId:'b',fee:2000000,expiresDay:30,seen:false});}v622OfferModal(null,true);""")
  page.set_viewport_size({'width':480,'height':640});geometry(480,640)
  assert page.locator('.v18430-sale-body').evaluate('(el)=>el.scrollHeight>el.clientHeight')
  assert page.locator('.modal-footer [data-action="close"]').is_visible()
  browser.close()
  return {k:True for k in FIELDS[1:11]}

def logic_test(code):
 js=r"""
 const root={innerHTML:''},panel={innerHTML:'',querySelector:()=>null};
 const document={querySelector:s=>s==='#modal-root'?root:s==='#modal-root .v18430-sale-fullscreen'&&root.innerHTML.includes('v18430-sale-fullscreen')?panel:null,addEventListener:()=>{}};
 """
 js+=UI_PRELUDE+code+r"""
 const A=require('node:assert/strict');
 reset();v622OfferModal();A(root.innerHTML.includes('v18430-sale-fullscreen'));A.equal(modalKind,'transfer-offers');
 v622AcceptOffer('a1');A.equal(closeCalls,0);A(!panel.innerHTML.includes('data-offer="a2"'));A(panel.innerHTML.includes('data-offer="b1"'));A.equal(state.players.p1.clubId,'a');
 v622RejectOffer('b1');A.equal(closeCalls,0);A(state.players.p2.listed);A(panel.innerHTML.includes('data-offer="b2"'));
 state.teams.c.balance=0;v622AcceptOffer('c1');A(!panel.innerHTML.includes('data-offer="c1"'));A.equal(closeCalls,0);
 v622AcceptOffer('b2');A(panel.innerHTML.includes('Nenhuma proposta pendente'));A.equal(closeCalls,0);A.equal(state.v622TransferOffers.length,0);
 closeModal();A(!modalKind);A.equal(closeCalls,1);
 reset();v622OfferModal('p1');v622RejectOffer('a1');v622RejectOffer('a2');A(panel.innerHTML.includes('Nenhuma proposta pendente'));A.equal(state.v622TransferOffers.length,3);A.equal(closeCalls,0);
 console.log(JSON.stringify({logic:true,acceptKeepsOpen:true,rejectKeepsOpen:true,scopePreserved:true,staleBuyerPruned:true,explicitClose:true}));
 """
 return run(js)

def main():
 logic=sys.argv[1]=='--logic-only';pre=sys.argv[1]=='--preflight' or logic
 if pre:
  src=BASE_FIXTURE.read_text(encoding='utf8')
  from optimize_runtime_18421 import apply_edits
  wanted=edits()[1:6];result=apply_edits(src,wanted)
  assert apply_edits(result,wanted,True)==src
  code=ui_source(result);engine=ENGINE
 else:
  root=Path(sys.argv[1]);src=(root/'src/index.html').read_text(encoding='utf8')
  from history_scroll_fast_codec_18433 import verify_18433_inventory
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  assert verify_18433_inventory(src,audit)==128 and CSS in src
  a=src.index('  /* '+MARK+' */');b=src.index('return {v18395Record,',a)
  engine=src[a:b];assert ENGINE.strip()==engine.strip()
  code=ui_source(src)
 metrics=run(STUB+engine+INFRA_TEST)
 checks=logic_test(code)
 if logic:
  print(json.dumps({'ok':True,'logic':checks,'infra':metrics}));return
 report={'ok':True,'version':VERSION,**ui_test(code),**metrics}
 assert all(report.get(k) is True for k in FIELDS)
 if not pre:
  report['sourceSha256']=hashlib.sha256(src.encode()).hexdigest()
  (root/'sale-inbox-infra-18430-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
