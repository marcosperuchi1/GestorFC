"""Two split tournaments in Mexico and Costa Rica, continuing historical saves safely."""
from pathlib import Path
import json,hashlib,sys
def rep(s,a,b,n=1):
 if s.count(a)!=n:raise RuntimeError(f'Expected {n} anchors ({s.count(a)}): {a[:140]}')
 return s.replace(a,b,n)
RANK=r"""
function v18408Rank(M,k,ids=M.ids){
 const P=M.periods[k];if(P.order&&ids.length===M.ids.length)return [...P.order];
 if(M.country==='crc')return v18405Rank(ids,P.standings,P.games,'crc');
 const v=(id,key)=>P.standings[id]?.[key]||0,gd=id=>v(id,'gf')-v(id,'ga'),x=(field,id)=>P[field]?.[id]||0;
 return [...ids].sort((a,b)=>v(b,'pts')-v(a,'pts')||gd(b)-gd(a)||v(b,'gf')-v(a,'gf')||x('awayGoals',b)-x('awayGoals',a)||x('red',a)-x('red',b)||x('yellow',a)-x('yellow',b)||String(a).localeCompare(String(b)));
}
"""
ENGINE=r"""
  /* FUTBR_MEXICO_COSTA_RICA_18408 */
  const V18408_COUNTS={mex:18,crc:10};
  const v18408Active=(s,ct)=>s?.v18408North?.[ct]?.year===Number(s?.year)&&s.v18408North[ct].ids.length===V18408_COUNTS[ct];
  const v18408Post=f=>!!f?.v18408NC&&f.v18408NC.phase!=='regular';
  function v18408Create(s){
   const all={};for(const [ct,n] of Object.entries(V18408_COUNTS)){
    const ids=s.teams.filter(t=>t.country===ct&&Number(t.division)===1).map(t=>t.id);if(ids.length!==n)continue;
    all[ct]={country:ct,year:Number(s.year),ids,periods:Object.fromEntries(['apertura','clausura','annual'].map(k=>[k,v18407Period(ids)]))};
   }
   s.v18408North=all;return all;
  }
  function v18408Plans(M){
   const rounds=M.country==='mex'?17:18,phases=M.country==='mex'?['qf','sf','final']:['sf','final','grand'];
   return ['apertura','clausura'].flatMap(period=>[...Array.from({length:rounds},(_,i)=>({period,phase:'regular',round:i+1})),...phases.flatMap(phase=>[1,2].map(leg=>({period,phase,leg,legs:2})))]);
  }
  function v18408Fixture(M,p,f,i){
   return {...f,id:'NC408-'+M.country+M.year+'-'+p.period+'-'+p.phase+'-'+(p.round||p.leg)+'-'+i,country:M.country,division:1,disciplineKey:'league:'+M.country+':1',result:null,v18408NC:{...p}};
  }
  function v18408Install(s,all){
   const days=s.schedule.filter(d=>d.type==='league'&&!d.v100CompletionRepair);
   for(const M of Object.values(all)){
    const plans=v18408Plans(M),first=roundRobin(M.ids,M.country==='crc'),second=v18401ARReversed(first);
    if(days.length<plans.length)throw Error(M.country+': calendário insuficiente');
    for(const [i,p] of plans.entries()){
     const d=days[Math.round(i*(days.length-1)/(plans.length-1))];
     if(p.phase==='regular'){const list=p.period==='apertura'?first:second;d.fixtures.push(...list[p.round-1].map((f,k)=>v18408Fixture(M,p,f,k)));}
     else{d.v18408Plans??=[];d.v18408Plans.push({country:M.country,...p});}
    }
    // Neither championship has a national cup tournament in the 2026/27 model.
    s.cupProgress[M.country]=[];s.cupDraws[M.country]=[];
   }
   syncEligibility(s);
  }
  function v18408Title(s,M,k,champion,runner){
   const P=M.periods[k];if(P.champion)return;
   if(!champion||!runner||champion===runner)throw Error(M.country+': campeão ou vice inválido');
   P.champion=champion;P.runner=runner;
   const key='league:'+M.country+':1:'+k,label=(M.country==='mex'?'México':'Costa Rica')+' · '+(k==='apertura'?'Apertura':'Clausura');
   v18110RecordChampion(s,champion,key,label,150);
   const row={year:s.year,kind:'league',country:M.country,division:1,competition:key,champion,championName:team(s,champion)?.name||champion,runner,runnerName:team(s,runner)?.name||'',scorers:v18402VenScorers(s,P.scorerStats)};
   s.v18322Champions=[row,...(s.v18322Champions||[]).filter(x=>Number(x.year)!==Number(s.year)||x.competition!==key)];
  }
  function v18408Pairs(M,p){
   const P=M.periods[p.period],order=v18408Rank(M,p.period),winner=(phase,n)=>v18406Winners(P,phase,n).sort((a,b)=>order.indexOf(a)-order.indexOf(b));
   if(p.phase==='qf')return Array.from({length:4},(_,i)=>[order[i],order[7-i]]);
   if(p.phase==='sf'){const w=M.country==='mex'?winner('qf',4):order.slice(0,4);return [[w[0],w[3]],[w[1],w[2]]];}
   if(p.phase==='final')return [winner('sf',2)];
   if(p.phase==='grand'&& !P.champion){const w=winner('final',1);if(w[0]===order[0])throw Error('Grande final desnecessária');return [[order[0],w[0]]];}
   return [];
  }
  function v18408Tie(M,d,p,key,a,b,i){
   if(!a||!b||a===b)throw Error(M.country+': confronto inválido '+key);
   const P=M.periods[p.period],t=P.ties[key]??={a,b,score:[0,0],results:[],winner:null};
   if(t.a!==a||t.b!==b)throw Error(M.country+': chave alterada '+key);
   const home=p.leg===2?a:b,away=home===a?b:a,ix=home===a?0:1;
   // Mexico's QF and SF are resolved in favor of the higher seed on a level
   // aggregate. Do not launch an incorrect penalty shootout in live or quick matches.
   const seeded=M.country==='mex'&&['qf','sf'].includes(p.phase);
   d.fixtures.push(v18408Fixture(M,{...p,tie:key,seeded},{home,away,leg:p.leg,legs:2,knockout:p.leg===2&&!seeded,aggregate:p.leg===2?[t.score[ix],t.score[1-ix]]:[0,0]},i));
  }
  function v18408Prepare(s){
   const d=s.schedule?.[s.day];if(!d?.v18408Plans||d.v18408Prepared)return;
   for(const p of d.v18408Plans){
    if(!v18408Active(s,p.country))continue;
    const M=s.v18408North[p.country],P=M.periods[p.period];
    if(P.played!==(p.country==='mex'?153:90))throw Error(p.country+': fase regular incompleta');
    // Once the first leg is created, retain exact pairings for the return leg.
    const pairs=p.leg===1?v18408Pairs(M,p):Object.entries(P.ties).filter(([key])=>key.startsWith(p.phase)).map(([,t])=>[t.a,t.b]);
    pairs.forEach(([a,b],i)=>v18408Tie(M,d,p,p.phase+i,a,b,i));
   }
   d.v18408Prepared=true;
  }
  function v18408Record(s,f,m){
   if(!f?.v18408NC||!v18408Active(s,f.country)||!f.result||f.v18408Recorded)return;
   const M=s.v18408North[f.country],x=f.v18408NC,P=M.periods[x.period],Y=M.periods.annual,r=f.result;
   if(m){v18401ARPhaseStats(s,f,m,P.scorerStats);v18401ARPhaseStats(s,f,m,Y.scorerStats);}
   if(x.phase==='regular'){
    v18405Stats(P,f,r);v18405Stats(Y,f,r);v18407Fair(P,f,r,m);v18407Fair(Y,f,r,m);
    if(P.played===(M.country==='mex'?153:90))P.order=v18408Rank(M,x.period);
   }else{
    const t=P.ties[x.tie],ix=f.home===t.a?0:1;t.score[ix]+=r.home;t.score[1-ix]+=r.away;t.results.push({...r});
    if(x.leg===2){
     t.winner=t.score[0]===t.score[1]?(x.seeded?t.a:m?.pens?.winner||r.winner):t.score[0]>t.score[1]?t.a:t.b;
     if(![t.a,t.b].includes(t.winner))throw Error('Confronto sem vencedor '+x.tie);
     const loser=t.winner===t.a?t.b:t.a;r.qualifier=t.winner;r.aggregate=[...t.score];
     if(x.seeded&&t.score[0]===t.score[1])r.v18408SeedAdvantage=true;
     if(x.phase==='grand'||x.phase==='final'&&(M.country==='mex'||t.winner===P.order[0]))v18408Title(s,M,x.period,t.winner,loser);
    }
   }
   f.v18408Recorded=true;
  }
  function v18408Quota(s,ct,upper,lower,n){
   if(!v18408Active(s,ct)||Number(upper)!==1||Number(lower)!==2)return n;
   return ct==='mex'?0:Math.min(1,n);
  }
  function v18408Candidates(s,ct){
   const p=s.v18408Previous?.[ct];if(!p||p.year!==s.year-1)return null;
   const valid=id=>team(s,id)?.country===ct&&Number(team(s,id)?.division)===1;
   const ids=s.teams.filter(t=>t.country===ct&&Number(t.division)===1).map(t=>t.id);
   const title=[...p.champions].sort((a,b)=>(p.points[b]||0)-(p.points[a]||0));
   return [...new Set([...title,...(ct==='mex'?p.runners:[]),...p.order,...ids])].filter(valid);
  }
  // Integrate the Mexican six domestic qualifiers with the existing adapted
  // CONCACAF engine. Costa Rican four regional candidates are stored, not
  // misrepresented as four automatic Champions Cup places.
  const v18408OldQualifiers=qualificationList;
  qualificationList=function(s,conf){
   const original=v18408OldQualifiers(s,conf);if(conf!=='CONCACAF')return original;
   const mx=v18408Candidates(s,'mex'),cr=v18408Candidates(s,'crc');let order=original;
   if(cr){let i=0;order=order.map(id=>team(s,id)?.country==='crc'?cr[i++]||id:id);}
   if(!mx)return [...new Set(order)];
   const picks=mx.slice(0,6),remaining=order.filter(id=>team(s,id)?.country!=='mex');
   return [...new Set([picks[0],...remaining.slice(0,4),...picks.slice(1),...remaining.slice(4)])].filter(Boolean);
  };
  function v18408Snapshot(s){return Object.fromEntries(Object.entries(s.v18408North||{}).map(([ct,M])=>[ct,{...M,periods:Object.fromEntries(Object.entries(M.periods).map(([k,{scorerStats,...p}])=>[k,p]))}]));}
  const v18408BaseSetup=setupSeason;
  setupSeason=function(s){const all=v18408Create(s),out=v18408BaseSetup(s);v18408Install(s,all);return out;};
  const v18408BasePrepare=v4_prepareStage;
  v4_prepareStage=function(s){v18408Prepare(s);return v18408BasePrepare(s);};
  const v18408BaseResult=applyIntlResult;
  applyIntlResult=function(s,f,m){
   const prior=v18408Post(f)&&v18408Active(s,f.country)?[f.home,f.away].map(id=>[team(s,id),copy(team(s,id).stats)]):null;
   const r=v18408BaseResult(s,f,m);if(prior)for(const [t,st] of prior)t.stats=st;
   v18408Record(s,f,m);return r;
  };
  const v18408BaseComplete=completeSeason;
  completeSeason=function(s){
   for(const ct of Object.keys(V18408_COUNTS))if(v18408Active(s,ct)){
    const M=s.v18408North[ct],A=M.periods.apertura,C=M.periods.clausura,Y=M.periods.annual;
    if(!A.champion||!C.champion)throw Error(ct+': torneios incompletos');
    const order=v18408Rank(M,'annual'),champions=[A.champion,C.champion],runners=[A.runner,C.runner],points=Object.fromEntries(M.ids.map(id=>[id,Y.standings[id].pts]));
    s.v18408Previous??={};s.v18408Previous[ct]={year:s.year,champions,runners,order,points,regional:ct==='crc'?[...new Set([...champions,...order])].slice(0,4):null};
   }
   const out=v18408BaseComplete(s);
   for(const ct of Object.keys(V18408_COUNTS))if(v18408Active(s,ct)){
    const M=s.v18408North[ct],prev=s.v18408Previous[ct],row=s.worldHistory?.find(x=>x.year===s.year)?.countries?.find(x=>x.country===ct);
    if(row){row.champion=M.periods.clausura.champion;row.leagueRunnerUp=M.periods.clausura.runner;}
    if(s.previousPlacements)s.previousPlacements[ct]=[...prev.order];
   }
   return out;
  };
"""
UI=r"""
/* FUTBR_MEXICO_COSTA_RICA_UI_18408 */
function v18408Node(M,k,phase,index){
 const t=M.periods[k].ties[phase+index],fixtures=[],scope='north408:'+M.country+':'+k;
 for(const [day,d] of (state.schedule||[]).entries())for(const f of d.fixtures||[])if(f.country===M.country&&f.v18408NC?.period===k&&f.v18408NC?.tie===phase+index)fixtures.push({f,day});
 const a=t?.a||null,b=t?.b||null;
 for(const [i,r] of (t?.results||[]).entries())if(!fixtures.some(x=>(x.f.leg||1)===i+1)){const home=i===0?b:a;fixtures.push({f:{home,away:home===a?b:a,leg:i+1,legs:2,result:r},day:-1});}
 return {id:scope+':'+phase+index,a,b,legs:2,phase,index,fixtures,score:t?.results?.length?t.score:null,winner:t?.winner||null,played:t?.results?.length||0,actual:!!(a&&b&&fixtures.length&&fixtures.every(x=>x.day>=0))};
}
function v18408Board(M,k){
 const mx=M.country==='mex',P=M.periods[k],scope='north408:'+M.country+':'+k;
 const phases=[...(mx?[['qf',4,'Quartas de final']]:[]),['sf',2,'Semifinais'],['final',1,'Final']];
 const stages=phases.map(([key,count,title])=>({key,title,count,legs:2,v18408Reseed:mx,nodes:Array.from({length:count},(_,i)=>v18408Node(M,k,key,i))}));
 if(!mx)stages.push({key:'grand',title:'Grande Final',count:1,legs:2,nodes:[v18408Node(M,k,'grand',0)]});
 return {scope,title:(mx?'México':'Costa Rica')+' · '+M.year+' · '+(k==='apertura'?'Apertura':'Clausura'),champion:P.champion,v18408NoClassicChampion:!mx&&(!P.champion||!!P.ties.grand0),stages};
}
const v18408BaseBracketModel=v51BracketModel;
v51BracketModel=function(scope){
 const m=/^north408:(mex|crc):(apertura|clausura)$/.exec(String(scope||''));
 if(m){const M=v18402Model(m[1]);return M?.periods?.[m[2]]?v18408Board(M,m[2]):null;}
 return v18408BaseBracketModel(scope);
};
function v18408Page(ct,M){
 const V=v18402Views[ct],k=v18402Period(ct,M),P=M.periods[k],mx=ct==='mex',annual=k==='annual',n=mx?17:18,phase=annual&&V.phase==='playoffs'?'regular':V.phase;
 const label=x=>({apertura:'Apertura',clausura:'Clausura',annual:'Tabela anual'}[x]);
 const tabs='<nav class="v216-mls-phase-tabs v18402-period-tabs" aria-label="Torneios">'+Object.keys(M.periods).map(x=>v18402Tab('data-v18408-period',x,label(x),x===k)).join('')+'</nav><nav class="v216-mls-phase-tabs" aria-label="Fases">'+[['regular','Classificação'],...(!annual?[['playoffs','2ª fase']]:[]),['results','Resultados']].map(([x,l])=>v18402Tab('data-v18402-phase',x,l,phase===x)).join('')+'</nav>';
 const header='<div class="panel-head"><div class="v216-mls-head-copy"><h3>'+(mx?'México / Liga MX':'Costa Rica')+' · '+M.year+' · '+label(k)+'</h3><div class="v54-rank-note"><span>'+M.ids.length+' clubes · '+(annual?n*2:n)+' jogos por clube'+(annual?(mx?' · Sem acesso/rebaixamento':' · Último: rebaixamento'):mx?' · 1º–8º: Liguilla':' · 1º–4º: semifinais; líder garante Grande Final')+'</span>'+(P.champion?'<span>Campeão: '+teamButton(E.team(state,P.champion))+'</span>':'')+'</div></div><div class="v18402-controls">'+tabs+'</div></div>';
 let body;
 if(phase==='results')body=v18402Results(ct,k);
 else if(phase==='regular')body='<div class="v216-mls-regular"><div class="v629-mls-grid v18402-one-grid">'+v18402Table(M.ids,P.standings,annual?'Tabela acumulada':'Classificação',M.ids.length+' clubes',annual?0:mx?8:4,false,annual&&!mx?1:0,g=>v18408Rank(M,k,g))+'</div></div>';
 else{
  const model=v18408Board(M,k),grand=mx?'':P.champion&&!P.ties.grand0?'<section class="v216-mls-stage"><header><strong>Grande Final</strong></header><div class="v216-mls-empty">Líder da fase regular venceu a final. Grande Final não necessária.</div></section>':'<section class="v216-mls-stage"><header><strong>Grande Final</strong></header><div class="v216-mls-stage-body">'+v222TieCard(v18408Node(M,k,'grand',0),model.scope)+(P.champion?'<div>Campeão: '+teamButton(E.team(state,P.champion))+'</div>':'')+'</div></section>';
  body='<div class="v18403-bracket-scroll">'+(mx?'<div class="v54-rank-note"><span>Semifinais reordenadas pela classificação. Empate no agregado nas quartas e semifinais favorece o melhor classificado.</span></div>':'')+'<div class="v18403-cup-body">'+v222ClassicBracket(model,model.scope,false,true)+'</div>'+(grand?'<div class="v18403-absolute">'+grand+'</div>':'')+'</div>';
 }
 return '<section class="panel v54-standings-panel v216-mls-panel v18402-split-panel" data-v18402-country="'+ct+'">'+header+body+'</section>';
}
const v18408OldBracket=v51Bracket;
v51Bracket=function(scope,fullscreen=false){
 const match=/^cup:(mex|crc)$/.exec(String(scope||''));
 if(match&&v18402Model(match[1]))return '<section class="panel v54-standings-panel"><div class="panel-head"><h3>'+(match[1]==='mex'?'México':'Costa Rica')+' · Copa nacional</h3></div><div class="v216-mls-empty">Sem torneio de copa nacional nesta temporada. Consulte Apertura e Clausura em Ligas nacionais.</div></section>';
 return v18408OldBracket(scope,fullscreen);
};
"""
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8');roster=root/'src/assets/data/rosters.v310.bin';digest=hashlib.sha256(roster.read_bytes()).hexdigest()
 # Catalog initial divisions only: Atlante replaced Mazatlán's top-flight place.
 # Retain Mazatlán's separate game identity and roster in the adapted lower division.
 a=s.index('const WorldCatalog = ')+len('const WorldCatalog = ');cat,n=json.JSONDecoder().raw_decode(s[a:]);by={c['id']:c for c in cat['clubs']};ids=set(by)
 atl,maz=by['v691_mex_atlante-f-c_127sas5'],by['x_mex_16'];assert atl['division']==2 and maz['division']==1 and not atl.get('v18397Inactive')
 atl['division']=1;maz['division']=2;atl['v18408CompetitionSource']='https://www.jornada.com.mx/noticia/2026/07/16/deportes/atlante-regresa-a-la-liga-mx-tras-12-anos'
 assert len([c for c in cat['clubs'] if c['country']=='mex' and c['division']==1 and not c.get('v18397Inactive')])==18 and set(by)==ids
 s=s[:a]+json.dumps(cat,ensure_ascii=False,separators=(',',':'))+s[a+n:]
 s=rep(s,"rounds=Number(div)===1&&v18407Active(s,c.id)?","rounds=Number(div)===1&&v18408Active(s,c.id)?Array.from({length:48},()=>[]):Number(div)===1&&v18407Active(s,c.id)?")
 s=rep(s,"||v18407Active(s,'chi'))?48:0);","||v18407Active(s,'chi'))?48:0,(v18408Active(s,'mex')||v18408Active(s,'crc'))?48:0);")
 s=rep(s,"function v100CoreSkipLeague(ct,div,ids,s){return ","function v100CoreSkipLeague(ct,div,ids,s){return (div===1&&v18408Active(s,ct))||")
 s=rep(s,"if(!f?.result||v18407Post(f)||","if(!f?.result||v18408Post(f)||v18407Post(f)||")
 s=rep(s,"if(!ct||div<1||div>4||(div===1&&v18407Active(s,ct))","if(!ct||div<1||div>4||(div===1&&v18408Active(s,ct))||(div===1&&v18407Active(s,ct))")
 s=rep(s,"const champion=Number(div)===1&&v18407Active(s,c.id)?","const champion=Number(div)===1&&v18408Active(s,c.id)?null:Number(div)===1&&v18407Active(s,c.id)?",2)
 s=rep(s,"let winner=Number(div)===1&&v18407Active(s,c.id)?","let winner=Number(div)===1&&v18408Active(s,c.id)?null:Number(div)===1&&v18407Active(s,c.id)?")
 s=rep(s,"champion:v18407Active(s,c.id)?","champion:v18408Active(s,c.id)?s.v18408North[c.id].periods.clausura.champion:v18407Active(s,c.id)?")
 s=rep(s,"champion:Number(t.division)===1&&v18407Active(s,t.country)?","champion:Number(t.division)===1&&v18408Active(s,t.country)?['apertura','clausura'].map(k=>team(s,s.v18408North[t.country].periods[k].champion)?.name||'-').join(' / '):Number(t.division)===1&&v18407Active(s,t.country)?")
 for key in ('champ','runner'):
  a=f"const {key}=div===1&&s.v18407South?.[c.id]?.year===s.year?"
  s=rep(s,a,f"const {key}=div===1&&s.v18408North?.[c.id]?.year===s.year?null:div===1&&s.v18407South?.[c.id]?.year===s.year?")
 a="n=v18407Quota(s,c.id,divs[i],divs[i+1],v18397MovementQuota(c.id,divs[i],divs[i+1],upper.length,lower.length));links.push"
 s=rep(s,a,"n=v18408Quota(s,c.id,divs[i],divs[i+1],v18407Quota(s,c.id,divs[i],divs[i+1],v18397MovementQuota(c.id,divs[i],divs[i+1],upper.length,lower.length)));links.push")
 s=rep(s,"down:n?(divs[i]===1&&v18407Active(s,c.id)?","down:n?(divs[i]===1&&v18408Active(s,c.id)?v18408Rank(s.v18408North[c.id],'annual').slice(-n):divs[i]===1&&v18407Active(s,c.id)?")
 s=rep(s,"if(c.id==='bra'||c.id==='bol'&&v18407Active(s,'bol'))continue;let ids=s.cupProgress[c.id];","if(c.id==='bra'||c.id==='bol'&&v18407Active(s,'bol')||v18408Active(s,c.id))continue;let ids=s.cupProgress[c.id];")
 a="if(world.v18407South&&(rawStage?.fixtures||[]).some(f=>f?.v18407SC))root.v18407SouthLive=E.v18407Snapshot(world);"
 s=rep(s,a,a+"\n  if(world.v18408North&&(rawStage?.fixtures||[]).some(f=>f?.v18408NC))root.v18408NorthLive=E.v18408Snapshot(world);")
 s=rep(s,"return {v18395Record,v18407Snapshot,",RANK+"\n"+ENGINE+"\n  return {v18395Record,v18408Snapshot,v18407Snapshot,")
 s=rep(s,"function v196FixtureMatches(mode,stage,f){","function v196FixtureMatches(mode,stage,f){if(f?.v18408NC){if(mode==='cup')return false;if(mode==='league')return f.country===selectedCountry()&&Number(selectedDivision())===1;}")
 s=rep(s,"chi:{period:'auto',phase:'regular',round:new Map()}","chi:{period:'auto',phase:'regular',round:new Map()},mex:{period:'auto',phase:'regular',round:new Map()},crc:{period:'auto',phase:'regular',round:new Map()}")
 s=rep(s,"function v18402Model(ct){","function v18402Model(ct){if(['mex','crc'].includes(ct)){const m=(v53Sim?.active&&state?.v18408NorthLive?.[ct]?.year===state?.year?state.v18408NorthLive:state?.v18408North)?.[ct];return m?.year===state?.year?m:null;}")
 s=rep(s,"['arg','ven','col','uru','par','per','ecu','bol','chi'].includes(ct)","['arg','ven','col','uru','par','per','ecu','bol','chi','mex','crc'].includes(ct)",2)
 s=rep(s,"function v18402Period(ct,M){","function v18402Period(ct,M){if(['mex','crc'].includes(ct)){const p=v18402Views[ct].period;return M.periods[p]?p:M.periods.apertura.champion?'clausura':'apertura';}")
 s=rep(s,"meta=['bol','chi'].includes(ct)?'v18407SC':","meta=['mex','crc'].includes(ct)?'v18408NC':['bol','chi'].includes(ct)?'v18407SC':")
 s=rep(s,"qualification:'Vaga na Libertadores'","qualification:'Vaga na Libertadores',grand:'Grande Final'")
 s=rep(s,"function v18402SplitPage(ct,M){\n if(['bol','chi'].includes(ct))",RANK+"\n"+UI+"\nfunction v18402SplitPage(ct,M){\n if(['mex','crc'].includes(ct))return v18408Page(ct,M);\n if(['bol','chi'].includes(ct))")
 s=rep(s,"[data-v18407-period],[data-v18402-phase]","[data-v18407-period],[data-v18408-period],[data-v18402-phase]")
 s=rep(s,"else if(b.hasAttribute('data-v18407-period'))","else if(b.hasAttribute('data-v18408-period')){V.period=b.dataset.v18408Period;V.phase='regular';}\n else if(b.hasAttribute('data-v18407-period'))")
 s=rep(s,"if(qf.length)seed(sf,qf);","if(qf.length&&!spec.stages.final?.v18408Reseed)seed(sf,qf);")
 s=rep(s,"function v222ChampionBlock(m,finalNode){","function v222ChampionBlock(m,finalNode){if(m?.v18408NoClassicChampion)return '';")
 s=rep(s,"(period==='annual'&&!(ct==='ecu'&&f[meta].period==='cup')&&!['bol','chi'].includes(ct)||f[meta].period===period)","(period==='annual'&&(['mex','crc'].includes(ct)?f[meta].phase==='regular':!(ct==='ecu'&&f[meta].period==='cup')&&!['bol','chi'].includes(ct))||f[meta].period===period)")
 s=rep(s,"if(pieces[0]==='league'&&pieces[1]==='chi'&&pieces[2]==='1'&&pieces[3]==='leaguecup')","if(pieces[0]==='league'&&['mex','crc'].includes(pieces[1])&&pieces[2]==='1'&&['apertura','clausura'].includes(pieces[3]))return v18322CountryLabel(pieces[1])+' · '+(pieces[3]==='apertura'?'Apertura':'Clausura');\n if(pieces[0]==='league'&&pieces[1]==='chi'&&pieces[2]==='1'&&pieces[3]==='leaguecup')")

 p.write_text(s,encoding='utf8');assert digest==hashlib.sha256(roster.read_bytes()).hexdigest()
 report=dict(ok=True,version='18.408.0',countries=['mex','crc'],newSeasonsOnly=True,unchangedRosterBinary=True,atlantePromoted=True,mexicoClosedTopTier=True,costaRicaCatalogProvisional=True,regionalQualificationAdapted=True)
 (root/'mexico-costa-rica-18408-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
