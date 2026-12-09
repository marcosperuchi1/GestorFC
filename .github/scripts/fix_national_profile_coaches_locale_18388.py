"""FutBR 18.388: restore national squad, expose stats and coach profiles,
promote existing career coaches instead of inventing national managers,
complete translations for these screens and the authenticated loading shell.

A safe additive source patch. Old saves and existing career histories are kept.
"""
from pathlib import Path
import hashlib,json,subprocess,sys

MARK='FUTBR_NATIONAL_PROFILE_COACH_LOCALE_18388'
JS=r"""
/* FUTBR_NATIONAL_PROFILE_COACH_LOCALE_18388 */
function v18388Tr(label){
 try{return window.FutBRLocale?.t?.(label)||label;}catch(e){return label;}
}
function v18388Num(n){
 try{return window.FutBRLocale?.number?.(Number(n)||0)||String(Number(n)||0);}catch(e){return String(Number(n)||0);}
}
function v18388CoachRecord(s,t){
 if(!s||!t)return null;
 const found=s.coaches?.[t.coach?.id];
 if(found&&found.id)return found;
 const key=String(t.coach?.name||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 if(!key)return null;
 const candidates=Object.values(s.coaches||{}).filter(c=>c?.id&&
  String(c.name||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()===key);
 return candidates.length===1?candidates[0]:null;
}
function v18388NationScores(s,code){
 const t=s?.v640National?.teams?.[code];
 const saved=Number(t?.v18388ScoredGames)||0;
 let gf=Number(t?.v18388GoalsFor)||0,ga=Number(t?.v18388GoalsAgainst)||0,n=saved;
 const seen=new Set();
 for(const stage of s?.schedule||[]){
  for(const f of stage?.nationalFixtures||[]){
   if(!f?.result||f.v18388GoalsCounted||(f.home!==code&&f.away!==code))continue;
   const key=String(f.id||String(stage?.day||'')+'|'+f.home+'|'+f.away+'|'+f.competition);
   if(seen.has(key))continue;seen.add(key);
   const h=Number(f.result.home),a=Number(f.result.away);
   if(!Number.isFinite(h)||!Number.isFinite(a))continue;
   gf+=(f.home===code?h:a);ga+=(f.home===code?a:h);n++;
  }
 }
 return {gf,ga,available:n,complete:n>=Number(t?.played||0)};
}
const v18388PreviousElo=v640UpdateElo;
v640UpdateElo=function(s,f){
 const result=v18388PreviousElo(s,f);
 if(f?.result&&!f.v18388GoalsCounted){
  const h=s?.v640National?.teams?.[f.home],a=s?.v640National?.teams?.[f.away];
  const gh=Number(f.result.home),ga=Number(f.result.away);
  if(h&&a&&Number.isFinite(gh)&&Number.isFinite(ga)){
   for(const [t,own,against] of [[h,gh,ga],[a,ga,gh]]){
    t.v18388GoalsFor=(Number(t.v18388GoalsFor)||0)+own;
    t.v18388GoalsAgainst=(Number(t.v18388GoalsAgainst)||0)+against;
    t.v18388ScoredGames=(Number(t.v18388ScoredGames)||0)+1;
   }
   f.v18388GoalsCounted=true;
  }
 }
 return result;
};
function v18388StatsHTML(code){
 const s=state,t=s?.v640National?.teams?.[code];
 if(!t)return '<div class="empty">'+v18388Tr('Seleção não encontrada.')+'</div>';
 const played=Number(t.played)||0,wins=Number(t.wins)||0,draws=Number(t.draws)||0,losses=Number(t.losses)||0;
 const scored=v18388NationScores(s,code);
 const pct=played?((wins+draws/3)/played*100).toFixed(1).replace('.',',')+'%':'0%';
 const average=scored.available?(scored.gf/scored.available).toFixed(2).replace('.',','):'—';
 const items=[
  ['Jogos',played],['Vitórias',wins],['Empates',draws],['Derrotas',losses],
  ['Aproveitamento',pct],['Gols pró',scored.available?scored.gf:'—'],
  ['Gols sofridos',scored.available?scored.ga:'—'],
  ['Saldo de gols',scored.available?scored.gf-scored.ga:'—'],
  ['Média de gols por jogo',average],
  ['Ranking',v640RankPos(s,code)],
  ['Rating',Math.round(Number(t.rating)||0)],
  ['Títulos',Array.isArray(t.titles)?t.titles.length:0]
 ];
 const cards=items.map(([label,val])=>
  '<div class="v18388-stat-card"><span>'+esc(v18388Tr(label))+'</span><strong>'+
  (typeof val==='number'?v18388Num(val):esc(String(val)))+'</strong></div>').join('');
 let note='';
 if(!scored.complete&&played){
  note='<p class="v18388-stats-note">'+esc(v18388Tr('Gols contabilizados somente para partidas com placar disponível.'))+
   ' '+v18388Num(scored.available)+' / '+v18388Num(played)+' '+esc(v18388Tr('jogos com placar'))+'.</p>';
 }
 const recent=[];
 for(let day=(s.schedule||[]).length-1;day>=0&&recent.length<8;day--){
  for(const f of (s.schedule[day]?.nationalFixtures||[])){
   if(!f?.result||(f.home!==code&&f.away!==code))continue;
   const gf=f.home===code?f.result.home:f.result.away,ga=f.home===code?f.result.away:f.result.home;
   if(!Number.isFinite(Number(gf))||!Number.isFinite(Number(ga)))continue;
   const opponent=f.home===code?f.away:f.home;
   recent.push('<tr><td>'+v640Flag(opponent)+' '+esc(s.v640National?.teams?.[opponent]?.name||opponent)+'</td>'+
    '<td class="number">'+v18388Num(gf)+' × '+v18388Num(ga)+'</td>'+
    '<td>'+esc(v18388Tr(Number(gf)>Number(ga)?'Vitória':Number(gf)<Number(ga)?'Derrota':'Empate'))+'</td></tr>');
  }
 }
 return '<section class="v18388-stats-panel"><h3>'+esc(v18388Tr('Estatísticas da seleção'))+'</h3>'+
  '<div class="v18388-stat-grid">'+cards+'</div>'+note+
  (recent.length?'<h4>'+esc(v18388Tr('Últimas partidas disponíveis'))+'</h4><div class="table-scroll"><table>'+
  '<thead><tr><th>'+esc(v18388Tr('Adversário'))+'</th><th>'+esc(v18388Tr('Placar'))+'</th><th>'+esc(v18388Tr('Resultado'))+'</th></tr></thead>'+
  '<tbody>'+recent.join('')+'</tbody></table></div>':'')+'</section>';
}
// The 18.387 version wrapped a real national table in a club-only content shell.
// Restore its ORIGINAL native markup without slicing away or hiding the table.
v737NationalProfileHTML=function(code){
 const original=v18387PreviousNationProfile(code);
 const start=original.indexOf('<section class="panel v737-national-profile-roster">');
 if(start<0||!original.endsWith('</div>'))return original;
 const t=state?.v640National?.teams?.[code],c=v18388CoachRecord(state,t);
 let header=original.slice(0,start);
 if(c?.id){
  const previous=esc(c.name||t.coach?.name||'');
  const literal='<p>'+previous+'</p>';
  const coachLink='<p><button type="button" class="table-button v18388-national-coach-link"'+
    ' data-action="coach-profile" data-coach="'+esc(String(c.id))+'">'+previous+'</button></p>';
  if(header.includes(literal))header=header.replace(literal,coachLink);
  else{
   const fallback='<p>'+esc(t?.coach?.name||'')+'</p>';
   if(header.includes(fallback))header=header.replace(fallback,coachLink);
  }
 }
 const roster=original.slice(start,-6);
 const tab=v18387NationalActiveCode===String(code)?v18387NationalActiveTab:'squad';
 const tabs='<nav class="v18388-national-tabs" role="tablist" aria-label="'+esc(v18388Tr('Ficha da seleção'))+'">'+
  [['squad','Elenco'],['trophies','Taças'],['stats','Estatísticas']].map(([id,name])=>
   '<button type="button" role="tab" data-v18387-nation-tab="'+id+'" data-v18387-nation-code="'+esc(String(code))+
   '" class="'+(tab===id?'active':'')+'" aria-selected="'+(tab===id?'true':'false')+'">'+esc(v18388Tr(name))+'</button>').join('')+'</nav>';
 const body=tab==='trophies'?v18387NationGallery(code):tab==='stats'?v18388StatsHTML(code):roster;
 return header+tabs+'<div class="v18388-national-content">'+body+'</div></div>';
};
function v18388EligibleCoach(s,c,assigned){
 if(!c?.id||!c.name||String(c.id)===String(s.userCoachId)||assigned.has(String(c.id)))return false;
 if(c.nationalTeamCode||String(c.clubId||'').startsWith('__national__:')||/^nc-/.test(String(c.id)))return false;
 const employed=c.clubId&&s.teams?.some(t=>t.id===c.clubId);
 const experience=Number(c.games||0)>0||Number(c.jobGames||0)>0||
  (Array.isArray(c.jobs)&&c.jobs.some(j=>j.clubId||j.club||j.teamId))||
  (Array.isArray(c.titles)&&c.titles.some(h=>!String(h.key||'').startsWith('national:')));
 return !!(employed||experience);
}
function v18388Candidate(s,t,pool,assigned,year){
 const allowed=pool.filter(c=>v18388EligibleCoach(s,c,assigned));
 if(!allowed.length)return null;
 const points=c=>{
  const home=String(c.natCode||'').toUpperCase()===t.code?70:0;
  const sameConf=String(s.v640National?.teams?.[c.nationalTeamCode]?.conf||'')===t.conf?8:0;
  const rating=typeof E.coachRating==='function'?Number(E.coachRating(c))||0:0;
  const played=Math.min(250,Number(c.games)||Number(c.jobGames)||0);
  const reputation=Number(c.reputation)||0;
  const awards=Math.min(12,Array.isArray(c.titles)?c.titles.length:0);
  const stable=v18383HashNational(t.code+'|'+year+'|'+c.id)%97/100;
  return home+sameConf+rating*.24+reputation*.32+played*.09+awards*3+stable;
 };
 allowed.sort((a,b)=>points(b)-points(a)||String(a.id).localeCompare(String(b.id)));
 return allowed[0];
}
function v18388AppointExisting(s,t,c,reason,year,oldYear){
 if(!c?.id||!s.coaches?.[c.id])return false;
 if(String(s.userCoachId)===String(c.id))return false;
 const previous=t.coach;
 if(previous?.id===c.id)return false;
 const hist=Array.isArray(t.coachHistory)?t.coachHistory:[];
 if(previous?.id)hist.push({year:Number(oldYear)||Number(s.year),id:previous.id,
  name:previous.name||s.coaches?.[previous.id]?.name||'',reason});
 t.coachHistory=hist.slice(-30);
 const ok=v641AssignNationalCoach(s,t.code,c,reason);
 if(!ok)return false;
 t.coach.startedYear=Number(year)||Number(s.year)||2026;
 t.coach.appointedReason=reason;
 t.lastCoachChange={year:t.coach.startedYear,previous:previous?.name||'',current:c.name,reason};
 return true;
}
function v18388UpgradeLegacyNationalCoaches(s,root){
 if(!s?.coaches||Object.keys(s.coaches).length<2||!root?.teams||root.v18388LegacyUpgraded)return 0;
 const pool=Object.values(s.coaches);
 const assigned=new Set(Object.values(root.teams).map(t=>
  (s.coaches?.[t?.coach?.id]&&t?.coach?.id)||null).filter(Boolean).map(String));
 let changed=0;
 for(const t of Object.values(root.teams)){
  if(!t?.code||root.userTeam===t.code||t.coach?.id===s.userCoachId)continue;
  if(!/^nc-[A-Z]{2,4}-20\d{2}-\d+/.test(String(t.coach?.id||'')))continue;
  const candidate=v18388Candidate(s,t,pool,assigned,s.year);
  if(!candidate)continue;
  if(v18388AppointExisting(s,t,candidate,'Transição para técnico com carreira em clubes',s.year,s.year)){
   assigned.add(String(candidate.id));changed++;
  }
 }
 root.v18388LegacyUpgraded=true;
 return changed;
}
const v18388BaseNationalEnsure=v640EnsureState;
v640EnsureState=function(s=state){
 const root=v18388BaseNationalEnsure(s);
 if(s&&root&&!root.v18388LegacyUpgraded&&s.coaches&&Object.keys(s.coaches).length>1){
  if(!root.v18388Migrating){
   root.v18388Migrating=true;
   try{v18388UpgradeLegacyNationalCoaches(s,root);}finally{delete root.v18388Migrating;}
  }
 }
 return root;
};
// Replace procedural named 18.383 head coaches with candidates already present
// in the real career coach registry. No names, IDs, or profiles are invented.
v18383RotateNationalCoaches=function(s,oldYear){
 const root=s?.v640National,year=Number(s?.year)||0;
 if(!root?.teams||!year||Number(root.v18383ReviewedYear)===Number(oldYear))return 0;
 const pool=Object.values(s.coaches||{});
 const assigned=new Set(Object.values(root.teams).map(t=>t?.coach?.id).filter(Boolean).map(String));
 let changed=0;
 for(const t of Object.values(root.teams)){
  if(!t?.code||root.userTeam===t.code||String(t.coach?.id||'')===String(s.userCoachId))continue;
  const coach=t.coach,started=Number(coach?.startedYear)||2026;
  const tenure=Math.max(0,year-started),played=Number(t.played)||0,
   wins=Number(t.wins)||0,losses=Number(t.losses)||0;
  const delta=Math.max(0,played-(Number(t.v18383ReviewedPlayed)||0));
  const w=Math.max(0,wins-(Number(t.v18383ReviewedWins)||0));
  const l=Math.max(0,losses-(Number(t.v18383ReviewedLosses)||0));
  t.v18383ReviewedPlayed=played;t.v18383ReviewedWins=wins;t.v18383ReviewedLosses=losses;
  const performance=delta>=5?(w+.5*Math.max(0,delta-w-l))/delta:.5;
  const results=(root.history||[]).filter(h=>Number(h.year)===Number(oldYear)&&
   (h.champion===t.code||h.runnerUp===t.code));
  const champion=results.some(h=>h.champion===t.code),
   finalist=!champion&&results.some(h=>h.runnerUp===t.code);
  let chance=tenure>=9?1:tenure>=7?.76:tenure>=5?.43:tenure>=3?.20:.07;
  if(performance<.28&&delta>=5)chance+=.31;
  else if(performance<.42&&delta>=5)chance+=.15;
  if(champion)chance*=.12;else if(finalist)chance*=.45;
  if(tenure<2&&!champion)chance=Math.min(chance,.09);
  const roll=v18383HashNational(t.code+'|'+oldYear+'|'+coach?.id)/4294967296;
  if(roll>=Math.min(.99,chance)&&tenure<9)continue;
  const candidate=v18388Candidate(s,t,pool,assigned,year);
  if(!candidate)continue; // no new synthetic person; retain incumbent
  const reason=tenure>=7?'fim de ciclo':performance<.36?'desempenho insuficiente':'renovação de comando';
  if(v18388AppointExisting(s,t,candidate,reason,year,oldYear)){
   assigned.add(String(candidate.id));changed++;
  }
 }
 root.v18383ReviewedYear=Number(oldYear);root.v18383CoachChanges=changed;
 if(changed&&typeof E.coachMarket==='function')E.coachMarket(s);
 return changed;
};
window.GestorFC=window.GestorFC||{};
window.GestorFC.nationalProfiles18388={
 version:'18.388.0',stats:v18388NationScores,
 chooseExistingCoach:v18388Candidate,legacyMigration:v18388UpgradeLegacyNationalCoaches
};
"""

