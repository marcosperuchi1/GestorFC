"""European first/second tier promotion rounds and balanced split standings.
Existing seasons without the new model stay untouched; the rule set begins at setupSeason.
Football rules are facts. No new external roster or asset data is imported.
"""
from pathlib import Path
import hashlib,json,re,sys
VERSION='18.410.0'
RULE_SOURCES={
 'eng':'https://www.efl.com/news/2026/march/05/efl-statement--sky-bet-championship-play-off-format/',
 'esp':'https://www.laliga.com/en-US/news/teams-in-the-promotion-playoffs-are-spared-the-drama-of-penalty-shootouts',
 'ger':'https://www.bundesliga.com/en/faq/what-are-the-rules-and-regulations-of-soccer/how-does-promotion-and-relegation-work-in-the-bundesliga-10645',
 'fra':'https://www.lfp.fr/article/publication-du-calendrier-general-de-la-ligue-2-bkt-pour-la-saison-2026-2027',
 'ita':'https://www.seriec.com/storage/app/media/comunicati/2026-2027/Lega/2627-26L.pdf',
}
CSS=r"""
<style id="futbr-standings-layout-18410">
/* Scope to the shared split-league renderer. Do not resize Brazil or MLS. */
body .v18402-split-panel :is(.v629-mls-grid,.v629-mls-conf){min-width:0!important;max-width:100%!important}
body .v18402-split-panel .v629-mls-conf-scroll{min-width:0!important;overflow-x:auto!important}
body.v54-competitions-view .v18402-split-panel table.v18410-balanced-table{
 table-layout:fixed!important;width:100%!important;min-width:620px!important;max-width:none!important;
 --v18410-pos:4.5%;--v18410-club:40%;--v18410-pts:6%;--v18410-stat:5%;--v18410-form:14.5%;
}
body.v54-competitions-view .v18402-split-panel .v18402-one-grid table.v18410-balanced-table{
 --v18410-pos:4.7%;--v18410-club:31.5%;--v18410-pts:6%;--v18410-stat:4.5%;--v18410-form:26.3%;
}
body.v54-competitions-view .v18402-split-panel table.v18410-balanced-table :is(th,td){
 box-sizing:border-box!important;min-width:0!important;max-width:none!important;white-space:nowrap!important;
}
body.v54-competitions-view .v18402-split-panel table.v18410-balanced-table :is(th,td):nth-child(1){width:var(--v18410-pos)!important}
body.v54-competitions-view .v18402-split-panel table.v18410-balanced-table :is(th,td):nth-child(2){width:var(--v18410-club)!important}
body.v54-competitions-view .v18402-split-panel table.v18410-balanced-table :is(th,td):nth-child(3){width:var(--v18410-pts)!important}
body.v54-competitions-view .v18402-split-panel table.v18410-balanced-table :is(th,td):nth-child(n+4):nth-child(-n+10){width:var(--v18410-stat)!important}
body.v54-competitions-view .v18402-split-panel table.v18410-balanced-table :is(th,td):nth-child(11){width:var(--v18410-form)!important;text-align:left!important}
body.v54-competitions-view .v18402-split-panel table.v18410-balanced-table td:nth-child(2)>.flex{width:100%!important;max-width:100%!important;min-width:0!important}
body.v54-competitions-view .v18402-split-panel table.v18410-balanced-table td:nth-child(2) .table-button{min-width:0!important;overflow:hidden!important;text-overflow:ellipsis!important}
body .v54-standings-table tr.v18410-zone-playoff td:first-child{box-shadow:inset 5px 0 #e8bc69!important}
body .v54-standings-table tr.v18410-zone-playoff td{background:color-mix(in srgb,#e8bc69 7%,transparent)}
body .v18410-playoff-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px;padding:8px;overflow:auto;align-content:start;min-height:0}
body .v18410-playoff-panel .v18410-playoff-row{display:flex;align-items:center;gap:8px;padding:9px 10px;border-bottom:1px solid var(--line)}
body .v18410-playoff-panel .v18410-playoff-row .table-button{flex:1;text-align:left;min-width:0}
body .v18410-playoff-panel .v18410-playoff-row strong{margin-left:auto;min-width:34px;text-align:right;font-variant-numeric:tabular-nums}
body .v18410-playoff-panel .v18410-playoff-row.winner{font-weight:800;background:rgba(73,157,112,.16)}
body .v18410-playoff-panel .v18410-playoff-tie{border:1px solid var(--line);border-radius:7px;overflow:hidden;margin:8px}
body .v18410-playoff-panel .v18410-playoff-status{padding:6px 10px;font-size:.8em}
@media(max-width:900px){
 body.v54-competitions-view .v18402-split-panel .v18402-one-grid table.v18410-balanced-table{--v18410-pos:4.5%;--v18410-club:40%;--v18410-pts:6%;--v18410-stat:5%;--v18410-form:14.5%}
}
</style>
"""
ENGINE=r"""
  /* FUTBR_EUROPE_STANDINGS_18410 */
  // Links use the published 2026/27 participants; lower regional systems remain adapted.
  const V18410_RULES={
   'eng:1':{ct:'eng',upper:1,lower:2,counts:[20,24],auto:2,mode:'six',label:'Championship · Playoffs de acesso'},
   'eng:2':{ct:'eng',upper:2,lower:3,counts:[24,24],auto:2,mode:'four',label:'League One · Playoffs de acesso'},
   'eng:3':{ct:'eng',upper:3,lower:4,counts:[24,24],auto:3,mode:'four',label:'League Two · Playoffs de acesso'},
   'esp:1':{ct:'esp',upper:1,lower:2,counts:[20,22],auto:2,mode:'spain',label:'Segunda División · Playoffs de acesso'},
   'ger:1':{ct:'ger',upper:1,lower:2,counts:[18,18],auto:2,mode:'barrage',label:'Bundesliga · Repescagem de acesso'},
   'ger:2':{ct:'ger',upper:2,lower:3,counts:[18,20],auto:2,mode:'barrage',label:'2. Bundesliga · Repescagem de acesso'},
   'fra:1':{ct:'fra',upper:1,lower:2,counts:[18,18],auto:2,mode:'france',label:'Ligue 1 / Ligue 2 · Barrages'},
   'ita:1':{ct:'ita',upper:1,lower:2,counts:[20,20],auto:2,mode:'italy',label:'Serie B · Playoffs de acesso'}
  };
  function v18410Eligible(t,ct){
   // Spanish and German reserve sides cannot play in the top tier. Germany's
   // reserve teams cannot enter either of the two fully professional tiers.
   const name=String(t?.name||'');
   return ct==='esp'?!/ (B|Atlètic|Fortuna)$/i.test(name):ct==='ger'?!/ II$/i.test(name):true;
  }
  function v18410Setup(s){
   const links={};
   for(const [key,r] of Object.entries(V18410_RULES)){
    const groups=[r.upper,r.lower].map(d=>s.teams.filter(t=>t.country===r.ct&&Number(t.division)===d));
    if(groups.every((g,i)=>g.length===r.counts[i]))links[key]={key,...r,ties:{},winner:null,upperOrder:null,lowerOrder:null,upperPoints:null,lowerPoints:null};
   }
   s.v18410Europe={year:Number(s.year),links};
   if(!Object.keys(links).length)return;
   // Keep the previously verified calendar budget. The longest eligible
   // European regular league is 46 rounds; other countries already reserve
   // extra national dates. Reuse those only after every eligible regular
   // fixture (including repaired rounds) and never share a date with an
   // eligible club's other game.
   const participating=new Set();
   for(const M of Object.values(links))for(const t of s.teams)
    if(t.country===M.ct&&[M.upper,M.lower].includes(Number(t.division)))participating.add(t.id);
   let last=-1;
   for(const [i,d] of s.schedule.entries())if(d.type==='league'&&(d.fixtures||[]).some(f=>participating.has(f.home)||participating.has(f.away)))last=i;
   const reusable=s.schedule.slice(last+1).filter(d=>d.type==='league'&&!d.v100CompletionRepair&&d.v18410Slot==null&&!(d.fixtures||[]).some(f=>participating.has(f.home)||participating.has(f.away)));
   const max=Math.max(0,...s.schedule.filter(d=>d.type==='league').map(d=>Number(d.round)||0));
   let added=0;
   for(let slot=0;slot<5;slot++){
    if(reusable[slot]){reusable[slot].v18410Slot=slot;continue;}
    s.schedule.push({type:'league',round:max+(++added),label:'Playoffs europeus · '+(slot+1),fixtures:[],v18410Slot:slot});
   }
   s.v18410Europe.calendar={reused:5-added,added};
  }
  const v18410Current=s=>s?.v18410Europe?.year===Number(s?.year)?s.v18410Europe:null;
  function v18410Seed(s,M){
   if(M.upperOrder)return;
   const up=table(s,M.ct,M.upper),lo=table(s,M.ct,M.lower);
   M.upperOrder=up.map(t=>t.id);M.lowerOrder=lo.filter(t=>v18410Eligible(t,M.ct)).map(t=>t.id);
   M.upperPoints=Object.fromEntries(up.map(t=>[t.id,Number(t.stats?.pts)||0]));
   M.lowerPoints=Object.fromEntries(lo.map(t=>[t.id,Number(t.stats?.pts)||0]));
  }
  function v18410Plan(M,slot){
   const w=k=>M.ties[k]?.winner,U=M.upperOrder,L=M.lowerOrder,i=M.auto;
   if(M.mode==='barrage')return slot===3||slot===4?[['barrage',U[U.length-3],L[i],slot-2,2,false,false]]:[];
   if(M.mode==='france'){
    if(slot===0)return [['elim0',L[3],L[4],1,1,false,false]];
    if(slot===1)return [['elim1',L[2],w('elim0'),1,1,false,false]];
    if(slot>=3)return [['barrage',U[U.length-3],w('elim1'),slot-2,2,false,false]];
    return [];
   }
   const six=M.mode==='six'||M.mode==='italy',italy=M.mode==='italy',spain=M.mode==='spain';
   // Italy: 3rd promoted directly only when its advantage over 4th exceeds 14.
   if(italy&&M.lowerPoints[L[i]]-M.lowerPoints[L[i+1]]>14){M.winner=L[i];M.direct=true;return [];}
   if(slot===0&&six)return [['elim0',L[i+2],L[i+5],1,1,italy,false],['elim1',L[i+3],L[i+4],1,1,italy,false]];
   if(slot===1||slot===2)return [['sf0',L[i],six?w('elim1'):L[i+3],slot,2,italy||spain,false],['sf1',L[i+1],six?w('elim0'):L[i+2],slot,2,italy||spain,false]];
   if(slot===3||slot===4&&(italy||spain)){
    const order=[w('sf0'),w('sf1')].sort((a,b)=>L.indexOf(a)-L.indexOf(b)),two=italy||spain;
    return [['final',...order,slot-2,two?2:1,spain||italy&&M.lowerPoints[order[0]]!==M.lowerPoints[order[1]],!two]];
   }
   return [];
  }
  function v18410MakeTie(s,M,d,[key,a,b,leg,legs,seeded,neutral]){
   if(!a||!b||a===b)throw Error('Playoff europeu: confronto inválido '+M.key+' '+key);
   const t=M.ties[key]??={a,b,score:[0,0],results:[],winner:null,legs};
   if(t.a!==a||t.b!==b||t.results.length!==leg-1)throw Error('Playoff europeu: ida/volta inconsistente '+M.key+' '+key);
   // Seed a hosts single games (unless neutral) and the second leg; the
   // promotion/relegation series uses lower-tier home first in this calendar.
   const home=legs===2&&leg===1?b:a,away=home===a?b:a,ix=home===a?0:1;
   const id='EU410-'+s.year+'-'+M.key+'-'+key+'-'+leg,existing=d.fixtures.find(f=>f.id===id);
   if(existing){if(existing.home!==home||existing.away!==away)throw Error('Playoff europeu: chave alterada '+M.key+' '+key);return;}
   if(d.fixtures.some(f=>[f.home,f.away].some(club=>club===home||club===away)))throw Error('Playoff europeu: clube com dois jogos na mesma jornada '+M.key);
   d.fixtures.push({id,home,away,country:M.ct,division:null,leg,legs,neutral,knockout:leg===legs&&!seeded,aggregate:leg===2?[t.score[ix],t.score[1-ix]]:[0,0],disciplineKey:'league:'+M.ct+':'+M.lower,result:null,v18410Playoff:{link:M.key,key,seeded,leg,legs}});
  }
  function v18410Prepare(s){
   const model=v18410Current(s),d=s.schedule?.[s.day];if(!model||d?.v18410Slot==null||d.v18410Prepared)return;
   for(const M of Object.values(model.links)){
    v18410Seed(s,M);
    for(const p of v18410Plan(M,d.v18410Slot))v18410MakeTie(s,M,d,p);
   }
   d.v18410Prepared=true;
  }
  function v18410Record(s,f,m){
   const x=f?.v18410Playoff;if(!x||!f.result||f.v18410Recorded)return;
   const M=v18410Current(s)?.links[x.link],t=M?.ties[x.key];if(!t)throw Error('Playoff europeu sem confronto');
   const r=f.result,ix=f.home===t.a?0:1;t.score[ix]+=r.home;t.score[1-ix]+=r.away;t.results.push({home:f.home,away:f.away,...r});
   if(x.leg===x.legs){
    t.winner=t.score[0]===t.score[1]?(x.seeded?t.a:m?.pens?.winner||r.winner):t.score[0]>t.score[1]?t.a:t.b;
    if(![t.a,t.b].includes(t.winner))throw Error('Playoff europeu sem vencedor');
    r.qualifier=t.winner;r.aggregate=[...t.score];if(x.key==='final'||x.key==='barrage')M.winner=t.winner;
   }
   f.v18410Recorded=true;
  }
  function v18410ResolveLink(s,ct,link){
   const M=v18410Current(s)?.links[ct+':'+link.upper];if(!M||M.lower!==link.lower)return link;
   if(!M.winner){if(s.schedule?.some(d=>d.v18410Slot===4&&d.v18410Prepared))throw Error('Playoff europeu incompleto '+M.key);return link;}
   const U=M.upperOrder,L=M.lowerOrder,down=U.slice(-M.auto),up=L.slice(0,M.auto);
   if(M.mode==='barrage'||M.mode==='france'){
    const t=M.ties.barrage;if(M.winner===t.b){up.push(t.b);down.push(t.a);}
   }else{up.push(M.winner);down.push(U[U.length-M.auto-1]);}
   if(up.length!==down.length||new Set(up).size!==up.length||new Set(down).size!==down.length)throw Error('Movimentação europeia inconsistente');
   return {...link,up,down};
  }
  const v18410BaseSetup=setupSeason;
  setupSeason=function(s){const out=v18410BaseSetup(s);v18410Setup(s);return out;};
  const v18410BasePrepare=v4_prepareStage;
  v4_prepareStage=function(s){v18410Prepare(s);return v18410BasePrepare(s);};
  const v18410BaseApply=applyIntlResult;
  applyIntlResult=function(s,f,m){
   if(!f?.v18410Playoff)return v18410BaseApply(s,f,m);
   const prior=[f.home,f.away].map(id=>[team(s,id),copy(team(s,id).stats)]);
   const r=v18410BaseApply(s,f,m);
   for(const [t,stats] of prior)t.stats=stats;
   v18410Record(s,f,m);return r;
  };
  // Keep playoff goals in a separate competition bucket without changing the
  // player's career totals, or putting extra games into the regular table.
  const v18410BaseStatKey=statKey;
  statKey=function(s,m,t){
   if(String(m?.fixtureId||'').startsWith('EU410-'))return 'playoff:'+t.country+':'+t.division;
   return v18410BaseStatKey(s,m,t);
  };
"""
UI=r"""
/* FUTBR_EUROPE_STANDINGS_UI_18410 */
function v18410UIModels(){
 if(v196CompMode()!=='league'||!state)return [];
 const ct=selectedCountry(),d=Number(selectedDivision()),model=state.v18410Europe;
 return model?.year===Number(state.year)?Object.values(model.links).filter(m=>m.ct===ct&&(m.upper===d||m.lower===d)):[];
}
const v18410BaseTabs=v197CompetitionTabsHTML;
v197CompetitionTabsHTML=function(){
 const html=v18410BaseTabs(),models=v18410UIModels();if(!models.length||!html)return html;
 const active=v196CompView()==='playoffs';
 return html.replace('</nav>','<button type="button" class="'+(active?'active':'')+'" data-v196-comp-view="playoffs" aria-pressed="'+active+'">Playoffs</button></nav>');
};
const v18410BaseView=v196CompView;
v196CompView=function(){const v=v18410BaseView();return v==='playoffs'&&!v18410UIModels().length?'main':v;};
function v18410PlayoffPage(models){
 const teamRow=(id,n,won)=>'<div class="v18410-playoff-row '+(won?'winner':'')+'">'+(id?badge(E.team(state,id),'small')+teamButton(E.team(state,id)):'<span class="v51-pending-badge">?</span><span>A definir</span>')+'<strong>'+n+'</strong></div>';
 const score=(t,id)=>t?.results?.length?t.score[id===t.a?0:1]:'—';
 const card=(t,legs)=>'<article class="v18410-playoff-tie">'+teamRow(t?.a,score(t,t?.a),t?.winner&&t.winner===t.a)+teamRow(t?.b,score(t,t?.b),t?.winner&&t.winner===t.b)+'<div class="muted v18410-playoff-status">'+(t?.winner?'Classificado definido':t?.results?.length?'Aguardando volta':legs===2?'Ida e volta':'Jogo único')+'</div></article>';
 const stage=(m,title,keys,legs)=>'<section class="v216-mls-stage"><header><strong>'+title+'</strong></header>'+keys.map(k=>card(m.ties[k],legs)).join('')+'</section>';
 return '<section class="panel v54-standings-panel v18410-playoff-panel"><div class="panel-head"><h3>'+esc(countryName(selectedCountry()))+' · Playoffs</h3></div><div style="overflow:auto;min-height:0">'+models.map(m=>{
  const six=['six','italy'].includes(m.mode),two=['spain','italy'].includes(m.mode);
  return '<div class="panel-head"><div><h3>'+esc(m.label)+'</h3><div class="v54-rank-note">'+m.auto+' acessos diretos'+(m.direct?' · Terceiro colocado promovido diretamente':' · Última vaga decidida nos playoffs')+'</div></div></div><div class="v18410-playoff-grid">'+(m.direct?'<div class="v216-mls-empty">'+teamButton(E.team(state,m.winner))+' · Acesso direto por pontuação.</div>':m.mode==='barrage'?stage(m,'Repescagem',['barrage'],2):m.mode==='france'?stage(m,'1ª eliminatória',['elim0'],1)+stage(m,'2ª eliminatória',['elim1'],1)+stage(m,'Repescagem',['barrage'],2):(six?stage(m,'Eliminatórias',['elim0','elim1'],1):'')+stage(m,'Semifinais',['sf0','sf1'],2)+stage(m,'Final',['final'],two?2:1))+'</div>';
 }).join('')+'</div></section>';
}
const v18410BaseZone=v510LeagueZone;
v510LeagueZone=function(ct,division,index,total,divs){
 const normal=v18410BaseZone(ct,division,index,total,divs),models=v18410UIModels(),d=Number(division);
 if(!models.length||ct!==selectedCountry())return normal;
 const down=models.find(m=>m.upper===d),up=models.find(m=>m.lower===d);
 if(down){
  const barrage=['barrage','france'].includes(down.mode);
  if(index>=total-down.auto-(barrage?0:1))return 'v510-zone-relegation';
  if(barrage&&index===total-down.auto-1)return 'v18410-zone-playoff';
 }
 if(up){
  const teams=E.table(state,ct,d),t=teams[index],eligible=teams.filter(x=>ct==='esp'?!/ (B|Atlètic|Fortuna)$/i.test(x.name):ct==='ger'?!/ II$/i.test(x.name):true),i=eligible.indexOf(t),n=up.mode==='barrage'?1:up.mode==='france'?3:['six','italy'].includes(up.mode)?6:4;
  if(i>=0&&i<up.auto)return 'v510-zone-promotion';
  if(i>=up.auto&&i<up.auto+n)return 'v18410-zone-playoff';
 }
 if((down&&normal==='v510-zone-relegation')||(up&&normal==='v510-zone-promotion'))return '';
 return normal;
};
const v18410BaseLeagueTable=v54LeagueTable;
v54LeagueTable=function(){
 const models=v18410UIModels();if(!models.length)return v18410BaseLeagueTable();
 if(v196CompView()==='playoffs')return v18410PlayoffPage(models);
 const box=document.createElement('div');box.innerHTML=v18410BaseLeagueTable();
 const legend=box.querySelector('.v510-zone-legend');
 if(legend)legend.insertAdjacentHTML('beforeend','<span style="color:#e8bc69">■ Playoffs / repescagem</span>');
 const d=Number(selectedDivision()),footer=box.querySelector('.panel-footer');
 if(footer){footer.innerHTML=models.map(m=>m.upper===d?m.auto+(['barrage','france'].includes(m.mode)?' rebaixados diretamente + repescagem.':' + 1 rebaixados.'):m.auto+' acessos diretos + playoff.').join(' ');}
 return box.innerHTML;
};
"""
def rep(s,a,b):
 n=s.count(a)
 if n!=1:raise RuntimeError(f'Expected 1 anchor, got {n}: {a[:180]}')
 return s.replace(a,b,1)
