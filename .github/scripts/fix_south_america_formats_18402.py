"""Argentina competition UI + Venezuela split-season engine. Existing calendars retained."""
from pathlib import Path
import sys,json,hashlib,re
def replace(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f'Expected one anchor, found {s.count(a)}: {a[:180]}')
    return s.replace(a,b,1)
ENGINE=r"""
  /* FUTBR_VENEZUELA_TOURNAMENTS_18402 */
  const V18402_VEN_PERIODS=['apertura','clausura'];
  const v18402VenActive=s=>s?.v18402Ven?.year===Number(s?.year)&&s?.v18402Ven?.ids?.length===14;
  const v18402VenPost=f=>!!f?.v18402VEN&&f.v18402VEN.phase!=='regular';
  function v18402VenCreate(s){
    const ids=s.teams.filter(t=>t.country==='ven'&&Number(t.division)===1).map(t=>t.id);
    if(ids.length!==14){delete s.v18402Ven;return null;}
    const M={year:Number(s.year),ids,format:Number(s.year)<=2026?'quadrangular':'knockout',periods:{},champion:null,runnerUp:null};
    for(const k of V18402_VEN_PERIODS)M.periods[k]={standings:v661StatMap(ids),regularPlayed:0,groups:null,groupStats:null,ties:{},scorerStats:{},champion:null,runnerUp:null};
    s.v18402Ven=M;return M;
  }
  function v18402VenInstall(s,M){
    if(!M)return;
    const days=s.schedule.filter(d=>d.type==='league'&&!d.v100CompletionRepair),quad=M.format==='quadrangular',size=quad?20:19,total=2*size+2;
    if(days.length<total)throw Error('Venezuela: calendário sem datas suficientes.');
    const slots=Array.from({length:total},(_,i)=>Math.round(i*(days.length-1)/(total-1)));
    const first=roundRobin(M.ids,false),regular=[first,v18401ARReversed(first)];
    for(const [pi,period] of V18402_VEN_PERIODS.entries()){
      regular[pi].forEach((games,r)=>games.forEach((f,i)=>days[slots[pi*size+r]].fixtures.push({...f,id:'VEN'+s.year+'-'+period+'-R'+(r+1)+'-'+i,country:'ven',division:1,knockout:false,result:null,v18402VEN:{period,phase:'regular',round:r+1}})));
      const plans=quad?[...Array.from({length:6},(_,i)=>({phase:'quad',round:i+1})),{phase:'final',leg:1,legs:1}]:['qf','sf','final'].flatMap(phase=>[1,2].map(leg=>({phase,leg,legs:2})));
      plans.forEach((plan,i)=>days[slots[pi*size+13+i]].v18402VENPlan={period,...plan});
    }
    [1,2].forEach((leg,i)=>days[slots[2*size+i]].v18402VENPlan={period:'absolute',phase:'absolute',leg,legs:2});
    syncEligibility(s);
  }
  function v18402VenOrder(ids,map){
    return [...ids].sort((a,b)=>{const A=map[a]||freshStats(),B=map[b]||freshStats();return B.pts-A.pts||B.w-A.w||(B.gf-B.ga)-(A.gf-A.ga)||B.gf-A.gf||String(a).localeCompare(String(b));});
  }
  function v18402VenAnnual(s){return v18402VenOrder(s.v18402Ven.ids,Object.fromEntries(s.v18402Ven.ids.map(id=>[id,team(s,id).stats])));}
  function v18402VenQualified(M,P){
    if(P.regularPlayed!==91)throw Error('Venezuela: fase regular incompleta.');
    return v18402VenOrder(M.ids,P.standings).slice(0,8);
  }
  function v18402VenGroupSetup(s,M,P){
    if(P.groups)return;const q=v18402VenQualified(M,P);
    const A=[q[0]],B=[q[1]];
    // Heads of series, then one club from each of the three adjacent pots.
    // A deterministic seeded draw survives save/reload without replaying RNG.
    for(let i=2;i<8;i+=2){const swap=v18395Hash(s.year+'|'+q[i]+'|'+q[i+1])%2;A.push(q[i+swap]);B.push(q[i+1-swap]);}
    P.groups=[A,B];P.groupStats=v661StatMap(q);
  }
  function v18402VenTies(s,M,P,phase){
    const absolute=phase==='absolute';if(absolute&&M.absolute)return [M.absolute];if(!absolute&&P.ties[phase])return P.ties[phase];
    let pairs=[],rank;
    if(absolute){
      const A=M.periods.apertura,C=M.periods.clausura;if(!A.champion||!C.champion)throw Error('Venezuela: torneos não concluídos.');
      if(A.champion===C.champion){v18402VenAbsoluteChampion(s,M,A.champion,v18402VenAnnual(s).find(id=>[A.runnerUp,C.runnerUp].includes(id)));return [];}
      pairs=[[A.champion,C.champion]];rank=v18402VenAnnual(s);
    }else{
      rank=v18402VenOrder(M.ids,P.standings);
      if(phase==='qf'){const q=v18402VenQualified(M,P);pairs=[[q[0],q[7]],[q[3],q[4]],[q[1],q[6]],[q[2],q[5]]];}
      else if(phase==='final'&&M.format==='quadrangular'){
        if(!P.groups||P.groups.flat().some(id=>P.groupStats[id].p!==6))throw Error('Venezuela: quadrangulares incompletos.');
        pairs=[P.groups.map(g=>v18402VenOrder(g,P.groupStats)[0])];
      }else{
        const prev=P.ties[phase==='sf'?'qf':'sf']||[],w=prev.map(t=>t.winner);if(w.length!==(phase==='sf'?4:2)||w.some(x=>!x))throw Error('Venezuela: mata-mata anterior incompleto.');
        pairs=phase==='sf'?[[w[0],w[1]],[w[2],w[3]]]:[[w[0],w[1]]];
      }
    }
    const ties=pairs.map(([a,b])=>{if(rank.indexOf(b)<rank.indexOf(a))[a,b]=[b,a];return {a,b,score:[0,0],results:[],winner:null};});
    if(absolute)M.absolute=ties[0];else P.ties[phase]=ties;return ties;
  }
  function v18402VenPrepare(s){
    const d=s.schedule?.[s.day],plan=d?.v18402VENPlan;if(!v18402VenActive(s)||!plan||d.v18402VENPrepared)return;
    const M=s.v18402Ven,P=M.periods[plan.period];
    if(plan.phase==='quad'){
      v18402VenGroupSetup(s,M,P);
      P.groups.forEach((g,gi)=>{const games=roundRobin(g,true)[plan.round-1];games.forEach((f,i)=>d.fixtures.push({...f,id:'VEN'+s.year+'-'+plan.period+'-G'+gi+'-'+plan.round+'-'+i,country:'ven',division:1,knockout:false,result:null,v18402VEN:{...plan,group:gi}}));});
    }else{
      const ties=v18402VenTies(s,M,P,plan.phase);
      ties.forEach((t,i)=>{const home=plan.legs===1||plan.leg===2?t.a:t.b,away=home===t.a?t.b:t.a,ix=home===t.a?0:1;
        d.fixtures.push({id:'VEN'+s.year+'-'+plan.period+'-'+plan.phase+'-'+i+'-L'+plan.leg,home,away,country:'ven',division:1,leg:plan.leg,legs:plan.legs,knockout:plan.leg===plan.legs,aggregate:plan.leg===2?[t.score[ix],t.score[1-ix]]:[0,0],result:null,v18402VEN:{...plan,tie:i}});
      });
    }
    d.v18402VENPrepared=true;
  }
  function v18402VenScorers(s,bucket){
    const rows=Object.values(bucket||{}).filter(x=>Number(x.goals)>0),max=rows.reduce((a,x)=>Math.max(a,Number(x.goals)),0);
    return rows.filter(x=>Number(x.goals)===max).map(x=>{const club=Object.entries(x.byClub||{}).sort((a,b)=>Number(b[1].goals)-Number(a[1].goals))[0]?.[0]||Object.keys(x.clubs||{})[0]||x.club||null;return {id:String(x.id),name:x.name,goals:max,club,clubName:x.clubs?.[club]||team(s,club)?.name||''};});
  }
  function v18402VenArchive(s,key,champ,runner,label,bucket){
    if(!champ)return;
    v18110RecordChampion(s,champ,key,label,key==='league:ven:1'?200:150);
    const row={year:s.year,kind:'league',country:'ven',division:1,competition:key,champion:champ,championName:team(s,champ)?.name||champ,runner,runnerName:team(s,runner)?.name||'',scorers:v18402VenScorers(s,bucket)};
    s.v18322Champions=[row,...(s.v18322Champions||[]).filter(x=>Number(x.year)!==Number(s.year)||x.competition!==key)];
  }
  function v18402VenAbsoluteChampion(s,M,champ,runner){
    if(M.champion)return;M.champion=champ;M.runnerUp=runner;
    v18402VenArchive(s,'league:ven:1',champ,runner,'Venezuela · Campeão absoluto',s.competitionStats?.['league:ven:1']);
  }
  function v18402VenRecord(s,f,m){
    if(!v18402VenActive(s)||!f?.v18402VEN||!f.result||f.v18402VENRecorded)return;
    const M=s.v18402Ven,meta=f.v18402VEN,P=M.periods[meta.period],r=f.result;
    if(P&&m)v18401ARPhaseStats(s,f,m,P.scorerStats);
    if(meta.phase==='regular'){
      v661RecordStat(P.standings,f.home,r.home,r.away);v661RecordStat(P.standings,f.away,r.away,r.home);P.regularPlayed++;
    }else if(meta.phase==='quad'){
      v661RecordStat(P.groupStats,f.home,r.home,r.away);v661RecordStat(P.groupStats,f.away,r.away,r.home);
    }else{
      const t=meta.phase==='absolute'?M.absolute:P.ties[meta.phase]?.[meta.tie];if(!t)throw Error('Venezuela: confronto ausente.');
      const ix=f.home===t.a?0:1;t.score[ix]+=r.home;t.score[1-ix]+=r.away;t.results.push({home:f.home,away:f.away,...r});
      if(meta.leg===meta.legs){
        t.winner=t.score[0]===t.score[1]?(m?.pens?.winner||r.winner):t.score[0]>t.score[1]?t.a:t.b;
        if(![t.a,t.b].includes(t.winner))throw Error('Venezuela: confronto sem vencedor.');
        r.qualifier=t.winner;r.aggregate=[...t.score];const runner=t.winner===t.a?t.b:t.a;
        if(meta.phase==='absolute')v18402VenAbsoluteChampion(s,M,t.winner,runner);
        else if(meta.phase==='final'){
          P.champion=t.winner;P.runnerUp=runner;v18402VenArchive(s,'league:ven:1:'+meta.period,t.winner,runner,'Venezuela · '+(meta.period==='apertura'?'Apertura':'Clausura'),P.scorerStats);
          if(meta.period==='clausura'&&M.periods.apertura.champion===P.champion)v18402VenAbsoluteChampion(s,M,P.champion,v18402VenAnnual(s).find(id=>[M.periods.apertura.runnerUp,P.runnerUp].includes(id)));
        }
      }
    }
    f.v18402VENRecorded=true;
  }
  function v18402VenLiveSnapshot(s){
    const M=s?.v18402Ven;if(!M)return null;
    return {...M,periods:Object.fromEntries(Object.entries(M.periods).map(([k,{scorerStats,...p}])=>[k,p]))};
  }
  const v18402VenBaseTable=table;
  table=function(s,c=human(s).country,div=human(s).division){
    if(c==='ven'&&Number(div)===1&&v18402VenActive(s))return v18402VenAnnual(s).map(id=>team(s,id));
    return v18402VenBaseTable(s,c,div);
  };
  const v18402VenBaseSetup=setupSeason;
  setupSeason=function(s){const M=v18402VenCreate(s);const out=v18402VenBaseSetup(s);v18402VenInstall(s,M);return out;};
  const v18402VenBasePrepare=v4_prepareStage;
  v4_prepareStage=function(s){v18402VenPrepare(s);return v18402VenBasePrepare(s);};
  const v18402VenBaseResult=applyIntlResult;
  applyIntlResult=function(s,f,m){
    const special=v18402VenActive(s)&&v18402VenPost(f),prior=special?[f.home,f.away].map(id=>[team(s,id),copy(team(s,id).stats)]):null;
    const r=v18402VenBaseResult(s,f,m);if(prior)for(const [t,st] of prior)t.stats=st;
    if(v18402VenActive(s)&&f.v18402VEN)v18402VenRecord(s,f,m);return r;
  };
  const v18402VenBaseComplete=completeSeason;
  completeSeason=function(s){
    if(v18402VenActive(s)){
      const M=s.v18402Ven;
      if(!M.champion||V18402_VEN_PERIODS.some(k=>!M.periods[k].champion||M.periods[k].regularPlayed!==91))throw Error('Venezuela: temporada ainda não concluída.');
      s.v18402VenPrevious={year:s.year,champion:M.champion,finalists:[...new Set(V18402_VEN_PERIODS.flatMap(k=>[M.periods[k].champion,M.periods[k].runnerUp]))]};
    }
    return v18402VenBaseComplete(s);
  };
"""
UI=r"""
/* FUTBR_SPLIT_LEAGUES_UI_18402 */
let v18401ARView='auto';
const v18402Views={arg:{phase:'regular',round:new Map()},ven:{period:'auto',phase:'regular',round:new Map()}};
const v18401ARPreviousLeagueTable=v54LeagueTable;
function v18402Model(ct){
 const k=ct==='arg'?'v18401Arg':'v18402Ven',live=state?.[k+'Live'];
 const m=v53Sim?.active&&live?.year===state?.year?live:state?.[k];
 return m?.year===state?.year?m:null;
}
function v18402IsSplitLeague(){if(!state)return false;const ct=selectedCountry();return v196CompMode()==='league'&&Number(selectedDivision())===1&&['arg','ven'].includes(ct)&&!!v18402Model(ct);}
function v18402Period(ct,M){const p=ct==='arg'?v18401ARView:v18402Views.ven.period;return p==='auto'?(M.periods.apertura.champion?'clausura':'apertura'):p;}
function v18402Tab(attr,value,label,active){return '<button type="button" class="'+(active?'active':'')+'" '+attr+'="'+value+'" aria-pressed="'+active+'">'+label+'</button>';}
function v18402Sort(ids,map,ven=false){
 return ids.slice().sort((a,b)=>{const A=map[a]||{},B=map[b]||{};return (B.pts||0)-(A.pts||0)||(ven?((B.w||0)-(A.w||0)):0)||((B.gf||0)-(B.ga||0))-((A.gf||0)-(A.ga||0))||(B.gf||0)-(A.gf||0)||String(a).localeCompare(String(b));});
}
function v18402Table(ids,map,title,subtitle,qualify=0,ven=false,relegate=0){
 const rows=v18402Sort(ids,map,ven);
 return '<div class="v629-mls-conf"><div class="v629-mls-conf-head"><strong>'+esc(title)+'</strong><span>'+esc(subtitle)+'</span></div><div class="v629-mls-conf-scroll"><table class="v54-standings-table v629-mls-table"><thead><tr><th>#</th><th>Clube</th>'+['PTS','J','V','E','D','GP','GC','SG'].map(x=>'<th class="number">'+x+'</th>').join('')+'<th class="v678-form-head">Últ. 5</th></tr></thead><tbody>'+rows.map((id,i)=>{const t=E.team(state,id),x=map[id]||{},cls=(state.userEmployed&&id===state.user?'is-user ':'')+(i<qualify?'v629-mls-direct ':'')+(relegate&&i>=rows.length-relegate?'v663-zone-relegate':'');return '<tr class="'+cls+'"><td>'+(i+1)+'</td><td><span class="flex v247-standing-club-box" style="'+v514ClubStyle(t)+'">'+badge(t,'small')+teamButton(t)+'</span></td>'+[x.pts,x.p,x.w,x.d,x.l,x.gf,x.ga,(x.gf||0)-(x.ga||0)].map((v,j)=>'<td class="number '+(j===0?'strong green':'')+'">'+(v||0)+'</td>').join('')+'<td class="v678-form-cell">'+v663RecentFormHTML(x)+'</td></tr>';}).join('')+'</tbody></table></div></div>';
}
function v18402TieCard(t){
 const a=t.a||t.home,b=t.b||t.away,ta=E.team(state,a),tb=E.team(state,b),sc=t.result?[t.result.home,t.result.away]:t.results?.length?t.score:null,pens=t.result?.pens||t.results?.at(-1)?.pens;
 return '<article class="v216-mls-tie"><div class="v216-mls-tie-label">'+(t.results?'Agregado':'Jogo único')+' · '+(sc?sc[0]+' × '+sc[1]:'A disputar')+(pens?' (pên. '+pens.join(' × ')+')':'')+'</div>'+[[a,ta,0],[b,tb,1]].map(([id,team,i])=>'<div class="v216-mls-team '+(id===t.winner?'winner':'')+'">'+badge(team,'small')+teamButton(team)+'<span class="v216-mls-score">'+(sc?sc[i]:'–')+'</span></div>').join('')+(t.results||[]).map((r,i)=>'<div class="tiny muted v18402-leg">'+(i+1)+'º jogo: '+esc(E.team(state,r.home)?.short||'')+' '+r.home+' × '+r.away+'</div>').join('')+'</article>';
}
function v18402Stage(name,ties){
 return '<section class="v216-mls-stage"><header><strong>'+name+'</strong><span>'+ties.length+' confronto(s)</span></header><div class="v216-mls-stage-body">'+(ties.length?ties.map(v18402TieCard).join(''):'<div class="v216-mls-empty">Aguardando os classificados.</div>')+'</div></section>';
}
function v18402Results(ct,period){
 const M=v18402Model(ct),V=v18402Views[ct],meta=ct==='arg'?'v18401AR':'v18402VEN',rows=[];
 for(const [i,d] of (state.schedule||[]).entries()){const fixtures=(d.fixtures||[]).filter(f=>!!f[meta]&&(period==='annual'||f[meta].period===period));if(fixtures.length)rows.push({i,fixtures,meta:fixtures[0][meta]});}
 if(!rows.length)return '<div class="v216-mls-empty">Aguardando partidas.</div>';
 const key=M.year+'|'+period;let n=V.round.get(key);if(n==null){n=rows.findLastIndex(x=>x.fixtures.some(f=>!!f.result));if(n<0)n=0;}n=Math.max(0,Math.min(rows.length-1,n));V.round.set(key,n);
 const row=rows[n],p=row.meta,phase={regular:'Rodada '+p.round,quad:'Quadrangular · Rodada '+p.round,r16:'Oitavas de final',qf:'Quartas de final',sf:'Semifinais',final:'Final',absolute:'Final absoluta'}[p.phase]||p.phase;
 return '<div class="v18402-results"><div class="v196-comp-round-nav"><button class="btn small ghost" data-v18402-result-step="-1" '+(n===0?'disabled':'')+' aria-label="Rodada anterior">‹</button><div><span>Resultados por rodada</span><strong>'+esc((period==='annual'&&p.period!=='absolute'?(p.period==='apertura'?'Apertura · ':'Clausura · '):'')+phase+(p.legs===2?' · '+p.leg+'º jogo':''))+'</strong><small>'+row.fixtures.filter(f=>!!f.result).length+' de '+row.fixtures.length+' partidas concluídas</small></div><button class="btn small ghost" data-v18402-result-step="1" '+(n===rows.length-1?'disabled':'')+' aria-label="Próxima rodada">›</button></div><div class="v18402-results-scroll">'+row.fixtures.map(f=>v196CompetitionResultCard(f,row.i)).join('')+'</div></div>';
}
function v18402SplitPage(ct,M){
 const ven=ct==='ven',ids=ven?M.ids:M.participants,period=v18402Period(ct,M),P=M.periods[period],annual=period==='annual',V=v18402Views[ct],phase=annual&&V.phase==='playoffs'?'regular':V.phase;
 const reg=ven?13:M.regularRounds,groups=ven?[ids]:M.groups,title=ven?'Venezuela / Liga FUTVE':'Argentina',label={apertura:'Apertura',clausura:'Clausura',annual:'Tabela anual'}[period];
 const champ=annual?(ven?M.champion:M.annualChampion):P.champion;
 const tabs='<nav class="v216-mls-phase-tabs v18402-period-tabs" aria-label="Torneios">'+['apertura','clausura','annual'].map(k=>v18402Tab(ven?'data-v18402-ven-period':'data-v18401-ar',k,{apertura:'Apertura',clausura:'Clausura',annual:'Tabela anual'}[k],period===k)).join('')+'</nav><nav class="v216-mls-phase-tabs" aria-label="Fases da competição">'+[['regular','Classificação'],...(!annual?[['playoffs','2ª fase']]:[]),['results','Resultados']].map(([k,l])=>v18402Tab('data-v18402-phase',k,l,phase===k)).join('')+'</nav>';
 const header='<div class="panel-head"><div class="v216-mls-head-copy"><h3>'+title+' · '+M.year+' · '+label+'</h3><div class="v54-rank-note"><span>'+ids.length+' clubes · '+(annual?reg*2:reg)+' jogos por clube</span>'+(!annual?'<span class="v629-direct-key">'+(ven?'1º–8º':groups.length===2?'1º–8º de cada zona':'1º–16º')+': 2ª fase</span>':'')+(champ?'<span>Campeão'+(!annual?' do '+label:'')+': '+teamButton(E.team(state,champ))+'</span>':'')+'</div></div><div class="v18402-controls">'+tabs+'</div></div>';
 let content='';
 if(phase==='results')content=v18402Results(ct,period);
 else if(phase==='regular'){
   const map=annual?Object.fromEntries(ids.map(id=>[id,E.team(state,id).stats])):P.standings,gs=annual?[ids]:groups;
   content='<div class="v216-mls-regular"><div class="v629-mls-grid '+(gs.length===1?'v18402-one-grid':'')+'">'+gs.map((g,i)=>v18402Table(g,map,annual?'Tabela acumulada':gs.length===2?'Zona '+String.fromCharCode(65+i):'Classificação',g.length+' clubes · '+(annual?reg*2:reg)+' jogos por clube',annual?0:ven?8:gs.length===2?8:16,ven,annual?(ven?1:2):0)).join('')+'</div></div>';
 }else{
    const stages=ven?(M.format==='quadrangular'?[['final','Final do '+label]]:[['qf','Quartas de final'],['sf','Semifinais'],['final','Final do '+label]]):[['r16','Oitavas de final'],['qf','Quartas de final'],['sf','Semifinais'],['final','Final']];
    const quad=ven&&M.format==='quadrangular'?(P.groups?'<div class="v629-mls-grid v18402-quad-grid">'+P.groups.map((g,i)=>v18402Table(g,P.groupStats,'Quadrangular '+String.fromCharCode(65+i),'4 clubes · 6 jogos',1,true)).join('')+'</div>':'<div class="v216-mls-empty">Os oito primeiros avançam aos dois quadrangulares.</div>'):'';
    const absolute=ven&&period==='clausura'?(M.champion&&!M.absolute?'<section class="v216-mls-stage"><header><strong>Campeão absoluto</strong></header><div class="v216-mls-stage-body">'+teamButton(E.team(state,M.champion))+'<span class="tiny muted">Vencedor dos dois torneios · sem final adicional</span></div></section>':v18402Stage('Final absoluta',M.absolute?[M.absolute]:[])):'';
    content='<div class="v216-mls-playoffs">'+quad+'<div class="v18402-bracket" style="--v18402-columns:'+Math.min(4,stages.length+(absolute?1:0))+'">'+stages.map(([k,n])=>v18402Stage(n,P.ties[k]||[])).join('')+absolute+'</div></div>';
 }
 return '<section class="panel v54-standings-panel v216-mls-panel v18402-split-panel" data-v18402-country="'+ct+'">'+header+content+'</section>';
}
function v18401ARPage(M){return v18402SplitPage('arg',M);}
v54LeagueTable=function(){const ct=selectedCountry();if(Number(selectedDivision())===1&&['arg','ven'].includes(ct)){const M=v18402Model(ct);if(M)return v18402SplitPage(ct,M);}return v18401ARPreviousLeagueTable();};
document.addEventListener('click',e=>{
 const b=e.target.closest?.('[data-v18401-ar],[data-v18402-ven-period],[data-v18402-phase],[data-v18402-result-step]');if(!b)return;
 const ct=selectedCountry(),V=v18402Views[ct];if(!V)return;
 if(b.hasAttribute('data-v18401-ar')){v18401ARView=b.dataset.v18401Ar;V.phase='regular';}
 else if(b.hasAttribute('data-v18402-ven-period')){V.period=b.dataset.v18402VenPeriod;V.phase='regular';}
 else if(b.hasAttribute('data-v18402-phase'))V.phase=b.dataset.v18402Phase;
 else{const M=v18402Model(ct),key=M.year+'|'+v18402Period(ct,M);V.round.set(key,(V.round.get(key)||0)+Number(b.dataset.v18402ResultStep));}
 render();
},true);
"""
# Same MLS layout, with flexible header and bracket columns rather than a tall stacked grid.
CSS=r"""
<style id="futbr-split-18402">
.v18402-split-panel{display:flex!important;flex-direction:column!important;flex:1 1 auto!important;min-height:0!important;overflow:hidden!important}
.v18402-split-panel>.panel-head{flex:0 0 auto!important;min-height:44px!important;align-items:center!important;display:flex!important;gap:8px!important;flex-wrap:wrap!important}
.v18402-controls{display:flex;flex-wrap:wrap;gap:7px;flex:0 0 auto;align-items:center}
.v18402-split-panel .v216-mls-phase-tabs{display:flex;gap:3px;border:1px solid var(--line);border-radius:999px;padding:2px}
.v18402-split-panel .v216-mls-phase-tabs button{border:0;border-radius:999px;padding:5px 12px;background:transparent;color:var(--muted);cursor:pointer;white-space:nowrap;font-size:10px;font-weight:800}
.v18402-split-panel .v216-mls-phase-tabs button.active{background:var(--accent);color:var(--on-accent,#081018)}
.v18402-split-panel .v216-mls-regular{display:flex!important;flex:1 1 auto!important;min-height:0!important;overflow:hidden!important}
.v18402-split-panel .v629-mls-grid{width:100%;min-height:0!important;flex:1 1 auto!important;padding:0 7px 7px}
.v18402-split-panel .v18402-one-grid{grid-template-columns:minmax(0,1fr)!important}
.v18402-split-panel .v629-mls-conf{min-height:0!important}
.v18402-split-panel .v629-mls-conf-scroll{min-height:0!important;overflow-y:auto!important}
.v18402-split-panel .v216-mls-playoffs{flex:1 1 auto!important;min-height:0!important;overflow:auto!important;padding:8px}
.v18402-bracket{display:grid;grid-template-columns:repeat(var(--v18402-columns),minmax(200px,1fr));gap:8px;align-items:start;min-width:0}
.v18402-quad-grid{min-height:250px!important;padding-bottom:8px!important}
.v18402-results{display:flex;flex-direction:column;min-height:0;flex:1 1 auto;overflow:hidden}
.v18402-results-scroll{display:flex;flex-direction:column;gap:5px;min-height:0;overflow:auto;padding:8px}
.v18402-leg{padding:3px 5px;border-top:1px solid var(--line)}
@media(max-width:900px){.v18402-controls{width:100%}.v18402-split-panel .v629-mls-grid{overflow-y:auto!important}.v18402-split-panel .v629-mls-conf{min-height:280px!important}.v18402-bracket{min-width:calc(var(--v18402-columns)*210px)}}
</style>
"""
def main():
 root=Path(sys.argv[1]).resolve();p=root/'src/index.html';s=p.read_text(encoding='utf8')
 before=hashlib.sha256((root/'src/assets/data/rosters.v310.bin').read_bytes()).hexdigest()
 a=s.index('/* FUTBR_ARGENTINA_TOURNAMENTS_UI_18401 */');b=s.index('\n})();',a)
 s=s[:a]+'/* FUTBR_ARGENTINA_TOURNAMENTS_UI_18401 */\n'+UI+s[b:]
 # Integrate the split leagues' own header with the global competition/results router.
 s=replace(s,"function v196CompView(){const mode=v196CompMode();", "function v196CompView(){if(v18402IsSplitLeague())return 'main';const mode=v196CompMode();")
 s=replace(s,"function v197CompetitionTabsHTML(){if(", "function v197CompetitionTabsHTML(){if(v18402IsSplitLeague())return '';if(")
 s=replace(s,'</head>',CSS+'\n</head>')
 # Install before the old generic calendar, and reserve enough of its league slots.
 a="rounds=c.id==='arg'&&Number(div)===1&&v18401ArgActive(s)?"
 s=replace(s,a,"rounds=c.id==='ven'&&Number(div)===1&&v18402VenActive(s)?Array.from({length:s.v18402Ven.format==='quadrangular'?42:40},()=>[]):c.id==='arg'&&Number(div)===1&&v18401ArgActive(s)?")
 s=replace(s,"function v100CoreSkipLeague(ct,div,ids,s){return ","function v100CoreSkipLeague(ct,div,ids,s){return (ct==='ven'&&div===1&&v18402VenActive(s))||")
 s=replace(s,'if(!f?.result||v18401ARPlayoff(f)||','if(!f?.result||v18402VenPost(f)||v18401ARPlayoff(f)||')
 s=replace(s,"if(!ct||div<1||div>4||v18401ARPlayoff(f)||","if(!ct||div<1||div>4||(ct==='ven'&&div===1&&v18402VenActive(s))||v18401ARPlayoff(f)||")
 # Generic award and historical world summary must use the actual champion, not accumulated leader.
 a="const champion=(c.id==='usa'&&Number(div)===1)?"
 assert s.count(a)==2
 s=s.replace(a,"const champion=c.id==='ven'&&Number(div)===1&&v18402VenActive(s)?team(s,s.v18402Ven.champion):"+a.split('=',1)[1])
 s=replace(s,"let winner=list[0],label='Liga ","let winner=c.id==='ven'&&Number(div)===1&&v18402VenActive(s)?team(s,s.v18402Ven.champion):list[0],label='Liga ")
 s=replace(s,"champion:c.id==='usa'?(s.competitions?.mls?.champion||null):groups[1]?.[0]?.id","champion:c.id==='ven'&&v18402VenActive(s)?s.v18402Ven.champion:c.id==='usa'?(s.competitions?.mls?.champion||null):groups[1]?.[0]?.id")
 s=replace(s,"champion:t.country==='usa'&&Number(t.division)===1?","champion:t.country==='ven'&&Number(t.division)===1&&v18402VenActive(s)?(team(s,s.v18402Ven.champion)?.name||'-'):t.country==='usa'&&Number(t.division)===1?")
 # 1 relegation / 1 access even for old catalogs with a different size D2.
 s=replace(s,"if(upper<2||lower<2)return 0;\n    const old=","if(upper<2||lower<2)return 0;\n    if(country==='ven'&&Number(upperDiv)===1&&Number(lowerDiv)===2&&upper===14)return 1;\n    const old=")
 # Prior season: champion and annual leader go directly, remaining finalists priority.
 a="      }else if(ct==='arg'&&s.year>2026&&s.v18401ArgHistory"
 s=replace(s,a,"""      }else if(ct==='ven'&&s.v18402VenPrevious?.year===s.year-1){
        const prev=s.v18402VenPrevious,prior=[...new Set([prev.champion,...order.slice(0,1),...prev.finalists,...order])];
        v511FillFromOrder(direct,prior,V511_LIB_DIRECT[ct],blocked);
        v511FillFromOrder(p2,prior,V511_LIB_P2[ct]||0,blocked);
        v511FillFromOrder(p1,prior,V511_LIB_P1[ct]||0,blocked);
"""+a)
 # Avoid generic history collector overturning the absolute winner.
 s=replace(s,"const champ=brazilLower?", "const venSpecial=c.id==='ven'&&div===1&&s.v18402Ven?.year===s.year?s.v18402Ven:null;\n    const champ=venSpecial?venSpecial.champion:brazilLower?")
 s=replace(s,"const runner=brazilLower?", "const runner=venSpecial?venSpecial.runnerUp:brazilLower?")
 s=replace(s,"if(pieces[0]==='league'&&pieces[1]==='arg'", "if(pieces[0]==='league'&&pieces[1]==='ven'&&pieces[2]==='1'&&pieces[3])return 'Venezuela · '+(pieces[3]==='apertura'?'Apertura':'Clausura');\n if(pieces[0]==='league'&&pieces[1]==='arg'")
 a="root.v18401ArgLive=E.v18401ARLiveSnapshot(world);\n  }"
 s=replace(s,a,a+"\n  if(world.v18402Ven&&(rawStage?.fixtures||[]).some(f=>f?.v18402VEN))root.v18402VenLive=E.v18402VenLiveSnapshot(world);")
 a='return {v18395Record,'
 s=replace(s,a,ENGINE+'\n  '+a+'v18402VenLiveSnapshot,')
 p.write_text(s,encoding='utf8')
 assert before==hashlib.sha256((root/'src/assets/data/rosters.v310.bin').read_bytes()).hexdigest()
 audit=json.loads(Path(__file__).with_name('venezuela_audit_18402.json').read_text(encoding='utf8'))
 report={'ok':True,'version':'18.402.0','unchangedRosterBinary':True,'newSeasonOnly':True,'argentinaSharedMlsLayout':True,'venezuelaFormats2026And2027':True,'secondTierAudit':audit}
 (root/'south-america-formats-18402-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
