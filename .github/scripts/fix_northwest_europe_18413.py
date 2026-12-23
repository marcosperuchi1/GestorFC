"""2026/27 membership and national formats. New squads are simulated, not a verified player dataset."""
from pathlib import Path
import hashlib,json,sys
from fix_missing_clubs_18409 import obj,put
VERSION='18.413.0'
SOURCES={'ned':'https://eredivisie.nl/','bel':'https://www.proleague.be/','sco':'https://spfl.co.uk/'}
def rep(s,a,b):
 if s.count(a)!=1:raise RuntimeError(f'Expected one anchor ({s.count(a)}): {a[:160]}')
 return s.replace(a,b,1)
def newid(ct,key):return 'v18413_'+ct+'_'+key
# Palette and economic attributes are illustrative game values, not verified
# crest/roster/finance feeds.
NEW={
'ned':[
 ('telstar','Telstar','TEL',1,'#f5f5f5','#1b294b',61,False),
 ('jong_ajax','Jong Ajax','JAJ',2,'#f5f5f5','#cf1333',57,True),
 ('jong_az','Jong AZ','JAZ',2,'#c8102e','#ffffff',55,True),
 ('jong_utrecht','Jong FC Utrecht','JUT',2,'#e62235','#ffffff',55,True),
 ('jong_psv','Jong PSV','JPS',2,'#e7212d','#ffffff',57,True)],
'bel':[
 ('lommel','Lommel SK','LOM',1,'#277a45','#ffffff',62,False),
 ('club_nxt','Club NXT','NXT',2,'#1457a1','#141414',56,True),
 ('jong_genk','Jong Genk','JGE',2,'#154fb2','#ffffff',56,True),
 ('jong_gent','Jong KAA Gent','JGT',2,'#2051a1','#ffffff',55,True),
 ('lierse','Lierse','LIE',2,'#f6cc17','#151515',57,False),
 ('lokeren','Lokeren','LOK',2,'#f5f5f5','#eac51c',57,False),
 ('patro_eisden','Patro Eisden','PAT',2,'#633782','#ffffff',57,False),
 ('rfc_liege','RFC Liège','RFL',2,'#ab1c31','#20437e',58,False),
 ('virton','Excelsior Virton','VIR',2,'#25864a','#ffffff',54,False),
 ('francs_borains','Francs Borains','FBO',2,'#217644','#ffffff',55,False),
 ('rsca_futures','RSCA Futures','RSF',2,'#693d8b','#ffffff',56,True),
 ('hasselt','Sporting Hasselt','HAS',2,'#1d5094','#ffffff',54,False)],
'sco':[
 ('st_johnstone','St Johnstone','STJ',1,'#2051a5','#ffffff',62,False),
 ('stenhousemuir','Stenhousemuir','STE',2,'#8b2434','#ffffff',53,False),
 ('raith_rovers','Raith Rovers','RAI',2,'#1b3450','#ffffff',56,False)]}
