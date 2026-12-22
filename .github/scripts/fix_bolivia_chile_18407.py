"""Top-flight formats of Bolivia and Chile, retaining existing teams and old-season calendars."""
from pathlib import Path
import json,hashlib,sys
def rep(s,a,b,n=1):
 if s.count(a)!=n:raise RuntimeError(f'Expected {n} anchors ({s.count(a)}): {a[:140]}')
 return s.replace(a,b,n)
ENGINE=r"""
  /* FUTBR_BOLIVIA_CHILE_18407 */
  const V18407_CHILE_2026=['x_chi_10','x_chi_2','x_chi_7','x_chi_1','x_chi_5','x_chi_3','x_chi_9','x_chi_0','x_chi_8','x_chi_12','x_chi_15','x_chi_14','x_chi_11','x_chi_6','v691_chi_c-d-universidad-de-concepcion_8fsnjc','v691_chi_deportes-concepcion_1dtmy7e'];
  const V18407_BOL_2026=[[13,5,9,7],[2,15,11,6],[8,3,1,12],[0,14,4,10]].map(g=>g.map(i=>'x_bol_'+i));
  const V18407_BOL_DERBIES=[[14,15],[6,7],[2,5],[0,1],[3,4],[13,8],[11,10],[12,9]].map(g=>g.map(i=>'x_bol_'+i));
  const v18407Active=(s,ct)=>s?.v18407South?.[ct]?.year===Number(s?.year)&&s.v18407South[ct].ids.length===16;
  const v18407Post=f=>!!f?.v18407SC&&f.v18407SC.phase!=='regular';
  function v18407Period(ids){return {...v18405NewPeriod(ids),awayGoals:{},red:{},yellow:{}};}
  function v18407Prior(s,ct,ids){
   const preferred=s.year===2026&&ct==='chi'?V18407_CHILE_2026:s.v18407Previous?.[ct]?.year===s.year-1?s.v18407Previous[ct].order:s.previousPlacements?.[ct]||[];
   const fallback=[...ids].sort((a,b)=>team(s,b).base-team(s,a).base||a.localeCompare(b));
   return [...new Set([...preferred,...fallback])].filter(id=>ids.includes(id));
  }
  function v18407Groups(M){
   const positions=[[0,7,8,15],[1,6,9,14],[2,5,10,13],[3,4,11,12]];
   if(M.country==='bol'&&M.year===2026&&V18407_BOL_2026.flat().every(id=>M.ids.includes(id)))return V18407_BOL_2026.map(g=>[...g]);
   return positions.map(g=>g.map(i=>M.seeds[i]));
  }
  function v18407Derbies(M){
   if(M.year===2026&&V18407_BOL_DERBIES.flat().every(id=>M.ids.includes(id)))return V18407_BOL_DERBIES.map(([home,away])=>({home,away}));
   return [[0,1],[2,3]].flatMap(([a,b])=>M.groups[a].map((home,i)=>({home,away:M.groups[b][i]})));
  }
  function v18407Create(s){
   const out={};
   for(const ct of ['bol','chi']){
    const ids=s.teams.filter(t=>t.country===ct&&Number(t.division)===1).map(t=>t.id);
    if(ids.length!==16)continue;
    const M={country:ct,year:Number(s.year),ids,seeds:v18407Prior(s,ct,ids),periods:{annual:v18407Period(ids),cup:v18407Period(ids),playoff:v18407Period(ids)},champion:null,runner:null,finalOrder:null,qualification:null,retention:null};
    M.groups=v18407Groups(M);out[ct]=M;
   }
   s.v18407South=out;return out;
  }
  function v18407Rank(M,k,ids=M.ids){
   const P=M.periods[k],v=(id,key)=>P.standings[id]?.[key]||0,gd=id=>v(id,'gf')-v(id,'ga'),d=(x,a,b)=>(x[b]||0)-(x[a]||0);
   if(k==='annual'&&M.finalOrder&&ids.length===16)return [...M.finalOrder];
   return [...ids].sort((a,b)=>v(b,'pts')-v(a,'pts')||(M.country==='bol'?v(b,'w')-v(a,'w')||gd(b)-gd(a):gd(b)-gd(a)||v(b,'w')-v(a,'w'))||v(b,'gf')-v(a,'gf')||d(P.awayGoals,a,b)||d(P.red,b,a)||d(P.yellow,b,a)||M.seeds.indexOf(a)-M.seeds.indexOf(b));
  }
  function v18407Plans(M){
   const league=Array.from({length:30},(_,i)=>({period:'annual',phase:'regular',round:i+1}));
   const bol=M.country==='bol',nr=bol?8:6,groups=Array.from({length:nr},(_,i)=>({period:'cup',phase:'group',round:i+1}));
   const ko=(phase,legs,period='cup')=>Array.from({length:legs},(_,i)=>({period,phase,leg:i+1,legs}));
   const cup=[...groups,...(bol||M.year>=2027?ko('qf',2):[]),...ko('sf',2),...ko('final',bol?2:1)];
   // Distribute each cup through league dates without double-booking a club.
   const plans=[];let j=0,start=bol?14:10;
   for(let i=0;i<league.length;i++){plans.push(league[i]);if(i>=start&&j<cup.length)plans.push(cup[j++]);}
   if(j!==cup.length)throw Error('Calendário da copa incompleto');
   return [...plans,...(bol?ko('retention',2,'playoff'):[...ko('title',1,'playoff'),...ko('qualification',1,'playoff')])];
  }
  function v18407Fixture(M,p,f,i){
   const key=p.period==='cup'?(M.country==='bol'?'cup:bol':'league:chi:1:leaguecup'):p.phase==='title'?'league:chi:1':p.period==='playoff'?'league:'+M.country+':1:'+p.phase:'league:'+M.country+':1';
   return {...f,id:'SC407-'+M.country+M.year+'-'+p.period+'-'+p.phase+'-'+(p.round||p.leg||1)+'-'+i,country:M.country,division:1,knockout:!!f.knockout,result:null,disciplineKey:key,v18407SC:{...p,key}};
  }
  function v18407Install(s,all){
   const days=s.schedule.filter(d=>d.type==='league'&&!d.v100CompletionRepair);
   for(const M of Object.values(all)){
    const plans=v18407Plans(M),regular=roundRobin(M.ids,true),groupDays=Array.from({length:6},()=>[]);
    M.groups.forEach(g=>roundRobin(g,true).forEach((fs,i)=>groupDays[i].push(...fs)));
    if(M.country==='bol'){const derby=v18407Derbies(M);groupDays.splice(1,0,derby);groupDays.splice(5,0,derby.map(f=>({home:f.away,away:f.home})));}
    if(days.length<plans.length)throw Error(M.country+': calendário insuficiente');
    for(const [i,p] of plans.entries()){
     const d=days[Math.round(i*(days.length-1)/(plans.length-1))];
     const fs=p.phase==='regular'?regular[p.round-1]:p.phase==='group'?groupDays[p.round-1]:null;
     if(fs)d.fixtures.push(...fs.map((f,k)=>v18407Fixture(M,p,f,k)));
     else{d.v18407Plans??=[];d.v18407Plans.push({country:M.country,...p});}
    }
    if(M.country==='bol'){s.cupProgress.bol=[];s.cupDraws.bol=[...M.ids];}
   }
   syncEligibility(s);
  }
  function v18407Title(s,M,k,a,b){
   const P=M.periods[k];if(P.champion)return;
   if(!a||!b||a===b)throw Error(M.country+': campeão ou vice inválido');
   P.champion=a;P.runner=b;
   const bol=M.country==='bol',key=k==='annual'?'league:'+M.country+':1':bol?'cup:bol':'league:chi:1:leaguecup';
   const label=k==='annual'?(bol?'Bolívia':'Chile'):bol?'Copa da Divisão Profissional':'Copa da Liga do Chile';
   v18110RecordChampion(s,a,key,label,k==='annual'?200:150);
   const row={year:s.year,kind:k==='cup'&&bol?'cup':'league',country:M.country,division:1,competition:key,champion:a,championName:team(s,a)?.name||a,runner:b,runnerName:team(s,b)?.name||'',scorers:v18402VenScorers(s,P.scorerStats)};
   s.v18322Champions=[row,...(s.v18322Champions||[]).filter(x=>Number(x.year)!==Number(s.year)||x.competition!==key)];
   if(k==='annual'){M.champion=a;M.runner=b;}
   if(k==='cup'&&bol){s.cupWinners.bol=a;s.cupRunners??={};s.cupRunners.bol=b;s.cupProgress.bol=[a];}
  }
  function v18407Tie(M,d,p,key,a,b,i,neutral=false){
   if(!a||!b||a===b)throw Error(M.country+': confronto inválido '+key);
   const P=M.periods[p.period],t=P.ties[key]??={a,b,score:[0,0],results:[],winner:null};
   if(t.a!==a||t.b!==b)throw Error(M.country+': chave alterada '+key);
   const home=p.legs===2&&p.leg===1?b:a,away=home===a?b:a,ix=home===a?0:1;
   d.fixtures.push(v18407Fixture(M,{...p,tie:key},{home,away,leg:p.leg,legs:p.legs,neutral,knockout:p.leg===p.legs,aggregate:p.leg===2?[t.score[ix],t.score[1-ix]]:[0,0]},i));
  }
  function v18407SeededPairs(M,p){
   const P=M.periods.cup,rank=M.groups.map(g=>v18407Rank(M,'cup',g)),higher=(a,b)=>M.seeds.indexOf(a)<M.seeds.indexOf(b)?[a,b]:[b,a];
   if(p.phase==='qf')return [[rank[0][0],rank[3][1]],[rank[1][0],rank[2][1]],[rank[2][0],rank[1][1]],[rank[3][0],rank[0][1]]];
   if(p.phase==='sf'&&M.country==='chi'&&M.year===2026){const w=rank.map(g=>g[0]).sort((a,b)=>M.seeds.indexOf(a)-M.seeds.indexOf(b));return [[w[0],w[3]],[w[1],w[2]]];}
   const w=v18406Winners(P,p.phase==='sf'?'qf':'sf',p.phase==='sf'?4:2);
   return p.phase==='sf'?[higher(w[0],w[1]),higher(w[2],w[3])]:[higher(w[0],w[1])];
  }
  function v18407ChileSeats(s,M){
   const order=M.finalOrder,first=order.slice(0,2),P=M.periods.cup,lower=table(s,'chi',2).slice(0,2).map(t=>t.id),eligible=new Set([...order.slice(0,14),...lower]);
   const lib3=[P.champion,P.runner,...order].find(id=>eligible.has(id)&&!first.includes(id)),blocked=new Set([...first,lib3]);
   const league=order.find(id=>eligible.has(id)&&!blocked.has(id));
   const rival=[s.cupWinners?.chi,s.cupRunners?.chi,...order.filter(id=>id!==league)].find(id=>eligible.has(id)&&!blocked.has(id)&&id!==league);
   return {lib3,league,rival};
  }
  function v18407Prepare(s){
   const d=s.schedule?.[s.day];if(!d?.v18407Plans||d.v18407Prepared)return;
   for(const p of d.v18407Plans){
    if(!v18407Active(s,p.country))continue;
    const M=s.v18407South[p.country],P=M.periods[p.period],Y=M.periods.annual;
    if(p.period==='cup'){
     const expected=M.country==='bol'?64:48;if(P.played!==expected)throw Error(M.country+': fase de grupos incompleta');
     const pairs=v18407SeededPairs(M,p);pairs.forEach(([a,b],i)=>v18407Tie(M,d,p,p.phase+i,a,b,i,p.phase==='final'&&M.country==='chi'));
    }else if(p.phase==='title'){
     if(Y.played!==240)throw Error('Chile: liga incompleta');
     if(!M.champion){const order=v18407Rank(M,'annual');v18407Tie(M,d,p,'title0',order[0],order[1],0,true);}
    }else if(p.phase==='qualification'){
     if(!M.champion||!M.periods.cup.champion||!s.cupWinners?.chi)throw Error('Chile: classificação continental aguardando competições');
     const q=M.qualification??=v18407ChileSeats(s,M);
     if(q.rival&&q.league!==q.rival)v18407Tie(M,d,p,'qualification0',q.league,q.rival,0,true);
     else{q.winner=q.league;q.loser=null;}
    }else if(p.phase==='retention'){
     if(!M.champion)throw Error('Bolívia: liga incompleta');
     if(!M.retention){
      const lower=table(s,'bol',2);
      M.retention={upper:M.finalOrder[14],lower:lower[1]?.id||null,played:false,winner:null};
     }
     const q=M.retention;
     if(q.lower)v18407Tie(M,d,p,'retention0',q.upper,q.lower,0);
    }
   }
   d.v18407Prepared=true;
  }
  function v18407Fair(P,f,r,m){
   P.awayGoals[f.away]=(P.awayGoals[f.away]||0)+r.away;
   if(m)for(const side of m.sides||[]){
    const count=x=>Object.values(x||{}).reduce((n,v)=>n+(Number(v)||0),0);
    P.red[side.id]=(P.red[side.id]||0)+(side.reds||[]).length;P.yellow[side.id]=(P.yellow[side.id]||0)+count(side.yellow);
   }
  }
  function v18407Record(s,f,m){
   if(!f?.v18407SC||!v18407Active(s,f.country)||!f.result||f.v18407Recorded)return;
   const M=s.v18407South[f.country],p=f.v18407SC,P=M.periods[p.period],r=f.result;
   if(m){v18401ARPhaseStats(s,f,m,P.scorerStats);if(p.phase==='title')v18401ARPhaseStats(s,f,m,M.periods.annual.scorerStats);}
   if(p.phase==='regular'||p.phase==='group'){
    v18405Stats(P,f,r);v18407Fair(P,f,r,m);
    if(p.phase==='regular'&&P.played===240){
     const order=v18407Rank(M,'annual');
     if(M.country==='bol'||P.standings[order[0]].pts!==P.standings[order[1]].pts){M.finalOrder=order;v18407Title(s,M,'annual',order[0],order[1]);}
    }
   }else{
    const t=P.ties[p.tie],ix=f.home===t.a?0:1;t.score[ix]+=r.home;t.score[1-ix]+=r.away;t.results.push({...r});
    if(p.leg===p.legs){
     t.winner=t.score[0]===t.score[1]?(m?.pens?.winner||r.winner):t.score[0]>t.score[1]?t.a:t.b;
     if(![t.a,t.b].includes(t.winner))throw Error('Confronto sem vencedor '+p.tie);
     const loser=t.winner===t.a?t.b:t.a;r.qualifier=t.winner;r.aggregate=[...t.score];
     if(p.phase==='final')v18407Title(s,M,'cup',t.winner,loser);
     if(p.phase==='title'){M.finalOrder=[t.winner,loser,...v18407Rank(M,'annual').filter(id=>id!==t.winner&&id!==loser)];v18407Title(s,M,'annual',t.winner,loser);}
     if(p.phase==='qualification'){M.qualification.winner=t.winner;M.qualification.loser=loser;}
     if(p.phase==='retention'){M.retention.winner=t.winner;M.retention.played=true;}
    }
   }
   f.v18407Recorded=true;
  }
  function v18407Quota(s,ct,upper,lower,n){
   if(!v18407Active(s,ct)||Number(upper)!==1||Number(lower)!==2)return n;
   if(ct==='chi')return Math.min(2,n);
   const R=s.v18407South.bol.retention;return n?R?.played&&R.winner===R.lower?2:1:0;
  }
  function v18407Order(s,ct){return s.v18407South[ct].finalOrder||v18407Rank(s.v18407South[ct],'annual');}
  function v18407Snapshot(s){return Object.fromEntries(Object.entries(s.v18407South||{}).map(([ct,M])=>[ct,{...M,periods:Object.fromEntries(Object.entries(M.periods).map(([k,{scorerStats,...p}])=>[k,p]))}]));}
  const v18407BaseSetup=setupSeason;
  setupSeason=function(s){const all=v18407Create(s),out=v18407BaseSetup(s);v18407Install(s,all);return out;};
  const v18407BasePrepare=v4_prepareStage;
  v4_prepareStage=function(s){v18407Prepare(s);return v18407BasePrepare(s);};
  const v18407BaseResult=applyIntlResult;
  applyIntlResult=function(s,f,m){
   const custom=v18407Post(f)&&v18407Active(s,f.country),prior=custom?[f.home,f.away].map(id=>[team(s,id),copy(team(s,id).stats)]):null;
   if(custom&&m)m.v18407Key=f.v18407SC.key;
   const r=v18407BaseResult(s,f,m);if(prior)for(const [t,st] of prior)t.stats=st;
   v18407Record(s,f,m);return r;
  };
  const v18407BaseComplete=completeSeason;
  completeSeason=function(s){
   for(const ct of ['bol','chi'])if(v18407Active(s,ct)){
    const M=s.v18407South[ct],P=M.periods.cup;
    if(!M.champion||!P.champion||ct==='chi'&&!M.qualification?.winner||ct==='bol'&&M.retention?.lower&&!M.retention.played)throw Error(ct+': temporada incompleta');
    s.v18407Previous??={};s.v18407Previous[ct]={year:s.year,order:M.finalOrder,cup:P.champion,runner:P.runner,lib3:M.qualification?.lib3||null,lib4:M.qualification?.winner||null,sudCup:ct==='chi'?M.qualification?.loser||null:P.runner};
   }
   const result=v18407BaseComplete(s),world=(s.worldHistory||[]).find(x=>x.year===s.year);
   for(const ct of ['bol','chi'])if(v18407Active(s,ct)){
    const M=s.v18407South[ct],row=world?.countries?.find(x=>x.country===ct);
    if(row){row.champion=M.champion;row.leagueRunnerUp=M.runner;}
    if(s.previousPlacements)s.previousPlacements[ct]=[...M.finalOrder];
   }
   return result;
  };
"""
UI=r"""
/* FUTBR_BOLIVIA_CHILE_UI_18407 */
function v18407UOrder(M,k,ids){
 const P=M.periods[k],v=(id,key)=>P.standings[id]?.[key]||0,gd=id=>v(id,'gf')-v(id,'ga'),d=(x,a,b)=>(x[b]||0)-(x[a]||0);
 if(k==='annual'&&M.finalOrder&&ids.length===16)return [...M.finalOrder];
 return [...ids].sort((a,b)=>v(b,'pts')-v(a,'pts')||(M.country==='bol'?v(b,'w')-v(a,'w')||gd(b)-gd(a):gd(b)-gd(a)||v(b,'w')-v(a,'w'))||v(b,'gf')-v(a,'gf')||d(P.awayGoals,a,b)||d(P.red,b,a)||d(P.yellow,b,a)||M.seeds.indexOf(a)-M.seeds.indexOf(b));
}
function v18407Node(M,k,phase,index,legs){
 const t=M.periods[k].ties[phase+index],fixtures=[],scope='south407:'+M.country+':'+k;
 for(const [day,d] of (state.schedule||[]).entries())for(const f of d.fixtures||[])if(f.country===M.country&&f.v18407SC?.period===k&&f.v18407SC?.tie===phase+index)fixtures.push({f,day});
 const a=t?.a||null,b=t?.b||null;
 for(const [i,r] of (t?.results||[]).entries())if(!fixtures.some(x=>(x.f.leg||1)===i+1)){const home=legs===2&&i===0?b:a;fixtures.push({f:{home,away:home===a?b:a,leg:i+1,legs,result:r},day:-1});}
 return {id:scope+':'+phase+index,a,b,legs,phase,index,fixtures,score:t?.results?.length?t.score:null,winner:t?.winner||null,played:t?.results?.length||0,actual:!!(a&&b&&fixtures.length&&fixtures.every(x=>x.day>=0))};
}
function v18407Board(M,k){
 const bol=M.country==='bol',scope='south407:'+M.country+':'+k;
 const phases=k==='cup'?[...(bol||M.year>=2027?[['qf',4,2,'Quartas de final']]:[]),['sf',2,2,'Semifinais'],['final',1,bol?2:1,'Final']]:bol?[['retention',1,2,'Repescagem de permanência']]:[['title',1,1,'Desempate pelo título'],['qualification',1,1,'Vaga na Libertadores']];
 const stages=phases.map(([key,count,legs,title])=>({key,title,count,legs,nodes:Array.from({length:count},(_,i)=>v18407Node(M,k,key,i,legs))}));
 return {scope,title:(bol?'Bolívia':'Chile')+' · '+M.year+' · '+(k==='cup'?(bol?'Copa da Divisão Profissional':'Copa da Liga'):'Repescagem'),champion:k==='cup'?M.periods.cup.champion:null,stages};
}
const v18407BaseBracketModel=v51BracketModel;
v51BracketModel=function(scope){
 const m=/^south407:(bol|chi):(cup|playoff)$/.exec(String(scope||''));
 if(m){const M=v18402Model(m[1]);return M?.periods?.[m[2]]?v18407Board(M,m[2]):null;}
 return v18407BaseBracketModel(scope);
};
function v18407Page(ct,M,forced){
 const V=v18402Views[ct],k=forced||v18402Period(ct,M),P=M.periods[k],bol=ct==='bol',cup=k==='cup',play=k==='playoff';
 const label=x=>({annual:'Liga',cup:bol?'Copa da Divisão Profissional':'Copa da Liga',playoff:bol?'Permanência':'Desempate / vagas'}[x]);
 const phase=play&&V.phase==='regular'?'playoffs':V.phase;
 const tabs=(forced?'':'<nav class="v216-mls-phase-tabs v18402-period-tabs" aria-label="Torneios">'+Object.keys(M.periods).map(x=>v18402Tab('data-v18407-period',x,label(x),x===k)).join('')+'</nav>')+'<nav class="v216-mls-phase-tabs" aria-label="Fases">'+(play?[['playoffs','Chaveamento'],['results','Resultados']]:cup?[['regular','Classificação'],['playoffs','2ª fase'],['results','Resultados']]:[['regular','Classificação'],['results','Resultados']]).map(([x,l])=>v18402Tab('data-v18402-phase',x,l,(k==='annual'&&phase==='playoffs'?'regular':phase)===x)).join('')+'</nav>';
 const header='<div class="panel-head"><div class="v216-mls-head-copy"><h3>'+(bol?'Bolívia':'Chile')+' · '+M.year+' · '+label(k)+'</h3><div class="v54-rank-note"><span>'+(!play?(M.ids.length+' clubes · '+(cup?(bol?'8':'6')+' jogos por clube na 1ª fase':'30 jogos por clube')):bol?'15º da liga × vice da divisão de acesso':'Desempate do título, se necessário, e vaga continental')+'</span>'+(P.champion?'<span>Campeão: '+teamButton(E.team(state,P.champion))+'</span>':'')+'</div></div><div class="v18402-controls">'+tabs+'</div></div>';
 const table=(ids,title,qual,relegate)=>v18402Table(ids,P.standings,title,ids.length+' clubes',qual,false,relegate,g=>v18407UOrder(M,k,g));
 let body;
 if(phase==='results')body=v18402Results(ct,k);
 else if(play){const model=v18407Board(M,k);body='<div class="v216-mls-playoffs"><div class="v18402-bracket" style="--v18402-columns:'+model.stages.length+'">'+model.stages.map(st=>'<section class="v216-mls-stage"><header><strong>'+st.title+'</strong></header><div class="v216-mls-stage-body">'+(st.key==='title'&&M.champion&&!M.periods.playoff.ties.title0?'<div class="v216-mls-empty">Não foi necessário desempate.</div>':st.nodes.map(n=>v222TieCard(n,model.scope)).join(''))+'</div></section>').join('')+'</div></div>';}
 else if(cup&&phase==='playoffs'){const model=v18407Board(M,k);body='<div class="v18403-bracket-scroll"><div class="v18403-cup-body">'+v222ClassicBracket(model,model.scope,false,true)+'</div></div>';}
 else body='<div class="v216-mls-regular"><div class="v629-mls-grid '+(cup?'v18402-quad-grid':'v18402-one-grid')+'">'+(cup?M.groups.map((g,i)=>table(g,'Grupo '+String.fromCharCode(65+i),bol||M.year>=2027?2:1,0)).join(''):table(M.ids,'Classificação',2,bol?1:2))+'</div></div>';
 return '<section class="panel v54-standings-panel v216-mls-panel v18402-split-panel" data-v18402-country="'+ct+'">'+header+body+'</section>';
}
const v18407OldBracket=v51Bracket;
v51Bracket=function(scope,fullscreen=false){if(scope==='cup:bol'){const M=v18402Model('bol');if(M)return v18407Page('bol',M,'cup');}return v18407OldBracket(scope,fullscreen);};
"""
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8');roster=root/'src/assets/data/rosters.v310.bin';digest=hashlib.sha256(roster.read_bytes()).hexdigest()
 s=rep(s,"rounds=Number(div)===1&&v18406Active(s,c.id)?","rounds=Number(div)===1&&v18407Active(s,c.id)?Array.from({length:48},()=>[]):Number(div)===1&&v18406Active(s,c.id)?")
 s=rep(s,"||v18406Active(s,'ecu'))?44:0);","||v18406Active(s,'ecu'))?44:0,(v18407Active(s,'bol')||v18407Active(s,'chi'))?48:0);")
 s=rep(s,"function v100CoreSkipLeague(ct,div,ids,s){return ","function v100CoreSkipLeague(ct,div,ids,s){return (div===1&&v18407Active(s,ct))||")
 s=rep(s,"if(!f?.result||v18406Post(f)||","if(!f?.result||v18407Post(f)||v18406Post(f)||")
 s=rep(s,"if(!ct||div<1||div>4||(div===1&&v18406Active(s,ct))","if(!ct||div<1||div>4||(div===1&&v18407Active(s,ct))||(div===1&&v18406Active(s,ct))")
 s=rep(s,"const champion=Number(div)===1&&v18406Active(s,c.id)?","const champion=Number(div)===1&&v18407Active(s,c.id)?null:Number(div)===1&&v18406Active(s,c.id)?",2)
 s=rep(s,"let winner=Number(div)===1&&v18406Active(s,c.id)?","let winner=Number(div)===1&&v18407Active(s,c.id)?null:Number(div)===1&&v18406Active(s,c.id)?")
 s=rep(s,"champion:v18406Active(s,c.id)?","champion:v18407Active(s,c.id)?s.v18407South[c.id].champion:v18406Active(s,c.id)?")
 s=rep(s,"champion:Number(t.division)===1&&v18406Active(s,t.country)?","champion:Number(t.division)===1&&v18407Active(s,t.country)?team(s,s.v18407South[t.country].champion)?.name||'-':Number(t.division)===1&&v18406Active(s,t.country)?")
 for key in ('champ','runner'):
  a=f"const {key}=div===1&&s.v18406Andes?.[c.id]?.year===s.year?"
  s=rep(s,a,f"const {key}=div===1&&s.v18407South?.[c.id]?.year===s.year?null:div===1&&s.v18406Andes?.[c.id]?.year===s.year?")
 s=rep(s,"n=v18397MovementQuota(c.id,divs[i],divs[i+1],upper.length,lower.length);links.push","n=v18407Quota(s,c.id,divs[i],divs[i+1],v18397MovementQuota(c.id,divs[i],divs[i+1],upper.length,lower.length));links.push")
 s=rep(s,"down:n?(divs[i]===1&&v18406Active(s,c.id)?","down:n?(divs[i]===1&&v18407Active(s,c.id)?v18407Order(s,c.id).slice(-n):divs[i]===1&&v18406Active(s,c.id)?")
 s=rep(s,"if(c.id==='bra')continue;let ids=s.cupProgress[c.id];","if(c.id==='bra'||c.id==='bol'&&v18407Active(s,'bol'))continue;let ids=s.cupProgress[c.id];")
 s=rep(s,"function statKey(s,m,t){return m.competition|| (m.comp==='league'?","function statKey(s,m,t){return m.v18407Key||m.competition|| (m.comp==='league'?")
 s=rep(s,"function v511LeagueOrder(s,ct){if(s.v18406Previous","function v511LeagueOrder(s,ct){if(s.v18407Previous?.[ct]?.year===s.year-1){const ids=s.teams.filter(t=>t.country===ct&&Number(t.division)===1).map(t=>t.id);return [...new Set([...s.v18407Previous[ct].order,...ids])].filter(id=>ids.includes(id));}if(s.v18406Previous")
 a="      }else if(s.v18406Previous?.[ct]?.year===s.year-1){"
 s=rep(s,a,"""      }else if(s.v18407Previous?.[ct]?.year===s.year-1){
        const prev=s.v18407Previous[ct],eligible=id=>team(s,id)?.country===ct&&Number(team(s,id)?.division)===1;
        v511FillFromOrder(direct,order,V511_LIB_DIRECT[ct],blocked);
        const picks=ct==='bol'?[prev.cup]:[prev.lib3,prev.lib4];
        v511FillFromOrder(p2,[...picks.filter(eligible),...order],V511_LIB_P2[ct]||0,blocked);
        v511FillFromOrder(p1,order,V511_LIB_P1[ct]||0,blocked);
"""+a)
 s=rep(s,"const chosen=[];for(const id of order)","const priority=s.v18407Previous?.[ct]?.year===s.year-1?s.v18407Previous[ct].sudCup:null;if(priority&&team(s,priority)?.country===ct&&Number(team(s,priority)?.division)===1)order=[priority,...order];const chosen=[];for(const id of order)")
 s=rep(s,"if(pieces[0]==='league'&&['per','ecu'].includes(pieces[1])","if(pieces[0]==='league'&&pieces[1]==='chi'&&pieces[2]==='1'&&pieces[3]==='leaguecup')return 'Chile · Copa da Liga';\n if(pieces[0]==='league'&&['per','ecu'].includes(pieces[1])")
 a="if(world.v18406Andes&&(rawStage?.fixtures||[]).some(f=>f?.v18406AN))root.v18406AndesLive=E.v18406Snapshot(world);"
 s=rep(s,a,a+"\n  if(world.v18407South&&(rawStage?.fixtures||[]).some(f=>f?.v18407SC))root.v18407SouthLive=E.v18407Snapshot(world);")
 s=rep(s,"return {v18395Record,v18406Snapshot,",ENGINE+"\n  return {v18395Record,v18407Snapshot,v18406Snapshot,")
 s=rep(s,"function v196FixtureMatches(mode,stage,f){","function v196FixtureMatches(mode,stage,f){if(f?.v18407SC){if(mode==='cup')return f.country===selectedCountry()&&f.country==='bol'&&f.v18407SC.period==='cup';if(mode==='league')return f.country===selectedCountry()&&Number(selectedDivision())===1&&f.v18407SC.period==='annual';}")
 s=rep(s,"ecu:{period:'auto',phase:'regular',round:new Map()}","ecu:{period:'auto',phase:'regular',round:new Map()},bol:{period:'auto',phase:'regular',round:new Map()},chi:{period:'auto',phase:'regular',round:new Map()}")
 s=rep(s,"function v18402Model(ct){","function v18402Model(ct){if(['bol','chi'].includes(ct)){const m=(v53Sim?.active&&state?.v18407SouthLive?.[ct]?.year===state?.year?state.v18407SouthLive:state?.v18407South)?.[ct];return m?.year===state?.year?m:null;}")
 s=rep(s,"['arg','ven','col','uru','par','per','ecu'].includes(ct)","['arg','ven','col','uru','par','per','ecu','bol','chi'].includes(ct)",2)
 s=rep(s,"function v18402Period(ct,M){","function v18402Period(ct,M){if(['bol','chi'].includes(ct)){if(ct==='bol'&&v196CompMode()==='cup')return 'cup';const p=v18402Views[ct].period;return M.periods[p]?p:'annual';}")
 s=rep(s,"meta=['per','ecu'].includes(ct)?'v18406AN':","meta=['bol','chi'].includes(ct)?'v18407SC':['per','ecu'].includes(ct)?'v18406AN':")
 s=rep(s,"(period==='annual'&&!(ct==='ecu'&&f[meta].period==='cup')||f[meta].period===period)","(period==='annual'&&!(ct==='ecu'&&f[meta].period==='cup')&&!['bol','chi'].includes(ct)||f[meta].period===period)")
 s=rep(s,"group:'2ª fase · Rodada '+p.round,repechage:'Repescagem'","group:(['bol','chi'].includes(ct)?'Fase de grupos':'2ª fase')+' · Rodada '+p.round,repechage:'Repescagem',retention:'Repescagem de permanência',title:'Desempate pelo título',qualification:'Vaga na Libertadores'")
 s=rep(s,"(ct==='ecu'?'':ct==='per'?","(['bol','chi','ecu'].includes(ct)?'':ct==='per'?")
 s=rep(s,"function v18402SplitPage(ct,M){\n if(['per','ecu'].includes(ct))",UI+"\nfunction v18402SplitPage(ct,M){\n if(['bol','chi'].includes(ct))return v18407Page(ct,M);\n if(['per','ecu'].includes(ct))")
 s=rep(s,"[data-v18406-period],[data-v18402-phase]","[data-v18406-period],[data-v18407-period],[data-v18402-phase]")
 s=rep(s,"else if(b.hasAttribute('data-v18406-period'))","else if(b.hasAttribute('data-v18407-period')){V.period=b.dataset.v18407Period;V.phase=V.period==='playoff'?'playoffs':'regular';}\n else if(b.hasAttribute('data-v18406-period'))")
 p.write_text(s,encoding='utf8');assert digest==hashlib.sha256(roster.read_bytes()).hexdigest()
 report=dict(ok=True,version='18.407.0',countries=['bol','chi'],newSeasonsOnly=True,unchangedRosterBinary=True,bolivia2026Cup=True,chile2026LeagueCup=True,chile2027Quarterfinals=True,provisionalBolivia2027=True,simulatedCatalogMembership=True)
 (root/'bolivia-chile-18407-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
