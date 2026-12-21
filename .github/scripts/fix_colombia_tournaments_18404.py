"""Colombia: independent short tournaments, real 2026 formats and announced 2027 structure.
Use existing club IDs, existing match engine, and shared league/cup UI. No roster migration.
"""
from pathlib import Path
import json,hashlib,sys
def rep(s,a,b):
 if s.count(a)!=1:raise RuntimeError(f'Expected one anchor ({s.count(a)}): {a[:120]}')
 return s.replace(a,b,1)

ENGINE=r"""
  /* FUTBR_COLOMBIA_TOURNAMENTS_18404 */
  const V18404_COL=['apertura','clausura'];
  const v18404ColActive=s=>s?.v18404Col?.year===Number(s?.year)&&s.v18404Col.ids?.length===20;
  const v18404ColPost=f=>!!f?.v18404COL&&f.v18404COL.phase!=='regular';
  function v18404ColOrder(ids,map,seed=[]){
    const rank=id=>seed.includes(id)?seed.indexOf(id):999;
    return [...ids].sort((a,b)=>{const A=map[a]||{},B=map[b]||{};
      return (B.pts||0)-(A.pts||0)||((B.gf||0)-(B.ga||0))-((A.gf||0)-(A.ga||0))||(B.gf||0)-(A.gf||0)||(B.awayGF||0)-(A.awayGF||0)||(A.ga||0)-(B.ga||0)||(A.awayGA||0)-(B.awayGA||0)||rank(a)-rank(b)||a.localeCompare(b);
    });
  }
  function v18404ColGroupOrder(ids,map,seed=[]){
    const ordinary=v18404ColOrder(ids,map,seed),heads=seed.slice(0,2);
    return [...ids].sort((a,b)=>(map[b]?.pts||0)-(map[a]?.pts||0)||Number(heads.includes(b))-Number(heads.includes(a))||ordinary.indexOf(a)-ordinary.indexOf(b));
  }
  function v18404ColCreate(s){
    const ids=s.teams.filter(t=>t.country==='col'&&Number(t.division)===1).map(t=>t.id);
    if(ids.length!==20){delete s.v18404Col;return null;}
    const M={year:Number(s.year),ids,regularRounds:s.year>=2027?20:19,periods:{},reclass:v661StatMap(ids)};
    for(const k of V18404_COL)M.periods[k]={format:s.year===2026&&k==='apertura'?'knockout':'quadrangular',standings:v661StatMap(ids),total:v661StatMap(ids),regularPlayed:0,groups:null,groupStats:null,ties:{},scorerStats:{},champion:null,runnerUp:null,seed:null};
    s.v18404Col=M;return M;
  }
  function v18404ColDraw(s,ids,key){return [...ids].sort((a,b)=>v18395Hash(s.seed+'|'+s.year+'|'+key+'|'+a)-v18395Hash(s.seed+'|'+s.year+'|'+key+'|'+b)||a.localeCompare(b));}
  function v18404ColDerbies(s,ids){
    const known=[['x_col_0','x_col_6'],['x_col_1','x_col_5'],['x_col_2','x_col_3'],['x_col_12','x_col_18'],['x_col_15','x_col_13']];
    const find=word=>s.teams.find(t=>ids.includes(t.id)&&normName(t.name).includes(word))?.id;
    known.push(['x_col_4',find('real cartagena')],['x_col_7',find('quindio')]);
    const left=new Set(ids),out=[];
    for(const [a,b] of known)if(a&&b&&a!==b&&left.has(a)&&left.has(b)){out.push({home:a,away:b});left.delete(a);left.delete(b);}
    const rest=v18404ColDraw(s,[...left],'derbies');
    for(let i=0;i<rest.length;i+=2)out.push({home:rest[i],away:rest[i+1]});
    return out;
  }
  function v18404ColPlans(P){return P.format==='knockout'?['qf','sf','final'].flatMap(phase=>[1,2].map(leg=>({phase,leg,legs:2}))):[...Array.from({length:6},(_,i)=>({phase:'quad',round:i+1})),...([1,2].map(leg=>({phase:'final',leg,legs:2})))];}
  function v18404ColDates(M){return M.regularRounds*2+V18404_COL.reduce((k,p)=>k+v18404ColPlans(M.periods[p]).length,0);}
  function v18404ColInstall(s,M){
    if(!M)return;
    const days=s.schedule.filter(d=>d.type==='league'&&!d.v100CompletionRepair),total=v18404ColDates(M);
    if(days.length<total)throw Error('Colômbia: calendário sem datas suficientes ('+days.length+'/'+total+').');
    const slots=Array.from({length:total},(_,i)=>Math.round(i*(days.length-1)/(total-1))),first=roundRobin(M.ids,false);
    if(M.regularRounds===20)first.splice(9,0,v18404ColDerbies(s,M.ids));
    let n=0;
    for(const [pi,period] of V18404_COL.entries()){
      const regular=pi?v18401ARReversed(first):first;
      regular.forEach((games,r)=>games.forEach((f,i)=>days[slots[n+r]].fixtures.push({...f,id:'COL'+s.year+'-'+period+'-R'+(r+1)+'-'+i,country:'col',division:1,knockout:false,result:null,v18404COL:{period,phase:'regular',round:r+1}})));
      n+=regular.length;
      for(const plan of v18404ColPlans(M.periods[period]))days[slots[n++]].v18404COLPlan={period,...plan};
    }
    syncEligibility(s);
  }
  function v18404ColQualified(s,M,P){
    if(P.regularPlayed!==M.regularRounds*10)throw Error('Colômbia: fase regular incompleta.');
    if(!P.seed)P.seed=v18404ColOrder(M.ids,P.standings,v18404ColDraw(s,M.ids,'regular-'+(P===M.periods.apertura?'I':'II')));
    return P.seed.slice(0,8);
  }
  function v18404ColGroups(s,M,P){
    if(P.groups)return;const q=v18404ColQualified(s,M,P),draw=v18404ColDraw(s,q.slice(2),'group-'+(P===M.periods.apertura?'I':'II'));
    P.groups=[[q[0],...draw.slice(0,3)],[q[1],...draw.slice(3)]];
    P.groupStats=v661StatMap(q);
    // Seeded group leaders host the final group match. Order the two legs
    // consistently; this is deterministic across save/reload.
    P.groupCalendar=P.groups.map(g=>{const rr=roundRobin(g,true);if(rr.at(-1).some(f=>f.away===g[0]))return rr.slice(3).concat(rr.slice(0,3));return rr;});
  }
  function v18404ColTies(s,M,P,phase){
    if(P.ties[phase])return P.ties[phase];
    const q=v18404ColQualified(s,M,P);let pairs;
    if(phase==='qf'){
      const d=v18404ColDraw(s,q.slice(2),'qf');pairs=[[q[0],d[0]],[d[1],d[2]],[d[3],d[4]],[q[1],d[5]]];
    }else if(phase==='final'&&P.format==='quadrangular'){
      if(!P.groups||P.groups.flat().some(id=>P.groupStats[id].p!==6))throw Error('Colômbia: quadrangulares incompletos.');
      pairs=[P.groups.map(g=>v18404ColGroupOrder(g,P.groupStats,P.seed)[0])];
    }else{
      const prev=P.ties[phase==='sf'?'qf':'sf']||[],w=prev.map(t=>t.winner);
      if(w.length!==(phase==='sf'?4:2)||w.some(id=>!id))throw Error('Colômbia: mata-mata anterior incompleto.');
      pairs=phase==='sf'?[[w[0],w[1]],[w[2],w[3]]]:[[w[0],w[1]]];
    }
    return P.ties[phase]=pairs.map(([a,b])=>{
      // a hosts the return match: top two seeds in QF/SF, draw in other QFs,
      // accumulated tournament points thereafter.
      let priority;
      if(phase!=='final'&&[a,b].some(id=>q.slice(0,2).includes(id)))priority=q.slice(0,2).find(id=>[a,b].includes(id));
      else if(phase==='qf')priority=v18404ColDraw(s,[a,b],'qf-home')[0];
      else if(P.format==='quadrangular'&&phase==='final')priority=(P.total[a].pts!==P.total[b].pts?(P.total[a].pts>P.total[b].pts?a:b):v18404ColOrder([a,b],Object.fromEntries([a,b].map(id=>[id,{...P.groupStats[id],pts:0}])),v18404ColDraw(s,[a,b],'final-home'))[0]);
      else priority=v18404ColOrder([a,b],P.total,P.seed)[0];
      if(priority===b)[a,b]=[b,a];
      return {a,b,score:[0,0],results:[],winner:null};
    });
  }
  function v18404ColPrepare(s){
    const d=s.schedule?.[s.day],plan=d?.v18404COLPlan;if(!v18404ColActive(s)||!plan||d.v18404COLPrepared)return;
    const M=s.v18404Col,P=M.periods[plan.period];
    if(plan.phase==='quad'){
      v18404ColGroups(s,M,P);
      P.groupCalendar.forEach((cal,gi)=>cal[plan.round-1].forEach((f,i)=>d.fixtures.push({...f,id:'COL'+s.year+'-'+plan.period+'-G'+gi+'-'+plan.round+'-'+i,country:'col',division:1,result:null,knockout:false,v18404COL:{...plan,group:gi}})));
    }else v18404ColTies(s,M,P,plan.phase).forEach((t,i)=>{
      const home=plan.leg===1?t.b:t.a,away=home===t.a?t.b:t.a,ix=home===t.a?0:1;
      d.fixtures.push({id:'COL'+s.year+'-'+plan.period+'-'+plan.phase+'-'+i+'-L'+plan.leg,home,away,country:'col',division:1,leg:plan.leg,legs:2,knockout:plan.leg===2,aggregate:plan.leg===2?[t.score[ix],t.score[1-ix]]:[0,0],result:null,v18404COL:{...plan,tie:i}});
    });
    d.v18404COLPrepared=true;
  }
  function v18404ColStats(map,f,r){
    v661RecordStat(map,f.home,r.home,r.away);v661RecordStat(map,f.away,r.away,r.home);
    const a=map[f.away];a.awayGF=(a.awayGF||0)+r.away;a.awayGA=(a.awayGA||0)+r.home;
  }
  function v18404ColArchive(s,P,period){
    const key='league:col:1:'+period,label='Colômbia · '+(period==='apertura'?'Apertura':'Finalización');
    v18110RecordChampion(s,P.champion,key,label,150);
    const row={year:s.year,kind:'league',country:'col',division:1,competition:key,champion:P.champion,championName:team(s,P.champion)?.name||P.champion,runner:P.runnerUp,runnerName:team(s,P.runnerUp)?.name||'',scorers:v18402VenScorers(s,P.scorerStats)};
    s.v18322Champions=[row,...(s.v18322Champions||[]).filter(x=>Number(x.year)!==Number(s.year)||x.competition!==key)];
  }
  function v18404ColRecord(s,f,m){
    if(!v18404ColActive(s)||!f?.v18404COL||!f.result||f.v18404COLRecorded)return;
    const M=s.v18404Col,meta=f.v18404COL,P=M.periods[meta.period],r=f.result;
    v18404ColStats(P.total,f,r);v18404ColStats(M.reclass,f,r);
    if(m)v18401ARPhaseStats(s,f,m,P.scorerStats);
    if(meta.phase==='regular'){v18404ColStats(P.standings,f,r);P.regularPlayed++;}
    else if(meta.phase==='quad')v18404ColStats(P.groupStats,f,r);
    else{
      const t=P.ties[meta.phase]?.[meta.tie];if(!t)throw Error('Colômbia: confronto ausente.');
      const ix=f.home===t.a?0:1;t.score[ix]+=r.home;t.score[1-ix]+=r.away;t.results.push({...r});
      if(meta.leg===2){
        t.winner=t.score[0]===t.score[1]?(m?.pens?.winner||r.winner):t.score[0]>t.score[1]?t.a:t.b;
        if(![t.a,t.b].includes(t.winner))throw Error('Colômbia: confronto sem vencedor.');
        r.qualifier=t.winner;r.aggregate=[...t.score];
        if(meta.phase==='final'){P.champion=t.winner;P.runnerUp=t.winner===t.a?t.b:t.a;v18404ColArchive(s,P,meta.period);}
      }
    }
    f.v18404COLRecorded=true;
  }
  function v18404ColLiveSnapshot(s){const M=s?.v18404Col;if(!M)return null;return {...M,periods:Object.fromEntries(Object.entries(M.periods).map(([k,{scorerStats,groupCalendar,...p}])=>[k,p]))};}
  const v18404ColBaseSetup=setupSeason;
  setupSeason=function(s){const M=v18404ColCreate(s),out=v18404ColBaseSetup(s);v18404ColInstall(s,M);return out;};
  const v18404ColBasePrepare=v4_prepareStage;
  v4_prepareStage=function(s){v18404ColPrepare(s);return v18404ColBasePrepare(s);};
  const v18404ColBaseResult=applyIntlResult;
  applyIntlResult=function(s,f,m){
    const special=v18404ColActive(s)&&v18404ColPost(f),prior=special?[f.home,f.away].map(id=>[team(s,id),copy(team(s,id).stats)]):null;
    const r=v18404ColBaseResult(s,f,m);if(prior)for(const [t,st] of prior)t.stats=st;
    if(v18404ColActive(s)&&f.v18404COL)v18404ColRecord(s,f,m);return r;
  };
  const v18404ColBaseComplete=completeSeason;
  completeSeason=function(s){
    if(v18404ColActive(s)){
      const M=s.v18404Col;
      if(V18404_COL.some(k=>!M.periods[k].champion||M.periods[k].regularPlayed!==M.regularRounds*10))throw Error('Colômbia: temporada ainda não concluída.');
      const records=Object.fromEntries(M.ids.map(id=>{const st=team(s,id).stats;return [id,{p:st.p,pts:st.pts}];}));
      s.v18404ColPrevious={year:s.year,champions:V18404_COL.map(k=>M.periods[k].champion),order:v18404ColOrder(M.ids,M.reclass)};
      s.v18404ColHistory=[{year:s.year,records},...(s.v18404ColHistory||[]).filter(x=>x.year!==s.year)].slice(0,3);
    }
    return v18404ColBaseComplete(s);
  };
  // Relegation history contains only simulated seasons; no invented pre-2026
  // points. Newly promoted clubs contribute their current top-flight season.
  function v18404ColRelegationOrder(s,M){
    const map=Object.fromEntries(M.ids.map(id=>{const st=team(s,id).stats;let p=st.p,pts=st.pts;for(let y=s.year-1;y>=s.year-2;y--){const rec=s.v18404ColHistory?.find(h=>h.year===y)?.records?.[id];if(!rec)break;p+=rec.p;pts+=rec.pts;}return [id,{p,pts}];}));
    const seed=v18404ColOrder(M.ids,Object.fromEntries(M.ids.map(id=>[id,team(s,id).stats])));
    return [...M.ids].sort((a,b)=>{const A=map[a],B=map[b];return B.pts/Math.max(1,B.p)-A.pts/Math.max(1,A.p)||seed.indexOf(a)-seed.indexOf(b);});
  }
"""
UI=r"""
/* FUTBR_COLOMBIA_TOURNAMENTS_UI_18404 */
function v18404ColUIOrder(ids,map,seed=[]){
 const rank=id=>seed.includes(id)?seed.indexOf(id):999;
 return [...ids].sort((a,b)=>{const A=map[a]||{},B=map[b]||{};return (B.pts||0)-(A.pts||0)||((B.gf||0)-(B.ga||0))-((A.gf||0)-(A.ga||0))||(B.gf||0)-(A.gf||0)||(B.awayGF||0)-(A.awayGF||0)||(A.ga||0)-(B.ga||0)||(A.awayGA||0)-(B.awayGA||0)||rank(a)-rank(b)||a.localeCompare(b);});
}
function v18404ColUIGroupOrder(ids,map,seed=[]){
 const ordinary=v18404ColUIOrder(ids,map,seed),heads=seed.slice(0,2);
 return [...ids].sort((a,b)=>(map[b]?.pts||0)-(map[a]?.pts||0)||Number(heads.includes(b))-Number(heads.includes(a))||ordinary.indexOf(a)-ordinary.indexOf(b));
}
function v18404ColPage(M){
 const V=v18402Views.col,period=v18402Period('col',M),P=M.periods[period],annual=period==='annual',phase=annual&&V.phase==='playoffs'?'regular':V.phase,label={apertura:'Apertura',clausura:'Finalización',annual:'Reclassificação'}[period];
 const tabs='<nav class="v216-mls-phase-tabs v18402-period-tabs" aria-label="Torneios">'+['apertura','clausura','annual'].map(k=>v18402Tab('data-v18402-col-period',k,{apertura:'Apertura',clausura:'Finalización',annual:'Reclassificação'}[k],period===k)).join('')+'</nav><nav class="v216-mls-phase-tabs" aria-label="Fases">'+[['regular','Classificação'],...(!annual?[['playoffs','2ª fase']]:[]),['results','Resultados']].map(([k,l])=>v18402Tab('data-v18402-phase',k,l,phase===k)).join('')+'</nav>';
 const expand=phase==='playoffs'&&P.format==='knockout'?'<button type="button" class="btn small secondary v18403-expand" data-v59-action="open-bracket" data-scope="split:col:'+period+'">Expandir</button>':'';
 const header='<div class="panel-head"><div class="v216-mls-head-copy"><h3>Colômbia · '+M.year+' · '+label+'</h3><div class="v54-rank-note"><span>20 clubes · '+(annual?'todas as fases':M.regularRounds+' jogos por clube')+'</span>'+(!annual?'<span class="v629-direct-key">1º–8º: 2ª fase</span>':'')+(!annual&&P.champion?'<span>Campeão: '+teamButton(E.team(state,P.champion))+'</span>':'')+'</div></div><div class="v18402-controls">'+tabs+expand+'</div></div>';
 let content;
 if(phase==='results')content=v18402Results('col',period);
 else if(phase==='regular'){
  const map=annual?M.reclass:P.standings;
  content='<div class="v216-mls-regular"><div class="v629-mls-grid v18402-one-grid">'+v18402Table(M.ids,map,annual?'Reclassificação acumulada':'Classificação','20 clubes',annual?0:8,false,0,ids=>v18404ColUIOrder(ids,map,P?.seed||[]))+'</div></div>';
 }else if(P.format==='knockout')content=v18403PlayoffBoard('col',M,period,'');
 else{
  const quad=P.groups?'<div class="v629-mls-grid v18402-quad-grid">'+P.groups.map((g,i)=>v18402Table(g,P.groupStats,'Quadrangular '+String.fromCharCode(65+i),'4 clubes · 6 jogos',1,false,0,ids=>v18404ColUIGroupOrder(ids,P.groupStats,P.seed||[]))).join('')+'</div>':'<div class="v216-mls-empty">Os oito primeiros avançam aos dois quadrangulares.</div>';
  const model=v18403SplitBracket('col',M,period),final=model.stages.find(x=>x.key==='final').nodes[0];
  content='<div class="v216-mls-playoffs">'+quad+'<section class="v216-mls-stage v18403-absolute"><header><strong>Final</strong></header><div class="v216-mls-stage-body">'+v222TieCard(final,model.scope)+'</div></section></div>';
 }
 return '<section class="panel v54-standings-panel v216-mls-panel v18402-split-panel" data-v18402-country="col">'+header+content+'</section>';
}
"""

