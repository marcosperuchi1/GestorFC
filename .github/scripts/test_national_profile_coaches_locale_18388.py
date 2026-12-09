"""18.388 real-source national squad, tabs, goals, coaches and locale regressions."""
from pathlib import Path
import json,re,subprocess,sys,tempfile,hashlib
from playwright.sync_api import sync_playwright

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: test_national_profile_coaches_locale_18388.py <prepared-root>')
 root=Path(sys.argv[1]);html=(root/'src/index.html').read_text(encoding='utf-8')
 a=html.index('/* FUTBR_NATIONAL_PROFILE_COACH_LOCALE_18388 */')
 b=html.index('window.GestorFC.render=render;',a)
 # 18.389 appends a separate AI coaching career panel after 18.388 UI.
 # Keep this inherited regression scoped to its own 18.388 national source.
 merit_ui=html.find('/* FUTBR_AI_COACH_MERIT_UI_18389',a,b)
 if merit_ui>=0:b=merit_ui
 js=html[a:b]
 css=re.search(r'<style id="futbr-national-profile-18388">([\s\S]*?)</style>',html)
 if not css:raise RuntimeError('18.388 national styles missing')
 if 'FUTBR_LOCALE_COMPLETION_18388' not in html:raise RuntimeError('Offline locale dictionary missing')
 for text in ['Bem-vindo de volta!','Sua conta foi verificada. Estamos preparando os dados',
              'Base de jogadores pronta. Finalizando a carreira...',
              "['Estatísticas','Statistics','Estadísticas'"]:
  if text not in html:raise RuntimeError('Missing localized text: '+text)
 for text in ["if(!next)continue;","v641ReleaseNationalCoach(s,t.code,'Resultados abaixo da expectativa');"]:
  if text not in html:raise RuntimeError('Missing conservative daily coach replacement guard')
 fixture=r"""
const assert=require('node:assert/strict');
global.window=global;
window.GestorFC={};window.FutBRLocale={t:s=>s,number:n=>String(n)};
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
const v640Flag=code=>'<span class="flag">'+esc(code)+'</span>';
const v640RankPos=(s,code)=>13;
const v18383HashNational=s=>{let n=2166136261>>>0;for(const c of s)n=Math.imul(n^c.charCodeAt(0),16777619)>>>0;return n>>>0};
let v18387NationalActiveTab='squad',v18387NationalActiveCode='FRA';
const v18387PreviousNationProfile=code=>'<div class="v737-national-profile">'+
 '<section class="v737-national-profile-hero"><div><p>Treinador de Clubes</p></div></section>'+
 '<section class="panel v737-national-profile-roster"><div class="panel-head"><h3>Convocação projetada</h3></div>'+
 '<div class="table-scroll"><table class="v140-national-profile-table"><thead><tr><th>Jogador</th></tr></thead>'+
 '<tbody><tr><td><button data-action="player" data-player="p1">Atleta da França</button></td></tr></tbody></table></div></section></div>';
const v18387NationGallery=code=>'<section class="v18387-nation-gallery">TAÇAS_EXISTENTES</section>';
const leagueClub={id:'t1',name:'Clube da França',coachId:'cReal'};
const french={code:'FRA',name:'França',conf:'UEFA',played:20,wins:11,draws:5,losses:4,rating:1789,titles:[],
 coach:{id:'nc-FRA-2033-99',name:'Pavel Novák',startedYear:2031},roster:[]};
const brazil={code:'BRA',name:'Brasil',conf:'CONMEBOL',played:2,wins:1,draws:1,losses:0,coach:{id:'c0',name:'Usuário'},roster:[]};
let state={year:2034,day:0,userCoachId:'c0',teams:[leagueClub],
 coaches:{c0:{id:'c0',name:'Usuário'},cReal:{id:'cReal',name:'Treinador de Clubes',natCode:'FRA',clubId:'t1',games:162,reputation:76,jobs:[{clubId:'t1',startYear:2026}],titles:[]}},
 v640National:{userTeam:'BRA',teams:{FRA:french,BRA:brazil},history:[]},schedule:[{nationalFixtures:[
 {id:'test-match',home:'FRA',away:'BRA',result:{home:3,away:1}}]}]};
const E={coachRating:c=>Number(c.reputation)||55,coachMarket:s=>{s._market=(s._market||0)+1},team:(s,id)=>s.teams.find(t=>t.id===id)};
let v640EnsureState=s=>s.v640National;
let v640UpdateElo=(s,f)=>{const h=s.v640National.teams[f.home],a=s.v640National.teams[f.away];h.played++;a.played++;return f.result};
function v641AssignNationalCoach(s,code,c,reason){
 const t=s.v640National.teams[code];const club=s.teams.find(x=>x.id===c.clubId);
 if(club&&club.coachId===c.id)club.coachId=null;
 c.clubId='__national__:'+code;c.nationalTeamCode=code;
 c.nationalJobs??=[];c.nationalJobs.unshift({team:code,startYear:s.year,reason});
 t.coach={id:c.id,name:c.name,natCode:c.natCode,ai:true,nationalTeam:code};
 return true;
}
"""
 check=r"""
const beforeHistory=JSON.stringify(state.v640National.history);
// Production v737NationalProfileHTML calls v640EnsureState before rendering.
v640EnsureState(state);
const squad=v737NationalProfileHTML('FRA');
assert(squad.includes('Atleta da França'),'Native player row must be rendered');
assert(squad.includes('data-action="coach-profile" data-coach="cReal"'),'Linked club manager must be clickable');
assert(!squad.includes('v523-club-content'),'Club tab CSS must not hide national roster');
assert(squad.includes('role="tab"')&&squad.includes('Estatísticas'));
assert(squad.includes('v737-national-profile-roster')&&squad.includes('<tbody>'));
v18387NationalActiveTab='trophies';
const trophy=v737NationalProfileHTML('FRA');
assert(trophy.includes('TAÇAS_EXISTENTES')&&!trophy.includes('Atleta da França'));
v18387NationalActiveTab='stats';
const stats=v737NationalProfileHTML('FRA');
assert(stats.includes('Estatísticas da seleção')&&stats.includes('Gols pró')&&stats.includes('Gols sofridos'));
assert(stats.includes('Gols contabilizados somente para partidas com placar disponível.'));
assert(stats.includes('3 × 1'));
v18387NationalActiveTab='squad';
const score=v18388NationScores(state,'FRA');
assert.equal(score.gf,3);assert.equal(score.ga,1);assert.equal(score.available,1);
const fixture={home:'FRA',away:'BRA',result:{home:2,away:0}};
v640UpdateElo(state,fixture);
assert.equal(state.v640National.teams.FRA.v18388GoalsFor,2);
assert.equal(state.v640National.teams.FRA.v18388GoalsAgainst,0);
v640UpdateElo(state,fixture);
assert.equal(state.v640National.teams.FRA.v18388GoalsFor,2,'Never count same match twice');
assert.equal(v18388NationScores(state,'FRA').gf,5);
assert.equal(JSON.stringify(state.v640National.history),beforeHistory,'Tournament history unchanged');
const originalCoachCount=Object.keys(state.coaches).length;
const migrated=v640EnsureState(state);
assert.equal(migrated.teams.FRA.coach.id,'cReal','Old fabricated coach should be replaced with club veteran');
assert.equal(state.teams[0].coachId,null,'Club must release promoted coach');
assert.equal(Object.keys(state.coaches).length,originalCoachCount,'No synthetic coach in global registry');
assert(state.coaches.cReal.nationalJobs.length>0,'Existing coach career records retained');
assert(migrated.teams.FRA.coachHistory.some(x=>x.name==='Pavel Novák'),'Historic incumbent remembered');
assert.equal(v640EnsureState(state).teams.FRA.coachHistory.length,1,'Migration must be idempotent');
const germany={code:'GER',name:'Alemanha',conf:'UEFA',played:10,wins:2,draws:2,losses:6,
 coach:{id:'nc-GER-2026-5',name:'Treinador original',startedYear:2026}};
state.v640National.teams.GER=germany;
state.coaches.cVeteran={id:'cVeteran',name:'Técnico Veterano',natCode:'GER',
 clubId:'t2',games:228,jobGames:125,reputation:85,titles:[{key:'league:ger'}],jobs:[{clubId:'t2'}]};
state.teams.push({id:'t2',name:'Clube da Alemanha',coachId:'cVeteran'});
state.year=2040;state.v640National.v18383ReviewedYear=2038;
const count=v18383RotateNationalCoaches(state,2039);
assert(count>=1,'Annual rotation should promote experienced club coach');
assert.equal(germany.coach.id,'cVeteran');
assert.equal(germany.lastCoachChange.current,'Técnico Veterano');
assert.equal(state.coaches.cVeteran.nationalTeamCode,'GER');
const totalAfter=Object.keys(state.coaches).length;
state.v640National.v18383ReviewedYear=2038;
v18383RotateNationalCoaches(state,2039);
assert.equal(Object.keys(state.coaches).length,totalAfter,'No new national coaches created on recheck');
assert.equal(state.v18388LegacyUpgraded,undefined);
console.log(JSON.stringify({ok:true,nativeSquadRendered:true,coachLink:true,threeTabs:true,
 statsWithPartialScoreHonesty:true,goalUpdatesIdempotent:true,
 promotedExistingClubCoach:true,oldSyntheticManagerReplaced:true,
 noGeneratedCoachProfiles:true,saveHistoryPreserved:true,
 testSquadHTML:squad,testStatsHTML:stats}));
"""
 with tempfile.TemporaryDirectory() as td:
  script=Path(td)/'real-national-18388.cjs'
  script.write_text(fixture+'\n'+js+'\n'+check,encoding='utf-8')
  res=subprocess.run(['node',str(script)],text=True,capture_output=True,timeout=45)
  if res.returncode:raise RuntimeError('18.388 JS runtime regression: '+res.stderr[-4200:])
  report=json.loads(res.stdout.splitlines()[-1])
 squad=report.pop('testSquadHTML');stats=report.pop('testStatsHTML')
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,args=['--disable-dev-shm-usage'])
  page=browser.new_page(viewport={'width':1650,'height':940})
  page.set_content('<html><head><style>'+css.group(1)+'</style><style>.v737-national-profile{display:flex;flex-direction:column;gap:10px}.v737-national-profile-roster .table-scroll{overflow:auto;max-height:58vh}.v737-national-profile-roster table{width:100%}</style></head><body><div id="modal-root"><div class="v645-national-modal"><div class="modal-body"><div class="v645-national-profile">'+squad+'</div></div></div></div></body></html>')
  table=page.locator('.v737-national-profile-roster tbody tr')
  assert table.count()==1,'National player rows disappeared in browser DOM'
  assert table.first.is_visible(),'National player row exists but is visually hidden'
  assert page.locator('.v737-national-profile-roster .table-scroll').is_visible()
  assert page.locator('.v18388-national-tabs button').count()==3
  assert page.locator('[data-action="coach-profile"]').is_visible()
  page.set_viewport_size({'width':450,'height':800})
  assert table.first.is_visible(),'Mobile national table hidden'
  page.set_content('<html><head><style>'+css.group(1)+'</style></head><body><div id="modal-root"><div class="v645-national-modal">'+stats+'</div></div></body></html>')
  assert page.locator('.v18388-stat-card').count()==12
  browser.close()
 report.update(version='18.388.0',actualChromiumSquadVisible=True,
  mobileSquadVisible=True,coachProfileLinkVisible=True,threeTabButtons=True,
  scoreStatsCards=12,gameSaveUntouched=True,sourceSha256=hashlib.sha256(html.encode()).hexdigest())
 (root/'national-profile-18388-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
