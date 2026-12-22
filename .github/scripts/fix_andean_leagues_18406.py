"""Peru and Ecuador first-tier calendars using existing catalog identities."""
from pathlib import Path
import hashlib,json,sys

def rep(s,a,b,n=1):
 if s.count(a)!=n:raise RuntimeError(f'Expected {n} anchors ({s.count(a)}): {a[:150]}')
 return s.replace(a,b,n)
ENGINE=r"""
  /* FUTBR_ANDEAN_LEAGUES_18406 */
  const V18406_COUNTS={per:18,ecu:16};
  const v18406Active=(s,ct)=>s?.v18406Andes?.[ct]?.year===Number(s?.year)&&s.v18406Andes[ct].ids.length===V18406_COUNTS[ct];
  const v18406Post=f=>!!f?.v18406AN&&!['regular','group'].includes(f.v18406AN.phase);
  function v18406Create(s){
   const all={};
   for(const [ct,n] of Object.entries(V18406_COUNTS)){
    const ids=s.teams.filter(t=>t.country===ct&&Number(t.division)===1).map(t=>t.id);
    if(ids.length!==n)continue;
    const keys=ct==='per'?['apertura','clausura','annual']:s.year===2026?['annual']:['annual','cup'];
    all[ct]={country:ct,year:Number(s.year),ids,periods:Object.fromEntries(keys.map(k=>[k,v18405NewPeriod(ids)])),groups:null,groupStats:null,groupCalendar:null,bracket:null,champion:null,runner:null,finalOrder:null};
   }
   s.v18406Andes=all;return all;
  }
  function v18406Rank(M,period='annual',ids=M.ids){
   const P=M.periods[period];return P.order&&ids.length===M.ids.length?[...P.order]:v18405Rank(ids,P.standings,P.games,M.country);
  }
  function v18406GroupRank(M,ids){return v18405Rank(ids,M.groupStats.standings,M.groupStats.games,M.country);}
  function v18406Plans(M){
   const days=(period,phase,n)=>Array.from({length:n},(_,i)=>({period,phase,round:i+1}));
   const ko=(period,phase,legs=1)=>Array.from({length:legs},(_,i)=>({period,phase,leg:i+1,legs}));
   if(M.country==='per')return [...days('apertura','regular',17),...days('clausura','regular',17),...ko('annual','sf',2),...ko('annual','final',2)];
   const reg=days('annual','regular',30);
   if(M.year===2026)return [...reg,...days('annual','group',10)];
   return [...reg.slice(0,15),...ko('cup','qf'),...ko('cup','sf'),...ko('cup','final'),...reg.slice(15),...days('annual','post',6)];
  }
  function v18406Fixture(M,p,f,i){
   return {...f,id:'AN'+M.country+M.year+'-'+p.period+'-'+p.phase+'-'+(p.round||p.leg||1)+'-'+i,country:M.country,division:1,result:null,knockout:!!f.knockout,v18406AN:{...p}};
  }
  function v18406Install(s,all){
   const days=s.schedule.filter(d=>d.type==='league'&&!d.v100CompletionRepair);
   for(const M of Object.values(all)){
    const plans=v18406Plans(M),first=roundRobin(M.ids,false),second=v18401ARReversed(first);
    if(days.length<plans.length)throw Error(M.country+': calendário insuficiente');
    for(const [i,p] of plans.entries()){
     const d=days[Math.round(i*(days.length-1)/(plans.length-1))];
     if(p.phase==='regular'){
      const games=M.country==='per'?(p.period==='apertura'?first:second)[p.round-1]:[...first,...second][p.round-1];
      d.fixtures.push(...games.map((f,j)=>v18406Fixture(M,p,f,j)));
     }else{d.v18406Plans??=[];d.v18406Plans.push({country:M.country,...p});}
    }
   }
   syncEligibility(s);
  }
  function v18406Title(s,M,k,a,b){
   const P=M.periods[k];if(P.champion)return;
   if(!a||!b||a===b)throw Error(M.country+': campeão ou vice inválido');
   P.champion=a;P.runner=b;
   const key='league:'+M.country+':1'+(k==='annual'?'':':'+(k==='cup'?'leaguecup':k));
   const label=(M.country==='per'?'Peru':'Equador')+(k==='annual'?'':k==='cup'?' · Copa da Liga':k==='apertura'?' · Apertura':' · Clausura');
   v18110RecordChampion(s,a,key,label,k==='annual'?200:150);
   const row={year:s.year,kind:'league',country:M.country,division:1,competition:key,champion:a,championName:team(s,a)?.name||a,runner:b,runnerName:team(s,b)?.name||'',scorers:v18402VenScorers(s,P.scorerStats)};
   s.v18322Champions=[row,...(s.v18322Champions||[]).filter(x=>Number(x.year)!==Number(s.year)||x.competition!==key)];
   if(k==='annual'){M.champion=a;M.runner=b;}
  }
  function v18406PerSeeds(M){
   if(M.bracket)return;
   const P=M.periods,order=v18406Rank(M),a=P.apertura.champion,b=P.clausura.champion;
   if(!a||!b||P.annual.played!==306)throw Error('Peru: fase regular incompleta');
   // The two tournament champions qualify only when among the top eight overall.
   if(a===b){M.bracket={direct:a,bye:order.find(id=>id!==a),pairs:[order.filter(id=>id!==a).slice(1,3)]};return;}
   const eligible=[a,b].filter(id=>order.indexOf(id)<8),ids=order.filter(id=>order.slice(0,2).includes(id)||eligible.includes(id));
   if(ids.length===4)M.bracket={pairs:[[ids[0],ids[3]],[ids[1],ids[2]]]};
   else if(ids.length===3){
    const duplicated=ids.find(id=>order.slice(0,2).includes(id)&&eligible.includes(id)),bye=duplicated||ids[0];
    M.bracket={bye,pairs:[ids.filter(id=>id!==bye)]};
   }else M.bracket={pairs:[],final:ids};
  }
  function v18406Groups(M){
   if(M.groups)return;
   const order=v18406Rank(M),P=M.periods.annual;
   if(P.played!==240)throw Error('Equador: fase regular incompleta');
   M.groups=M.year===2026?[order.slice(0,6),order.slice(6,10),order.slice(10)]:[order.slice(12)];
   M.groupStats={standings:copy(P.standings),games:[...P.games],played:0};
   M.groupCalendar=M.groups.map(g=>roundRobin(g,true));
   if(M.year>=2027)M.bracket={seeds:order.slice(0,12)};
  }
  function v18406Tie(M,d,p,key,a,b,i,drawSeed=false){
   if(!a||!b||a===b)throw Error(M.country+': confronto inválido '+key);
   const P=M.periods[p.period],t=P.ties[key]??={a,b,score:[0,0],results:[],winner:null};
   if(t.a!==a||t.b!==b)throw Error('Sementes inconsistentes '+key);
   const leg=p.leg||1,legs=p.legs||1,home=legs===2&&leg===1?b:a,away=home===a?b:a,ix=home===a?0:1;
   d.fixtures.push(v18406Fixture(M,{...p,leg,legs,tie:key,drawSeed},{home,away,leg,legs,neutral:false,knockout:leg===legs&&!drawSeed,aggregate:leg===2?[t.score[ix],t.score[1-ix]]:[0,0]},i));
  }
  function v18406Pairs(M,d,p,pairs,drawSeed=false){
   const order=p.period==='cup'?M.cupSeeds:v18406Rank(M);
   pairs.forEach(([a,b],i)=>{if(order.indexOf(a)>order.indexOf(b))[a,b]=[b,a];v18406Tie(M,d,p,p.phase+i,a,b,i,drawSeed);});
  }
  function v18406Winners(P,key,n){return Array.from({length:n},(_,i)=>{const t=P.ties[key+i];if(!t?.winner)throw Error('Confronto não concluído: '+key+i);return t.winner;});}
  function v18406Prepare(s){
   const d=s.schedule?.[s.day];if(!d?.v18406Plans||d.v18406Prepared)return;
   for(const p of d.v18406Plans){
    const M=s.v18406Andes?.[p.country];if(!v18406Active(s,p.country))continue;
    const P=M.periods[p.period],annual=M.periods.annual;
    if(M.country==='per'){
     v18406PerSeeds(M);const B=M.bracket;
     if(p.phase==='sf')v18406Pairs(M,d,p,B.pairs);
     else{
      if(!B.final)B.final=[...v18406Winners(P,'sf',B.pairs.length),B.bye].filter(Boolean);
      v18406Pairs(M,d,p,[B.final]);
     }
    }else if(p.period==='cup'){
     if(!M.cupSeeds){if(annual.played!==120)throw Error('Copa da Liga: 15 rodadas incompletas');M.cupSeeds=v18405Rank(M.ids,annual.standings,annual.games,M.country).slice(0,8);}
     const w=p.phase==='qf'?M.cupSeeds:p.phase==='sf'?v18406Winners(P,'qf',4):v18406Winners(P,'sf',2);
     const pairs=p.phase==='qf'?[[w[0],w[7]],[w[3],w[4]],[w[1],w[6]],[w[2],w[5]]]:w.length===4?[[w[0],w[1]],[w[2],w[3]]]:[w];
     v18406Pairs(M,d,p,pairs);
    }else{
     v18406Groups(M);
     M.groupCalendar.forEach((cal,g)=>{(cal[p.round-1]||[]).forEach((f,i)=>d.fixtures.push(v18406Fixture(M,{period:'annual',phase:'group',round:p.round,group:g},f,g*4+i)));});
     if(M.year>=2027&&p.round<=4){
      const w=M.bracket.seeds,base={period:'annual',leg:1,legs:1};
      if(p.round===1)v18406Pairs(M,d,{...base,phase:'repechage'},[[w[4],w[11]],[w[5],w[10]],[w[6],w[9]],[w[7],w[8]]],true);
      if(p.round===2){const q=v18406Winners(P,'repechage',4);v18406Pairs(M,d,{...base,phase:'qf'},[[w[0],q[3]],[w[3],q[0]],[w[1],q[2]],[w[2],q[1]]],true);}
      if(p.round===3){const q=v18406Winners(P,'qf',4);v18406Pairs(M,d,{...base,phase:'sf'},[[q[0],q[1]],[q[2],q[3]]],true);}
      if(p.round===4)v18406Pairs(M,d,{...base,phase:'final'},[v18406Winners(P,'sf',2)],true);
     }
    }
   }
   d.v18406Prepared=true;
  }
  function v18406FinishPer(s,M,t){
   const B=M.bracket,order=v18406Rank(M),loser=t.winner===t.a?t.b:t.a;
   const top=B.direct?[B.direct,t.winner,loser]:[t.winner,loser];
   const semifinalists=Object.values(M.periods.annual.ties).filter(x=>x!==t).flatMap(x=>[x.a,x.b]);
   M.finalOrder=[...new Set([...top,...order.filter(id=>semifinalists.includes(id)),...order])];
   v18406Title(s,M,'annual',top[0],top[1]);
  }
  function v18406Record(s,f,m){
   if(!f?.v18406AN||!v18406Active(s,f.country)||!f.result||f.v18406Recorded)return;
   const M=s.v18406Andes[f.country],p=f.v18406AN,P=M.periods[p.period],Y=M.periods.annual,r=f.result;
   if(m){v18401ARPhaseStats(s,f,m,P.scorerStats);if(M.country==='per'&&P!==Y)v18401ARPhaseStats(s,f,m,Y.scorerStats);}
   if(p.phase==='regular'){
    v18405Stats(P,f,r);
    if(M.country==='per'){
     v18405Stats(Y,f,r);
     if(P.played===153){P.order=v18406Rank(M,p.period);v18406Title(s,M,p.period,P.order[0],P.order[1]);}
    }
    if(Y.played===(M.country==='per'?306:240))Y.order=v18406Rank(M);
   }else if(p.phase==='group'){
    v18405Stats(M.groupStats,f,r);
    if(M.year===2026&&M.groupStats.played===72){
     M.finalOrder=M.groups.flatMap(g=>v18406GroupRank(M,g));
     v18406Title(s,M,'annual',M.finalOrder[0],M.finalOrder[1]);
    }
   }else{
    const t=P.ties[p.tie],ix=f.home===t.a?0:1;t.score[ix]+=r.home;t.score[1-ix]+=r.away;t.results.push({...r});
    if(p.leg===p.legs){
     t.winner=t.score[0]===t.score[1]?(p.drawSeed?t.a:(m?.pens?.winner||r.winner)):t.score[0]>t.score[1]?t.a:t.b;
     if(![t.a,t.b].includes(t.winner))throw Error(M.country+': confronto sem vencedor');
     r.qualifier=t.winner;r.aggregate=[...t.score];
     if(p.phase==='final'){
      const loser=t.winner===t.a?t.b:t.a;
      if(M.country==='per')v18406FinishPer(s,M,t);
      else v18406Title(s,M,p.period,t.winner,loser);
     }
    }
   }
   if(M.country==='ecu'&&M.year>=2027&&M.champion&&M.groupStats?.played===12&&!M.finalOrder){
    const order=v18406Rank(M),semis=['sf0','sf1'].flatMap(k=>[Y.ties[k].a,Y.ties[k].b]),releg=M.groups[0];
    M.finalOrder=[...new Set([M.champion,M.runner,...order.filter(id=>semis.includes(id)),...order.filter(id=>!releg.includes(id)),...v18406GroupRank(M,releg)])];
   }
   f.v18406Recorded=true;
  }
  function v18406Down(s,ct){const M=s.v18406Andes[ct];return ct==='per'?v18406Rank(M):M.finalOrder||v18406Rank(M);}
  function v18406Snapshot(s){
   return Object.fromEntries(Object.entries(s.v18406Andes||{}).map(([ct,M])=>{const {groupCalendar,...rest}=M;return [ct,{...rest,periods:Object.fromEntries(Object.entries(M.periods).map(([k,{scorerStats,...p}])=>[k,p]))}];}));
  }
  const v18406BaseSetup=setupSeason;
  setupSeason=function(s){const all=v18406Create(s),out=v18406BaseSetup(s);v18406Install(s,all);return out;};
  const v18406BasePrepare=v4_prepareStage;
  v4_prepareStage=function(s){v18406Prepare(s);return v18406BasePrepare(s);};
  const v18406BaseResult=applyIntlResult;
  applyIntlResult=function(s,f,m){
   const prior=v18406Post(f)&&v18406Active(s,f.country)?[f.home,f.away].map(id=>[team(s,id),copy(team(s,id).stats)]):null;
   const r=v18406BaseResult(s,f,m);if(prior)for(const [t,st] of prior)t.stats=st;
   v18406Record(s,f,m);return r;
  };
  const v18406BaseComplete=completeSeason;
  completeSeason=function(s){
   for(const ct of Object.keys(V18406_COUNTS))if(v18406Active(s,ct)){
    const M=s.v18406Andes[ct];if(!M.champion||!M.runner||M.finalOrder?.length!==M.ids.length)throw Error(ct+': temporada incompleta');
    s.v18406Previous??={};s.v18406Previous[ct]={year:s.year,order:M.finalOrder};
   }
   return v18406BaseComplete(s);
  };
"""
UI=r"""
/* FUTBR_ANDEAN_LEAGUES_UI_18406 */
function v18406Node(M,k,phase,index,legs){
 const t=M.periods[k].ties[phase+index],fixtures=[],ct=M.country,scope='andes:'+ct+':'+k;
 for(const [day,d] of (state.schedule||[]).entries())for(const f of d.fixtures||[])if(f.country===ct&&f.v18406AN?.period===k&&f.v18406AN?.tie===phase+index)fixtures.push({f,day});
 const a=t?.a||null,b=t?.b||null;
 for(const [i,r] of (t?.results||[]).entries())if(!fixtures.some(x=>(x.f.leg||1)===i+1)){const home=legs===2&&i===0?b:a;fixtures.push({f:{home,away:home===a?b:a,leg:i+1,legs,result:r},day:-1});}
 return {id:scope+':'+phase+index,a,b,legs,phase,index,fixtures,score:t?.results?.length?t.score:null,winner:t?.winner||null,played:t?.results?.length||0,actual:!!(a&&b&&fixtures.length&&fixtures.every(x=>x.day>=0))};
}
function v18406Board(M,k){
 const per=M.country==='per',P=M.periods[k],legs=per?2:1,scope='andes:'+M.country+':'+k;
 const n=per?(M.bracket?M.bracket.pairs.length:2):2;
 // If only one semifinal is necessary, present just the genuine matchup
 // and the direct finalist, not an invented second semifinal.
 const phases=per?[...(n?[['sf',n]]:[]),['final',1]]:[...(k==='annual'?[['repechage',4]]:[]),['qf',4],['sf',2],['final',1]];
 const stages=phases.map(([key,count])=>({key,title:key==='repechage'?'Repescagem':v222StageLabel(key),count,legs,nodes:Array.from({length:count},(_,i)=>v18406Node(M,k,key,i,legs))}));
 return {scope,title:(per?'Peru':'Equador')+' · '+M.year+(k==='cup'?' · Copa da Liga':' · 2ª fase'),champion:per&&M.bracket?.direct?null:P.champion,stages};
}
const v18406BaseBracketModel=v51BracketModel;
v51BracketModel=function(scope){
 const m=/^andes:(per|ecu):(annual|cup)$/.exec(String(scope||''));
 if(m){const M=v18402Model(m[1]);return M?.periods?.[m[2]]?v18406Board(M,m[2]):null;}
 return v18406BaseBracketModel(scope);
};
function v18406Page(ct,M){
 const V=v18402Views[ct],k=v18402Period(ct,M),P=M.periods[k],per=ct==='per',cup=k==='cup',annual=k==='annual';
 const label=x=>({apertura:'Apertura',clausura:'Clausura',annual:per?'Tabela anual':'Campeonato',cup:'Copa da Liga'}[x]),keys=Object.keys(M.periods);
 const canPlay=annual||cup,phase=!canPlay&&V.phase==='playoffs'?'regular':V.phase;
 const tabs=(keys.length>1?'<nav class="v216-mls-phase-tabs v18402-period-tabs" aria-label="Torneios">'+keys.map(x=>v18402Tab('data-v18406-period',x,label(x),x===k)).join('')+'</nav>':'')+'<nav class="v216-mls-phase-tabs" aria-label="Fases">'+(cup?[['playoffs','Chaveamento'],['results','Resultados']]:[['regular','Classificação'],...(canPlay?[['playoffs','2ª fase']]:[]),['results','Resultados']]).map(([x,l])=>v18402Tab('data-v18402-phase',x,l,(cup&&phase==='regular'?'playoffs':phase)===x)).join('')+'</nav>';
 const header='<div class="panel-head"><div class="v216-mls-head-copy"><h3>'+(per?'Peru':'Equador')+' · '+M.year+' · '+label(k)+'</h3><div class="v54-rank-note"><span>'+M.ids.length+' clubes'+(cup?' · 8 classificados':per?' · '+(annual?34:17)+' jogos por clube':' · 30 jogos na 1ª fase')+'</span>'+(P.champion?'<span>Campeão: '+teamButton(E.team(state,P.champion))+'</span>':'')+'</div></div><div class="v18402-controls">'+tabs+'</div></div>';
 const table=(ids,map,title,q,r,rank)=>v18402Table(ids,map,title,ids.length+' clubes',q,false,r,rank);
 const wrap=(body,one=false)=>'<div class="v216-mls-regular"><div class="v629-mls-grid '+(one?'v18402-one-grid':'')+'">'+body+'</div></div>';
 const group=(g,i)=>table(g,M.groupStats.standings,M.year===2026?['Hexagonal do título','Quadrangular continental','Hexagonal do descenso'][i]:'Quadrangular do descenso',i===0&&M.year===2026?2:0,i===M.groups.length-1?2:0,ids=>v18405Rank(ids,M.groupStats.standings,M.groupStats.games,M.country));
 let body;
 if(phase==='results')body=v18402Results(ct,k);
 else if(phase==='regular'&&!cup)body=wrap(table(M.ids,P.standings,annual&&per?'Tabela acumulada':'Classificação',per?(annual?2:1):M.year===2026?6:4,per&&annual?2:0,ids=>v18405Rank(ids,P.standings,P.games,ct)),true);
 else if(!per&&M.year===2026)body=M.groups?wrap(M.groups.map(group).join('')):'<div class="v216-mls-empty">Os seis primeiros disputam o título; 7º–10º, as vagas continentais; 11º–16º, a permanência. Pontos acumulados da 1ª fase.</div>';
 else{
  const model=v18406Board(M,k),repechage=!per&&!cup?'<div class="v216-mls-stage"><header><strong>Repescagem</strong></header><div class="v629-mls-grid">'+Array.from({length:4},(_,i)=>v222TieCard(v18406Node(M,k,'repechage',i,1),model.scope)).join('')+'</div></div>':'';
  let board;
  if(per&&M.bracket&&(M.bracket.direct||M.bracket.pairs.length===1)){
   board='<div class="v18402-bracket" style="--v18402-columns:2">'+model.stages.map(st=>'<section class="v216-mls-stage"><header><strong>'+st.title+'</strong></header><div class="v216-mls-stage-body">'+st.nodes.map(n=>v222TieCard(n,model.scope)).join('')+'</div></section>').join('')+'</div>';
  }else board='<div class="v18403-cup-body">'+v222ClassicBracket(model,model.scope,false,true)+'</div>';
  const direct=per&&M.bracket?.direct?'<div class="v54-rank-note"><span>Campeão pelo Apertura e Clausura: '+teamButton(E.team(state,M.bracket.direct))+' · mata-mata pelo vice-campeonato.</span></div>':'';
  body='<div class="v18403-bracket-scroll">'+direct+repechage+board+(!per&&!cup&&M.groups?wrap(M.groups.map(group).join(''),true):'')+'</div>';
 }
 return '<section class="panel v54-standings-panel v216-mls-panel v18402-split-panel" data-v18402-country="'+ct+'">'+header+body+'</section>';
}
"""

