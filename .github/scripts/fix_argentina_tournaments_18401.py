"""Add Argentina's split seasons on the actual engine, without rebuilding current saves."""
from pathlib import Path
import sys,json,hashlib
DATA=Path(__file__).with_name('argentina_format_18401.json')
def replace(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f'Expected one anchor, found {s.count(a)}: {a[:160]}')
    return s.replace(a,b,1)
ENGINE=r"""
  /* FUTBR_ARGENTINA_TOURNAMENTS_18401 */
  const V18401_ARG_DATA=__DATA__;
  const V18401_AR_P=['apertura','clausura'];
  const v18401ArgActive=s=>Number(s?.v18401Arg?.year)===Number(s?.year)&&s?.v18401Arg?.participants?.length===30;
  const v18401ARLeague=f=>f?.country==='arg'&&Number(f?.division)===1;
  const v18401ARPlayoff=f=>v18401ARLeague(f)&&f.v18401AR&&f.v18401AR.phase!=='regular';
  function v18401ARReversed(rounds){return rounds.map(g=>g.map(f=>({home:f.away,away:f.home})));}
  function v18401AROrient(a,b,order){
    const i=order.indexOf(a),j=order.indexOf(b),d=(j-i+order.length)%order.length;
    return d<order.length/2||d===order.length/2&&i<j?{home:a,away:b}:{home:b,away:a};
  }
  function v18401ARMatching(ids){
    const free=new Set(ids),pairs=[];
    for(const [a,b] of V18401_ARG_DATA.rivalries2026)if(free.has(a)&&free.has(b)){pairs.push([a,b]);free.delete(a);free.delete(b);}
    const rest=[...free].sort();for(let i=0;i<rest.length;i+=2)pairs.push([rest[i],rest[i+1]]);
    return pairs;
  }
  function v18401ARCreate(s){
    const ids=s.teams.filter(t=>t.country==='arg'&&Number(t.division)===1).map(t=>t.id);
    if(ids.length!==30){delete s.v18401Arg;return null;}
    const official=Number(s.year)===2026&&V18401_ARG_DATA.groups2026.flat().every(id=>ids.includes(id));
    let groups,regular,format;
    if(Number(s.year)<=2026){
      format='zones-2026';
      const pair=official?V18401_ARG_DATA.rivalries2026:v18401ARMatching(ids);
      const left=official?V18401_ARG_DATA.groups2026[0]:pair.map(p=>p[0]),right=left.map(id=>pair.find(p=>p[0]===id)?.[1]);
      groups=[left,right];if(right.some(x=>!x)||new Set(groups.flat()).size!==30)throw Error('Argentina: zonas inválidas.');
      const a=roundRobin(left,false),b=roundRobin(right,false);
      regular=a.map((round,i)=>{
        const used=new Set(round.flatMap(f=>[f.home,f.away])),bye=left.find(id=>!used.has(id)),other=right[left.indexOf(bye)];
        return [...round.map(f=>v18401AROrient(f.home,f.away,left)),...b[i].map(f=>v18401AROrient(f.home,f.away,right)),{home:bye,away:other}];
      });
      const extra=official?V18401_ARG_DATA.extra2026:left.map((id,i)=>[id,right[(i+1)%15]]);
      regular.splice(5,0,extra.map(([a,b])=>({home:b,away:a})));
      regular=[regular,v18401ARReversed(regular)];
    }else{
      // LPF announced one full 30-date annual schedule in 2027, split into two
      // short tournaments with the extra rivalry match reversed in semester two.
      format='annual-2027-projected';const pair=v18401ARMatching(ids),a=pair.map(p=>p[0]),b=pair.map(p=>p[1]);
      groups=[ids.slice()];
      // Construct one derby on EACH date in both halves, not all 15 derbies
      // together. The first half's byes use paired opponents; the second half
      // is an odd-order Latin matching, containing exactly one diagonal.
      const A=roundRobin(a,false),B=roundRobin(b,false);
      const first=A.map((g,i)=>{const seen=new Set(g.flatMap(f=>[f.home,f.away])),bye=a.find(id=>!seen.has(id));return [...g.map(f=>v18401AROrient(f.home,f.away,a)),...B[i].map(f=>v18401AROrient(f.home,f.away,b)),{home:bye,away:b[a.indexOf(bye)]}];});
      const second=Array.from({length:15},(_,r)=>a.map((id,i)=>{const j=(r-i+15)%15,d=(j-i+15)%15;return d>0&&d<=7?{home:id,away:b[j]}:{home:b[j],away:id};}));
      regular=[first,second];
      if(Number(s.year)%2===0)regular=regular.map(v18401ARReversed);
    }
    const M={year:Number(s.year),format,official2026:official,participants:ids,groups,regularRounds:regular[0].length,periods:{},annualScorerStats:{},annualDone:false,slots:[]};
    for(const key of V18401_AR_P)M.periods[key]={standings:v661StatMap(ids),regularPlayed:0,scorerStats:{},ties:{},champion:null,runnerUp:null};
    s.v18401Arg=M;return {M,regular};
  }
  function v18401ARInstall(s,created){
    if(!created)return;const {M,regular}=created,days=s.schedule.filter(d=>d.type==='league'&&!d.v100CompletionRepair),need=M.regularRounds+4;
    if(days.length<need*2)throw Error('Argentina: calendário sem datas suficientes.');
    const split=Math.floor(days.length/2),slot=(i,n,offset)=>Array.from({length:need},(_,j)=>offset+Math.round(j*(n-1)/(need-1)));
    const indexes=[slot(0,split,0),slot(1,days.length-split,split)];
    for(const [pi,key] of V18401_AR_P.entries()){
      M.slots.push(indexes[pi].map(i=>days[i].round));
      regular[pi].forEach((games,r)=>{
        const d=days[indexes[pi][r]];
        games.forEach((f,i)=>d.fixtures.push({...f,id:'ARG'+s.year+'-'+key+'-R'+(r+1)+'-'+i,country:'arg',division:1,knockout:false,result:null,v18401AR:{period:key,phase:'regular',round:r+1}}));
      });
      ['r16','qf','sf','final'].forEach((phase,i)=>days[indexes[pi][M.regularRounds+i]].v18401ARPlan={period:key,phase});
    }
    syncEligibility(s);
  }
  function v18401AROrder(ids,map){
    return [...ids].sort((a,b)=>{const A=map[a]||freshStats(),B=map[b]||freshStats();return B.pts-A.pts||(B.gf-B.ga)-(A.gf-A.ga)||B.gf-A.gf||String(a).localeCompare(String(b));});
  }
  function v18401ARAnnual(s){const M=s.v18401Arg;return v18401AROrder(M.participants,Object.fromEntries(M.participants.map(id=>[id,team(s,id).stats])));}
  function v18401ARDown(s){
    const M=s.v18401Arg,annual=v18401ARAnnual(s),prior=(s.v18401ArgHistory||[]).filter(x=>x.year>=s.year-2&&x.year<s.year);
    const avg=id=>{const t=team(s,id),rows=[t.stats,...prior.map(h=>h.records?.[id]).filter(Boolean)];const games=rows.reduce((n,r)=>n+r.p,0),pts=rows.reduce((n,r)=>n+r.pts,0);return games?pts/games:0;};
    const byAverage=[...annual].sort((a,b)=>avg(a)-avg(b)||annual.indexOf(b)-annual.indexOf(a));
    const one=byAverage[0],two=annual.slice().reverse().find(id=>id!==one);return [one,two];
  }
  function v18401ARTies(s,period,phase){
    const M=s.v18401Arg,P=M.periods[period];if(P.ties[phase])return P.ties[phase];
    let pairs=[],seeds;
    if(phase==='r16'){
      if(P.regularPlayed!==M.regularRounds*15)throw Error('Argentina: fase regular incompleta.');
      const blocked=new Set(period==='clausura'?v18401ARDown(s):[]);
      const ranked=M.groups.map(g=>v18401AROrder(g,P.standings)),qualified=ranked.map(g=>g.filter(id=>!blocked.has(id)));
      seeds=Object.fromEntries(ranked.flatMap(g=>g.map((id,i)=>[id,i+1])));
      if(qualified.length===2){
        const [A,B]=qualified;for(let i=0;i<4;i++)pairs.push([A[i],B[7-i]],[B[i],A[7-i]]);
      }else{
        const q=qualified[0].slice(0,16);for(let i=0;i<8;i++)pairs.push([q[i],q[15-i]]);
      }
      P.seed=seeds;
    }else{
      const prior={qf:'r16',sf:'qf',final:'sf'}[phase],prev=P.ties[prior]||[],wins=prev.map(t=>t.winner);
      if(wins.some(x=>!x)||wins.length!==({qf:8,sf:4,final:2}[phase]))throw Error('Argentina: mata-mata anterior incompleto.');
      const links=phase==='qf'?(M.groups.length===2?[[0,7],[1,6],[2,5],[3,4]]:[[0,7],[1,6],[2,5],[3,4]]):phase==='sf'?[[0,3],[1,2]]:[[0,1]];
      pairs=links.map(([a,b])=>[wins[a],wins[b]]);
    }
    if(pairs.some(p=>!p[0]||!p[1])||new Set(pairs.flat()).size!==pairs.length*2)throw Error('Argentina: cruzamento inválido.');
    const better=(a,b)=>P.seed[a]-P.seed[b]||v18401AROrder([a,b],P.standings).indexOf(a)-v18401AROrder([a,b],P.standings).indexOf(b);
    return P.ties[phase]=pairs.map(([a,b])=>better(a,b)<=0?{home:a,away:b,winner:null}:{home:b,away:a,winner:null});
  }
  function v18401ARPrepare(s){
    const d=s.schedule?.[s.day],plan=d?.v18401ARPlan;
    if(!v18401ArgActive(s)||!plan||d.v18401ARPrepared)return;
    const ties=v18401ARTies(s,plan.period,plan.phase);
    ties.forEach((t,i)=>d.fixtures.push({id:'ARG'+s.year+'-'+plan.period+'-'+plan.phase+'-'+i,home:t.home,away:t.away,country:'arg',division:1,knockout:true,neutral:plan.phase==='final',leg:1,legs:1,result:null,v18401AR:{period:plan.period,phase:plan.phase,tie:i}}));
    d.v18401ARPrepared=true;
  }
  function v18401ARStatKey(period){return 'league:arg:1:'+period;}
  function v18401ARPhaseStats(s,f,m,bucket){
    for(const [ix,side] of m.sides.entries()){
      const t=team(s,side.id);
      for(const [id,mins] of Object.entries(side.minutes||{})){if(mins<=0)continue;const p=player(s,id);if(!p)continue;const row=statRow(s,bucket,p,t);row.apps++;row.minutes+=mins;if(row.byClub){row.byClub[t.id].apps++;row.byClub[t.id].minutes+=mins;}}
      for(const e of (m.events||[]).filter(e=>e.type==='goal'&&Number(e.side)===ix)){const p=player(s,e.pid);if(!p)continue;const r=statRow(s,bucket,p,t);r.goals++;if(r.byClub)r.byClub[t.id].goals++;if(e.assist&&player(s,e.assist)){const ar=statRow(s,bucket,player(s,e.assist),t);ar.assists++;if(ar.byClub)ar.byClub[t.id].assists++;}}
    }
  }
  function v18401ARLiveSnapshot(s){
    const M=s?.v18401Arg;if(!M)return null;
    const {annualScorerStats,...header}=M;
    return {...header,periods:Object.fromEntries(Object.entries(M.periods).map(([k,{scorerStats,...p}])=>[k,p]))};
  }
  function v18401ARScorers(s,key){
    const M=s.v18401Arg,bucket=key==='league:arg:1'?M.annualScorerStats:M.periods[key.split(':').at(-1)].scorerStats;
    const r=Object.values(bucket||{}).filter(x=>Number(x.goals)>0),max=r.reduce((a,x)=>Math.max(a,Number(x.goals)),0);
    return r.filter(x=>Number(x.goals)===max).map(x=>{const club=Object.entries(x.byClub||{}).sort((a,b)=>Number(b[1].goals)-Number(a[1].goals))[0]?.[0]||Object.keys(x.clubs||{})[0]||x.club||null;return {id:String(x.id),name:x.name,goals:max,club,clubName:x.clubs?.[club]||team(s,club)?.name||''};});
  }
  function v18401ARArchive(s,key,winner,runner,label){
    if(!winner||!runner)return;
    v18110RecordChampion(s,winner,key,label,key==='league:arg:1'?200:150);
    const row={year:s.year,kind:'league',country:'arg',division:1,competition:key,champion:winner,championName:team(s,winner)?.name||winner,runner,runnerName:team(s,runner)?.name||runner,scorers:v18401ARScorers(s,key)};
    s.v18322Champions=[row,...(s.v18322Champions||[]).filter(x=>Number(x.year)!==Number(s.year)||x.competition!==key)];
  }
  function v18401ARRecord(s,f,m){
    if(!v18401ArgActive(s)||!f?.v18401AR||!f.result||f.v18401ARRecorded)return;
    const meta=f.v18401AR,M=s.v18401Arg,P=M.periods[meta.period],r=f.result;
    if(m){v18401ARPhaseStats(s,f,m,P.scorerStats);if(meta.phase==='regular')v18401ARPhaseStats(s,f,m,M.annualScorerStats);}
    if(meta.phase==='regular'){
      v661RecordStat(P.standings,f.home,r.home,r.away);v661RecordStat(P.standings,f.away,r.away,r.home);
      P.regularPlayed++;
      if(meta.period==='clausura'&&P.regularPlayed===M.regularRounds*15){
        const annual=v18401ARAnnual(s);M.annualDone=true;M.annualChampion=annual[0];M.annualRunnerUp=annual[1];M.relegated=v18401ARDown(s);
        v18401ARArchive(s,'league:arg:1',annual[0],annual[1],'Argentina · Campeão de Liga');
      }
    }else{
      const tie=P.ties[meta.phase]?.[meta.tie],winner=r.winner||m?.pens?.winner;
      if(!tie||![f.home,f.away].includes(winner))throw Error('Argentina: mata-mata sem vencedor.');
      tie.winner=winner;tie.result={home:r.home,away:r.away,pens:r.pens||null};
      if(meta.phase==='final'){P.champion=winner;P.runnerUp=winner===f.home?f.away:f.home;const title=meta.period==='apertura'?'Apertura':'Clausura';v18401ARArchive(s,v18401ARStatKey(meta.period),P.champion,P.runnerUp,'Argentina · '+title);}
    }
    f.v18401ARRecorded=true;
  }
  const v18401ARBaseTable=table;
  table=function(s,c=human(s).country,division=human(s).division){
    if(c==='arg'&&Number(division)===1&&v18401ArgActive(s))return v18401ARAnnual(s).map(id=>team(s,id));
    return v18401ARBaseTable(s,c,division);
  };
  const v18401ARBaseSetup=setupSeason;
  setupSeason=function(s){const created=v18401ARCreate(s);const out=v18401ARBaseSetup(s);v18401ARInstall(s,created);return out;};
  const v18401ARBasePrepare=v4_prepareStage;
  v4_prepareStage=function(s){v18401ARPrepare(s);return v18401ARBasePrepare(s);};
  const v18401ARBaseResult=applyIntlResult;
  applyIntlResult=function(s,f,m){
    const special=v18401ArgActive(s)&&v18401ARPlayoff(f);
    // Base match simulation still books appearances, goals, discipline, coach
    // performance and finances. Elimination matches must never add annual points.
    const prior=special?[f.home,f.away].map(id=>[team(s,id),copy(team(s,id).stats)]):null;
    const r=v18401ARBaseResult(s,f,m);
    if(prior)for(const [t,st] of prior)t.stats=st;
    if(v18401ArgActive(s)&&f.v18401AR)v18401ARRecord(s,f,m);
    return r;
  };
  const v18401ARBaseComplete=completeSeason;
  completeSeason=function(s){
    if(v18401ArgActive(s)){
      const M=s.v18401Arg;if(!M.annualDone||V18401_AR_P.some(p=>!M.periods[p].champion))throw Error('Argentina: temporada ainda não concluída.');
      const records=Object.fromEntries(M.participants.map(id=>{const st=team(s,id).stats;return [id,{p:st.p,pts:st.pts}];}));
      s.v18401ArgHistory=[{year:s.year,records,apertura:M.periods.apertura.champion,clausura:M.periods.clausura.champion},...(s.v18401ArgHistory||[]).filter(x=>x.year!==s.year)].slice(0,3);
    }
    const out=v18401ARBaseComplete(s);
    if(v18401ArgActive(s)&&s.seasonDone){
      const M=s.v18401Arg,m=s.movements?.find(x=>x.country==='arg'),link=m?.links?.find(x=>Number(x.upper)===1&&Number(x.lower)===2);
      if(link&&link.down.length===2){link.down=[...M.relegated];m.down=[...M.relegated];const world=s.worldHistory?.find(x=>Number(x.year)===Number(s.year))?.countries?.find(x=>x.country==='arg');if(world){world.down=[...M.relegated];const old=world.links?.find(x=>Number(x.upper)===1&&Number(x.lower)===2);if(old)old.down=[...M.relegated];}}
    }
    return out;
  };
"""
UI=r"""
/* FUTBR_ARGENTINA_TOURNAMENTS_UI_18401 */
let v18401ARView='auto';
const v18401ARPreviousLeagueTable=v54LeagueTable;
function v18401ARTabTable(ids,map,title,qualify=0){
 const rows=ids.slice().sort((a,b)=>{const A=map[a],B=map[b];return B.pts-A.pts||(B.gf-B.ga)-(A.gf-A.ga)||B.gf-A.gf||String(a).localeCompare(String(b));});
 return '<section class="panel v54-standings-panel v663-standing-card"><div class="panel-head"><h3>'+esc(title)+'</h3><span class="tiny muted">'+rows.length+' clubes</span></div><div class="table-scroll"><table class="v54-standings-table"><thead><tr><th>#</th><th>Clube</th>'+['PTS','J','V','E','D','GP','GC','SG'].map(x=>'<th class="number">'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map((id,i)=>{const t=E.team(state,id),x=map[id],cls=(state.userEmployed&&id===state.user?'is-user ':'')+(i<qualify?'v663-zone-qualify':'');return '<tr class="'+cls+'"><td>'+(i+1)+'</td><td><span class="flex">'+badge(t,'small')+teamButton(t)+'</span></td>'+[x.pts,x.p,x.w,x.d,x.l,x.gf,x.ga,x.gf-x.ga].map((v,j)=>'<td class="number '+(j===0?'strong green':'')+'">'+v+'</td>').join('')+'</tr>';}).join('')+'</tbody></table></div></section>';
}
function v18401ARPage(M){
 const view=v18401ARView==='auto'?(M.periods.apertura.champion?'clausura':'apertura'):v18401ARView;
 const label={apertura:'Apertura',clausura:'Clausura',annual:'Tabela anual'},tabs=['apertura','clausura','annual'].map(k=>'<button class="btn small '+(view===k?'primary':'ghost')+'" data-v18401-ar="'+k+'" aria-pressed="'+(view===k)+'">'+label[k]+'</button>').join('');
 const titleFor=(id)=>id&&E.team(state,id)?teamButton(E.team(state,id)):'';
 const P=M.periods[view],reg=M.regularRounds;
 const top='<section class="panel"><div class="panel-head"><div><h3>Argentina · 1ª divisão</h3><div class="tiny muted">'+(M.groups.length===2?'Duas zonas de 15 · '+reg+' jogos por torneio':'Tabela única · '+reg+' jogos por torneio')+' · mata-mata com 16 clubes</div></div><div class="flex" style="flex-wrap:wrap">'+tabs+'</div></div></section>';
 if(view==='annual'){
  const map=Object.fromEntries(M.participants.map(id=>[id,E.team(state,id).stats]));
  return '<div style="display:grid;gap:10px;min-height:0;overflow:auto">'+top+v18401ARTabTable(M.participants,map,'Tabela geral · '+(reg*2)+' jogos por clube')+(M.annualChampion?'<section class="panel"><div class="panel-body">Campeão de Liga: '+titleFor(M.annualChampion)+' · Vice: '+titleFor(M.annualRunnerUp)+'</div></section>':'')+(M.relegated?.length?'<section class="panel"><div class="panel-body">Rebaixados: '+M.relegated.map(titleFor).join(' · ')+'</div></section>':'')+'</div>';
 }
 const phases={r16:'Oitavas de final',qf:'Quartas de final',sf:'Semifinais',final:'Final'};
 const finals=Object.entries(phases).map(([phase,name])=>{
  const ties=P.ties[phase]||[];return '<section class="panel"><div class="panel-head"><h3>'+name+'</h3></div><div class="panel-body">'+(ties.length?ties.map(t=>'<div class="flex" style="justify-content:space-between;gap:8px;padding:6px 0;border-bottom:1px solid var(--line)"><span>'+titleFor(t.home)+'</span><b>'+ (t.result?t.result.home+' × '+t.result.away+(t.result.pens?' (pên. '+t.result.pens.join(' × ')+')':''):'A disputar')+'</b><span>'+titleFor(t.away)+'</span></div>').join(''):'<p class="tiny muted">Aguardando classificação</p>')+'</div></section>';
 }).join('');
 return '<div style="display:grid;gap:10px;min-height:0;overflow:auto">'+top+(P.champion?'<section class="panel"><div class="panel-body"><b>Campeão do '+label[view]+':</b> '+titleFor(P.champion)+' · Vice: '+titleFor(P.runnerUp)+'</div></section>':'')+'<div class="v663-c-quads">'+M.groups.map((g,i)=>v18401ARTabTable(g,P.standings,M.groups.length===2?'Zona '+String.fromCharCode(65+i):'Classificação',M.groups.length===2?8:16)).join('')+'</div><div class="v663-c-quads">'+finals+'</div></div>';
}
v54LeagueTable=function(){const M=v53Sim?.active&&state?.v18401ArgLive?.year===state?.year?state.v18401ArgLive:state?.v18401Arg;if(selectedCountry()==='arg'&&Number(selectedDivision())===1&&M?.year===state.year)return v18401ARPage(M);return v18401ARPreviousLeagueTable();};
document.addEventListener('click',e=>{const b=e.target.closest?.('[data-v18401-ar]');if(!b)return;v18401ARView=b.dataset.v18401Ar;render();},true);
"""
def main():
    root=Path(sys.argv[1]).resolve();p=root/'src/index.html';s=p.read_text(encoding='utf8')
    data=json.loads(DATA.read_text());assert len(set(sum(data['groups2026'],[])))==30
    before=hashlib.sha256((root/'src/assets/data/rosters.v310.bin').read_bytes()).hexdigest()
    # Skip generic league generation and the round-robin repair only when the new
    # season explicitly owns the special model. Legacy 58-match calendars remain valid.
    a="rounds=c.id==='bra'&&Number(div)>=3?[]:c.id==='usa'&&Number(div)===1?Array.from({length:38},()=>[]):v628DomesticLeagueRounds(leagueIds);"
    s=replace(s,a,a.replace('rounds=',"rounds=c.id==='arg'&&Number(div)===1&&v18401ArgActive(s)?Array.from({length:(s.v18401Arg.regularRounds+4)*2},()=>[]):"))
    s=replace(s,"function v100CoreSkipLeague(ct,div,ids){return", "function v100CoreSkipLeague(ct,div,ids,s){return (ct==='arg'&&div===1&&v18401ArgActive(s))||")
    assert s.count('v100CoreSkipLeague(g.ct,g.div,ids)')==2
    s=s.replace('v100CoreSkipLeague(g.ct,g.div,ids)','v100CoreSkipLeague(g.ct,g.div,ids,s)')
    # The older human league audit and title index must not add playoff results to annual standings.
    s=replace(s,'if(!f?.result||(f.home!==clubId&&f.away!==clubId))continue;','if(!f?.result||v18401ARPlayoff(f)||(f.home!==clubId&&f.away!==clubId))continue;')
    s=replace(s,"if(!ct||div<1||div>4||(ct==='bra'&&div>=3)||(ct==='usa'&&div===1))continue;","if(!ct||div<1||div>4||v18401ARPlayoff(f)||(ct==='bra'&&div>=3)||(ct==='usa'&&div===1))continue;")
    s=replace(s,"for(const f of stage.fixtures||[]){\n        const key='league:'+String(f?.country||'')", "for(const f of stage.fixtures||[]){\n        if(v18401ARPlayoff(f))continue;\n        const key='league:'+String(f?.country||'')")
    # Prior tournament champions get first access; the cup winner is protected if
    # distinct, while remaining places fall to the annual ranking.
    a="      }else{\n        v511FillFromOrder(direct,order,V511_LIB_DIRECT[ct],blocked);"
    b="""      }else if(ct==='arg'&&s.year>2026&&s.v18401ArgHistory?.some(h=>h.year===s.year-1)){
        const prev=s.v18401ArgHistory.find(h=>h.year===s.year-1),world=v511PrevWorld(s,'arg');
        const winners=[prev.apertura,prev.clausura,world?.cup].filter(id=>id&&team(s,id));
        if(world?.cup&&winners.slice(0,2).includes(world.cup)&&world.cupRunner&&team(s,world.cupRunner))winners.push(world.cupRunner);
        v511FillFromOrder(direct,[...new Set([...winners,...order])],V511_LIB_DIRECT[ct],blocked);
        v511FillFromOrder(p2,order,V511_LIB_P2[ct]||0,blocked);
      }else{
        v511FillFromOrder(direct,order,V511_LIB_DIRECT[ct],blocked);"""
    s=replace(s,a,b)
    # Distinct labels for the two tournament titles in the historical filters.
    s=replace(s,"if(pieces[0]==='league')return v18322CountryLabel(pieces[1])+' · '+pieces[2]+'ª divisão';",
      "if(pieces[0]==='league'&&pieces[1]==='arg'&&pieces[2]==='1'&&pieces[3])return 'Argentina · '+(pieces[3]==='apertura'?'Apertura':'Clausura');\n if(pieces[0]==='league')return v18322CountryLabel(pieces[1])+' · '+pieces[2]+'ª divisão';")
    s=replace(s,"add('league',c.id,div,key,champ,runner,v18322Scorers(s.competitionStats?.[key]));",
      "add('league',c.id,div,key,champ,runner,key==='league:arg:1'&&s.v18401Arg?.year===s.year?v18322Scorers(s.v18401Arg.annualScorerStats):v18322Scorers(s.competitionStats?.[key]));")
    # While the worker owns the world, publish only the compact standings and
    # bracket snapshot on Argentina matchdays. The full save keeps scorer maps
    # and history; they are not retransmitted each live round.
    a="if(world.braLower&&(rawStage?.fixtures||[]).some(f=>f?.v661Brazil))root.braLower=world.braLower;"
    b=a+'''\n  if(world.v18401Arg&&(rawStage?.fixtures||[]).some(f=>f?.v18401AR)){
   root.v18401ArgLive=E.v18401ARLiveSnapshot(world);
  }'''
    s=replace(s,a,b)
    a='return {v18395Record,'
    s=replace(s,a,ENGINE.replace('__DATA__',json.dumps(data,ensure_ascii=False,separators=(',',':')))+ '\n  '+a+'v18401ARLiveSnapshot,')
    a=s.index('let state=null,saved=null');b=s.index('</script>',a);at=s.rfind('})();',a,b);assert at>=a
    s=s[:at]+UI+'\n'+s[at:]
    p.write_text(s,encoding='utf8')
    assert before==hashlib.sha256((root/'src/assets/data/rosters.v310.bin').read_bytes()).hexdigest()
    report={'ok':True,'version':'18.401.0','sourceReferences':data['sources'],'unchangedRosterBinary':True,'newSeasonOnly':True,'official2026Zones':True,'2027AnnouncedFormat':True}
    (root/'argentina-tournaments-18401-install.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report))
if __name__=='__main__':main()
