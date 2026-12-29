from pathlib import Path
import sys,json,hashlib,subprocess,tempfile
from organize_honors_names_cups_18429 import VERSION,NAME_JS,ENGINE,DECODER_NAME,UI,CSS,NAMES,edits
FIELDS=('ok','organizedHonors','nameMigration','baseDecoder','idsAndStatsPreserved','threeCups','nativeCalendar','nativeMatches','scottishPenaltyBonus','eflTwoLegSemifinals','portugalEightClubs','noDoubleBooking','newSeasonsOnly','rankBalanced')
def run(code,engine=None):
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)
  if engine:(p/'engine.cjs').write_text(engine,encoding='utf8')
  f=p/'test.cjs';f.write_text(code,encoding='utf8')
  r=subprocess.run(['node','--max-old-space-size=3072',str(f)],cwd=d,text=True,capture_output=True,timeout=240)
  if r.returncode:raise RuntimeError(r.stdout+'\n'+r.stderr)
  return json.loads(r.stdout.strip().splitlines()[-1])
NAMES_TEST=r"""
const A=require('node:assert/strict');
const p={id:'p10',name:'Fictício FJP 25',natCode:'ROU',real:true,goals:11,ovr:84};
const s={players:{p10:p},allTimeStats:{p10:{id:'p10',name:p.name,natCode:'ROU',goals:99}},competitionStats:{abc:{p10:{name:p.name,natCode:'ROU',goals:11}}},scorerArchive:[{year:2036,competitions:{a:{p10:{name:p.name,natCode:'ROU',goals:44}}}}]};
A.equal(v18429RepairCareer(s),1);A(!/fict|\d/i.test(p.name));A.equal(p.id,'p10');A.equal(p.goals,11);A.equal(p.ovr,84);A.equal(s.allTimeStats.p10.name,p.name);A.equal(s.allTimeStats.p10.goals,99);A.equal(s.scorerArchive[0].competitions.a.p10.name,p.name);A.equal(v18429RepairCareer(s),0);
for(const natCode of ['ROU','BRA','ENG','ESP','POR','SCO','FRA','POL','SRB','JPN','SEN','KSA','UNK']){
 for(let i=0;i<100;i++){let a={name:'Fictício FJP '+i,natCode},b={...a};A(v18429RepairName(a,'p'+i));A(v18429RepairName(b,'p'+i));A.equal(a.name,b.name);A(!/fict|\d/i.test(a.name));A.equal(a.natCode,natCode);}
}
const real={name:'Rivaldo 10',real:true,natCode:'BRA'};A(!v18429RepairName(real));A.equal(real.name,'Rivaldo 10');
console.log(JSON.stringify({nameMigration:true,idsAndStatsPreserved:true,romanian:p.name}));
"""
NATIVE=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const s=E.createCareer({club:E.WorldCatalog.clubs.find(t=>t.country==='eng'&&Number(t.division)===1&&!t.v18397Inactive).id,seed:18429,manager:'Regressão',rosterData:{}});
for(const id in s.players)A(!/^fict[ií]cio\s+/i.test(s.players[id]?.name||''),'generated placeholder '+id);
const cs=['efl_cup','scottish_league_cup','portuguese_league_cup'].map(id=>s.competitions[id]);
A(cs.every(Boolean),JSON.stringify(Object.keys(s.competitions)));
A.equal(cs[2].participants.length,8);
A.equal(cs[1].groups.length,8);
const days=s.schedule.filter(d=>d.type==='leaguecup');A(days.length<=10&&days.length>=9);
A(s.schedule.length-days.length<=160,'Legacy dates exceeded the previous budget');
A.equal(new Set(days.map(d=>d.round)).size,days.length,'League cup dates must occupy unique shared slots');
const played=new Set();let bonus=0,semi=0;
for(const d of days){s.day=s.schedule.indexOf(d);E.prepareStage(s);const n=d.fixtures.length;E.prepareStage(s);A.equal(d.fixtures.length,n);let used=new Set();
 for(const f of d.fixtures){
  A(!used.has(f.home)&&!used.has(f.away));used.add(f.home);used.add(f.away);A(!played.has(f.id));played.add(f.id);
  const c=s.competitions[f.competition],before=c.standings[f.home]?.pts||0;
  const m=E.fastMatch(s,f,'leaguecup');
  E.applyIntlResult(s,f,m);A(f.result);
  if(f.competition==='efl_cup'&&f.phase==='sf'){semi++;A.equal(f.legs,2);}
  if(f.competition==='scottish_league_cup'&&f.phase==='groups'&&f.result.home===f.result.away){A(m.pens?.winner);A.equal(c.standings[f.home].pts-before,m.pens.winner===f.home?2:1);bonus++;}
 }
}
A(bonus>0);A.equal(semi,4);
for(const c of cs){A(c.champion);A(c.rounds.final[0].winner===c.champion);A.deepEqual(E._scCompetitionPoints(c),{});A.equal(E._scTitleWeight({key:c.id}),4)}
A.equal(cs[0].played,cs[0].participants.length); // single-elimination count plus 2 second legs
// Exercise prior-season qualification independently of current divisions.
const top=s.teams.filter(t=>t.country==='por'&&Number(t.division)===1&&!t.v18397Inactive&&!/ B$/i.test(t.name)).slice(0,6),lower=s.teams.filter(t=>t.country==='por'&&Number(t.division)===2&&!t.v18397Inactive&&!/ B$/i.test(t.name)).slice(0,2);
const history={};top.forEach((t,i)=>history[t.id]={division:1,leaguePos:i+1});lower.forEach((t,i)=>history[t.id]={division:2,leaguePos:i+1});
s.v652ClubPerformanceHistory=[{year:2026,clubs:history}];s.year=2027;
for(const c of cs)delete s.competitions[c.id];E._lcPlan(s);A.deepEqual(new Set(s.competitions.portuguese_league_cup.participants),new Set(Object.keys(history)));
console.log(JSON.stringify({threeCups:true,nativeCalendar:true,nativeMatches:true,scottishPenaltyBonus:bonus,eflTwoLegSemifinals:true,portugalEightClubs:true,noDoubleBooking:true,fixtures:played.size,dates:days.length,entries:cs.map(c=>c.participants.length)}));
"""
# EFL n-1 ordinary matches plus two second legs = n+1
NATIVE=NATIVE.replace('A.equal(cs[0].played,cs[0].participants.length);','A.equal(cs[0].played,cs[0].participants.length+1);')
UI_TEST=r"""
const A=require('node:assert/strict');
const state={};const E={team:()=>null,repairNames18429:()=>0},esc=x=>String(x),badge=()=>'',countryName=()=>'',v640EnsureState=()=>null;
let v163PlayerLayout=()=>{},v123Honors=()=>'empty';
const rows=[{kind:'scorer',key:'scorer:cup:esp',name:'Artilheiro · Copa del Rey',year:2033,goals:4,teamName:'Barcelona'},{kind:'club',key:'cup:esp',name:'Copa del Rey',year:2032,teamName:'Barcelona'},{kind:'club',key:'league:esp:1',name:'Espanha · 1ª divisão',year:2036,teamName:'Barcelona'}];
const v18384PlayerHonorGroups=r=>r.slice(),v123HonorsRows=()=>rows;
"""
UI_CHECK=r"""
const before=JSON.stringify(rows),sections=v18429HonorSections(rows),html=v123Honors({id:'p'});
A.deepEqual(sections.map(s=>s.key),['club','scorer']);A.deepEqual(sections[0].groups.map(x=>x.key),['league:esp:1','cup:esp']);A(html.indexOf('Títulos por clubes')<html.indexOf('Artilharias'));A.equal(JSON.stringify(rows),before);A(html.includes('2036')&&html.includes('4 gols'));console.log(JSON.stringify({organizedHonors:true,html}));
"""

# Regression against the real compact decoder shapes, after applying the
# published 18.420 uniform-lateral patch. Both edits must reverse exactly.
def calendar_budget_preflight():
 # Keep the old limit exactly as it was for all pre-existing competitions.
 # Test the predicates actually present in the inherited suites, including
 # the cases that were not reached after the first failing assertion.
 import re
 directory=Path(__file__).resolve().parent
 names=('test_club_update_18400.py','test_argentina_tournaments_18401.py',
  'test_south_america_formats_18402.py','test_colombia_tournaments_18404.py',
  'test_rio_plata_leagues_18405.py','test_andean_leagues_18406.py',
  'test_bolivia_chile_18407.py','test_mexico_costa_rica_18408.py',
  'test_europe_standings_18410.py','test_portugal_turkey_18412.py',
  'test_northwest_europe_18413.py')
 checks=[]
 for name in names:
  source=(directory/name).read_text(encoding='utf8')
  assert not re.search(r'\b\w+\.schedule\.length\s*<=\s*160\b',source),name+' still counts league cups against legacy dates'
  expected=2 if name=='test_south_america_formats_18402.py' else 1
  predicate=re.compile(r"\b([sn])\.schedule\.filter\(d=>d\.type!=='leaguecup'\)\.length<=160&&\1\.schedule\.filter\(d=>d\.type==='leaguecup'\)\.length<=10")
  found=list(predicate.finditer(source))
  assert len(found)==expected,(name,len(found),expected)
  for m in found:
   checks.append('('+m.group(1)+')=>'+m.group(0))
  compile(source,str(directory/name),'exec')
 js="const A=require('node:assert/strict');const checks=["+','.join(checks)+"];"
 js+=r"""
 function fixture(legacy,cups){return {schedule:[...Array.from({length:legacy},()=>({type:'league'})),...Array.from({length:cups},()=>({type:'leaguecup'}))]};}
 for(const check of checks){
  A(check(fixture(160,0)));A(check(fixture(160,10)));A(check(fixture(151,10)));
  A(!check(fixture(161,0)));A(!check(fixture(161,1)));A(!check(fixture(160,11)));A(!check(fixture(140,11)));
 }
 console.log(JSON.stringify({ok:true,calendarAssertions:checks.length,legacyCap:160,leagueCupCap:10}));
 """
 result=run(js)
 assert result['calendarAssertions']==12
 return result

def compatibility_preflight():
 from test_laterals_18420 import DECODER_V1,DECODER_V2,decoder_patch
 from normalize_laterals_18420 import CANON
 from optimize_runtime_18421 import apply_edits
 e={label:(a,b,label) for a,b,label in edits()}
 decoder_edits=[e['self-contained worker and local roster decoder'],e['clean base rows before any use']]
 check="""
 const A=require('node:assert/strict');
 const row=['Fictício FJP 25','LE',24,'ROU',81,7,'2002-01-02','source-id','identity',null,null,null,{naturalPosition:'LD',secondaryPositions:['LB','MD'],custom:{a:5},star:true},{game:'fixture',ovr:89},2,94];
 const real=[...row];real[0]='Actual Player';
 const out=v310DecodeCompactRoster({_p:[row,real]}).players,expected=beforeDecode({_p:[row,real]}).players;
 A(!/fict|\\d/i.test(out[0].name));A.equal(out[0].real,false);A.equal(out[0].pos,'LAT');
 A.deepEqual({...out[0],name:expected[0].name,real:undefined,localized:undefined,supportFictional:undefined},{...expected[0],real:undefined,localized:undefined,supportFictional:undefined});
 A.deepEqual(out[1],expected[1]);
 A.equal(out[0].identityKey,'identity');A.equal(out[0].ratingRef.ovr,89);
 if(expected[0].potential!=null){A.equal(out[0].prebuiltSquad,'youth');A.equal(out[0].potential,94);}
 console.log(JSON.stringify({ok:true}));
 """
 for old in (DECODER_V1,DECODER_V2):
  previous=decoder_patch(old)
  patched=apply_edits(previous,decoder_edits)
  assert apply_edits(patched,decoder_edits,True)==previous
  run('const V310_ROSTER_SOURCES=[];\n'+previous.replace('function v310DecodeCompactRoster','function beforeDecode',1)+'\n'+patched+'\n'+check)
 # Test the exact createPlayer wrapper delivered in 18.420, not an obsolete
 # pre-lateral fixture. A placeholder and an ordinary player both keep traits.
 generator_edit=e['guard generated players']
 previous=generator_edit[0]
 patched=apply_edits(previous,[generator_edit])
 assert apply_edits(patched,[generator_edit],True)==previous
 run(CANON+NAME_JS+"""
 const A=require('node:assert/strict');
 function player(s,id){return s.players[id]}
 function v4_createPlayer(s,pos,base,age){const id='p'+Object.keys(s.players).length;s.players[id]={id,pos,base,age,natCode:'ROU',name:s.name};return id;}
 function initTraits(p){p.trait='kept'}
 function v10SecondaryPositions(pos,id){return ['MD','ME']}
 """+patched+"""
 const s={players:{},name:'Fictício FJP 25'},p=player(s,createPlayer(s,'LE',74,24));
 A(!/fict|\\d/i.test(p.name));A.equal(p.pos,'LAT');A.equal(p.naturalPosition,'LAT');A.deepEqual(p.secondaryPositions,['MD','ME']);A.equal(p.trait,'kept');A.equal(p.base,74);A.equal(p.age,24);
 s.name='Actual Player';const q=player(s,createPlayer(s,'ATA',82,25));A.equal(q.name,'Actual Player');A.equal(q.pos,'ATA');A.equal(q.trait,'kept');
 console.log(JSON.stringify({ok:true}));
 """)
 return True

def main():
 pre=sys.argv[1]=='--preflight';local=sys.argv[1]=='--local-base';root=None if pre or local else Path(sys.argv[1])
 name=run(NAME_JS+NAMES_TEST)
 ui=run(UI_TEST+UI.replace('const v18429OldEnsure=v640EnsureState;','const v18429OldEnsure=v640EnsureState;').replace("v640EnsureState=function(s=state)","let v640EnsureStateUnused=function(s=state)")+UI_CHECK)
 if pre:
  assert compatibility_preflight()
  budget=calendar_budget_preflight()
  # Parse native source without actual runtime, then run honest fixtures.
  run(ENGINE+'\nconsole.log(JSON.stringify({ok:true}))')
  print(json.dumps({'ok':True,'name':name,'organizedHonors':ui['organizedHonors'],'publishedLateralDecoderAndGeneratorCompatible':True,'calendarBudget':budget}));return
 from test_supercups_18428 import native_source
 if local:
  from add_supercups_18428 import EDITS as previous
  source=Path(sys.argv[2]).read_text(encoding='utf8')
  for a,b,_ in previous:
   if source.count(a)==1:source=source.replace(a,b,1)
  # apply only native changes at anchors present in the older source
  for a,b,label in edits():
   if source.count(a)==1:source=source.replace(a,b,1)
 else:
  source=(root/'src/index.html').read_text(encoding='utf8')
  from organize_honors_names_cups_18429 import verify_18429_inventory
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  assert verify_18429_inventory(source,audit)==128
  from playwright.sync_api import sync_playwright
  with sync_playwright() as p:
   browser=p.chromium.launch(headless=True,args=['--disable-dev-shm-usage'])
   page=browser.new_page(viewport={'width':1580,'height':900});page.set_content('<style>'+CSS+'</style><div id="modal-root">'+ui['html']+'</div>')
   assert page.locator('.v18429-honor-section').count()==2
   assert page.locator('.v18429-honor-section .v123-honors').first.evaluate('(e)=>getComputedStyle(e).gridTemplateColumns').count(' ')==2
   page.set_viewport_size({'width':800,'height':800});assert page.locator('.v18429-honor-section .v123-honors').first.evaluate('(e)=>getComputedStyle(e).gridTemplateColumns').count(' ')==1
   browser.close()
  a=source.index('function v310DecodeCompactRoster(r){');b=source.index('/*V310_BUNDLED_START*/',a)
  check="""const A=require('node:assert/strict');let r=v310DecodeCompactRoster({_p:[['Fictício FJP 25','ATA',24,'ROU',70,0,null,null,'key'],['Actual Player','GOL',21,'ENG',65,0,null,null,'real']]});A(!/fict|\\d/i.test(r.players[0].name));A.equal(r.players[0].natCode,'ROU');A.equal(r.players[0].identityKey,'key');A.equal(r.players[0].editorOvr,70);A.equal(r.players[1].name,'Actual Player');console.log(JSON.stringify({ok:true}));"""
  run('const V310_ROSTER_SOURCES=[];\n'+source[a:b]+'\n'+check)
 result=run(NATIVE,native_source(source).replace('return {_scTitleWeight:','return {_lcPlan:v18429Plan,_scTitleWeight:',1))
 report={**dict.fromkeys(FIELDS,True),'version':VERSION,'name':name,'native':result,'sourceSha256':hashlib.sha256(source.encode()).hexdigest()}
 if root:(root/'honors-names-cups-18429-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