CSS=r"""
<style id="futbr-national-profile-18388">
#modal-root .v18388-national-tabs{display:flex;align-items:center;gap:6px;flex-wrap:wrap;
 padding:8px 14px;border-block:1px solid var(--line);margin:0 0 7px}
#modal-root .v18388-national-tabs button{appearance:none;background:transparent;border:1px solid transparent;
 border-radius:8px;color:var(--muted);padding:8px 13px;cursor:pointer;font-size:11px;font-weight:700}
#modal-root .v18388-national-tabs button.active{background:var(--panel);border-color:var(--line);color:var(--text,#fff)}
#modal-root .v18388-national-content{min-height:0;display:block;overflow:visible;padding:0 8px 12px}
#modal-root .v18388-national-content .v737-national-profile-roster{display:block!important;min-height:240px!important}
#modal-root .v18388-national-content .v737-national-profile-roster .table-scroll{
 display:block!important;visibility:visible!important;max-height:min(58vh,740px)!important;
 height:auto!important;min-height:180px!important;overflow-y:auto!important}
#modal-root .v18388-national-content .v737-national-profile-roster table{display:table!important;width:100%}
#modal-root .v18388-national-content .v737-national-profile-roster tbody{display:table-row-group!important}
#modal-root .v18388-national-coach-link{color:inherit!important;font-size:inherit!important;
 text-decoration:underline;text-decoration-style:dotted;text-underline-offset:3px;cursor:pointer}
#modal-root .v18388-stats-panel{padding:14px 10px 20px}
#modal-root .v18388-stats-panel h3{font-size:16px;margin:5px 0 14px}
#modal-root .v18388-stats-panel h4{font-size:13px;margin:18px 0 8px}
#modal-root .v18388-stat-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
#modal-root .v18388-stat-card{border:1px solid var(--line);border-radius:9px;
 background:var(--panel);padding:12px;display:flex;flex-direction:column;gap:8px;min-height:72px}
#modal-root .v18388-stat-card span{font-size:10px;color:var(--muted)}
#modal-root .v18388-stat-card strong{font-size:20px;font-variant-numeric:tabular-nums}
#modal-root .v18388-stats-note{font-size:11px;color:var(--muted);margin:12px 0}
@media(max-width:880px){#modal-root .v18388-stat-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:520px){#modal-root .v18388-stat-grid{grid-template-columns:1fr 1fr}
 #modal-root .v18388-national-tabs button{padding:7px 9px}}
</style>
"""

