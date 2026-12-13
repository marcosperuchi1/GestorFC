"""18.393 real-source regression: chronology of the actual coach profile renderer."""
from pathlib import Path
import json,hashlib,subprocess,sys,tempfile

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: test_coach_career_order_18393.py <prepared-root>')
 root=Path(sys.argv[1]);s=(root/'src/index.html').read_text(encoding='utf-8')
 assert s.count('FUTBR_COACH_CAREER_CHRONOLOGY_18393')==1
 assert "rows.sort((a,b)=>b.year-a.year||(a.type==='national'?1:-1));" not in s
 assert 'oldJob.endYear=s.year;oldJob.endDay=s.day;' in s
 assert 'if(oldJob&&String(oldJob.club)===String(from.id)&&!oldJob.end)' in s
 a=s.index('function v126CoachCareer(c,club,nt,root){')
 b=s.index('function v126ShowCoach(id){',a)
 real_render=s[a:b]
 assert real_render.count('rows.sort((a,b)=>{')==1
 fixture=r"""
const assert=require('node:assert/strict');
const state={year:2033,teams:[
 {id:'ceara',name:'Ceará'}, {id:'barca',name:'Barcelona'},
 {id:'mamelodi',name:'Mamelodi Sundowns'}
]};
const E={team:(s,id)=>s.teams.find(t=>t.id===id)||null};
const badge=t=>'[Badge:'+t.name+']';
const v640Flag=code=>'[Flag:'+code+']';
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;');
const roots={teams:{CHI:{name:'Chile'},BRA:{name:'Brasil'}}};
const club=state.teams[0];
"""
 checks=r"""
const coach={
 id:'miguel',clubId:'ceara',
 jobs:[
  {year:2029,day:72,club:'ceara',clubName:'Ceará',reason:'Reposição imediata após saída para seleção'},
  {year:2026,day:89,club:'barca',clubName:'Barcelona',
   reason:'Promoção por mérito após convocação à seleção',end:'Aceitou a seleção Chile',endYear:2027,endDay:101},
  {year:2026,day:0,club:'mamelodi',clubName:'Mamelodi Sundowns',
   reason:'Início da carreira',end:'Aceitou proposta de Barcelona',endYear:2026,endDay:89}
 ],
 nationalJobs:[
  {team:'CHI',name:'Chile',startYear:2027,startDay:101,reason:'Renovação de comando',
   end:'Substituído no comando',endYear:2028,endDay:55}
 ]
};
const before=JSON.stringify(coach);
function order(html){
 return [...html.matchAll(/class="v126-job-brand">[\s\S]*?<strong>([^<]+)<\/strong>/g)].map(x=>x[1]);
}
function articles(html){return [...html.matchAll(/<article class="v126-job-row[^"]*">([\s\S]*?)<\/article>/g)].map(x=>x[1]);}
const html=v126CoachCareer(coach,club,null,roots);
assert.deepEqual(order(html),['Ceará','Chile','Barcelona','Mamelodi Sundowns'],
 'Screenshot sequence (2029, 2027, 2026 Barcelona, 2026 Mamelodi)');
const list=articles(html);
assert.equal(list.length,4);
assert(list[2].includes('Aceitou a seleção Chile'),'Barcelona departure stays on Barcelona');
assert(list[3].includes('Aceitou proposta de Barcelona'),'Mamelodi departure stays on Mamelodi');
assert(list[1].includes('Substituído no comando'),'Chile exit stays on Chile');
assert(list[0].includes('Projeto em andamento'),'Current Ceará job stays current');
assert.equal(JSON.stringify(coach),before,'Renderer cannot rewrite save jobs');
for(let i=0;i<10;i++)assert.deepEqual(order(v126CoachCareer(coach,club,null,roots)),
 ['Ceará','Chile','Barcelona','Mamelodi Sundowns'],'Stable repeated rendering');
const sameYear={
 jobs:[{year:2030,day:0,club:'barca',clubName:'Barcelona'},
       {year:2030,day:0,club:'mamelodi',clubName:'Mamelodi Sundowns'}],
 nationalJobs:[]};
assert.deepEqual(order(v126CoachCareer(sameYear,null,null,roots)),
 ['Barcelona','Mamelodi Sundowns'],'Same-day clubs retain newest-first unshift order');
// Club hired away by a selection on exactly the same day, even in old saves.
const sameDay={
 jobs:[{year:2031,day:45,club:'barca',clubName:'Barcelona',
        end:'Aceitou a seleção Chile',endYear:2031,endDay:45}],
 nationalJobs:[{team:'CHI',name:'Chile',startYear:2031,startDay:45}]};
assert.deepEqual(order(v126CoachCareer(sameDay,null,null,roots)),['Chile','Barcelona']);
// Now coach leaves national team and is appointed at a club on the same day.
const reverse={
 jobs:[{year:2031,day:100,club:'ceara',clubName:'Ceará'}],
 nationalJobs:[{team:'CHI',name:'Chile',startYear:2031,startDay:45,
 end:'Substituído no comando',endYear:2031,endDay:100}]};
assert.deepEqual(order(v126CoachCareer(reverse,club,null,roots)),['Ceará','Chile']);
const undated={
 jobs:[{year:2028,club:'barca',clubName:'Barcelona'},
       {year:2028,club:'mamelodi',clubName:'Mamelodi Sundowns'}],
 nationalJobs:[]};
assert.deepEqual(order(v126CoachCareer(undated,null,null,roots)),
 ['Barcelona','Mamelodi Sundowns'],'Old save without day must not flip same-year club chronology');
const empty={jobs:[],nationalJobs:[]};
assert(order(v126CoachCareer(empty,club,null,roots))[0]==='Ceará');
assert(!v126CoachCareer(empty,null,null,roots).includes('v126-job-row'));
console.log(JSON.stringify({ok:true,version:'18.393.0',
 screenshotMiguelChronologyCorrect:true,
 newestClubFirstSameYear:true,nationalClubSameDayTransfer:true,
 nationalToClubSameDayTransfer:true,
 preservesSourceReasonsOnCorrectJobs:true,
 oldUndatedSavesDeterministic:true,
 noSavedHistoryMutation:true,worksForCurrentAndUnemployed:true}));
"""
 with tempfile.TemporaryDirectory() as d:
  f=Path(d)/'coach-career-18393.cjs'
  f.write_text(fixture+'\n'+real_render+'\n'+checks,encoding='utf-8')
  check=subprocess.run(['node','--check',str(f)],capture_output=True,text=True,timeout=25)
  if check.returncode:raise RuntimeError('18.393 actual UI JavaScript syntax failed: '+check.stderr[-3600:])
  r=subprocess.run(['node',str(f)],capture_output=True,text=True,timeout=30)
  if r.returncode:raise RuntimeError('18.393 chronological UI test failed: '+r.stderr[-4800:])
  report=json.loads(r.stdout.strip().splitlines()[-1])
 report['sourceSha256']=hashlib.sha256(s.encode()).hexdigest()
 (root/'coach-career-order-18393-tests.json').write_text(
  json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
