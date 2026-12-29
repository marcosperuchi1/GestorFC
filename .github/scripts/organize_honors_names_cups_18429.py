"""Organized player honors, deterministic placeholder repair, three native league cups."""
from pathlib import Path
import sys,json,hashlib,re
VERSION='18.429.0'
PREDECESSOR='18.428.0'
PUBLISHED_PREDECESSOR_SHA256='77158f40ad3a15c55194fd3e7a1b9352da74b90b75a77e5b782c1eddc81ec299'
MARK='FUTBR_HONORS_NAMES_LEAGUE_CUPS_18429'
NAMES={'efl_cup':'Copa da Liga Inglesa (EFL Cup)','scottish_league_cup':'Copa da Liga Escocesa','portuguese_league_cup':'Taça da Liga Portuguesa'}
NAME_JS=r"""
function v18429RepairName(p,seed){
 if(!p||typeof p.name!=='string')return false;
 const old=p.name.trim(),placeholder=/^(?:fict[ií]ci[oa]\s+[A-Z0-9]{1,12}(?:[\s-]+\d+)?|(?:fict[ií]ci[oa]|fictional|placeholder|jogador|player)\s+(?:[A-Z0-9]{1,12}[\s-]+)?\d+)$/iu.test(old);
 if(!placeholder)return false;
 const nat=String(p.natCode||'UNK').toUpperCase();
 const pools={
 ROU:[['Andrei','Mihai','Radu','Alexandru','Vlad','Ionuț','Matei','Darius','Gabriel','Ștefan','Sorin','Nicolae','Florin','Cătălin','Rareș','Cristian'],['Popescu','Ionescu','Dumitrescu','Stan','Marin','Stoica','Radu','Tudor','Dobre','Munteanu','Ilie','Petrescu','Neagu','Matei','Enache','Moldovan']],
 BRA:[['Lucas','Gabriel','Rafael','Caio','João','Felipe','Matheus','André','Pedro','Gustavo','Bruno','Daniel'],['Almeida','Ferreira','Mendes','Rocha','Santos','Costa','Martins','Vieira','Barros','Ribeiro','Lopes','Cardoso']],
 POR:[['João','Diogo','Tiago','Gonçalo','Rui','André','Miguel','Tomás'],['Sousa','Pereira','Lopes','Moreira','Mendes','Almeida','Correia','Pinto','Nunes','Rocha']],
 ENG:[['Oliver','Jack','George','Harry','Lewis','Ethan','James','Alfie'],['Bennett','Miller','Carter','Hughes','Walker','Parker','Reed','Clarke','Morgan','Watson']],
 SCO:[['Callum','Ewan','Finlay','Jamie','Lewis','Ross','Fraser','Alasdair'],['McLeod','Douglas','Graham','Fraser','Stewart','Cameron','Reid','Duncan']],
 ESP:[['Pablo','Iker','Álex','Diego','Álvaro','Hugo','Sergio','Iván'],['García','Romero','Serrano','Molina','Soler','Vega','Navarro','Martín']],
 ARG:[['Mateo','Nicolás','Tomás','Julián','Facundo','Santiago','Lautaro','Ignacio'],['Gómez','Fernández','Pérez','López','González','Martínez','Romero','Acosta']],
 FRA:[['Lucas','Hugo','Nathan','Louis','Enzo','Rayan','Amine','Théo'],['Moreau','Laurent','Faure','Roux','Leroy','Garnier','Dupont','Henry']],
 GER:[['Lukas','Felix','Jonas','Leon','Finn','Emil','Paul','Niklas'],['Weber','Fischer','Wagner','Schulz','Becker','Hoffmann','Bauer','Klein']],
 ITA:[['Luca','Matteo','Lorenzo','Andrea','Davide','Marco','Nicolò','Simone'],['Rossi','Conti','Marino','Greco','Costa','Rizzo','Moretti','Ferrari']],
 NED:[['Daan','Sem','Luuk','Finn','Bram','Sven','Thijs','Niels'],['de Vries','Bakker','Visser','Smit','de Boer','Mulder','de Groot','Bos']],
 POL:[['Jakub','Kacper','Piotr','Mateusz','Adam','Bartosz','Michał','Tomasz'],['Nowak','Kowalski','Wiśniewski','Wójcik','Kamiński','Lewandowski','Zieliński','Szymański']],
 };
 const latin=new Set(['URU','PAR','CHI','COL','ECU','PER','BOL','VEN','MEX','CRC','PAN','HON','GUA','SLV']);
 const english=new Set(['USA','CAN','AUS','NZL','IRL','WAL','NIR','JAM','TRI']);
 const arab=new Set(['KSA','QAT','UAE','EGY','MAR','ALG','TUN','IRQ','JOR','LBN','BHR','OMA','KUW','SYR','YEM','SDN']);
 const africa=new Set(['SEN','CIV','MLI','GUI','NGA','GHA','CMR','BEN','TOG','BFA','GAB','COD','CGO']);
 const eastern=new Set(['SRB','BIH','CRO','SVK','SVN','MNE','MKD','BUL','UKR','RUS','BLR']);
 const q=pools[nat]||(latin.has(nat)?pools.ARG:english.has(nat)?pools.ENG:arab.has(nat)?[['Omar','Youssef','Karim','Ahmed','Rami','Hassan','Hamza','Sami'],['Haddad','Mansour','Saleh','Nasser','Khalil','Amrani','Fadel','Hamdan']]:africa.has(nat)?[['Moussa','Ibrahim','Amadou','Abdou','Lamine','Mamadou','Sékou','Ousmane'],['Diallo','Traoré','Keita','Touré','Sow','Camara','Konaté','Diop']]:eastern.has(nat)?[['Luka','Marko','Nikola','Ivan','Filip','Petar','Stefan','Milan'],['Petrović','Nikolić','Kovačević','Ilić','Marković','Jovanović','Pavlović','Tomić']]:['JPN'].includes(nat)?[['Haruto','Yuto','Sota','Riku','Ren','Kaito','Takumi','Daichi'],['Sato','Suzuki','Tanaka','Watanabe','Ito','Yamamoto','Nakamura','Kobayashi']]:pools.ENG);
 let h=2166136261;for(const ch of nat+'|'+old+'|'+String(seed||p.identityKey||p.id||'')){h=Math.imul(h^ch.charCodeAt(0),16777619)>>>0;}
 const f=q[0][h%q[0].length],l=q[1][(h>>>8)%q[1].length],l2=q[1][(h>>>17)%q[1].length];
 p.name=f+' '+l+(l2!==l?' '+l2:'');return true;
}
function v18429RepairCareer(s){
 if(!s?.players||s.v18429NamesRepaired)return 0;
 const renamed=new Map();let count=0;
 const fix=(p,id)=>{if(!p||typeof p.name!=='string')return;if(renamed.has(String(id))){if(/^(?:fict[ií]ci[oa]\s+[A-Z0-9]{1,12}(?:[\s-]+\d+)?|(?:fict[ií]ci[oa]|fictional|placeholder|jogador|player)\s+(?:[A-Z0-9]{1,12}[\s-]+)?\d+)$/iu.test(p.name.trim()))p.name=renamed.get(String(id));return;}if(v18429RepairName(p,id)){renamed.set(String(id),p.name);count++;}};
 for(const id in s.players)fix(s.players[id],id);
 // Stream over existing records; no archive copy or JSON serialization.
 for(const id in s.allTimeStats||{})fix(s.allTimeStats[id],id);
 for(const db of Object.values(s.competitionStats||{}))for(const id in db)fix(db[id],id);
 for(const a of s.scorerArchive||[])for(const db of Object.values(a.competitions||{}))for(const id in db)fix(db[id],id);
 for(const db of [s.retiredPlayers,s.v96RetiredPlayers,s.retirementArchive])if(db)for(const id in db){const r=db[id];if(r&&typeof r==='object'){const key=r.id||r.playerId||r.profile?.id||id;fix(r,key);fix(r.profile,key);}}
 s.v18429NamesRepaired=true;return count;
}
"""
# National cup days share nine slots across three countries. Separate from
# existing league, domestic and continental days; ordinary native fixtures.
ENGINE=r"""
  /* FUTBR_HONORS_NAMES_LEAGUE_CUPS_18429 */
  const V18429_CUPS=['efl_cup','scottish_league_cup','portuguese_league_cup'];
  function v18429Eligible(s,ct,max=4){return s.teams.filter(t=>t.country===ct&&!t.v18397Inactive&&Number(t.division)<=max&&!t.v18413Reserve&&!/ (?:B|II|U23)$/i.test(t.name||''));}
  function v18429Europe(s,ct){return [...new Set(['ucl','uel','uecl'].flatMap(k=>s.competitions[k]?.participants||[]))].filter(id=>team(s,id)?.country===ct);}
  function v18429Shuffle(s,ids,key){return [...ids].sort((a,b)=>hash5(s.year+'|'+key+'|'+a)-hash5(s.year+'|'+key+'|'+b)||String(a).localeCompare(String(b)));}
  function v18429Tie(a=null,b=null){return {a,b,score:[0,0],winner:null,results:[]};}
  function v18429Plan(s){
    const days=new Map(),place=(c,phase,slot,target=null,leg=1,legs=1,extra={})=>{
      c.v18429Plan??={};if(phase!=='groups'&&leg===1){c.v18429Plan[phase]={target,...extra};c.rounds[phase]=Array.from({length:extra.matches??target},()=>v18429Tie());}
      if(!days.has(slot))days.set(slot,{type:'leaguecup',round:slot,label:'Copas da Liga',fixtures:[],v18429Stages:[]});
      days.get(slot).v18429Stages.push({id:c.id,phase,leg,legs,index:extra.index});
    };
    const make=(id,name,ids,format='knockout')=>{const c=newCompetition(s,id,name,'Nacional',format,ids);c.v18429LeagueCup=true;c.v18429Byes={};return c;};
    const en=v18429Eligible(s,'eng'),pl=en.filter(t=>Number(t.division)===1).map(t=>t.id),efl=en.filter(t=>Number(t.division)>1).map(t=>t.id);
    const eu=v18429Europe(s,'eng').filter(id=>pl.includes(id)),other=pl.filter(id=>!eu.includes(id)),need=64-pl.length-eu.length;
    if(en.length>=64&&need>0&&efl.length>=need&&efl.length<=need*4){
      const c=make('efl_cup','Copa da Liga Inglesa (EFL Cup)',[...efl,...pl]);
      c.qualification='Clubes das quatro primeiras divisões; clubes europeus entram na 3ª fase. Semifinais de ida e volta; final única.';
      const pre=Math.min(efl.length,need*2);
      if(pre<efl.length)place(c,'lc_pre',0,pre,1,1,{initial:efl,matches:efl.length-pre});
      place(c,'lc_r1',1,need,1,1,{from:pre<efl.length?'lc_pre':null,initial:pre<efl.length?[]:efl,matches:pre-need});
      place(c,'lc_r2',2,32-eu.length,1,1,{from:'lc_r1',late:other,matches:32-eu.length});
      place(c,'lc_r3',4,16,1,1,{from:'lc_r2',late:eu,matches:16});
      place(c,'r16',5,8,1,1,{from:'lc_r3'});
      place(c,'qf',6,4,1,1,{from:'r16'});
      place(c,'sf',7,2,1,2,{from:'qf'});place(c,'sf',8,2,2,2);
      place(c,'final',9,1,1,1,{from:'sf'});
    }
    const sc=v18429Eligible(s,'sco'),se=v18429Europe(s,'sco').filter(id=>sc.some(t=>t.id===id)).slice(0,8);
    const sg=sc.filter(t=>!se.includes(t.id)).sort((a,b)=>a.division-b.division||b.base-a.base||a.id.localeCompare(b.id)).slice(0,40).map(t=>t.id);
    if(sg.length>=24&&se.length<=8){
      const c=make('scottish_league_cup','Copa da Liga Escocesa',[...sg,...se],'groups');
      c.qualification='Oito grupos; 3 pontos por vitória, empate com pênaltis e ponto extra. Vencedores e melhores segundos, mais os europeus, completam as oitavas. Vagas adaptadas aos clubes ativos.';
      const ordered=v18429Shuffle(s,sg,c.id);c.groups=Array.from({length:8},()=>[]);
      ordered.forEach((id,i)=>c.groups[i%8].push(id));c.groupSchedule=[];
      // Explicit round robin for odd groups (one bye per round).
      c.groups.forEach((g,gi)=>{let wheel=[...g];if(wheel.length%2)wheel.push(null);for(let r=0;r<wheel.length-1;r++){c.groupSchedule[r]??=[];for(let i=0;i<wheel.length/2;i++){let a=wheel[i],b=wheel[wheel.length-1-i];if(a&&b)c.groupSchedule[r].push({home:(r+i)%2?b:a,away:(r+i)%2?a:b,group:gi});}wheel=[wheel[0],wheel.at(-1),...wheel.slice(1,-1)];}});
      c.v18429Europe=se;c.groupSchedule.forEach((_,i)=>place(c,'groups',i,null,1,1,{index:i}));
      place(c,'r16',5,8,1,1,{groups:true});place(c,'qf',6,4,1,1,{from:'r16'});
      place(c,'sf',7,2,1,1,{from:'qf'});place(c,'final',9,1,1,1,{from:'sf'});
    }
    const pt=v18429Eligible(s,'por',2),valid=id=>!!team(s,id)&&team(s,id).country==='por'&&!/ B$/i.test(team(s,id).name||'');
    const prev=(s.v652ClubPerformanceHistory||[]).find(h=>Number(h.year)===Number(s.year)-1);
    const order=div=>Object.entries(prev?.clubs||{}).filter(([id,r])=>valid(id)&&Number(r.division)===div&&Number(r.leaguePos)>0).sort((a,b)=>a[1].leaguePos-b[1].leaguePos).map(([id])=>id);
    let top=order(1).slice(0,6),lower=order(2).slice(0,2);
    if(!prev&&Number(s.year)===2026){
      const find=names=>names.map(rx=>pt.find(t=>rx.test(t.name))?.id).filter(Boolean);
      top=find([/^FC Porto$/i,/^Sporting CP$/i,/^(?:SL )?Benfica$/i,/^SC Braga$/i,/Famalicão/i,/Gil Vicente/i]);lower=find([/Marítimo/i,/Académico de Viseu/i]);
    }
    if(top.length===6&&lower.length===2&&new Set([...top,...lower]).size===8){
      const c=make('portuguese_league_cup','Taça da Liga Portuguesa',[...top,...lower]);
      c.qualification='Seis melhores da primeira divisão e dois da segunda na temporada anterior; quartas e Final Four, jogo único.';
      place(c,'qf',4,4,1,1,{initial:[...top,...lower]});place(c,'sf',7,2,1,1,{from:'qf'});place(c,'final',9,1,1,1,{from:'sf'});
    }
    return [...days.values()].sort((a,b)=>a.round-b.round);
  }
  function v18429Prepare(s,d){
    const used=new Set(),added=[];
    for(const stage of d.v18429Stages||[]){
      const {id,phase,leg,legs,index}=stage,c=s.competitions[id];if(!c?.v18429LeagueCup)throw Error('Copa da Liga ausente');
      if(phase==='groups'){
        for(const [i,f] of (c.groupSchedule[index]||[]).entries())added.push({...f,id:'LC'+s.year+'-'+id+'-G'+index+'-'+i,competition:id,country:'international',division:null,phase:'groups',leg:1,legs:1,knockout:true,aggregate:[0,0],final:false,result:null});
        continue;
      }
      if(leg===1){
        const plan=c.v18429Plan[phase];let ids=[...(plan.initial||[]),...(plan.late||[])];
        if(plan.from){const previous=c.rounds[plan.from];if(!previous?.length||previous.some(t=>!t.winner))throw Error(c.name+': fase anterior incompleta');ids.push(...(c.v18429Byes[plan.from]||[]),...previous.map(t=>t.winner));}
        if(plan.groups){
          const compare=(a,b)=>{const x=c.standings[a],y=c.standings[b];return y.pts-x.pts||(y.gf-y.ga)-(x.gf-x.ga)||y.gf-x.gf||y.w-x.w||hash5(a)-hash5(b);};
          const groups=c.groups.map(g=>{if(g.some(id=>c.standings[id].p!==g.length-1))throw Error(c.name+': grupo incompleto');return [...g].sort(compare);});
          ids=[...groups.map(g=>g[0]),...groups.map(g=>g[1]).sort(compare).slice(0,8-c.v18429Europe.length),...c.v18429Europe];
        }
        if(new Set(ids).size!==ids.length||ids.some(x=>!c.participants.includes(x))||ids.length<plan.target||ids.length>2*plan.target)throw Error(c.name+': vagas inconsistentes');
        ids=v18429Shuffle(s,ids,id+'|'+phase);const n=ids.length-plan.target,byes=ids.slice(0,ids.length-2*n),draw=ids.slice(byes.length);
        c.v18429Byes[phase]=byes;c.rounds[phase]=Array.from({length:n},(_,i)=>v18429Tie(draw[2*i],draw[2*i+1]));
      }
      for(const [i,t] of c.rounds[phase].entries()){
        if(!t.a||!t.b||t.a===t.b)throw Error(c.name+': confronto inválido');
        added.push({id:'LC'+s.year+'-'+id+'-'+phase+'-'+i+'-'+leg,home:leg===1?t.a:t.b,away:leg===1?t.b:t.a,competition:id,country:'international',division:null,phase,tieIndex:i,leg,legs,knockout:leg===legs,aggregate:leg===2?[t.score[1],t.score[0]]:[0,0],final:phase==='final',neutral:phase==='final'||(id==='portuguese_league_cup'&&phase==='sf'),result:null});
      }
    }
    for(const f of added){if(used.has(f.home)||used.has(f.away)||!team(s,f.home)||!team(s,f.away))throw Error('Conflito de calendário das Copas da Liga');used.add(f.home);used.add(f.away);}
    d.fixtures.push(...added);
  }
""" 
UI=r"""
/* FUTBR_PLAYER_HONOR_SECTIONS_18429 */
const v18429OldHonors=v123Honors;
function v18429HonorSections(rows){
 const map=new Map();
 for(const h of rows||[]){
  if(!h||!Number(h.year))continue;
  const key=String(h.key||h.name||'').toLowerCase().replace(/([:/._-])(?:19|20)\d{2}$/,'');
  const kind=h.kind==='scorer'?'scorer':h.kind==='national'||h.kind==='selection'||/^(?:nation:|national:|nt:)/.test(key)?'national':'club';
  const teamId=String(h.teamId||''),teamName=String(h.teamName||''),sig=[kind,key,teamId||teamName.toLowerCase()].join('|');
  let g=map.get(sig);if(!g){g={kind,key,name:String(h.name||'Conquista'),teamId,teamName,count:0,years:[],goals:0};map.set(sig,g);}
  const year=Number(h.year);if(g.years.some(y=>y.year===year))continue;
  const goals=Math.max(0,Number(h.goals)||0);g.years.push({year,goals});g.goals+=goals;g.count++;
 }
 const group=[...map.values()];group.forEach(g=>g.years.sort((a,b)=>b.year-a.year));
 const cat=g=>{const key=String(g.key||'').replace(/^scorer:/,'');return key==='cwc'||key==='icup'||key==='world'?0:/^(?:ucl|uel|uecl|lib|sud|afc|caf|ofc|concacaf)/.test(key)?1:key.startsWith('league:')?2:key.includes('supercup')||key.includes('supercopa')||key==='recopa'?4:3;};
 const order=(a,b)=>cat(a)-cat(b)||String(a.name).localeCompare(String(b.name),'pt-BR')||b.count-a.count||String(a.teamId||'').localeCompare(String(b.teamId||''));
 const groupKey=g=>g.kind==='scorer'?'scorer':g.kind==='national'||g.kind==='selection'||/^(?:nation:|national:|nt:)/.test(String(g.key))?'national':'club';
 return [['club','Títulos por clubes'],['national','Títulos por seleções'],['scorer','Artilharias']].map(([key,title])=>({key,title,groups:group.filter(x=>groupKey(x)===key).sort(order)})).filter(x=>x.groups.length);
}
v123Honors=function(p){
 const sections=v18429HonorSections(v123HonorsRows(p.id));if(!sections.length)return v18429OldHonors(p);
 return '<div class="v18429-honors">'+sections.map(s=>`<section class="v18429-honor-section"><header><h3>${s.title}</h3><span>${s.groups.reduce((n,g)=>n+g.count,0)} conquista(s)</span></header><div class="v123-honors v18384-player-honors">${s.groups.map(g=>{const club=g.teamId?E.team(state,g.teamId):null;return `<article class="v123-honor ${g.kind==='scorer'?'scorer':''}" data-v18384-group="1"><div class="v18429-honor-top"><h4>${esc(g.name)}</h4><b>${g.count} ${g.kind==='scorer'?(g.count===1?'artilharia':'artilharias'):(g.count===1?'título':'títulos')}</b></div><div class="v18429-honor-years">${g.years.map(y=>`<span>${esc(y.year)}${g.kind==='scorer'?' · '+esc(y.goals||0)+' gols':''}</span>`).join('')}</div>${g.kind==='scorer'?`<p class="tiny gold">${g.goals||0} gols nas artilharias</p>`:''}<div class="v123-honor-club">${club?badge(club,'small'):''}<div><strong>${esc(club?.name||g.teamName||'Equipe não registrada')}</strong><small>${club?esc(countryName(club.country)||''):''}</small></div></div></article>`;}).join('')}</div></section>`).join('')+'</div>';
};
const v18429OldPlayerLayout=v163PlayerLayout;
v163PlayerLayout=function(wrap){
 const panel=wrap?.querySelector('.v123-panel:not([hidden])');
 if(panel?.querySelector('.v18429-honors')){panel.style.overflowY='auto';const canvas=panel.querySelector('.v163-fit-canvas');if(canvas){canvas.style.width='100%';canvas.style.transform='none';}return;}
 if(panel)panel.style.removeProperty('overflow-y');
 return v18429OldPlayerLayout(wrap);
};
const v18429OldEnsure=v640EnsureState;
v640EnsureState=function(s=state){if(s?.players&&!s.v18429NamesRepaired&&s?.teams?.length&&s?.coaches&&Object.keys(s.coaches).length>=Math.max(2,Math.floor(s.teams.length*.75)))E.repairNames18429(s);return v18429OldEnsure(s);};
"""
CSS=r"""
#modal-root .v18429-honors{display:flex;flex-direction:column;gap:18px;padding:2px 0 16px}
#modal-root .v18429-honor-section>header{display:flex;align-items:center;justify-content:space-between;gap:12px;border-bottom:1px solid var(--line,rgba(255,255,255,.18));margin-bottom:9px;padding:3px 2px 8px}
#modal-root .v18429-honor-section h3{margin:0;font-size:15px}
#modal-root .v18429-honor-section>header>span{font-size:11px;opacity:.75}
#modal-root .v18429-honors .v123-honors{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px!important}
#modal-root .v18429-honors .v123-honor{display:flex;flex-direction:column;gap:9px;padding:12px 14px;min-height:130px;height:auto;min-width:0}
#modal-root .v18429-honor-top{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
#modal-root .v18429-honor-top h4{margin:0;line-height:1.25;overflow-wrap:anywhere}
#modal-root .v18429-honor-top b{font-size:12px;white-space:nowrap;opacity:.9}
#modal-root .v18429-honor-years{display:flex;gap:5px;flex-wrap:wrap}
#modal-root .v18429-honor-years span{border:1px solid rgba(255,255,255,.35);border-radius:20px;padding:4px 8px;font-size:12px}
#modal-root .v18429-honors .v123-honor-club{margin-top:auto}
@media(max-width:940px){#modal-root .v18429-honors .v123-honors{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:590px){#modal-root .v18429-honors .v123-honors{grid-template-columns:minmax(0,1fr)}}
"""
DECODER_NAME=NAME_JS.split('function v18429RepairCareer',1)[0]
UI_ANCHOR='return `<div class="v59-trophy-photo v510-trophy-real ${esc(g.type||\'other\')}"><img src="${entry.src}" alt="Réplica artística da taça ${esc(g.name)}" loading="lazy" decoding="async">${credit}<span class="v510-trophy-source">RÉPLICA</span></div>`;\n};'
# The last two gallery renderers may share this return statement. Use the
# complete gallery anchor rather than changing any earlier artwork.
def edits():
 names=json.dumps(NAMES,ensure_ascii=False,separators=(',',':'))
 ids="['efl_cup','scottish_league_cup','portuguese_league_cup']"
 return [
 ("  function v18428Tie(a,b)",ENGINE+NAME_JS+"\n  function v18428Tie(a,b)",'worker native cups and names'),
 ("continentalSetup(s);s.schedule.push(...v511SetupSupercups(s));const max=days.length;", "continentalSetup(s);s.schedule.push(...v511SetupSupercups(s),...v18429Plan(s));const max=days.length;",'three competitions only on new-season construction'),
 ("    if(d.type==='supercup'&&d.v18428Stages?.length)v18428Prepare(s,d);","    if(d.type==='leaguecup'){v18429Prepare(s,d);d.prepared=true;return;}\n    if(d.type==='supercup'&&d.v18428Stages?.length)v18428Prepare(s,d);",'native stage materialization'),
 ("if(d.type==='supercup')return -9+(Number(d.v18428Order??d.round)||0)*.35;","if(d.type==='leaguecup')return R([1.35,4.7,7.7,10.7,13.7,18.7,23.7,28.7,31.7,35.7][Number(d.round)]??35.7);\n    if(d.type==='supercup')return -9+(Number(d.v18428Order??d.round)||0)*.35;",'shared chronological calendar'),
 ("s.schedule.length>160||!s.competitions", "s.schedule.length>160+Math.min(10,s.schedule.filter(d=>d.type==='leaguecup').length)||!s.competitions",'bounded extra calendar slots'),
 ("if(gf>ga){st.w++;st.pts+=3;}else if(gf===ga){st.d++;st.pts++;}else st.l++;}}", "if(gf>ga){st.w++;st.pts+=3;}else if(gf===ga){st.d++;st.pts++;if(c.id==='scottish_league_cup'&&m.pens?.winner===id)st.pts++;}else st.l++;}}",'Scottish draw shootout bonus'),
 ("const prize=c.v18428Supercup?", "const prize=c.v18429LeagueCup?Math.round(3500000*financeFactor58(t)):c.v18428Supercup?",'bounded domestic cup prize'),
 ("awardCoach(s,t,c.id,c.name,c.v18428Supercup?", "awardCoach(s,t,c.id,c.name,c.v18429LeagueCup?65:c.v18428Supercup?",'domestic cup coach merit'),
 ("if(c.v18428Supercup){const tie=c.rounds.final[0];","if(c.v18428Supercup||c.v18429LeagueCup){const tie=c.rounds.final[0];",'champion and runner recorded'),
 ("if(c?.v18428Supercup)return {};","if(c?.v18428Supercup||c?.v18429LeagueCup)return {};",'no secondary continental performance points'),
 ("if(!c||c.id==='mls'||c.v18428Supercup)continue;const points={};","if(!c||c.id==='mls'||c.v18428Supercup||c.v18429LeagueCup)continue;const points={};",'no legacy extra points'),
 ("if(key==='recopa'||key==='uefa_supercup')return 7;","if("+ids+".includes(key))return 4;\n    if(key==='recopa'||key==='uefa_supercup')return 7;",'native ranking cup weight'),
 ("if(k==='recopa'||k==='uefa_supercup')return 7;if(k==='supercopa_bra'||k.startsWith('supercup_'))return 4;", "if("+ids+".includes(k))return 4;if(k==='recopa'||k==='uefa_supercup')return 7;if(k==='supercopa_bra'||k.startsWith('supercup_'))return 4;",'historical ranking cup weight'),
 ("if(k.startsWith('cup:')||k.startsWith('copa:'))return 'C';","if("+ids+".includes(k)||k.startsWith('cup:')||k.startsWith('copa:'))return 'C';",'ranking C not L'),
 ("if(cat==='C')return 7;","if(cat==='C')return "+ids+".includes(k)?4:7;",'moderate additional cup points'),
 ("if(key.startsWith('cup:')||key.startsWith('copa:'))return 'C';","if("+ids+".includes(key)||key.startsWith('cup:')||key.startsWith('copa:'))return 'C';",'legacy title classification'),
 ("const V4_PHASES={groups:","const V4_PHASES={lc_pre:'Preliminar',lc_r1:'1ª fase',lc_r2:'2ª fase',lc_r3:'3ª fase',groups:",'round labels'),
 ("if(String(record.key)==='supercopa_bra'||String(record.key).startsWith('supercup_'))", "if("+ids+".includes(String(record.key))){x.name=V51_CUPS[record.key]||x.name;x.type='cup';}if(String(record.key)==='supercopa_bra'||String(record.key).startsWith('supercup_'))",'club trophy national cup classification'),
 ("V51_CUPS.supercopa_bra='Supercopa Rei';","V51_CUPS.supercopa_bra='Supercopa Rei';Object.assign(V51_CUPS,"+names+");",'persistent cup names'),
 ("((String(key).startsWith('supercup_')||key==='uefa_supercup')?V51_CUPS[key]:null)","((String(key).startsWith('supercup_')||key==='uefa_supercup'||"+ids+".includes(key))?V51_CUPS[key]:null)",'old edition name'),
 ("(String(h.id).startsWith('supercup_')||h.id==='uefa_supercup')","(String(h.id).startsWith('supercup_')||h.id==='uefa_supercup'||"+ids+".includes(h.id))",'legacy runner copy 1'),
 ("(String(h.id).startsWith('supercup_')||h.id==='uefa_supercup')&& (h.runnerUp||h.runner)","(String(h.id).startsWith('supercup_')||h.id==='uefa_supercup'||"+ids+".includes(h.id))&& (h.runnerUp||h.runner)",'legacy runner copy 2'),
 ("for(const [key,ties] of Object.entries(c.rounds)){if(stages.some(s=>s.key===key))continue;stages.push({key,title:V4_PHASES[key]||key,count:ties.length,nodes:ties.map((t,i)=>v51Node(t,key,i,refs.filter(x=>x.f.phase===key&&x.f.tieIndex===i),1)),legs:1});}","for(const [key,ties] of Object.entries(c.rounds)){if(stages.some(s=>s.key===key))continue;const legs=c.id==='efl_cup'&&key==='sf'?2:1;stages.push({key,title:V4_PHASES[key]||key,count:ties.length,nodes:ties.map((t,i)=>v51Node(t,key,i,refs.filter(x=>x.f.phase===key&&x.f.tieIndex===i),legs)),legs});}",'two-leg bracket scoreboard'),
 ("function v310DecodeCompactRoster(r){","function v310DecodeCompactRoster(r){\n"+DECODER_NAME,'self-contained worker and local roster decoder'),
 ("return v18420NormalizeLateral(p,false)});return x;","if(v18429RepairName(p,v[8]||p.name)){p.real=false;p.localized=true;p.supportFictional=true;}return v18420NormalizeLateral(p,false)});return x;",'clean base rows before any use'),
 ("function createPlayer(s,pos,base,age){const id=v4_createPlayer(s,v18420CanonicalPosition(pos),base,age),p=player(s,id);initTraits(p);if(p.pos==='LAT'){p.naturalPosition='LAT';p.specificPositionEstimated=true;p.secondaryPositions=v10SecondaryPositions('LAT',p.id);}return id;}","function createPlayer(s,pos,base,age){const id=v4_createPlayer(s,v18420CanonicalPosition(pos),base,age),p=player(s,id);initTraits(p);if(p.pos==='LAT'){p.naturalPosition='LAT';p.specificPositionEstimated=true;p.secondaryPositions=v10SecondaryPositions('LAT',p.id);}v18429RepairName(p,id);return id;}",'guard generated players'),
 ("const s=v3CreateCareer(options);s.version=4;","const s=v3CreateCareer(options);v18429RepairCareer(s);s.version=4;",'fallback/legacy initial player input'),
 ("WorldCatalog,BundledRosters,","WorldCatalog,BundledRosters,repairNames18429:v18429RepairCareer,", 'shared native and UI repair'),
 ("window.GestorFC.render=render;\nwindow.GestorFC.fontSettings18376=","window.GestorFC.render=render;\n"+UI+"\nwindow.GestorFC.fontSettings18376=",'separate honorable achievements from top scorers'),
 ('<style id="futbr-player-honors-grouped-18384">','<style id="futbr-player-honors-grouped-18384">\n'+CSS,'responsive organized cards')
 ]