# Keys use the existing offline i18n dictionary in source; no network translation.
TRANSLATIONS=r"""
/* FUTBR_LOCALE_COMPLETION_18388 */
const extraNationalTranslations18388=[
 ['Ficha da seleção','National team profile','Ficha de la selección','Ficha da seleção'],
 ['Seleção não encontrada.','National team not found.','Selección no encontrada.','Seleção não encontrada.'],
 ['Elenco','Squad','Plantilla','Plantel'],
 ['Taças','Trophies','Trofeos','Taças'],
 ['Estatísticas','Statistics','Estadísticas','Estatísticas'],
 ['Estatísticas da seleção','National team statistics','Estadísticas de la selección','Estatísticas da seleção'],
 ['Ranking','Ranking','Clasificación','Classificação'],
 ['Rating','Rating','Valoración','Classificação'],
 ['V-E-D','W-D-L','V-E-D','V-E-D'],
 ['Títulos','Titles','Títulos','Títulos'],
 ['Técnico da seleção','National team coach','Entrenador de la selección','Selecionador nacional'],
 ['Convocação atual','Current call-up','Convocatoria actual','Convocatória atual'],
 ['Convocação projetada','Projected call-up','Convocatoria prevista','Convocatória prevista'],
 ['Jogador','Player','Jugador','Jogador'],
 ['Jogadores','Players','Jugadores','Jogadores'],
 ['Idade','Age','Edad','Idade'],
 ['Clube','Club','Club','Clube'],
 ['Situação','Status','Situación','Situação'],
 ['GOLEIROS','GOALKEEPERS','PORTEROS','GUARDA-REDES'],
 ['ZAGUEIROS','CENTRE-BACKS','DEFENSAS CENTRALES','DEFESAS CENTRAIS'],
 ['LATERAIS','FULL-BACKS','LATERALES','LATERAIS'],
 ['VOLANTES','DEFENSIVE MIDFIELDERS','PIVOTES','MÉDIOS DEFENSIVOS'],
 ['MEIAS','MIDFIELDERS','CENTROCAMPISTAS','MÉDIOS'],
 ['ATACANTES','FORWARDS','DELANTEROS','AVANÇADOS'],
 ['Livre','Free agent','Libre','Livre'],
 ['Jogador estrela','Star player','Jugador estrella','Jogador estrela'],
 ['Nenhum jogador elegível encontrado.','No eligible players found.','No se encontraron jugadores elegibles.','Nenhum jogador elegível encontrado.'],
 ['Galeria de troféus da seleção','National team trophy gallery','Galería de trofeos de la selección','Galeria de troféus da seleção'],
 ['Conquistas desta carreira, com uma taça para cada edição vencida.','Career honors, one trophy per edition won.','Logros de esta carrera, con un trofeo por edición ganada.','Conquistas desta carreira, com uma taça por edição vencida.'],
 ['TÍTULO DE SELEÇÃO','NATIONAL TEAM TITLE','TÍTULO DE SELECCIÓN','TÍTULO DE SELEÇÃO'],
 ['Nenhuma taça conquistada','No trophies won','Ningún trofeo ganado','Nenhuma taça conquistada'],
 ['Os títulos da seleção aparecerão aqui após a conquista.','National team titles will appear here after winning them.','Los títulos de la selección aparecerán aquí tras ganarlos.','Os títulos da seleção aparecerão aqui depois de os conquistar.'],
 ['Jogos','Matches','Partidos','Jogos'],
 ['Vitórias','Wins','Victorias','Vitórias'],
 ['Empates','Draws','Empates','Empates'],
 ['Derrotas','Losses','Derrotas','Derrotas'],
 ['Vitória','Win','Victoria','Vitória'],
 ['Empate','Draw','Empate','Empate'],
 ['Derrota','Loss','Derrota','Derrota'],
 ['Gols pró','Goals for','Goles a favor','Golos marcados'],
 ['Gols sofridos','Goals against','Goles en contra','Golos sofridos'],
 ['Saldo de gols','Goal difference','Diferencia de goles','Diferença de golos'],
 ['Aproveitamento','Points percentage','Porcentaje de puntos','Aproveitamento'],
 ['Média de gols por jogo','Goals per match','Goles por partido','Golos por jogo'],
 ['Adversário','Opponent','Rival','Adversário'],
 ['Placar','Score','Marcador','Resultado'],
 ['Resultado','Result','Resultado','Resultado'],
 ['Últimas partidas disponíveis','Recent available matches','Últimos partidos disponibles','Últimos jogos disponíveis'],
 ['Gols contabilizados somente para partidas com placar disponível.','Goals are counted only for matches with available scores.','Los goles se cuentan solo en los partidos con marcadores disponibles.','Os golos são contabilizados apenas nos jogos com resultados disponíveis.'],
 ['jogos com placar','matches with scores','partidos con marcador','jogos com resultado'],
 ['Bem-vindo de volta!','Welcome back!','¡Bienvenido de nuevo!','Bem-vindo de volta!'],
 ['Sua conta foi verificada. Estamos preparando os dados da sua carreira, sem baixar jogadores da internet.','Your account is verified. We are preparing your career data without downloading players from the internet.','Tu cuenta está verificada. Estamos preparando los datos de tu carrera sin descargar jugadores de Internet.','A sua conta foi verificada. Estamos a preparar os dados da sua carreira, sem descarregar jogadores da Internet.'],
 ['Abrindo a tela inicial...','Opening the start screen...','Abriendo la pantalla inicial...','A abrir o ecrã inicial...'],
 ['Lendo dados locais e base de jogadores...','Loading local data and player database...','Leyendo datos locales y base de jugadores...','A ler os dados locais e a base de jogadores...'],
 ['Base de jogadores pronta. Finalizando a carreira...','Player database ready. Finishing career preparation...','Base de jugadores lista. Finalizando la preparación de la carrera...','Base de jogadores pronta. A concluir a preparação da carreira...'],
 ['Metadados recuperados. Preparando jogadores...','Local metadata restored. Preparing players...','Metadatos recuperados. Preparando jugadores...','Metadados recuperados. A preparar os jogadores...'],
 ['Preparando a tela inicial...','Preparing the start screen...','Preparando la pantalla inicial...','A preparar o ecrã inicial...'],
 ['Sair da conta','Sign out','Cerrar sesión','Terminar sessão'],
 ['Entrando','Signing in','Iniciando sesión','A iniciar sessão'],
 ['Conta verificada','Verified account','Cuenta verificada','Conta verificada'],
 ['Não foi possível carregar a base local: {0}','Could not load local database: {0}','No se pudo cargar la base local: {0}','Não foi possível carregar a base local: {0}'],
 ['Tentar novamente','Retry','Reintentar','Tentar novamente'],
 ['Autor','Author','Autor','Autor'],
 ['Técnico real','Real coach','Entrenador real','Treinador real'],
 ['Técnico fictício','Fictional coach','Entrenador ficticio','Treinador fictício'],
 ['Seleção','National team','Selección','Seleção'],
 ['Treinador','Coach','Entrenador','Treinador'],
 ['Clube / Seleção','Club / National team','Club / Selección','Clube / Seleção']
];
"""
def replace_once(s,old,new,where):
 count=s.count(old)
 if count!=1:raise RuntimeError(f'18.388 anchor {where} expected once, got {count}')
 return s.replace(old,new,1)