def ids(ct,div):return [newid(ct,x[0]) for x in NEW[ct] if x[3]==div]
MEMBERS={
 'ned':{1:['t'+str(i) for i in range(280,300) if i not in (293,294,296)]+ids('ned',1),2:['t'+str(i) for i in range(300,313)]+['t293','t294','t296']+ids('ned',2)},
 'bel':{1:['x_bel_'+str(i) for i in range(16) if i!=13]+['v691_bel_kv-kortrijk_1iwlc15','v691_bel_s-k-beveren_1kpkuyt']+ids('bel',1),2:['x_bel_13','v691_bel_beerschot_lnfc9n','v691_bel_kas-eupen_18e1se8','v691_bel_rfc-seraing_gwcify']+ids('bel',2)},
 'sco':{1:['x_sco_'+str(i) for i in range(11)]+ids('sco',1),2:['x_sco_11','v691_sco_partick-thistle_pf4yd5','v691_sco_dunfermline-athletic_89entf','v691_sco_inverness-caledonian-thistle_16xxh0a','v691_sco_ayr-united_1oasgy3','v691_sco_arbroath_ua8x03','v691_sco_greenock-morton_99wyh9','v691_sco_queen-s-park_18jkta9']+ids('sco',2)}
}
ARCHIVE={ 'v691_bel_cercle-brugge-ksv_1xj0fws':'x_bel_9','v691_bel_kaa-gent_iayqe7':'x_bel_4','v691_bel_krc-genk_1h5pnbl':'x_bel_3','v691_bel_kvc-westerlo_1t550or':'x_bel_11','v691_bel_oud-heverlee-leuven_e119w9':'x_bel_10','v691_bel_royal-charleroi-s-c_3gw34o':'x_bel_7','v691_bel_rsc-anderlecht_1sgwv62':'x_bel_1','v691_bel_sint-truidense_6u8izr':'x_bel_12','v691_bel_royal-antwerp-f-c_wzvbhv':'x_bel_5','v691_bel_royale-union-saint-gilloise_hbzeik':'x_bel_2','v691_sco_airdrie-united_j630gm':'v691_sco_airdrieonians_ldj8r0'}
def catalog(c):
 by={t['id']:t for t in c['clubs']};old=set(by);active=sum(not t.get('v18397Inactive') for t in by.values())
 for ct,rows in NEW.items():
  for key,name,short,div,a,b,base,reserve in rows:
   id=newid(ct,key);assert id not in by
   t=dict(id=id,name=name,short=short,alias=name,aliases=[name],country=ct,division=div,base=base,city='',capacity=10000,balance=2000000,color=a,clubPalette=[a,b],clubPalette1864=[a,b],crestVerified=False,v18413Reserve=reserve,v18413Club=True,stadiumEstimated=True,catalogStatus='Clube confirmado no campeonato; elenco simulado, atributos, finanças e estádio estimados; escudo não confirmado.',sourceClubCatalog=SOURCES[ct])
   c['clubs'].append(t);by[id]=t
 for id,keep in ARCHIVE.items():
  assert by[id]['country']==by[keep]['country'] and not by[keep].get('v18397Inactive')
  by[id].update(v18397Inactive=True,v18397InactiveReason='Alias histórico; ID preservado.',v18399CanonicalClubId=keep)
 for ct,levels in MEMBERS.items():
  used=set()
  for div,ls in levels.items():
   for id in ls:
    assert id not in used and by[id]['country']==ct and not by[id].get('v18397Inactive')
    by[id]['division']=div;by[id]['v18413CompetitionSource']=SOURCES[ct];used.add(id)
  rest=[t for t in by.values() if t['country']==ct and t['id'] not in used and not t.get('v18397Inactive')]
  # Keep the adapted leagues in active play without inflating the global calendar.
  rest.sort(key=lambda t:(t['division'],t['id']))
  n=(len(rest)+1)//2 if len(rest)>24 else len(rest)
  for i,t in enumerate(rest):
   t['division']=3 if i<n else 4;t['v18397AdaptedDivision']=True
  country=next(t for t in c['countries'] if t['id']==ct)
  country['leagues']=[ct+'.'+str(d) for d in sorted({t['division'] for t in by.values() if t['country']==ct and not t.get('v18397Inactive')})]
 for ct,levels in MEMBERS.items():
  for d,ls in levels.items():assert {t['id'] for t in by.values() if t['country']==ct and t['division']==d and not t.get('v18397Inactive')}==set(ls)
 return dict(newClubIds=sorted(set(by)-old),previousTotalClubs=len(old),previousActiveClubs=active,totalClubs=len(by),activeClubs=sum(not t.get('v18397Inactive') for t in by.values()),archivedAliases=ARCHIVE,members=MEMBERS,legacyIdsSha256=hashlib.sha256('\n'.join(sorted(old)).encode()).hexdigest())