def patch(s,reverse=False):
 from optimize_runtime_18421 import apply_edits
 e=edits()
 # The historical runner-up condition is present twice with distinct
 # following expressions. Make the first one exact instead of ambiguous.
 e=[(a+('?teamId(h.runnerUp||h.runner):null' if l=='legacy runner copy 1' else ''),b+('?teamId(h.runnerUp||h.runner):null' if l=='legacy runner copy 1' else ''),l) for a,b,l in e]
 return apply_edits(s,e,reverse)
def set_version(s,reverse=False):
 from optimize_runtime_18421 import apply_edits
 for a,b in [("const EDITION='18.428.0';","const EDITION='18.429.0';"),("window.GestorFC.version='18.428.0';window.GestorFC.visualVersion='18.428.0';","window.GestorFC.version='18.429.0';window.GestorFC.visualVersion='18.429.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'version')],reverse)
 return s
def restore_predecessor_18429(source):return set_version(patch(source,True),True)
def verify_18429_inventory(source,audit):
 from add_supercups_18428 import verify_18428_inventory
 from fix_career_start_preview_18394 import executable_inventory
 assert source.count(MARK)==1
 previous=restore_predecessor_18429(source)
 assert hashlib.sha256(previous.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published 18.428'
 count=verify_18428_inventory(previous,audit);roundtrip=patch(previous)
 if "const EDITION='18.429.0';" in source:roundtrip=set_version(roundtrip)
 assert roundtrip==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def audit_rosters(root,s):
 from fix_missing_clubs_18409 import obj
 index,*_=obj(s,'const V310_ROSTER_INDEX=');bootstrap,*_=obj(s,'const V310_BOOTSTRAP_ROSTERS=')
 raw=(root/'src/assets/data/rosters.v310.bin').read_bytes().decode('utf8')
 pattern=re.compile(r'^(?:fict[ií]ci[oa]\s+[A-Z0-9]{1,12}(?:[\s-]+\d+)?|(?:fict[ií]ci[oa]|fictional|placeholder|jogador|player)\s+(?:[A-Z0-9]{1,12}[\s-]+)?\d+)$',re.I)
 count=0;clubs=set();nationalities=set();rows=0
 for id in set(index)|set(bootstrap):
  r=bootstrap.get(id)
  if r is None:
   off,n=index[id];r=json.loads(raw[off:off+n])
  for p in r.get('_p',[]):
   rows+=1
   if p and isinstance(p[0],str) and pattern.fullmatch(p[0].strip()):count+=1;clubs.add(id);nationalities.add(p[3] if len(p)>3 else 'UNK')
 return {'rosterRecordsReviewed':rows,'placeholderRows':count,'affectedClubs':len(clubs),'nationalities':sorted(nationalities)}
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 scan=audit_rosters(root,s)
 result=patch(s);assert patch(result,True)==s and verify_18429_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'threeLeagueCups':True,'boundedCalendar':True,'groupedHonors':True,'baseNamesRepairedOnDecode':True,'stablePlayerIds':True,'previousSavesPreserved':True,**scan,'sourceSha256':hashlib.sha256(result.encode('utf8')).hexdigest()}
 (root/'honors-names-cups-18429-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
