"""Paraguay and Uruguay first tiers, using existing game IDs and match engine."""
from pathlib import Path
import json,hashlib,sys
def rep(s,a,b):
 if s.count(a)!=1:raise RuntimeError(f'Expected one anchor ({s.count(a)}): {a[:140]}')
 return s.replace(a,b,1)
RANK=r"""
function v18405Rank(ids,table,games,ct){
 const buckets=new Map(),out=[];
 for(const id of ids){const p=table[id]?.pts||0;if(!buckets.has(p))buckets.set(p,[]);buckets.get(p).push(id);}
 const gdiff=x=>(x?.gf||0)-(x?.ga||0),gf=x=>x?.gf||0;
 for(const p of [...buckets.keys()].sort((a,b)=>b-a)){
  const group=buckets.get(p),mini=Object.fromEntries(group.map(id=>[id,{pts:0,gf:0,ga:0}]));
  for(const f of games||[]){const h=mini[f.home],a=mini[f.away];if(!h||!a)continue;h.gf+=f.h;h.ga+=f.a;a.gf+=f.a;a.ga+=f.h;h.pts+=f.h>f.a?3:f.h===f.a?1:0;a.pts+=f.a>f.h?3:f.h===f.a?1:0;}
  const head=(a,b)=>mini[b].pts-mini[a].pts||gdiff(mini[b])-gdiff(mini[a]);
  const goal=(a,b)=>gdiff(table[b])-gdiff(table[a])||gf(table[b])-gf(table[a]);
  group.sort((a,b)=>(ct==='par'?head(a,b)||goal(a,b):goal(a,b)||head(a,b))||String(a).localeCompare(String(b)));
  out.push(...group);
 }
 return out;
}
function v18405RankPeriod(M,k,ids=M.ids){
 const P=M.periods[k],order=v18405Rank(ids,P.standings,P.games,M.country);
 return P.order&&ids.length===M.ids.length?[...P.order]:order;
}
"""
ENGINE=r"""
  /* FUTBR_RIO_PLATA_LEAGUES_18405 */
  const V18405_COUNTS={par:12,uru:16};
  const v18405Active=(s,ct)=>s?.v18405RP?.[ct]?.year===Number(s?.year)&&s.v18405RP[ct].ids.length===V18405_COUNTS[ct];
  const v18405Post=f=>!!f?.v18405RP&&f.v18405RP.phase!=='regular';
  function v18405NewPeriod(ids){return {standings:v661StatMap(ids),games:[],scorerStats:{},champion:null,runner:null,order:null,ties:{},played:0};}
  function v18405Create(s){
   const all={};
   for(const [ct,count] of Object.entries(V18405_COUNTS)){
    const ids=s.teams.filter(t=>t.country===ct&&Number(t.division)===1).map(t=>t.id);
    if(ids.length!==count)continue;
    const periods=Object.fromEntries((ct==='uru'?['apertura','short','clausura','annual']:['apertura','clausura','annual']).map(k=>[k,v18405NewPeriod(ids)]));
    all[ct]={country:ct,year:Number(s.year),ids,periods,groups:null,groupCalendar:null,annualLeader:null,contender:null,champion:null,runner:null};
   }
   s.v18405RP=all;return all;
  }
  function v18405Label(ct,key,year){if(key==='annual')return ct==='uru'?'Uruguai':'Tabela anual';return key==='apertura'?'Apertura':key==='clausura'?'Clausura':year===2026?'Intermedio':'Copa de la Liga';}
  function v18405Schedule(M){
   if(M.country==='par')return ['apertura','clausura'].flatMap(k=>Array.from({length:22},(_,i)=>({period:k,phase:'regular',round:i+1})));
   const reg=k=>[...Array.from({length:15},(_,i)=>({period:k,phase:'regular',round:i+1})),{period:k,phase:'tie'}];
   const short=[...Array.from({length:7},(_,i)=>({period:'short',phase:'regular',round:i+1})),{period:'short',phase:'final'}];
   return [...(M.year===2026?[...reg('apertura'),...short]:[...short,...reg('apertura')]),...reg('clausura'),{period:'annual',phase:'tie'},{period:'annual',phase:'semi'},{period:'annual',phase:'final',leg:1},{period:'annual',phase:'final',leg:2}];
  }
  function v18405Fixture(M,plan,f,index){return {...f,id:'RP'+M.country+M.year+'-'+plan.period+'-'+plan.phase+'-'+(plan.round||plan.leg||1)+'-'+index,country:M.country,division:1,knockout:false,result:null,v18405RP:{...plan,...(f.legs?{legs:f.legs}: {})}};}
  function v18405Install(s,all){
   const days=s.schedule.filter(d=>d.type==='league'&&!d.v100CompletionRepair);
   for(const M of Object.values(all)){
    const plans=v18405Schedule(M),n=plans.length;if(days.length<n)throw Error(M.country+': calendário insuficiente ('+days.length+'/'+n+')');
    const first=roundRobin(M.ids,M.country==='par'),second=v18401ARReversed(first);
    if(M.country==='uru'&&M.year>=2027)v18405Groups(s,M);
    for(const [i,plan] of plans.entries()){
     const day=days[Math.round(i*(days.length-1)/(n-1))];
     if(plan.phase==='regular'&&plan.period!=='short'){
      const games=(plan.period==='apertura'?first:second)[plan.round-1];
      day.fixtures.push(...games.map((f,j)=>v18405Fixture(M,plan,f,j)));
     }else{day.v18405Plans??=[];day.v18405Plans.push({country:M.country,...plan});}
    }
   }
   syncEligibility(s);
  }
  function v18405WriteTitle(s,M,k,champ,runner){
   const P=M.periods[k];if(P.champion)return;
   P.champion=champ;P.runner=runner;
   const key='league:'+M.country+':1'+(k==='annual'?'':':'+(k==='short'?(M.year===2026?'intermedio':'leaguecup'):k)),name=M.country==='uru'?'Uruguai':'Paraguai',label=k==='annual'?name:name+' · '+v18405Label(M.country,k,M.year);
   v18110RecordChampion(s,champ,key,label,k==='annual'?200:150);
   const row={year:s.year,kind:'league',country:M.country,division:1,competition:key,champion:champ,championName:team(s,champ)?.name||champ,runner,runnerName:team(s,runner)?.name||'',scorers:v18402VenScorers(s,P.scorerStats)};
   s.v18322Champions=[row,...(s.v18322Champions||[]).filter(x=>Number(x.year)!==Number(s.year)||x.competition!==key)];
   if(k==='annual'){M.champion=champ;M.runner=runner;}
  }
  function v18405FinalizeRegular(s,M,k){
   const P=M.periods[k],order=v18405RankPeriod(M,k),a=order[0],b=order[1];
   if(M.country==='uru'&&P.standings[a].pts===P.standings[b].pts)return;
   P.order=order;v18405WriteTitle(s,M,k,a,b);
  }
  function v18405PriorOrder(s,M){
   const prev=s.v18405Previous?.uru,recent=prev?.year===s.year-1?[...prev.order,...(prev.promoteOrder||[])]:s.previousPlacements?.uru||[];
   const fallback=M.ids.slice().sort((a,b)=>team(s,b).base-team(s,a).base||a.localeCompare(b));
   return [...new Set([...recent,...fallback])].filter(id=>M.ids.includes(id));
  }
  function v18405Groups(s,M){
   if(M.groups)return;
   const order=M.year===2026?v18405RankPeriod(M,'apertura'):v18405PriorOrder(s,M);
   const positions=M.year===2026?[[1,3,5,7,9,11,13,15],[2,4,6,8,10,12,14,16]]:[[1,4,5,8,9,12,13,16],[2,3,6,7,10,11,14,15]];
   M.groups=positions.map(g=>g.map(p=>order[p-1]));
   M.groupCalendar=M.groups.map(g=>roundRobin(g,false));
  }
  function v18405Tie(M,d,plan,a,b,legs=1){
   if(!a||!b||a===b)throw Error('RP: confronto inválido');
   const P=M.periods[plan.period],key=plan.phase,t=P.ties[key]??={a,b,score:[0,0],results:[],winner:null};
   const leg=plan.leg||1,home=legs===2&&leg===1?t.b:t.a,away=home===t.a?t.b:t.a,ix=home===t.a?0:1;
   d.fixtures.push(v18405Fixture(M,plan,{home,away,leg,legs,neutral:legs===1,knockout:leg===legs,aggregate:leg===2?[t.score[ix],t.score[1-ix]]:[0,0]},0));
   const f=d.fixtures.at(-1);f.knockout=leg===legs;
  }
  function v18405Prepare(s){
   const d=s.schedule?.[s.day];if(!d?.v18405Plans||d.v18405Prepared)return;
   for(const plan of d.v18405Plans){
    const M=s.v18405RP?.[plan.country];if(!v18405Active(s,plan.country))continue;
    const k=plan.period,P=M.periods[k],annual=M.periods.annual;
    if(k==='short'){
     v18405Groups(s,M);
     if(plan.phase==='regular'){M.groupCalendar.forEach((cal,gi)=>cal[plan.round-1].forEach((f,j)=>d.fixtures.push(v18405Fixture(M,{...plan,group:gi},f,gi*4+j))));}
     else{const [a,b]=M.groups.map(g=>v18405RankPeriod(M,'short',g)[0]);v18405Tie(M,d,plan,a,b);}
    }else if(plan.phase==='tie'){
     const order=v18405RankPeriod(M,k),a=order[0],b=order[1];
     if(P.standings[a].pts===P.standings[b].pts)v18405Tie(M,d,plan,a,b);
     else{P.order=order;if(k==='annual')M.annualLeader=a;else v18405WriteTitle(s,M,k,a,b);}
    }else if(k==='annual'&&plan.phase==='semi'){
     const a=M.periods.apertura.champion,b=M.periods.clausura.champion,leader=M.annualLeader;
     if(!a||!b||!leader)throw Error('Uruguai: torneios ainda não concluídos');
     if(a===b){if(a===leader)v18405WriteTitle(s,M,k,a,annual.order.find(id=>id!==a));else M.contender=a;}
     else v18405Tie(M,d,plan,a,b);
    }else if(k==='annual'&&plan.phase==='final'&&!M.champion){
     v18405Tie(M,d,plan,M.annualLeader,M.contender,2);
    }
   }
   d.v18405Prepared=true;
  }
  function v18405Stats(P,f,r){
   v661RecordStat(P.standings,f.home,r.home,r.away);v661RecordStat(P.standings,f.away,r.away,r.home);
   P.games.push({home:f.home,away:f.away,h:r.home,a:r.away});P.played++;
  }
  function v18405Record(s,f,m){
   if(!f?.v18405RP||!v18405Active(s,f.country)||!f.result||f.v18405Recorded)return;
   const M=s.v18405RP[f.country],x=f.v18405RP,P=M.periods[x.period],r=f.result,annual=M.periods.annual;
   if(m){v18401ARPhaseStats(s,f,m,P.scorerStats);if(P!==annual)v18401ARPhaseStats(s,f,m,annual.scorerStats);}
   if(x.phase==='regular'){
    v18405Stats(P,f,r);v18405Stats(annual,f,r);
    const expected=M.country==='par'?132:120;
    if(x.period!=='short'&&P.played===expected)v18405FinalizeRegular(s,M,x.period);
   }else{
    const t=P.ties[x.phase],ix=f.home===t.a?0:1;t.score[ix]+=r.home;t.score[1-ix]+=r.away;t.results.push({...r});
    if(!f.knockout){f.v18405Recorded=true;return;}
    t.winner=t.score[0]===t.score[1]?(m?.pens?.winner||r.winner):t.score[0]>t.score[1]?t.a:t.b;
    if(![t.a,t.b].includes(t.winner))throw Error('RP: confronto sem vencedor');
    const loser=t.winner===t.a?t.b:t.a;r.qualifier=t.winner;r.aggregate=[...t.score];
    if(x.phase==='tie'){
     P.order=[t.winner,loser,...v18405RankPeriod(M,x.period).filter(id=>id!==t.winner&&id!==loser)];
     if(x.period==='annual')M.annualLeader=t.winner;else v18405WriteTitle(s,M,x.period,t.winner,loser);
    }else if(x.period==='annual'&&x.phase==='semi'){
     if(t.winner===M.annualLeader)v18405WriteTitle(s,M,'annual',t.winner,annual.order.find(id=>id!==t.winner));
     else M.contender=t.winner;
    }else v18405WriteTitle(s,M,x.period,t.winner,loser);
   }
   f.v18405Recorded=true;
  }
  function v18405Snapshot(s){return Object.fromEntries(Object.entries(s.v18405RP||{}).map(([ct,M])=>{const {groupCalendar,...rest}=M;return [ct,{...rest,periods:Object.fromEntries(Object.entries(M.periods).map(([k,{scorerStats,...p}])=>[k,p]))}];}));}
  const v18405BaseSetup=setupSeason;
  setupSeason=function(s){const all=v18405Create(s),out=v18405BaseSetup(s);v18405Install(s,all);return out;};
  const v18405BasePrepare=v4_prepareStage;
  v4_prepareStage=function(s){v18405Prepare(s);return v18405BasePrepare(s);};
  const v18405BaseResult=applyIntlResult;
  applyIntlResult=function(s,f,m){
   const prior=v18405Post(f)&&v18405Active(s,f.country)?[f.home,f.away].map(id=>[team(s,id),copy(team(s,id).stats)]):null;
   const r=v18405BaseResult(s,f,m);if(prior)for(const [t,st] of prior)t.stats=st;
   v18405Record(s,f,m);return r;
  };
  function v18405Relegation(s,ct){
   const M=s.v18405RP[ct],current=M.periods.annual,years=ct==='uru'?1:2,records=s.v18405History?.[ct]||[],order=v18405RankPeriod(M,'annual');
   const value=id=>{const t=current.standings[id];let p=t.p,pts=t.pts;for(let y=s.year-1;y>=s.year-years;y--){const x=records.find(r=>r.year===y)?.records?.[id];if(!x)break;p+=x.p;pts+=x.pts;}return pts/Math.max(1,p);};
   return order.slice().sort((a,b)=>value(b)-value(a)||order.indexOf(a)-order.indexOf(b));
  }
  const v18405BaseComplete=completeSeason;
  completeSeason=function(s){
   for(const ct of Object.keys(V18405_COUNTS))if(v18405Active(s,ct)){
    const M=s.v18405RP[ct],P=M.periods.annual;
    if(!M.periods.apertura.champion||!M.periods.clausura.champion||ct==='uru'&&(!M.champion||!M.periods.short.champion))throw Error(ct+': temporada incompleta');
    const records=Object.fromEntries(M.ids.map(id=>[id,{p:P.standings[id].p,pts:P.standings[id].pts}]));
    s.v18405Previous??={};s.v18405History??={};
    const promoteOrder=s.teams.filter(t=>t.country===ct&&Number(t.division)===2).sort((a,b)=>b.stats.pts-a.stats.pts||(b.stats.gf-b.stats.ga)-(a.stats.gf-a.stats.ga)||a.id.localeCompare(b.id)).map(t=>t.id);
    s.v18405Previous[ct]={year:s.year,order:v18405RankPeriod(M,'annual'),champions:ct==='uru'?[M.champion,M.runner]:[M.periods.apertura.champion,M.periods.clausura.champion],short:ct==='uru'?M.periods.short.champion:null,promoteOrder};
    s.v18405History[ct]=[{year:s.year,records},...(s.v18405History[ct]||[]).filter(r=>r.year!==s.year)].slice(0,3);
   }
   return v18405BaseComplete(s);
  };
"""
UI=r"""
/* FUTBR_RIO_PLATA_LEAGUES_UI_18405 */
function v18405Page(ct,M){
 const V=v18402Views[ct],period=v18402Period(ct,M),P=M.periods[period],annual=period==='annual',short=period==='short',label=k=>k==='annual'?'Tabela anual':k==='apertura'?'Apertura':k==='clausura'?'Clausura':M.year===2026?'Intermedio':'Copa de la Liga';
 const canFinal=ct==='uru',phase=V.phase==='playoffs'&&!canFinal?'regular':V.phase;
 const keys=ct==='par'?['apertura','clausura','annual']:M.year===2026?['apertura','short','clausura','annual']:['short','apertura','clausura','annual'];
 const tabs='<nav class="v216-mls-phase-tabs v18402-period-tabs" aria-label="Torneios">'+keys.map(k=>v18402Tab('data-v18405-period',k,label(k),k===period)).join('')+'</nav><nav class="v216-mls-phase-tabs" aria-label="Fases">'+[['regular','Classificação'],...(canFinal?[['playoffs','Final']]:[]),['results','Resultados']].map(([k,l])=>v18402Tab('data-v18402-phase',k,l,k===phase)).join('')+'</nav>';
 const header='<div class="panel-head"><div class="v216-mls-head-copy"><h3>'+(ct==='uru'?'Uruguai':'Paraguai')+' · '+M.year+' · '+label(period)+'</h3><div class="v54-rank-note"><span>'+M.ids.length+' clubes · '+(ct==='par'?(annual?44:22):annual?37:short?7:15)+' jogos por clube</span>'+(P.champion?'<span>Campeão: '+teamButton(E.team(state,P.champion))+'</span>':'')+'</div></div><div class="v18402-controls">'+tabs+'</div></div>';
 const table=(ids,title,qualify)=>v18402Table(ids,P.standings,title,ids.length+' clubes',qualify,false,0,g=>v18405RankPeriod(M,period,g));
 let body;
 if(phase==='results')body=v18402Results(ct,period);
 else if(phase==='regular')body='<div class="v216-mls-regular"><div class="v629-mls-grid '+(short?'':'v18402-one-grid')+'">'+(short?(M.groups?M.groups.map((g,i)=>table(g,'Série '+String.fromCharCode(65+i),1)).join(''):'<div class="v216-mls-empty">Aguardando a definição das séries.</div>'):table(M.ids,annual?'Tabela acumulada':'Classificação',1))+'</div></div>';
 else{
  const phases=annual?[['tie','Desempate da tabela anual',1],['semi','Semifinal',1],['final','Final do Campeonato Uruguaio',2]]:short?[['final','Final',1]]:[['tie','Desempate pelo título',1]];
  const card=([key,title,legs])=>{const t=P.ties[key],fixtures=[];if(t)for(const [day,d] of (state.schedule||[]).entries())for(const f of d.fixtures||[])if(f.country===ct&&f.v18405RP?.period===period&&f.v18405RP?.phase===key)fixtures.push({f,day});if(!t&&P.champion)return '<section class="v216-mls-stage"><header><strong>'+title+'</strong></header><div class="v216-mls-empty">Não foi necessário disputar esta fase.</div></section>';const n={a:t?.a||null,b:t?.b||null,legs,phase:key,index:0,fixtures,score:t?.results?.length?t.score:null,winner:t?.winner||null,actual:false};return '<section class="v216-mls-stage"><header><strong>'+title+'</strong></header><div class="v216-mls-stage-body">'+v222TieCard(n,'rp:'+ct+':'+period)+'</div></section>';};
  body='<div class="v216-mls-playoffs"><div class="v18402-bracket" style="--v18402-columns:'+phases.length+'">'+phases.map(card).join('')+'</div></div>';
 }
 return '<section class="panel v54-standings-panel v216-mls-panel v18402-split-panel" data-v18402-country="'+ct+'">'+header+body+'</section>';
}
"""
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8');roster=root/'src/assets/data/rosters.v310.bin';digest=hashlib.sha256(roster.read_bytes()).hexdigest()
 # Reserved dates are within the 52/56 dates already present for Colombia.
 s=rep(s,"rounds=c.id==='col'&&Number(div)===1&&v18404ColActive(s)?","rounds=Number(div)===1&&v18405Active(s,c.id)?Array.from({length:44},()=>[]):c.id==='col'&&Number(div)===1&&v18404ColActive(s)?")
 s=rep(s,"v18404ColActive(s)?v18404ColDates(s.v18404Col):0);","v18404ColActive(s)?v18404ColDates(s.v18404Col):0,(v18405Active(s,'uru')||v18405Active(s,'par'))?44:0);")
 s=rep(s,"function v100CoreSkipLeague(ct,div,ids,s){return ","function v100CoreSkipLeague(ct,div,ids,s){return (div===1&&v18405Active(s,ct))||")
 s=rep(s,"if(!f?.result||v18404ColPost(f)||","if(!f?.result||v18405Post(f)||v18404ColPost(f)||")
 s=rep(s,"if(!ct||div<1||div>4||(ct==='col'","if(!ct||div<1||div>4||(div===1&&v18405Active(s,ct))||(ct==='col'")
 a="const champion=c.id==='col'&&Number(div)===1&&v18404ColActive(s)?";assert s.count(a)==2;s=s.replace(a,"const champion=Number(div)===1&&v18405Active(s,c.id)?null:c.id==='col'&&Number(div)===1&&v18404ColActive(s)?")
 s=rep(s,"let winner=c.id==='col'&&Number(div)===1&&v18404ColActive(s)?","let winner=Number(div)===1&&v18405Active(s,c.id)?null:c.id==='col'&&Number(div)===1&&v18404ColActive(s)?")
 s=rep(s,"champion:c.id==='col'&&v18404ColActive(s)?","champion:v18405Active(s,c.id)?(s.v18405RP[c.id].champion||s.v18405RP[c.id].periods.clausura.champion):c.id==='col'&&v18404ColActive(s)?")
 s=rep(s,"champion:t.country==='col'&&Number(t.division)===1&&v18404ColActive(s)?","champion:Number(t.division)===1&&v18405Active(s,t.country)?(t.country==='uru'?team(s,s.v18405RP.uru.champion)?.name||'-':['apertura','clausura'].map(k=>team(s,s.v18405RP.par.periods[k].champion)?.name||'-').join(' / ')):t.country==='col'&&Number(t.division)===1&&v18404ColActive(s)?")
 for key in ('champ','runner'):
  a=f"const {key}=c.id==='col'&&div===1&&s.v18404Col?.year===s.year?"
  s=rep(s,a,f"const {key}=div===1&&s.v18405RP?.[c.id]?.year===s.year?null:c.id==='col'&&div===1&&s.v18404Col?.year===s.year?")
 s=rep(s,"down:n?(c.id==='col'&&divs[i]===1","down:n?(divs[i]===1&&v18405Active(s,c.id)?v18405Relegation(s,c.id).slice(-n):c.id==='col'&&divs[i]===1")
 a="function v511LeagueOrder(s,ct){if(ct==='col'"
 s=rep(s,a,"function v511LeagueOrder(s,ct){if(s.v18405Previous?.[ct]?.year===s.year-1){const ids=s.teams.filter(t=>t.country===ct&&Number(t.division)===1).map(t=>t.id);return [...new Set([...s.v18405Previous[ct].order,...ids])].filter(id=>ids.includes(id));}if(ct==='col'")
 a="      }else if(ct==='col'&&s.v18404ColPrevious"
 s=rep(s,a,"""      }else if(s.v18405Previous?.[ct]?.year===s.year-1){
        const prev=s.v18405Previous[ct],champions=prev.champions.filter(id=>Number(team(s,id)?.division)===1);
        v511FillFromOrder(direct,[...new Set([...champions,...order])],V511_LIB_DIRECT[ct],blocked);
        v511FillFromOrder(p2,order,V511_LIB_P2[ct]||0,blocked);
        const cup=v511PrevWorld(s,ct),choices=[cup?.cup,...(ct==='par'?[cup?.cupRunner]:[])].filter(id=>team(s,id)?.country===ct&&Number(team(s,id)?.division)===1);
        v511FillFromOrder(p1,[...choices,...order],V511_LIB_P1[ct]||0,blocked);
"""+a)
 s=rep(s,"if(pieces[0]==='league'&&pieces[1]==='col'","if(pieces[0]==='league'&&['uru','par'].includes(pieces[1])&&pieces[2]==='1'&&pieces[3])return v18322CountryLabel(pieces[1])+' · '+({apertura:'Apertura',clausura:'Clausura',intermedio:'Intermedio',leaguecup:'Copa de la Liga'}[pieces[3]]||pieces[3]);\n if(pieces[0]==='league'&&pieces[1]==='col'")
 a="if(world.v18404Col&&(rawStage?.fixtures||[]).some(f=>f?.v18404COL))root.v18404ColLive=E.v18404ColLiveSnapshot(world);"
 s=rep(s,a,a+"\n  if(world.v18405RP&&(rawStage?.fixtures||[]).some(f=>f?.v18405RP))root.v18405RPLive=E.v18405Snapshot(world);")
 s=rep(s,"return {v18395Record,v18404ColLiveSnapshot,",RANK+"\n"+ENGINE+"\n  return {v18395Record,v18405Snapshot,v18404ColLiveSnapshot,")
 s=rep(s,"col:{period:'auto',phase:'regular',round:new Map()}","col:{period:'auto',phase:'regular',round:new Map()},uru:{period:'auto',phase:'regular',round:new Map()},par:{period:'auto',phase:'regular',round:new Map()}")
 s=rep(s,"function v18402Model(ct){","function v18402Model(ct){if(['uru','par'].includes(ct)){const m=(v53Sim?.active&&state?.v18405RPLive?.[ct]?.year===state?.year?state.v18405RPLive:state?.v18405RP)?.[ct];return m?.year===state?.year?m:null;}")
 a="['arg','ven','col'].includes(ct)";assert s.count(a)==2;s=s.replace(a,"['arg','ven','col','uru','par'].includes(ct)")
 s=rep(s,"function v18402Period(ct,M){","function v18402Period(ct,M){if(['uru','par'].includes(ct)){const p=v18402Views[ct].period;if(p!=='auto')return p;if(ct==='uru'&&M.year>=2027&&!M.periods.short.champion)return 'short';if(!M.periods.apertura.champion)return 'apertura';if(ct==='uru'&&!M.periods.short.champion)return 'short';return 'clausura';}")
 s=rep(s,"meta=ct==='arg'?'v18401AR':ct==='col'?'v18404COL':'v18402VEN',rows=[]","meta=ct==='arg'?'v18401AR':ct==='col'?'v18404COL':['uru','par'].includes(ct)?'v18405RP':'v18402VEN',rows=[]")
 s=rep(s,"filter(f=>!!f[meta]&&(period==='annual'","filter(f=>f.country===ct&&!!f[meta]&&(period==='annual'")
 s=rep(s,"absolute:'Final absoluta'","absolute:'Final absoluta',tie:'Desempate',semi:'Semifinal'")
 s=rep(s,"(p.period==='apertura'?'Apertura · ':'Clausura · ')","(['uru','par'].includes(ct)?(p.period==='short'?(M.year===2026?'Intermedio · ':'Copa de la Liga · '):p.period==='annual'?'Campeonato Uruguaio · ':p.period==='apertura'?'Apertura · ':'Clausura · '):(p.period==='apertura'?'Apertura · ':'Clausura · '))")
 s=rep(s,"function v18402SplitPage(ct,M){\n if(ct==='col')","\n"+RANK+"\n"+UI+"\nfunction v18402SplitPage(ct,M){\n if(['uru','par'].includes(ct))return v18405Page(ct,M);\n if(ct==='col')")
 s=rep(s,"[data-v18402-col-period],[data-v18402-phase]","[data-v18402-col-period],[data-v18405-period],[data-v18402-phase]")
 s=rep(s,"else if(b.hasAttribute('data-v18402-col-period'))","else if(b.hasAttribute('data-v18405-period')){V.period=b.dataset.v18405Period;V.phase='regular';}\n else if(b.hasAttribute('data-v18402-col-period'))")
 p.write_text(s,encoding='utf8');assert digest==hashlib.sha256(roster.read_bytes()).hexdigest()
 report=dict(ok=True,version='18.405.0',countries=['uru','par'],newSeasonsOnly=True,unchangedRosterBinary=True,uruguay2027LeagueCup=True,paraguay44Rounds=True,previousRealRelegationPointsNotImported=True)
 (root/'rio-plata-leagues-18405-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