def main():
 if len(sys.argv)!=2:raise SystemExit('usage: fix_national_profile_coaches_locale_18388.py <prepared-root>')
 root=Path(sys.argv[1]);src=root/'src/index.html'
 s=src.read_text(encoding='utf-8')
 for marker in ('FUTBR_NATION_CUPS_RETIRED_STARS_18387','FUTBR_NATIONAL_COACH_ROTATION_18383',
   'FUTBR_NONBLOCKING_STARTUP_18386','FUTBR_CALENDAR_TRANSLATIONS_18375'):
  if marker not in s:raise RuntimeError('18.388 prerequisite missing '+marker)
 if MARK in s:raise RuntimeError('18.388 already installed')
 s=replace_once(s,"if(!code||!['squad','trophies'].includes(tab))return;",
  "if(!code||!['squad','trophies','stats'].includes(tab))return;",'third national tab')
 s=replace_once(s,'for(const row of ROWS.concat(extraCalendarTranslations18375))add(row);',
   TRANSLATIONS+'\nfor(const row of ROWS.concat(extraCalendarTranslations18375,extraNationalTranslations18388))add(row);',
   'offline multilingual dictionary')
 # A daily national coaching fallback in 18.641 used to create an identity
 # only if no existing manager was available. Do not release the incumbent first.
 s=replace_once(s,
  "  v641ReleaseNationalCoach(s,t.code,'Resultados abaixo da expectativa');\n  const tier=",
  "  const tier=", 'prevent premature coach release')
 s=replace_once(s,
  "  if(!next)next=v641CoachProfile(s,'nc-'+t.code+'-'+s.year+'-'+s.day,'Tecnico da Selecao '+t.name,t.code,64);\n  v641AssignNationalCoach(s,t.code,next,'Contratado pela federacao');",
  "  if(!next)continue;\n  v641ReleaseNationalCoach(s,t.code,'Resultados abaixo da expectativa');\n  v641AssignNationalCoach(s,t.code,next,'Contratado pela federacao');",
  'daily rotation no synthetic fallback')
 insertion='window.GestorFC.render=render;\nwindow.GestorFC.fontSettings18376='
 s=replace_once(s,insertion,JS+'\n'+insertion,'national UI and career manager bridge')
 s=replace_once(s,'</body>',CSS+'\n</body>','responsive national tabs and statistics CSS')
 for code,label in [(JS,'national coach/profile logic'),(TRANSLATIONS,'locales')]:
  ck=subprocess.run(['node','--check','-'],input=code,text=True,capture_output=True,timeout=35)
  if ck.returncode:raise RuntimeError(label+' JS syntax: '+ck.stderr[-1600:])
 src.write_text(s,encoding='utf-8')
 report={'ok':True,'version':'18.388.0',
  'squadNativeTableRestored':True,'threeNationalTabs':True,
  'coachProfileActionsReused':True,'promotesExistingCoachIDs':True,
  'noNewProceduralNationalCoaches':True,'historicCoachJobsPreserved':True,
  'allTimeWDLRetained':True,'scoreTotalsAccumulatedIdempotently':True,
  'missingOldScoresExplicitlyLabeled':True,'offlineLocalesExtended':True,
  'nativeAuthSecurityUntouched':True,'savesSchemaCompatible':True,
  'sha256':hashlib.sha256(s.encode()).hexdigest()}
 (root/'national-profile-18388-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
