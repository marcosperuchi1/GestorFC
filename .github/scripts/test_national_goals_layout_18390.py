"""18.390: real score migration, national manager flag and full-height roster tests."""
from pathlib import Path
import json,re,subprocess,sys,tempfile,hashlib
from playwright.sync_api import sync_playwright

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: test_national_goals_layout_18390.py <prepared-root>')
 root=Path(sys.argv[1]);source=(root/'src/index.html').read_text(encoding='utf-8')
 a=source.index('/* FUTBR_NATIONAL_GOALS_LAYOUT_18390')
 b=source.index('window.GestorFC.render=render;',a)
 nextFix=source.find('/* FUTBR_IDENTITY_SAVE_REPAIR_18391',a,b)
 if nextFix>=0:b=nextFix
 script=source[a:b]
 css=re.search(r'<style id="futbr-national-goals-layout-18390">([\s\S]*?)</style>',source)
 if not css:raise RuntimeError('18.390 full-height roster CSS absent')
 if source.count('FUTBR_NATIONAL_GOALS_LAYOUT_18390')!=1:raise RuntimeError('Duplicate stats patch')
 fixture=r"""
const assert=require('node:assert/strict');
global.window=global;window.GestorFC={};
const NAT={ENG:['Inglaterra','GB'],USA:['Estados Unidos','US'],BRA:['Brasil','BR']};
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/"/g,'&quot;');
const v640Flag=code=>({ENG:'🏴',USA:'🇺🇸',BRA:'🇧🇷'}[code]||'⚑');
const v18388CoachRecord=(s,t)=>s?.coaches?.[t.coach?.id]||null;
const eng={code:'ENG',name:'Inglaterra',played:216,wins:126,draws:54,losses:36,
 v18388GoalsFor:0,v18388GoalsAgainst:0,v18388ScoredGames:0,coach:{id:'cUSA',name:'Matt Badiee',natCode:'USA'}};
const bra={code:'BRA',played:6,wins:3,draws:1,losses:2,coach:{id:'cBR',name:'Treinador brasileiro'}};
let state={v640National:{teams:{ENG:eng,BRA:bra}},coaches:{cUSA:{id:'cUSA',name:'Matt Badiee',natCode:'USA'}},
 schedule:[{nationalFixtures:[{id:'eng1',home:'ENG',away:'BRA',result:{home:3,away:1}},
 {id:'eng2',home:'BRA',away:'ENG',result:{home:0,away:2}},
 {id:'eng3',home:'ENG',away:'BRA'}]}]};
let v18388NationScores=(s,code)=>{
 const t=s.v640National.teams[code];
 let gf=t.v18388GoalsFor||0,ga=t.v18388GoalsAgainst||0,n=t.v18388ScoredGames||0;
 for(const day of s.schedule)for(const f of day.nationalFixtures||[]){
  if(f.v18388GoalsCounted||!f.result||!(f.home===code||f.away===code))continue;
  gf+=f.home===code?f.result.home:f.result.away;
  ga+=f.home===code?f.result.away:f.result.home;
  n++;
 }
 return {gf,ga,available:n,complete:n>=t.played};
};
let v640AfterNationalStage=()=>({ok:true});
let v737NationalProfileHTML=code=>
 '<div class="v737-national-profile"><section class="v737-national-profile-hero">England overview'+
 '<button type="button" class="table-button v18388-national-coach-link" data-action="coach-profile" data-coach="cUSA">Matt Badiee</button></section>'+
 '<nav class="v18388-national-tabs"><button>Elenco</button><button>Taças</button><button>Estatísticas</button></nav>'+
 '<div class="v18388-national-content"><section class="panel v737-national-profile-roster">'+
 '<div class="panel-head">Convocação projetada</div><div class="table-scroll">'+
 '<table><thead><tr><th>Jogador</th><th>OVR</th></tr></thead><tbody>'+
 Array.from({length:26},(_,n)=>'<tr><td>Atleta '+(n+1)+'</td><td>85</td></tr>').join('')+
 '</tbody></table></div></section></div></div>';
"""
 check=r"""
const before=eng.played;
assert.equal(v18390RecoverNationalScores(state),2);
assert.equal(eng.v18388GoalsFor,5);assert.equal(eng.v18388GoalsAgainst,1);
assert.equal(bra.v18388GoalsFor,1);assert.equal(bra.v18388GoalsAgainst,5);
assert.equal(eng.v18388ScoredGames,2);
assert.equal(v18390RecoverNationalScores(state),0,'Backfill is idempotent');
assert.equal(eng.played,before,'Historic WDL must not be touched');
assert.equal(v18388NationScores(state,'ENG').available,2);
assert.equal(v18388NationScores(state,'ENG').complete,false,'Old 214 match scores cannot be invented');
const emptyState={v640National:{teams:{ENG:{played:216}}},schedule:[],coaches:{}};
assert.equal(v18390RecoverNationalScores(emptyState),0,'Old scoreless save is not invented');
assert.equal(v18388NationScores(emptyState,'ENG').gf,0);
const fixture={id:'eng3',home:'ENG',away:'BRA',result:{home:1,away:1}};
state.schedule[0].nationalFixtures[2]=fixture;
v640AfterNationalStage(state,state.schedule[0]);
assert.equal(eng.v18388GoalsFor,6);assert.equal(eng.v18388GoalsAgainst,2);
assert.equal(eng.v18388ScoredGames,3);
v640AfterNationalStage(state,state.schedule[0]);
assert.equal(eng.v18388ScoredGames,3,'Do not count match twice');
const html=v737NationalProfileHTML('ENG');
assert(html.includes('🇺🇸'),'Use coach nationality USA, not national team England');
assert(html.includes('data-action="coach-profile"'),'Coach card remains clickable');
assert(html.includes('Matt Badiee'));
assert(html.includes('Atleta 26'),'Full roster preserved');
console.log(JSON.stringify({ok:true,version:'18.390.0',
 legacyScoresFromRealFixtures:true,duplicateScoresPrevented:true,
 scorelessSaveDoesNotFabricateGoals:true,playedAndWDLUnchanged:true,
 newFutureGoalsPersisted:true,coachFlagUsesNationality:true,
 clickableCoachKept:true,rosterMarkupKept:true,rendered:html}));
"""
 with tempfile.TemporaryDirectory() as td:
  file=Path(td)/'national-goals-18390.cjs'
  file.write_text(fixture+'\n'+script+'\n'+check,encoding='utf-8')
  test=subprocess.run(['node',str(file)],text=True,capture_output=True,timeout=35)
  if test.returncode:raise RuntimeError('18.390 national score test: '+test.stderr[-4500:])
  report=json.loads(test.stdout.strip().splitlines()[-1])
 html=report.pop('rendered')
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,args=['--disable-dev-shm-usage'])
  page=browser.new_page(viewport={'width':1650,'height':940})
  page.set_content('''<html><head><style>
  html,body,#modal-root{height:100%;margin:0}
  .v645-national-modal{height:100dvh;display:flex;flex-direction:column}
  .modal-header{height:40px;flex:0 0 40px}
  .modal-body{flex:1;min-height:0;overflow:hidden}
  .v645-national-profile{height:100%;min-height:0;overflow:hidden}
  .v737-national-profile{height:100%;min-height:0;display:flex;flex-direction:column;gap:5px}
  .v737-national-profile-hero{height:95px;flex:0 0 95px}
  .v18388-national-tabs{height:50px;flex:0 0 50px}
  .v18388-national-content{display:block;padding:0 8px 8px;min-height:0}
  .v737-national-profile-roster{display:flex;flex-direction:column}
  .v737-national-profile-roster>.panel-head{height:40px;flex:0 0 40px}
  .v737-national-profile-roster .table-scroll{max-height:58vh;overflow:auto}
  .v737-national-profile-roster tr{height:39px}
  table{width:100%;border-collapse:collapse}
  th{text-align:left;background:#541010}
  </style><style>'''+css.group(1)+'''</style></head><body><div id="modal-root"><div class="v645-national-modal">
  <div class="modal-header">Ficha da seleção</div><div class="modal-body"><div class="v645-national-profile">'''+html+'''</div></div></div></div></body></html>''')
  outer=page.locator('.v18388-national-content')
  panel=page.locator('.v737-national-profile-roster')
  scroll=page.locator('.v737-national-profile-roster>.table-scroll')
  assert page.locator('.v737-national-profile-roster tbody tr').count()==26
  assert panel.is_visible()
  geom=panel.bounding_box()
  assert geom and geom['y']+geom['height']>800,('Roster did not fill vertical height:',geom)
  measurements=scroll.evaluate('(el)=>({client:el.clientHeight,scroll:el.scrollHeight,overflow:getComputedStyle(el).overflowY})')
  assert measurements['scroll']>measurements['client'],'26 players must scroll inside roster, not overflow modal'
  assert measurements['overflow']=='auto','Roster internal scroll should be enabled'
  assert page.locator('.v18390-manager-flag').is_visible()
  assert page.locator('button[data-action="coach-profile"]').is_visible()
  page.set_viewport_size({'width':430,'height':780})
  assert page.locator('.v18388-national-content').is_visible()
  assert page.locator('.v737-national-profile-roster tbody tr').first.is_visible()
  browser.close()
 report.update(actualChromiumRosterFillsHeight=True,internalScrollFor26Players=True,
  nativeCoachFlagVisible=True,mobileRosterKept=True,
  sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'national-goals-layout-18390-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
