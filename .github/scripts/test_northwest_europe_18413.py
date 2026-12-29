"""Final-source tests for catalog identity, split, playoff schedules and save compatibility."""
from pathlib import Path
import hashlib,json,sys,subprocess,tempfile
from fix_northwest_europe_18413 import MEMBERS,VERSION,ARCHIVE
from fix_missing_clubs_18409 import obj
FLAGS=('memberships','calendar2026And2027','scottishSplit38','scottishChampionship36','splitRankLocked','dutchPeriodsAndReserveExclusion','belgianPromotionPlayoff','scottishPromotionPlayoff','dutchPromotionPlayoff','balancedMovement','noDuplicateFixtures','packedSave','legacyRulesPreserved','newClubIdentityPreserved','realMatchEngine','newLeagueTabsAndStandings')
LOGIC=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const fresh=()=>({p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]});
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive);
const make=year=>({year,seed:413,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:fresh()})),playerIndex:{},players:{},free:[],coaches:{},user:'t0',userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:year===2027?[{year:2026,id:'lib',champion:'t0'},{year:2026,id:'sud',champion:'t321'}]:[],previousPlacements:null,competitionStats:{},cupWinners:{},cupRunners:{},news:[]});
const ctSet=new Set(['ned','sco','bel']);
for(const year of [2026,2027]){
 const s=make(year);E.setupSeason(s);const links=s.v18410Europe.links,fs=()=>s.schedule.flatMap(d=>d.fixtures||[]),rows=(ct,d)=>s.teams.filter(t=>t.country===ct&&t.division===d);
 const N=links['ned:1'],B=links['bel:1'],S=links['sco:1'];A(N&&B&&S);A(s.schedule.filter(d=>d.type!=='leaguecup').length<=160&&s.schedule.filter(d=>d.type==='leaguecup').length<=10,'calendar budget '+s.schedule.length);
 for(const [ct,d,n,j] of [['ned',1,18,34],['ned',2,20,38],['bel',1,18,34],['bel',2,15,28],['sco',1,12,33],['sco',2,10,36]]){
  const ts=rows(ct,d),matches=fs().filter(f=>f.country===ct&&f.division===d);A.equal(ts.length,n,ct+d);A.equal(matches.length,n*j/2,ct+d);
  for(const t of ts)A.equal(matches.filter(f=>f.home===t.id||f.away===t.id).length,j,ct+d+t.id);
 }
 const order=Object.fromEntries([...ctSet].flatMap(ct=>[1,2].flatMap(d=>rows(ct,d).map((t,i)=>[t.id,i]))));
 const update=f=>{const h=E.team(s,f.home),a=E.team(s,f.away),winner=order[h.id]<order[a.id]?h.id:a.id;f.result={home:h.id===winner?2:0,away:a.id===winner?2:0,winner};for(const [t,isHome] of [[h,true],[a,false]]){const st=t.stats;st.p++;st.gf+=isHome?f.result.home:f.result.away;st.ga+=isHome?f.result.away:f.result.home;if(t.id===winner){st.w++;st.pts+=3;}else st.l++;}};
 const seen=new Set(),counts={};
 for(const [i,d] of s.schedule.entries()){
  s.day=i;E._nwPrep(s);E._nwPrep(s);
  const ids=new Set();for(const f of d.fixtures.filter(f=>ctSet.has(f.country)&&((f.division===1||f.division===2)||f.v18410Playoff))){
   A(!seen.has(f.id),'duplicate fixture '+f.id);seen.add(f.id);for(const id of [f.home,f.away]){A(!ids.has(id),'duplicate club '+id+' on '+i);ids.add(id);}
   if(!f.v18410Playoff)update(f);
   else{const x=f.v18410Playoff,M=links[x.link],t=M.ties[x.key],winner=year===2026?t.b:t.a;counts[x.link]=(counts[x.link]||0)+1;
    A.equal(f.home,x.leg===1?t.b:t.a);f.result={home:f.home===winner?1:0,away:f.away===winner?1:0,winner};E._euRecord(s,f,null);E._euRecord(s,f,null);}
  }
 }
 A.deepEqual(counts,{'bel:1':6,'sco:1':6,'ned:1':12});
 for(const t of rows('sco',1))A.equal(t.stats.p,38);
 A.equal(S.groups.length,2);A.equal(new Set(S.groups.flat()).size,12);
 const split=fs().filter(f=>f.v18413Split);A.equal(split.length,30);
 for(const f of split)A(S.groups.some(g=>g.includes(f.home)&&g.includes(f.away)));
 for(const t of rows('sco',1)){const games=fs().filter(f=>f.country==='sco'&&f.division===1&&(f.home===t.id||f.away===t.id));const home=games.filter(f=>f.home===t.id).length;A(home>=18&&home<=20);}
 // A bottom-six club cannot overtake the top-six even with more points.
 E.team(s,S.groups[1][0]).stats.pts=999;A(E.table(s,'sco',1).slice(0,6).every(t=>S.groups[0].includes(t.id)));
 A.equal(N.periodWinners.length,4);A.equal(N.lowerOrder.length,8);A.equal(new Set(N.lowerOrder).size,8);
 for(const M of [N,B,S]){
  A(M.winner);A(M.lowerOrder.every(id=>!E.team(s,id).v18413Reserve&&!/^(Jong |Club NXT$|RSCA Futures$)/i.test(E.team(s,id).name)));
  const x=E._euLink(s,M.ct,{upper:1,lower:2,up:[],down:[]});const expected=M===B?2:M.auto+(year===2026?1:0);
  A.equal(x.up.length,expected);A.equal(x.down.length,expected);A(x.up.every(id=>E.team(s,id).division===2));A(x.down.every(id=>E.team(s,id).division===1));
 }
 const closed=E._euLink(s,'ned',{upper:2,lower:3,up:['x'],down:['y']});A.deepEqual([closed.up,closed.down],[[],[]]);
 A.deepEqual(E._euLink(s,'bel',{upper:2,lower:3,up:[],down:[]}).down, E.table(s,'bel',2).slice(-2).map(t=>t.id));
 A.deepEqual(JSON.parse(E.pack(s)).data.v18410Europe,s.v18410Europe);
}
const legacy={year:2026,v18410Europe:{year:2026,links:{}}},l={upper:1,lower:2,up:['a'],down:['b']};for(const ct of ctSet)A.equal(E._euLink(legacy,ct,l),l);
console.log(JSON.stringify({memberships:true,calendar2026And2027:true,scottishSplit38:true,scottishChampionship36:true,splitRankLocked:true,dutchPeriodsAndReserveExclusion:true,belgianPromotionPlayoff:true,scottishPromotionPlayoff:true,dutchPromotionPlayoff:true,balancedMovement:true,noDuplicateFixtures:true,packedSave:true,legacyRulesPreserved:true}));
"""
MATCH=r"""
const E=require('./engine.cjs'),A=require('node:assert/strict');
const club='v18413_sco_st_johnstone',s=E.createCareer({club,manager:'Regressao 18413',seed:18413,rosterData:{}});
const t=E.team(s,club);A(t&&t.roster.length>=18,'new club must have a playable roster');
for(const ct of ['ned','bel','sco']){
 const M=s.v18410Europe.links[ct+':1'],a=E.table(s,ct,1).at(-2).id,b=E.table(s,ct,2).find(t=>!t.v18413Reserve&&!/^Jong /i.test(t.name)).id;
 const prior=[a,b].map(id=>JSON.stringify(E.team(s,id).stats));
 for(let leg=1;leg<=2;leg++){
  const d=s.schedule.find(x=>x.v18413Slots?.[M.key]===leg-1);s.day=s.schedule.indexOf(d);E._euTie(s,M,d,['barrage',a,b,leg,2,false,false]);const f=d.fixtures.at(-1),m=E.fastMatch(s,f,'league');E.applyIntlResult(s,f,m);A(f.result);A.deepEqual([a,b].map(id=>JSON.stringify(E.team(s,id).stats)),prior);
 }
 A([a,b].includes(M.winner));
}
console.log(JSON.stringify({realMatchEngine:true}));
"""
def main():
 root=Path(sys.argv[1]).resolve();source=(root/'src/index.html').read_text(encoding='utf8')
 assert source.count('FUTBR_NORTHWEST_EUROPE_18413')==1
 r=json.loads((root/'northwest-europe-18413-install.json').read_text(encoding='utf8'));cat,*_=obj(source,'const WorldCatalog = ');by={t['id']:t for t in cat['clubs']}
 assert len(by)==r['totalClubs'] and len(r['newClubIds'])==20
 assert hashlib.sha256('\n'.join(sorted(set(by)-set(r['newClubIds']))).encode()).hexdigest()==r['legacyIdsSha256']
 for ct,ds in MEMBERS.items():
  for d,ls in ds.items():assert {t['id'] for t in by.values() if t['country']==ct and t['division']==d and not t.get('v18397Inactive')}==set(ls)
 for id,keep in ARCHIVE.items():assert by[id]['v18397Inactive'] and not by[keep].get('v18397Inactive')
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 engine=source[a:b].replace('return {v18395Record,','return {_nwPrep:v18413Prepare,_euRecord:v18410Record,_euTie:v18410MakeTie,_euLink:v18410ResolveLink,v18395Record,',1)
 out={'newClubIdentityPreserved':True}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(cat,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;',encoding='utf8')
  for name,code in [('calendar',LOGIC),('match',MATCH)]:
   (d/'test.cjs').write_text(code,encoding='utf8');p=subprocess.run(['node','--max-old-space-size=4096',str(d/'test.cjs')],capture_output=True,text=True,timeout=300,encoding='utf8')
   if p.returncode:raise RuntimeError(name+': '+p.stderr[-6000:]+'\n'+p.stdout[-2000:])
   out.update(json.loads(p.stdout.strip().splitlines()[-1]));print(name,p.stdout.strip().splitlines()[-1],flush=True)
 ui=json.loads((root/'europe-standings-18410-tests.json').read_text(encoding='utf8'))
 assert ui['sourceSha256']==hashlib.sha256(source.encode()).hexdigest() and ui.get('newLeagueTabsAndStandings') is True
 out['newLeagueTabsAndStandings']=True
 assert all(out.get(k) is True for k in FLAGS)
 out.update(ok=True,version=VERSION,sourceSha256=hashlib.sha256(source.encode()).hexdigest())
 (root/'northwest-europe-18413-tests.json').write_text(json.dumps(out,indent=2),encoding='utf8');print(json.dumps(out),flush=True)
if __name__=='__main__':main()