ENGINE=r"""
  /* FUTBR_NORTHWEST_EUROPE_18413 */
  const V18413_RULES={
   'ned:1':{ct:'ned',upper:1,lower:2,counts:[18,20],auto:2,mode:'dutch',label:'Eredivisie / Eerste Divisie · Repescagem',slots:8},
   'bel:1':{ct:'bel',upper:1,lower:2,counts:[18,15],auto:1,mode:'belgium',label:'Challenger Pro League · Playoffs de acesso',slots:4},
   'sco:1':{ct:'sco',upper:1,lower:2,counts:[12,10],auto:1,mode:'scotland',label:'SPFL · Repescagem de acesso',slots:6}
  };
  function v18413Eligible(t){return !t?.v18413Reserve&&!/^(Jong |Club NXT$|RSCA Futures$)/i.test(t?.name||'');}
  function v18413Supported(s,ct){
   const r=V18413_RULES[ct+':1'];return !!r&&r.counts.every((n,i)=>s.teams.filter(t=>t.country===ct&&Number(t.division)===i+1).length===n);
  }
  function v18413Single(ids){
   const n=ids.length,half=n/2,pos=new Map(ids.map((id,i)=>[id,i]));
   return roundRobin(ids,false).map(games=>games.map(f=>{
    const a=pos.get(f.home),b=pos.get(f.away),delta=(b-a+n)%n;
    return delta<half||delta===half&&a<b?f:{home:f.away,away:f.home};
   }));
  }
  function v18413Rounds(s,ct,div,ids){
   const base=v628DomesticLeagueRounds(ids);
   if(ct!=='sco'||!v18413Supported(s,ct))return base;
   if(Number(div)===1)return [...base,...v18413Single(ids),...Array.from({length:5},()=>[])];
   if(Number(div)===2)return [...base,...base.map(fs=>fs.map(f=>({...f})))];
   return base;
  }
  function v18413Setup(s){
   if(!v18410Current(s))return;
   const days=s.schedule.filter(d=>d.type==='league'&&!d.v100CompletionRepair&&!d.v100CoreRepair);
   for(const [key,r] of Object.entries(V18413_RULES)){
    if(!v18413Supported(s,r.ct))continue;
    const M=s.v18410Europe.links[key]={key,...r,v18413Extra:true,ties:{},winner:null,upperOrder:null,lowerOrder:null};
    if(r.ct==='sco'){
     const split=days.filter(d=>d.round>=34&&d.round<=38);if(split.length!==5)throw Error('Calendário SPFL: 5 rodadas finais');
     split.forEach((d,i)=>d.v18413SplitSlot=i);
    }
    const ids=new Set(s.teams.filter(t=>t.country===r.ct&&[1,2].includes(Number(t.division))).map(t=>t.id));
    let last=s.schedule.reduce((n,d,i)=>d.type==='league'&&((d.fixtures||[]).some(f=>ids.has(f.home)||ids.has(f.away))||(r.ct==='sco'&&d.v18413SplitSlot!=null))?i:n,-1);
    const avail=s.schedule.slice(last+1).filter(d=>d.type==='league'&&!d.v100CompletionRepair&&!d.v100CoreRepair);
    for(let i=0;i<r.slots;i++){
     let d=avail[i];if(!d){const n=Math.max(0,...s.schedule.filter(x=>x.type==='league').map(x=>Number(x.round)||0))+1;d={type:'league',round:n,label:'Playoffs europeus · '+n,fixtures:[],prepared:true};s.schedule.push(d);}
     (d.v18413Slots??={})[key]=i;
    }
   }
  }
  function v18413Rank(ids,fs,original){
   const st=Object.fromEntries(ids.map(id=>[id,{p:0,pts:0,w:0,gf:0,ga:0}]));
   for(const f of fs){const a=st[f.home],b=st[f.away],r=f.result;if(!a||!b||!r)continue;
    a.p++;b.p++;a.gf+=r.home;a.ga+=r.away;b.gf+=r.away;b.ga+=r.home;
    if(r.home===r.away){a.pts++;b.pts++;}else if(r.home>r.away){a.pts+=3;a.w++;}else{b.pts+=3;b.w++;}
   }
   return {order:[...ids].sort((a,b)=>st[b].pts-st[a].pts||(st[b].gf-st[b].ga)-(st[a].gf-st[a].ga)||st[b].gf-st[a].gf||original.indexOf(a)-original.indexOf(b)),stats:st};
  }
  function v18413Split(s,M,d){
   const slot=d.v18413SplitSlot;if(slot==null||d.v18413SplitPrepared)return;
   if(!M.groups){
    const regular=table(s,'sco',1),ids=regular.map(t=>t.id);
    const fs=s.schedule.filter(x=>x.type==='league'&&x.round<=33).flatMap(x=>x.fixtures||[]).filter(f=>f.country==='sco'&&Number(f.division)===1);
    const r=v18413Rank(ids,fs,ids);
    if(ids.some(id=>r.stats[id].p!==33))throw Error('Escócia: fase regular incompleta');
    M.groups=[r.order.slice(0,6),r.order.slice(6)];
    const home=Object.fromEntries(ids.map(id=>[id,0]));for(const f of fs)home[f.home]++;
    M.splitDraw=M.groups.map(g=>v18413Single([...g].sort((a,b)=>home[a]-home[b])));

   }
   for(const [g,rounds] of M.splitDraw.entries())for(const [i,f] of rounds[slot].entries()){
    if(d.fixtures.some(x=>[x.home,x.away].some(id=>id===f.home||id===f.away)))throw Error('SPFL: clube duplicado');
    d.fixtures.push({...f,id:'L'+s.year+'-sco-1-split-'+slot+'-'+g+'-'+i,country:'sco',division:1,knockout:false,result:null,v18413Split:true});
   }
   d.v18413SplitPrepared=true;
  }
  function v18413Seed(s,M){
   if(M.upperOrder)return;
   v18410Seed(s,M);
   const eligible=M.lowerOrder.filter(id=>v18413Eligible(team(s,id)));M.lowerOrder=eligible;
   if(M.mode==='dutch'){
    // Four period berths; promoted clubs and reserve teams cannot use them.
    const fs=s.schedule.filter(d=>d.type==='league'&&d.round<=38&&d.round>=1);
    const periods=[[1,10],[11,20],[21,29],[30,38]],all=table(s,'ned',2).map(t=>t.id),qualified=new Set(eligible.slice(0,2)),periodWinners=[];
    for(const [start,end] of periods){
     const matches=fs.filter(d=>d.round>=start&&d.round<=end).flatMap(d=>d.fixtures||[]).filter(f=>f.country==='ned'&&Number(f.division)===2);
     if(matches.length!==(end-start+1)*10||matches.some(f=>!f.result))throw Error('Eerste Divisie: período incompleto');
     const rank=v18413Rank(all,matches,all).order,win=rank.find(id=>eligible.includes(id)&&!qualified.has(id));
     if(win){qualified.add(win);periodWinners.push(win);}
    }
    for(const id of eligible)if(qualified.size<8)qualified.add(id);
    M.periodWinners=periodWinners;M.lowerOrder=eligible.slice(0,2).concat(eligible.filter(id=>qualified.has(id)&&!eligible.slice(0,2).includes(id)));
   }
  }
  function v18413Plan(M,i){
   const w=k=>M.ties[k]?.winner,U=M.upperOrder,L=M.lowerOrder,leg=i%2+1;
   if(M.mode==='belgium')return i<2?[['sf0',L[1],L[4],leg,2,false,false],['sf1',L[2],L[3],leg,2,false,false]]:[['final',...['sf0','sf1'].map(w).sort((a,b)=>L.indexOf(a)-L.indexOf(b)),leg,2,false,false]];
   if(M.mode==='scotland')return i<2?[['elim0',L[2],L[3],leg,2,false,false]]:i<4?[['sf0',L[1],w('elim0'),leg,2,false,false]]:[['barrage',U.at(-2),w('sf0'),leg,2,false,false]];
   if(i<2)return [['elim0',L[4],L[7],leg,2,false,false],['elim1',L[5],L[6],leg,2,false,false]];
   if(i<4)return [['sf0',L[2],w('elim1'),leg,2,false,false],['sf1',L[3],w('elim0'),leg,2,false,false]];
   if(i<6)return [['lf',...['sf0','sf1'].map(w).sort((a,b)=>L.indexOf(a)-L.indexOf(b)),leg,2,false,false]];
   return [['barrage',U.at(-3),w('lf'),leg,2,false,false]];
  }
  function v18413Prepare(s){
   const mod=v18410Current(s),d=s.schedule?.[s.day];if(!mod||!d)return;
   if(mod.links['sco:1'])v18413Split(s,mod.links['sco:1'],d);
   if(!d.v18413Slots||d.v18413Prepared)return;
   for(const [key,i] of Object.entries(d.v18413Slots)){const M=mod.links[key];if(!M)continue;v18413Seed(s,M);for(const p of v18413Plan(M,i))v18410MakeTie(s,M,d,p);}
   d.v18413Prepared=true;
  }
  function v18413Resolve(s,ct,link){
   const M=v18410Current(s)?.links[ct+':1'];if(!M?.v18413Extra)return null;
   if(link.upper===2&&link.lower===3){
    if(ct==='ned')return {...link,up:[],down:[]};
    if(ct==='bel'){const U=table(s,ct,2),L=table(s,ct,3),n=Math.min(2,L.length);return {...link,up:L.slice(0,n).map(t=>t.id),down:U.slice(-n).map(t=>t.id)};}
    return null;
   }
   if(link.upper!==1||link.lower!==2)return null;
   if(!M.winner){if(s.schedule?.some(d=>d.v18413Slots?.[M.key]===M.slots-1&&d.v18413Prepared))throw Error('Playoff incompleto '+M.key);return link;}
   const U=M.upperOrder,L=M.lowerOrder,up=L.slice(0,M.auto),down=U.slice(-M.auto);
   if(M.mode==='belgium'){up.push(M.winner);down.push(U.at(-2));}
   else if(M.winner===M.ties.barrage.b){up.push(M.winner);down.push(M.ties.barrage.a);}
   if(up.length!==down.length||new Set(up).size!==up.length||new Set(down).size!==down.length)throw Error('Acesso inconsistente '+M.key);
   return {...link,up,down};
  }
  const v18413BaseTable=table;
  table=function(s,ct,div){
   const rows=v18413BaseTable(s,ct,div),M=v18410Current(s)?.links['sco:1'];
   if(ct!=='sco'||Number(div)!==1||!M?.groups)return rows;
   const top=new Set(M.groups[0]);return [...rows.filter(t=>top.has(t.id)),...rows.filter(t=>!top.has(t.id))];
  };
"""
UI=r"""
 /* Classification sections share the existing standings renderer. */
 const v18413BaseLeague=v54LeagueTable;
 v54LeagueTable=function(){
  const html=v18413BaseLeague(),ct=selectedCountry(),div=Number(selectedDivision()),M=v18410UIModels().find(m=>m.v18413Extra);
  if(!M||v196CompView()==='playoffs')return html;
  const box=document.createElement('div');box.innerHTML=html;
  if(ct==='sco'){
   const note=box.querySelector('.v54-rank-note'),n=div===1?38:36;
   if(note)note.innerHTML=note.innerHTML.replace(/\d+(?= jogos)/,String(n))+(div===1?' · 33 rodadas + 5 na fase final':'');
   if(div===1&&M.groups){
    const rows=box.querySelectorAll('tbody tr');
    for(const [i,title] of [[0,'Grupo do título'],[6,'Grupo de permanência']])if(rows[i]){
     const row=document.createElement('tr');row.className='v18413-group-label';const cell=document.createElement('td');cell.colSpan=rows[i].cells.length;cell.textContent=title;cell.style.cssText='font-weight:700;text-align:left;padding:8px 14px;background:var(--panel)';row.append(cell);rows[i].before(row);
    }
   }
  }
  if(ct==='bel'&&div===1){const note=box.querySelector('.v54-rank-note');if(note)note.insertAdjacentHTML('beforeend',' · Pontos corridos, sem playoffs de título');}
  if(ct==='ned'&&div===2){const footer=box.querySelector('.panel-footer');if(footer)footer.insertAdjacentHTML('beforeend',' · 6 vagas para repescagem (períodos + tabela anual); equipes Jong não sobem.');}
  return box.innerHTML;
 };
"""
def patch(s):
 s=rep(s,'rounds=Number(div)===1&&v18408Active(s,c.id)?','rounds=c.id===\'sco\'&&v18413Supported(s,c.id)?v18413Rounds(s,c.id,div,leagueIds):Number(div)===1&&v18408Active(s,c.id)?') if 'rounds=Number(div)===1&&v18408Active(s,c.id)?' in s else s
 # Anchor the actual final regular-round fallback if prior wrappers use a different prefix.
 if "rounds=c.id==='sco'" not in s:
  s=rep(s,':v628DomesticLeagueRounds(leagueIds);',":(c.id==='sco'&&v18413Supported(s,c.id)?v18413Rounds(s,c.id,div,leagueIds):v628DomesticLeagueRounds(leagueIds));")
 s=rep(s,'  const v18410BaseSetup=setupSeason;',ENGINE+'\n  const v18410BaseSetup=setupSeason;')
 s=rep(s,'v18410Setup(s);return out;','v18410Setup(s);v18413Setup(s);return out;')
 s=rep(s,'v18410Prepare(s);return v18410BasePrepare(s);','v18413Prepare(s);v18410Prepare(s);return v18410BasePrepare(s);')
 s=rep(s,'for(const M of Object.values(model.links)){\n    v18410Seed(s,M);','for(const M of Object.values(model.links)){\n    if(M.v18413Extra)continue;\n    v18410Seed(s,M);')
 s=rep(s,'  function v18410ResolveLink(s,ct,link){','  function v18410ResolveLink(s,ct,link){\n   const special=v18413Resolve(s,ct,link);if(special)return special;')
 s=rep(s,'v18410Seed(s,M);\n   const eligible=','v18410Seed(s,M);\n   const eligible=') # ensure seed wrapper exists
 # Current playoff models share the 18.411 save/delta transport.
 s=rep(s,"['v18410Europe','v18410Playoff']","['v18410Europe','v18410Playoff'],['v18410Europe','v18413Split']")
 # Existing league card width and regular-result tab are preserved.
 a="m.mode==='turkey'?stage(m,'1ª eliminatória · 4º × 7º / 5º × 6º'"
 idx=s.index(a);s=s[:idx]+"""m.mode==='dutch'?stage(m,'1ª eliminatória',['elim0','elim1'],2)+stage(m,'2ª eliminatória',['sf0','sf1'],2)+stage(m,'Final Eerste Divisie',['lf'],2)+stage(m,'Repescagem',['barrage'],2):m.mode==='scotland'?stage(m,'3º × 4º',['elim0'],2)+stage(m,'Semifinal · 2º colocado',['sf0'],2)+stage(m,'Repescagem',['barrage'],2):m.mode==='belgium'?stage(m,'Semifinais · 2º × 5º / 3º × 4º',['sf0','sf1'],2)+stage(m,'Final',['final'],2):"""+s[idx:]
 s=rep(s,"['barrage','france'].includes(down.mode)","['barrage','france','dutch','scotland'].includes(down.mode)")
 s=rep(s,"eligible=teams.filter(x=>ct==='por'?","eligible=teams.filter(x=>['ned','bel'].includes(ct)?!x.v18413Reserve&&!/^(Jong |Club NXT$|RSCA Futures$)/i.test(x.name):ct==='por'?")
 s=rep(s,"up.mode==='turkey'?5:","up.mode==='turkey'?5:up.mode==='dutch'?6:up.mode==='scotland'?3:")
 # Dutch period qualifiers are not known from the table alone: highlight direct
 # promotion, only highlight the exact confirmed playoff participants after seeding.
 s=rep(s,"if(i>=up.auto&&i<up.auto+n)return 'v18410-zone-playoff';","if(up.mode==='dutch'){if(up.lowerOrder?.slice(2,8).includes(t?.id))return 'v18410-zone-playoff';}else if(i>=up.auto&&i<up.auto+n)return 'v18410-zone-playoff';")
 a=" if(!models.length||ct!==selectedCountry())return normal;"
 s=rep(s,a," if(ct==='ned'&&d===3&&state?.v18410Europe?.year===Number(state.year)&&state.v18410Europe.links['ned:1']&&normal==='v510-zone-promotion')return '';\n"+a+"""
 if(ct==='ned'&&d===2&&models.some(m=>m.mode==='dutch')&&normal==='v510-zone-relegation')return '';
 if(ct==='bel'&&d===2&&models.some(m=>m.mode==='belgium')&&divs.includes(3)&&index>=total-2)return 'v510-zone-relegation';
 if(ct==='bel'&&d===2&&models.some(m=>m.mode==='belgium')&&normal==='v510-zone-relegation')return '';
""")
 s=rep(s,"['barrage','france'].includes(m.mode)?m.auto+","['barrage','france','dutch','scotland'].includes(m.mode)?m.auto+")
 a=s.index('/* FUTBR_EUROPE_STANDINGS_UI_18410 */');end=s.index('</script>',a);at=s.rfind('})();',a,end);assert at>a
 s=s[:at]+UI+'\n'+s[at:]
 return s
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert 'FUTBR_PORTUGAL_TURKEY_18412' in s and 'FUTBR_NORTHWEST_EUROPE_18413' not in s
 cat,*_=obj(s,'const WorldCatalog = ');report=catalog(cat);s=put(s,'const WorldCatalog = ',cat)
 a='[5532,5628,5677,5688,WorldCatalog.clubs.length,WorldCatalog.clubs.filter(t=>!t.v18397Inactive).length]'
 s=rep(s,a,a.replace('5688,','5688,'+str(report['previousActiveClubs'])+','+str(report['previousTotalClubs'])+','))
 s=patch(s);p.write_text(s,encoding='utf8')
 report.update(ok=True,version=VERSION,sources=SOURCES,provisionalSquads=True,sourceSha256=hashlib.sha256(s.encode()).hexdigest())
 (root/'northwest-europe-18413-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