def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8');roster=root/'src/assets/data/rosters.v310.bin';digest=hashlib.sha256(roster.read_bytes()).hexdigest()
 s=rep(s,"rounds=Number(div)===1&&v18405Active(s,c.id)?","rounds=Number(div)===1&&v18406Active(s,c.id)?Array.from({length:44},()=>[]):Number(div)===1&&v18405Active(s,c.id)?")
 s=rep(s,"(v18405Active(s,'uru')||v18405Active(s,'par'))?44:0);","(v18405Active(s,'uru')||v18405Active(s,'par')||v18406Active(s,'per')||v18406Active(s,'ecu'))?44:0);")
 s=rep(s,"function v100CoreSkipLeague(ct,div,ids,s){return ","function v100CoreSkipLeague(ct,div,ids,s){return (div===1&&v18406Active(s,ct))||")
 s=rep(s,"if(!f?.result||v18405Post(f)||","if(!f?.result||v18406Post(f)||v18405Post(f)||")
 s=rep(s,"if(!ct||div<1||div>4||(div===1&&v18405Active(s,ct))","if(!ct||div<1||div>4||(div===1&&v18406Active(s,ct))||(div===1&&v18405Active(s,ct))")
 s=rep(s,"const champion=Number(div)===1&&v18405Active(s,c.id)?","const champion=Number(div)===1&&v18406Active(s,c.id)?null:Number(div)===1&&v18405Active(s,c.id)?",2)
 s=rep(s,"let winner=Number(div)===1&&v18405Active(s,c.id)?","let winner=Number(div)===1&&v18406Active(s,c.id)?null:Number(div)===1&&v18405Active(s,c.id)?")
 s=rep(s,"champion:v18405Active(s,c.id)?","champion:v18406Active(s,c.id)?s.v18406Andes[c.id].champion:v18405Active(s,c.id)?")
 s=rep(s,"champion:Number(t.division)===1&&v18405Active(s,t.country)?","champion:Number(t.division)===1&&v18406Active(s,t.country)?team(s,s.v18406Andes[t.country].champion)?.name||'-':Number(t.division)===1&&v18405Active(s,t.country)?")
 for key in ('champ','runner'):
  a=f"const {key}=div===1&&s.v18405RP?.[c.id]?.year===s.year?"
  s=rep(s,a,f"const {key}=div===1&&s.v18406Andes?.[c.id]?.year===s.year?null:div===1&&s.v18405RP?.[c.id]?.year===s.year?")
 s=rep(s,"down:n?(divs[i]===1&&v18405Active(s,c.id)?","down:n?(divs[i]===1&&v18406Active(s,c.id)?v18406Down(s,c.id).slice(-n):divs[i]===1&&v18405Active(s,c.id)?")
 s=rep(s,"function v511LeagueOrder(s,ct){if(s.v18405Previous","function v511LeagueOrder(s,ct){if(s.v18406Previous?.[ct]?.year===s.year-1){const ids=s.teams.filter(t=>t.country===ct&&Number(t.division)===1).map(t=>t.id);return [...new Set([...s.v18406Previous[ct].order,...ids])].filter(id=>ids.includes(id));}if(s.v18405Previous")
 a="      }else if(s.v18405Previous?.[ct]?.year===s.year-1){"
 s=rep(s,a,"""      }else if(s.v18406Previous?.[ct]?.year===s.year-1){
        v511FillFromOrder(direct,order,V511_LIB_DIRECT[ct],blocked);
        v511FillFromOrder(p2,order,V511_LIB_P2[ct]||0,blocked);
        const cup=v511PrevWorld(s,ct),choices=ct==='ecu'?[cup?.cup,cup?.cupRunner].filter(id=>team(s,id)?.country===ct&&Number(team(s,id)?.division)===1):[];
        v511FillFromOrder(p1,[...choices,...order],V511_LIB_P1[ct]||0,blocked);
"""+a)
 s=rep(s,"if(pieces[0]==='league'&&['uru','par'].includes(pieces[1])","if(pieces[0]==='league'&&['per','ecu'].includes(pieces[1])&&pieces[2]==='1'&&pieces[3])return v18322CountryLabel(pieces[1])+' · '+({apertura:'Apertura',clausura:'Clausura',leaguecup:'Copa da Liga'}[pieces[3]]||pieces[3]);\n if(pieces[0]==='league'&&['uru','par'].includes(pieces[1])")
 a="if(world.v18405RP&&(rawStage?.fixtures||[]).some(f=>f?.v18405RP))root.v18405RPLive=E.v18405Snapshot(world);"
 s=rep(s,a,a+"\n  if(world.v18406Andes&&(rawStage?.fixtures||[]).some(f=>f?.v18406AN))root.v18406AndesLive=E.v18406Snapshot(world);")
 s=rep(s,"return {v18395Record,v18405Snapshot,",ENGINE+"\n  return {v18395Record,v18406Snapshot,v18405Snapshot,")
 s=rep(s,"par:{period:'auto',phase:'regular',round:new Map()}","par:{period:'auto',phase:'regular',round:new Map()},per:{period:'auto',phase:'regular',round:new Map()},ecu:{period:'auto',phase:'regular',round:new Map()}")
 s=rep(s,"function v18402Model(ct){","function v18402Model(ct){if(['per','ecu'].includes(ct)){const m=(v53Sim?.active&&state?.v18406AndesLive?.[ct]?.year===state?.year?state.v18406AndesLive:state?.v18406Andes)?.[ct];return m?.year===state?.year?m:null;}")
 s=rep(s,"['arg','ven','col','uru','par'].includes(ct)","['arg','ven','col','uru','par','per','ecu'].includes(ct)",2)
 s=rep(s,"function v18402Period(ct,M){","function v18402Period(ct,M){if(['per','ecu'].includes(ct)){const p=v18402Views[ct].period;return M.periods[p]?p:ct==='ecu'?'annual':M.periods.apertura.champion?'clausura':'apertura';}")
 s=rep(s,"meta=ct==='arg'?'v18401AR':ct==='col'?'v18404COL':['uru','par'].includes(ct)?'v18405RP':'v18402VEN',rows=[]","meta=['per','ecu'].includes(ct)?'v18406AN':ct==='arg'?'v18401AR':ct==='col'?'v18404COL':['uru','par'].includes(ct)?'v18405RP':'v18402VEN',rows=[]")
 s=rep(s,"(period==='annual'||f[meta].period===period)","(period==='annual'&&!(ct==='ecu'&&f[meta].period==='cup')||f[meta].period===period)")
 s=rep(s,"absolute:'Final absoluta',tie:'Desempate',semi:'Semifinal'","absolute:'Final absoluta',tie:'Desempate',semi:'Semifinal',group:'2ª fase · Rodada '+p.round,repechage:'Repescagem'")
 # Results headers retain existing countries' labels.
 s=rep(s,"(['uru','par'].includes(ct)?(p.period==='short'","(ct==='ecu'?'':ct==='per'?(p.period==='annual'?'Mata-mata · ':p.period==='apertura'?'Apertura · ':'Clausura · '):['uru','par'].includes(ct)?(p.period==='short'")
 s=rep(s,"function v18402SplitPage(ct,M){\n if(['uru','par'].includes(ct))",UI+"\nfunction v18402SplitPage(ct,M){\n if(['per','ecu'].includes(ct))return v18406Page(ct,M);\n if(['uru','par'].includes(ct))")
 s=rep(s,"[data-v18405-period],[data-v18402-phase]","[data-v18405-period],[data-v18406-period],[data-v18402-phase]")
 s=rep(s,"else if(b.hasAttribute('data-v18405-period'))","else if(b.hasAttribute('data-v18406-period')){V.period=b.dataset.v18406Period;V.phase=V.period==='cup'?'playoffs':'regular';}\n else if(b.hasAttribute('data-v18405-period'))")
 p.write_text(s,encoding='utf8');assert digest==hashlib.sha256(roster.read_bytes()).hexdigest()
 report=dict(ok=True,version='18.406.0',countries=['per','ecu'],newSeasonsOnly=True,unchangedRosterBinary=True,peru2026Rules=True,ecuador2026Groups=True,ecuador2027Playoffs=True,provisionalFutureRules=True)
 (root/'andean-leagues-18406-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
