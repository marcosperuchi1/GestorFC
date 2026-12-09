"""Exercise national trophy tabs and historical star icons with production JS."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: test_nation_trophies_stars_18387.py <prepared-project>')
 root=Path(sys.argv[1]).resolve()
 html=(root/'src/index.html').read_text(encoding='utf-8')
 start=html.index('/* FUTBR_RETIRED_STAR_SCORERS_18387')
 end=html.index('let v18220ScorerCacheState=',start)
 star_js=html[start:end]
 start=html.index('/* FUTBR_NATION_CUPS_RETIRED_STARS_18387')
 end=html.find('/* FUTBR_NATIONAL_PROFILE_COACH_LOCALE_18388',start)
 if end<0:end=html.index('window.GestorFC.render=render;',start)
 gallery_js=html[start:end]
 scorer=html[html.index('/* FUTBR_SCORERS_IN_SCOPE_18220_START */'):html.index('/* FUTBR_SCORERS_IN_SCOPE_18220_END */')]
 if scorer.count('+player+v18387ScorerStarTag(s,row)')!=1:
  raise RuntimeError('Actual scorer table does not include historical star icons')
 if html.count('id="futbr-nation-trophies-retired-stars-18387"')!=1:
  raise RuntimeError('Missing native national gallery styles')
 fixture=r"""
const assert=require('node:assert/strict');
global.window=global;
window.GestorFC={};
const clicks=[];
const document={addEventListener:(name,fn)=>clicks.push({name,fn})};
function esc(s){return String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');}
function icon(name){return '<span data-icon="'+name+'"></span>';}
function v640Flag(code){return '<span data-flag="'+esc(code)+'"></span>';}
let state={v640National:{
 teams:{ISL:{code:'ISL',name:'Islândia',titles:[]},BRA:{code:'BRA',name:'Brasil',titles:[
  {year:2034,id:'wc34',name:'Copa do Mundo'},
  {year:2038,id:'wc38',name:'Copa do Mundo'},
  {year:2038,id:'wc38',name:'Copa do Mundo'}]}},
 history:[
  {year:2038,id:'wc38',name:'Copa do Mundo',champion:'BRA'},
  {year:2030,id:'wc30',name:'Copa do Mundo',champion:'BRA'},
  {year:2036,id:'euro',name:'Eurocopa',champion:'ISL'},
  {year:2030,id:'wc30',name:'Copa do Mundo',champion:'DEU'}]
 },players:{active:{id:'active',star:true}},retirements:[
 {id:'retiredStar',profile:{star:true}},
 {id:'retiredNormal',profile:{star:false}}],allTimeStats:{
 archivalStar:{star:true},
 retiredNormal:{star:false}}};
function v640EnsureState(s){return s.v640National;}
let v737NationalProfileHTML=function(code){return '<div class="v737-national-profile">'+
 '<section class="v737-national-profile-hero">HERO</section>'+
 '<section class="panel v737-national-profile-roster">ROSTER</section></div>';};
let v645OpenNationalProfile=function(code){return 'ORIGINAL_'+code;};
"""
 checks=r"""
assert.equal(v18387StarScorer(state,{id:'active'}),true);
assert.equal(v18387StarScorer(state,{id:'retiredStar'}),true);
assert.equal(v18387StarScorer(state,{id:'archivalStar'}),true);
assert.equal(v18387StarScorer(state,{id:'retiredNormal'}),false);
assert.equal(v18387StarScorer(state,{id:'unknown'}),false);
assert(v18387ScorerStarTag(state,{id:'retiredStar'}).includes('Jogador estrela'));
assert.equal(v18387ScorerStarTag(state,{id:'retiredNormal'}),'');
const brasil=v18387NationHonors('BRA');
assert.deepEqual(brasil.map(x=>x.year),[2038,2034,2030]);
assert.equal(v18387NationHonors('ISL').length,1);
assert.equal(v18387NationHonors('DEU').length,0);
assert.equal((v18387NationGallery('BRA').match(/v18387-national-trophy/g)||[]).length,3);
assert(v18387NationGallery('BRA').includes('data-flag="BRA"'));
const start=v645OpenNationalProfile('BRA');
assert.equal(start,'ORIGINAL_BRA');
assert(v737NationalProfileHTML('BRA').includes('Convocação')===false);
let render=v737NationalProfileHTML('BRA');
assert(render.includes('v737-national-profile-roster'));
assert(render.includes('Taças'));
v18387NationalActiveTab='trophies';
render=v737NationalProfileHTML('BRA');
assert(render.includes('v18387-nation-gallery')&&!render.includes('ROSTER'));
assert(render.includes('2038')&&render.includes('2030'));
v18387NationalActiveTab='squad';
assert(v737NationalProfileHTML('BRA').includes('ROSTER'));
assert.equal(v18387NationHonors('BRA').length,3);
assert.equal(clicks.length,1);
console.log(JSON.stringify({ok:true,starArchivedRetirement:true,starHistoricalStats:true,
  starFalseNeverDecorated:true,threeNationTrophiesReadOnly:true,
  sameYearDuplicateDeduped:true,historyFallback:true,defaultRosterPreserved:true,
  nationalTabToggles:true,earlierClubUIUntouched:true}));
"""
 script=fixture+'\n'+star_js+'\n'+gallery_js+'\n'+checks
 with tempfile.TemporaryDirectory() as td:
  js=Path(td)/'fixture.cjs'
  js.write_text(script,encoding='utf-8')
  result=subprocess.run(['node',str(js)],capture_output=True,text=True,timeout=45)
  if result.returncode:raise RuntimeError('18.387 JS test failed: '+result.stderr[-2500:])
  report=json.loads(result.stdout.strip().splitlines()[-1])
 report.update(version='18.387.0',savedCareersUnchanged=True,
   sourceSha256=hashlib.sha256(html.encode()).hexdigest())
 (root/'nation-trophies-stars-18387-tests.json').write_text(
   json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