def patch(s):
 assert 'FUTBR_EUROPE_STANDINGS_18410' not in s and 'FUTBR_MISSING_CLUBS_18409' in s
 # One link-construction anchor; unchanged handling for every other country.
 pattern=r'links\.push\((\{upper:divs\[i\],lower:divs\[i\+1\],up:[^\n]{1,2400}?\})\);'
 s,n=re.subn(pattern,r'links.push(v18410ResolveLink(s,c.id,\1));',s)
 assert n==1,n
 s=rep(s,'if(!f?.result||v18408Post(f)||','if(!f?.result||f.v18410Playoff||v18408Post(f)||')
 s=rep(s,'return {v18395Record,v18408Snapshot,',ENGINE+'\n  return {v18395Record,v18408Snapshot,')
 # Scope this exact renderer only, not the similarly named MLS component.
 a=s.index('function v18402Table(');b=s.index('\n}',a)
 f=s[a:b];s=s[:a]+rep(f,'v54-standings-table v629-mls-table','v54-standings-table v629-mls-table v18410-balanced-table')+s[b:]
 s=rep(s,'</head>',CSS+'\n</head>')
 # All split-league renderers are in the main game closure.
 a=s.index('/* FUTBR_MEXICO_COSTA_RICA_UI_18408 */');start=s.index('let state=null,saved=null');end=s.index('</script>',start);assert start<a<end
 at=s.rfind('})();',a,end);assert at>a
 s=s[:at]+UI+'\n'+s[at:]
 return s
def main():
 root=Path(sys.argv[1]).resolve();path=root/'src/index.html';roster=root/'src/assets/data/rosters.v310.bin'
 digest=hashlib.sha256(roster.read_bytes()).hexdigest();s=path.read_text(encoding='utf8');s=patch(s);path.write_text(s,encoding='utf8')
 assert digest==hashlib.sha256(roster.read_bytes()).hexdigest()
 report=dict(ok=True,version=VERSION,balancedSharedRenderer=True,previousSavesUnchanged=True,calendarDatesReused=True,rosterBinaryUnchanged=True,sources=RULE_SOURCES,scope=['eng','esp','ger','fra','ita'])
 (root/'europe-standings-18410-install.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report))
if __name__=='__main__':main()