def main():
 root=Path(sys.argv[1]).resolve();p=root/'src/index.html';s=p.read_text(encoding='utf8')
 roster=root/'src/assets/data/rosters.v310.bin';digest=hashlib.sha256(roster.read_bytes()).hexdigest()
 s=rep(s,"rounds=c.id==='ven'&&Number(div)===1&&v18402VenActive(s)?","rounds=c.id==='col'&&Number(div)===1&&v18404ColActive(s)?Array.from({length:v18404ColDates(s.v18404Col)},()=>[]):c.id==='ven'&&Number(div)===1&&v18402VenActive(s)?")
 # Brazil's legacy optimizer runs before the split-league installers. Keep the
 # reserved (still empty) Colombia dates, using the same count as generation.
 # Legacy saves without the model keep the original trimming behavior.
 s=rep(s,"function v662TrimLegacyLeagueTail(s,target){\n    target=Math.max(1,Number(target)||38);","function v662TrimLegacyLeagueTail(s,target){\n    target=Math.max(1,Number(target)||38,v18404ColActive(s)?v18404ColDates(s.v18404Col):0);")
 s=rep(s,"function v100CoreSkipLeague(ct,div,ids,s){return ","function v100CoreSkipLeague(ct,div,ids,s){return (ct==='col'&&div===1&&v18404ColActive(s))||")
 s=rep(s,"if(!f?.result||v18402VenPost(f)||","if(!f?.result||v18404ColPost(f)||v18402VenPost(f)||")
 s=rep(s,"if(!ct||div<1||div>4||(ct==='ven'","if(!ct||div<1||div>4||(ct==='col'&&div===1&&v18404ColActive(s))||(ct==='ven'")
 # No third fictitious trophy for the accumulated standings.
 a="const champion=c.id==='ven'&&Number(div)===1&&v18402VenActive(s)?"
 assert s.count(a)==2;s=s.replace(a,"const champion=c.id==='col'&&Number(div)===1&&v18404ColActive(s)?null:c.id==='ven'&&Number(div)===1&&v18402VenActive(s)?")
 s=rep(s,"let winner=c.id==='ven'&&Number(div)===1&&v18402VenActive(s)?","let winner=c.id==='col'&&Number(div)===1&&v18404ColActive(s)?null:c.id==='ven'&&Number(div)===1&&v18402VenActive(s)?")
 s=rep(s,"champion:c.id==='ven'&&v18402VenActive(s)?","champion:c.id==='col'&&v18404ColActive(s)?s.v18404Col.periods.clausura.champion:c.id==='ven'&&v18402VenActive(s)?")
 s=rep(s,"champion:t.country==='ven'&&Number(t.division)===1&&v18402VenActive(s)?","champion:t.country==='col'&&Number(t.division)===1&&v18404ColActive(s)?V18404_COL.map(k=>team(s,s.v18404Col.periods[k].champion)?.name||'-').join(' / '):t.country==='ven'&&Number(t.division)===1&&v18402VenActive(s)?")
 s=rep(s,"const champ=venSpecial?","const champ=c.id==='col'&&div===1&&s.v18404Col?.year===s.year?null:venSpecial?")
 s=rep(s,"const runner=venSpecial?","const runner=c.id==='col'&&div===1&&s.v18404Col?.year===s.year?null:venSpecial?")
 s=rep(s,"down:n?upper.slice(-n).map(t=>t.id):[]","down:n?(c.id==='col'&&divs[i]===1&&v18404ColActive(s)?v18404ColRelegationOrder(s,s.v18404Col).slice(-n):upper.slice(-n).map(t=>t.id)):[]")
 a="function v511LeagueOrder(s,ct){const prev="
 s=rep(s,a,"function v511LeagueOrder(s,ct){if(ct==='col'&&s.v18404ColPrevious?.year===s.year-1)return s.v18404ColPrevious.order.filter(id=>team(s,id)?.division===1);const prev=")
 a="      }else if(ct==='ven'&&s.v18402VenPrevious"
 s=rep(s,a,"""      }else if(ct==='col'&&s.v18404ColPrevious?.year===s.year-1){
        const champions=s.v18404ColPrevious.champions.filter(id=>team(s,id)?.division===1);
        v511FillFromOrder(direct,[...new Set([...champions,...order])],V511_LIB_DIRECT[ct],blocked);
        v511FillFromOrder(p2,order,V511_LIB_P2[ct]||0,blocked);
"""+a)
 a="for(const ct of V511_CONMEBOL){const order=v511LeagueOrder(s,ct),chosen=[];"
 s=rep(s,a,"for(const ct of V511_CONMEBOL){let order=v511LeagueOrder(s,ct);if(ct==='col'&&s.v18404ColPrevious?.year===s.year-1){const cup=v511PrevWorld(s,ct)?.cup;if(cup&&team(s,cup)?.division===1)order=[cup,...order];}const chosen=[];")
 s=rep(s,"if(pieces[0]==='league'&&pieces[1]==='ven'","if(pieces[0]==='league'&&pieces[1]==='col'&&pieces[2]==='1'&&pieces[3])return 'Colômbia · '+(pieces[3]==='apertura'?'Apertura':'Finalización');\n if(pieces[0]==='league'&&pieces[1]==='ven'")
 a="if(world.v18402Ven&&(rawStage?.fixtures||[]).some(f=>f?.v18402VEN))root.v18402VenLive=E.v18402VenLiveSnapshot(world);"
 s=rep(s,a,a+"\n  if(world.v18404Col&&(rawStage?.fixtures||[]).some(f=>f?.v18404COL))root.v18404ColLive=E.v18404ColLiveSnapshot(world);")
 s=rep(s,'return {v18395Record,',ENGINE+'\n  return {v18395Record,v18404ColLiveSnapshot,')
 # Extend the shared phase navigator and same classic bracket adapter.
 s=rep(s,"ven:{period:'auto',phase:'regular',round:new Map()}","ven:{period:'auto',phase:'regular',round:new Map()},col:{period:'auto',phase:'regular',round:new Map()}")
 s=rep(s,"const k=ct==='arg'?'v18401Arg':'v18402Ven'","const k=ct==='arg'?'v18401Arg':ct==='col'?'v18404Col':'v18402Ven'")
 a="['arg','ven'].includes(ct)";assert s.count(a)==2;s=s.replace(a,"['arg','ven','col'].includes(ct)")
 s=rep(s,"ct==='arg'?v18401ARView:v18402Views.ven.period","ct==='arg'?v18401ARView:v18402Views[ct].period")
 s=rep(s,"ven=false,relegate=0){\n const rows=v18402Sort(ids,map,ven);","ven=false,relegate=0,sorter=null){\n const rows=sorter?sorter(ids):v18402Sort(ids,map,ven);")
 s=rep(s,"meta=ct==='arg'?'v18401AR':'v18402VEN',rows=[]","meta=ct==='arg'?'v18401AR':ct==='col'?'v18404COL':'v18402VEN',rows=[]")
 s=rep(s,"ven=ct==='ven',scope='split:'+ct+':'+period,meta=ven?'v18402VEN':'v18401AR'","ven=ct!=='arg',scope='split:'+ct+':'+period,meta=ct==='col'?'v18404COL':ven?'v18402VEN':'v18401AR'")
 s=rep(s,"const kinds=ven?['qf','sf','final']","const kinds=ct==='col'&&P.format==='quadrangular'?['final']:ven?['qf','sf','final']")
 s=rep(s,"title:(ven?'Venezuela':'Argentina')","title:(ct==='col'?'Colômbia':ven?'Venezuela':'Argentina')")
 s=rep(s,"+(period==='apertura'?'Apertura':'Clausura'),champion:P.champion","+(period==='apertura'?'Apertura':ct==='col'?'Finalización':'Clausura'),champion:P.champion")
 s=rep(s,"/^split:(arg|ven):(apertura|clausura)$/","/^split:(arg|ven|col):(apertura|clausura)$/")
 s=rep(s,"function v18402SplitPage(ct,M){",UI+"\nfunction v18402SplitPage(ct,M){\n if(ct==='col')return v18404ColPage(M);")
 s=rep(s,"[data-v18402-ven-period],[data-v18402-phase]","[data-v18402-ven-period],[data-v18402-col-period],[data-v18402-phase]")
 s=rep(s,"else if(b.hasAttribute('data-v18402-ven-period'))","else if(b.hasAttribute('data-v18402-col-period')){V.period=b.dataset.v18402ColPeriod;V.phase='regular';}\n else if(b.hasAttribute('data-v18402-ven-period'))")

 p.write_text(s,encoding='utf8')
 assert digest==hashlib.sha256(roster.read_bytes()).hexdigest()
 report={'ok':True,'version':'18.404.0','existingClubIds':True,'unchangedRosterBinary':True,'newSeasonOnly':True,'2026Formats':True,'2027Formats':True,'historicalRelegationBaseline':'Simulated seasons only; 2024/25 official baseline not imported.','sources':['https://dimayor.com.co/wp-content/uploads/2026/04/REGLAMENTO-LIGA-2026-V0.pdf','https://primertiempo.co/futbol/dimayor-sacude-la-liga-2027-vuelven-los-clasicos-siguen-los-cuadrangulares-y-los-derechos-de-tv-no-tienen-desenlace/','https://ligafutve.org/arranca-la-temporada-2026-de-la-liga-futve-2-apuestas-royal/']}
 (root/'colombia-tournaments-18404-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
