"""Run the actual game engine against the complete initial competition catalog.
No user saves touched; no claim of a complete simulated multi-season career.
"""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile
from fix_competition_pyramid_18397 import EU,BRA_D
CHECKS=r"""
const assert=require('node:assert/strict'),E=require('./engine.cjs'),data=require('./data.json');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive);
const ids=new Set(E.WorldCatalog.clubs.map(t=>t.id));
assert.equal(ids.size,E.WorldCatalog.clubs.length);
for(const id of data.oldIds)assert(ids.has(id),'Lost legacy ID '+id);
const rows=(country,division)=>active.filter(t=>t.country===country&&t.division===division);
for(const [co,levels] of Object.entries(data.expected)){
 for(const [d,n] of Object.entries(levels)){
  const group=rows(co,+d);assert.equal(group.length,n,co+' '+d);
  const sched=E.roundRobin(group.map(t=>t.id),true);
  assert.equal(sched.length,2*(n-1));const seen=new Set(),counts={};
  for(const round of sched){const clubs=new Set();assert.equal(round.length,n/2);for(const f of round){
   assert(!clubs.has(f.home)&&!clubs.has(f.away)&&f.home!==f.away,'Schedule collision');clubs.add(f.home);clubs.add(f.away);
   const k=f.home+'>'+f.away;assert(!seen.has(k),'Duplicate fixture');seen.add(k);counts[f.home]=(counts[f.home]||0)+1;counts[f.away]=(counts[f.away]||0)+1;
  }}
  assert.equal(seen.size,n*(n-1));assert(Object.values(counts).every(x=>x===2*(n-1)));
 }
}
for(const d of [1,2,3])assert.equal(rows('bra',d).length,20);
const s={year:2026,seed:397,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:'t0',userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:[],cupWinners:{},cupRunners:{},news:[]};
const selection=E._selection(s,rows('bra',4));assert.equal(selection.matched,96);assert.equal(selection.ids.length,96);assert.equal(new Set(selection.ids).size,96);assert(Object.values(selection.sources).every(x=>x==='cbf-2026'));
const groups=E._groups(s,selection.ids);assert.equal(groups.length,16);assert(groups.every(g=>g.length===6));
for(const [i,g] of groups.entries())assert.deepEqual(g,data.brazilGroups[i]);
assert.equal(E._quota('usa',1,2,30,20),0);
assert.equal(E._quota('fij',3,4,10,4),1);
assert.equal(E._quota('eng',1,2,20,24),3);
assert.equal(E._quota('eng',2,3,24,24),3);
assert.equal(E._quota('eng',3,4,24,24),4);
assert.equal(E._quota('esp',1,2,20,22),3);
assert.equal(E._quota('ger',1,2,18,18),3);
const previous={teams:[{id:'legacy-a',country:'sol',division:3},{id:'legacy-b',country:'sol',division:3},{id:'legacy-sole',country:'sol',division:4},{id:'old-english',country:'eng',division:1}],history:[{year:2026,id:'legacy-sole'}],year:2027};
const before=JSON.stringify(previous.history);E._normalize(previous);assert.equal(previous.teams[2].division,3);assert.equal(previous.teams[3].division,1);assert.equal(JSON.stringify(previous.history),before);
assert.equal(rows('sol',4).length,0);assert(rows('sol',3).length>=2);
const t0=performance.now();E.setupSeason(s);
const matches=s.schedule.filter(x=>x.type==='league').flatMap(x=>x.fixtures||[]);
for(const [co,levels] of Object.entries(data.expected)){for(const [d,n] of Object.entries(levels)){
 const games=matches.filter(f=>f.country===co&&Number(f.division)===Number(d));
 assert.equal(games.length,n*(n-1),'Actual calendar '+co+' '+d);
 assert.equal(new Set(games.map(f=>f.home+'>'+f.away)).size,games.length);
}}
assert.equal(matches.filter(f=>f.country==='bra'&&Number(f.division)===4&&f.v661Brazil==='D'&&f.v661Phase==='groups').length,480);
assert.equal(matches.filter(f=>f.country==='bra'&&Number(f.division)===4&&!f.v661Brazil).length,0);
assert.equal(s.v661SerieDSelection.officialMatched,96);
assert.equal(s.braLower.serieD.groups.length,16);
console.log(JSON.stringify({ok:true,version:'18.397.0',completeCatalogCalendar:true,actualRoundRobin:true,exactBrazilGroups:true,originalIdsPreserved:true,smallLeagueProgression:true,closedMlsMovement:true,legacySingletonAtSeasonSetup:true,actualNewCalendar:true,fixtures:matches.length,stages:s.schedule.length,calendarMs:Math.round(performance.now()-t0),activeClubs:active.length}));
"""
def main():
 root=Path(sys.argv[1]);source=(root/'src/index.html').read_text(encoding='utf8')
 catalog=json.loads(source.split('const WorldCatalog = ',1)[1].split(';\n',1)[0]);install=json.loads((root/'competition-pyramid-18397-install.json').read_text(encoding='utf8'))
 clubs=catalog['clubs'];new=set(install['newClubIds']);bootstrap=json.loads(source.split('const V310_BOOTSTRAP_ROSTERS=',1)[1].split(';\n',1)[0])
 report409=root/'missing-clubs-18409-install.json'
 extra=json.loads(report409.read_text(encoding='utf8')) if report409.exists() else {}
 added=set(extra.get('newClubIds',[]));overlays=set(extra.get('targetIds',{}).values())|set(extra.get('donorOverrides',[]))
 extra414=root/'club-rosters-crests-18414-install.json'
 if extra414.exists():
  r414=json.loads(extra414.read_text(encoding='utf8'))
  overlays|=set(r414['rosterCounts'])|set(r414['donorOverrides'])
 assert set(bootstrap)==new|overlays
 bootstrap={id:r for id,r in bootstrap.items() if id in new}
 extra413=root/'northwest-europe-18413-install.json'
 added413=set(json.loads(extra413.read_text(encoding='utf8'))['newClubIds']) if extra413.exists() else set()
 old_ids=sorted(t['id'] for t in clubs if t['id'] not in new|added|added413)
 assert len(old_ids)==install['originalClubCount']
 assert hashlib.sha256('\n'.join(old_ids).encode('utf8')).hexdigest()==install['originalIdsSha256']
 identities=set()
 for id,r in bootstrap.items():
  assert r['prebuiltInitial'] and 22<=len(r['_p'])<=32
  assert all(p[12]['real'] is True and not p[12].get('supportFictional') for p in r['_p'])
  assert all(35<=p[4]<=95 and p[8].startswith('v18397:') for p in r['_p'])
  for p in r['_p']:
   assert p[8] not in identities
   identities.add(p[8])
  for role,minimum in {'GOL':2,'ZAG':3,'LAT':3,'VOL':2,'MEI':3,'ATA':3}.items():assert sum(p[1]==role for p in r['_p'])>=minimum
 badges=json.JSONDecoder().raw_decode(source.split('v18397SeasonCrests=',1)[1])[0]
 assert set(badges)==new
 for id,b in badges.items():
  assert b['offlineAsset']
  assert hashlib.sha256((root/'src'/b['url']).read_bytes()).hexdigest()==b['sha256']
 assert len({b['sha256'] for b in badges.values()})==60
 groups=[[t['id'] for t in sorted((t for t in clubs if t.get('v18397BrazilDGroup')==g),key=lambda t:t['v18397BrazilDSlot'])] for g in range(1,17)]
 assert all(len(g)==6 for g in groups)
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a);engine=source[a:b]
 anchor='return {v18395Record,'
 assert engine.count(anchor)==1
 engine=engine.replace(anchor,'return {_selection:v661Official2026Selection,_groups:v661BuildOfficialGroups2026,_quota:v18397MovementQuota,_normalize:v18397NormalizeSingleton,v18395Record,',1)
 with tempfile.TemporaryDirectory() as d:
  d=Path(d);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(catalog,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;',encoding='utf8')
  data=dict(oldIds=old_ids,expected={co:{div:len(names.split('|')) for div,names in levels.items()} for co,levels in EU.items()},brazilGroups=groups)
  (d/'data.json').write_text(json.dumps(data),encoding='utf8');(d/'test.cjs').write_text(CHECKS,encoding='utf8')
  proc=subprocess.run(['node',str(d/'test.cjs')],capture_output=True,text=True,timeout=120)
  if proc.returncode:raise RuntimeError(proc.stderr[-6000:])
  report=json.loads(proc.stdout.strip().splitlines()[-1])
 proc=subprocess.run(['node','--max-old-space-size=3800',str(Path(__file__).with_name('test_new_clubs_18397.cjs').resolve()),str(root.resolve())],capture_output=True,text=True,timeout=180)
 if proc.returncode:raise RuntimeError(proc.stdout[-2000:]+proc.stderr[-5000:])
 engine_report=json.loads((root/'roster-engine-18397.json').read_text())
 # The source reader must support the CRLF HTML generated by Python on Windows.
 assert engine_report['sourceLineEndings'] in ('LF','CRLF')
 assert engine_report['crestUrlsResolved']==len(badges) and engine_report['crestManualOverridePreserved']
 assert engine_report['players']==len(identities)==engine_report['real'] and engine_report['maxDiff']==0
 report.update(seasonRostersPrebuilt=True,crestsOffline=True,seasonPlayerRecords=len(identities),badgeCount=len(badges),rosterEngine=engine_report)

 report['sourceSha256']=hashlib.sha256(source.encode('utf8')).hexdigest()
 (root/'competition-pyramid-18397-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()

