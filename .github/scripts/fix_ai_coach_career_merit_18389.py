"""FutBR 18.389: require credible career merits for AI club appointments.

The fixed-size existing coach pool and user coach job-offer engine are preserved.
The engine used to give any prestigious vacancy to the highest REPUTATION,
independent of repeated bad results at much weaker clubs. Both immediate vacancy
repair and general market now share one career eligibility function.
"""
from pathlib import Path
import hashlib,json,subprocess,sys

MARK='FUTBR_AI_COACH_MERIT_18389'
ENGINE=r"""
  /* FUTBR_AI_COACH_MERIT_18389
     Deterministic, bounded merit model for AI club management only.
     User job offers and human career decision rules remain unchanged. */
  function v18389BadExit(reason){
    return /demiss|sequ[eê]ncia negativa|insuficiente|rebaixamento|resultados abaixo|desempenho insuficiente|ultimo lugar|último lugar|press[aã]o da (torcida|diretoria)|campanha muito abaixo/i.test(String(reason||''));
  }
  function v18389RecentForm(c){
    const rows=(Array.isArray(c?.recent)?c.recent:[]).slice(-10).map(Number).filter(Number.isFinite);
    const last6=rows.slice(-6);
    return {games:Number(c?.jobGames)||0,known:rows.length,
      ppg:rows.length?rows.reduce((a,b)=>a+b,0)/rows.length:0,
      last6:last6.reduce((a,b)=>a+b,0),pressure:Number(c?.pressure)||0};
  }
  function v18389LastCareerJob(s,c){
    const jobs=Array.isArray(c?.jobs)?c.jobs:[];
    const last=jobs.find(j=>j&&j.club&&j.end)||null;
    if(!last)return null;
    const latest=c.v18389LastExit,club=team(s,last.club),
      base=latest?.clubId===last.club&&Number.isFinite(Number(latest.clubBase))?
        Number(latest.clubBase):(Number(club?.base)||Number(c.reputation)||60);
    const bad=latest?.clubId===last.club&&latest.endYear===last.endYear?
        !!latest.bad:v18389BadExit(last.end);
    const badStreak=jobs.slice(0,4).filter(j=>j?.end&&v18389BadExit(j.end)).length;
    const clubTitles=Array.isArray(c.titles)?c.titles.filter(x=>x&&x.club===last.club&&!String(x.key||'').startsWith('promotion:')):[];
    return {job:last,base,bad,badStreak,clubTitles,club};
  }
  function v18389CurrentSuccess(s,c,club){
    const form=v18389RecentForm(c);
    const won=(c.titles||[]).some(x=>x&&x.club===club.id&&!String(x.key||'').startsWith('promotion:')&&
      Number(x.year)>=(Number(s.year)||2026)-1);
    const consistent=form.games>=12&&form.known>=8&&form.ppg>=2.10&&form.last6>=12&&form.pressure<=40;
    const champion=won&&form.games>=8&&form.known>=6&&form.ppg>=1.65&&form.pressure<=50;
    return {earned:consistent||champion,champion,...form};
  }
  function v18389CoachFit(s,t,c){
    if(!s||!t||!c||String(c.id)===String(s.userCoachId)||c.nationalTeamCode)return {ok:false,reason:'Proteção do técnico do usuário/seleção'};
    if(c.clubId&&String(c.clubId).startsWith('__national__:'))return {ok:false,reason:'Técnico de seleção ativo'};
    const current=c.clubId?team(s,c.clubId):null,level=Number(t.base)||60,
      last=v18389LastCareerJob(s,c),form=v18389RecentForm(c);
    let cap=Number(c.reputation)||60,basis=cap,earned=false,status='livre',bonus=0;
    if(current){
      if(current.id===t.id)return {ok:false,reason:'Já comanda o clube'};
      const success=v18389CurrentSuccess(s,c,current);
      basis=Number(current.base)||60;earned=success.earned;
      cap=basis+(success.earned?(success.champion?11:8):1);
      if(level>basis+1&&!success.earned)return {ok:false,reason:'Sem campanha comprovada para promoção'};
      if(level>cap)return {ok:false,reason:'Salto de nível excessivo para a campanha'};
      if(Number(current.division)>1&&Number(t.division)===1&&level>basis+8&&!success.champion)
        return {ok:false,reason:'Acesso à elite exige experiência adicional'};
      status='promocao';bonus=success.earned?12+Math.min(8,Math.max(0,success.ppg-2)*12):0;
    }else if(last){
      basis=last.base;status=last.bad?'apos-demissao':'livre-com-historico';
      if(last.bad){
        // After a poor dismissal: same level or slightly below, NEVER a giant.
        // A second recent poor job makes the cap marginally tighter.
        cap=basis+(last.badStreak>=2?-1:1);
        bonus=-11-Math.max(0,last.badStreak-1)*6;
      }else{
        const recentTitle=last.clubTitles.some(x=>Number(x.year)>=(Number(last.job.endYear)||Number(s.year))-2);
        cap=basis+(recentTitle?9:3);
        bonus=recentTitle?12:0;
      }
      if(level>cap)return {ok:false,reason:'Nível superior ao permitido pela última passagem'};
    }else{
      // Archive coaches without played jobs may have genuine pre-game
      // reputation; untested fictitious coaches cannot start at giants.
      status='sem-historico';basis=Number(c.reputation)||60;
      cap=basis+(c.real?6:2);
      if(!c.real)cap=Math.min(77,cap);
      if(level>cap)return {ok:false,reason:'Sem currículo para um clube desse nível'};
    }
    if(level>=83){
      const eliteProof=current?
        (basis>=level-11&&earned):
        last?(last.base>=level-10&&!last.bad):
        (c.real&&Number(c.reputation)>=level-6);
      if(!eliteProof)return {ok:false,reason:'Clube de elite exige currículo de elite'};
    }
    // Favor proven experience at similarly rated clubs and successful spells,
    // rather than pure technical ability or a fictional initial reputation.
    const fit=Math.max(-13,11-Math.abs(level-basis)*.65),
      native=String(c.natCode||'')===String(t.natCode||'')?1:0;
    const score=v172CoachScore(c)+fit+bonus+native+Math.min(6,(last?.clubTitles?.length||0)*2);
    return {ok:true,score,cap,basis,status,earned,reason:'Currículo compatível com o nível'};
  }
  function v18389RecordDismissal(s,t,c,reason){
    if(!c||!t||String(c.id)===String(s.userCoachId))return;
    const form=v18389RecentForm(c);
    c.v18389LastExit={clubId:t.id,clubBase:Number(t.base)||60,
      year:Number(s.year)||2026,day:Number(s.day)||0,endYear:Number(s.year)||2026,
      bad:v18389BadExit(reason),reason:String(reason||''),jobGames:form.games,
      knownRecent:form.known,ppg:Number(form.ppg.toFixed(3)),pressure:form.pressure};
  }
"""

UI=r"""
/* FUTBR_AI_COACH_MERIT_UI_18389
   Explain the applicable rules alongside the coach's genuine career history. */
function v18389CoachUiTranslation(value){
 try{return window.FutBRLocale?.t?.(value)||value;}catch(e){return value;}
}
function v18389CoachUiSummary(c,club,nt){
 if(!c||!state||c.id===state.userCoachId||nt)return '';
 const T=v18389CoachUiTranslation,items=[];
 let title='',description='',tone='neutral';
 const ppg=(Array.isArray(c.recent)&&c.recent.length)?
  c.recent.slice(-10).reduce((sum,n)=>sum+(Number(n)||0),0)/Math.min(10,c.recent.length):null;
 const last6=(c.recent||[]).slice(-6).reduce((sum,n)=>sum+(Number(n)||0),0);
 if(club){
  const earned=Number(c.jobGames)>=12&&(c.recent||[]).length>=8&&
    ppg>=2.1&&last6>=12&&Number(c.pressure||0)<=40;
  title=earned?'Campanha consistente: pode receber propostas de clubes superiores.':
    'Promoção exige resultados positivos e consistentes.';
  description=T('Nível do clube')+': '+Math.round(Number(club.base)||0)+
    ' · '+T('Jogos no cargo')+': '+Math.round(Number(c.jobGames)||0);
  tone=earned?'success':'neutral';
 }else{
  const last=(c.jobs||[]).find(j=>j?.club&&j.end);
  const reason=String(last?.end||'');
  const bad=/demiss|sequ[eê]ncia negativa|insuficiente|rebaixamento|resultados abaixo|press[aã]o da (torcida|diretoria)|campanha muito abaixo|desempenho insuficiente|ultimo lugar|último lugar/i.test(reason)||
    (last&&c.v18389LastExit?.clubId===last.club&&c.v18389LastExit?.bad===true);
  const failures=(c.jobs||[]).slice(0,4).filter(j=>/sequ[eê]ncia negativa|demiss|press[aã]o da (torcida|diretoria)|desempenho insuficiente/i.test(j?.end||'')).length;
  title=bad?(failures>=2?
    'Demissões consecutivas: recuperação em clubes de menor nível.':
    'Após demissão, próximo clube deve ser de nível similar ou inferior.'):
    'O mercado considera as conquistas e o histórico profissional.';
  const past=last&&E.team(state,last.club);
  const base=past?.base??c.v18389LastExit?.clubBase;
  description=last?T('Último clube')+': '+(last.clubName||past?.name||last.club)+
    (Number.isFinite(Number(base))?' · '+T('Nível')+': '+Math.round(Number(base)):''):
    T('Sem experiência de clube registrada nesta carreira.');
  tone=bad?'warn':'neutral';
 }
 return '<section class="v18389-coach-merit '+tone+'">'+
  '<strong>'+esc(T('Mérito no mercado'))+'</strong>'+
  '<p>'+esc(T(title))+'</p>'+
  '<span>'+esc(description)+'</span>'+
  (ppg!=null?'<span>'+esc(T('Média de pontos recente'))+': '+
    ppg.toFixed(2).replace('.',',')+'</span>':'')+
  '</section>';
}
const v18389PreviousCoachCareer=v126CoachCareer;
v126CoachCareer=function(c,club,nt,root){
 const original=v18389PreviousCoachCareer(c,club,nt,root);
 return v18389CoachUiSummary(c,club,nt)+original;
};
"""
STYLE=r"""
<style id="futbr-ai-coach-merit-18389">
.v126-coach-modal .v18389-coach-merit{border:1px solid var(--line,#56645a);
 border-radius:10px;background:var(--panel,#101c18);padding:12px 16px;
 margin:4px 0 14px;display:flex;flex-direction:column;gap:6px}
.v126-coach-modal .v18389-coach-merit>strong{font-size:13px}
.v126-coach-modal .v18389-coach-merit>p{font-size:12px;margin:0;font-weight:600}
.v126-coach-modal .v18389-coach-merit>span{font-size:11px;color:var(--muted,#a4b3ad)}
.v126-coach-modal .v18389-coach-merit.warn{border-color:#d0a45888}
.v126-coach-modal .v18389-coach-merit.success{border-color:#65c88c88}
</style>
"""
LOCALE=r"""
/* FUTBR_AI_COACH_MERIT_LOCALES_18389 */
const extraCoachMeritTranslations18389=[
 ['Mérito no mercado','Market merit','Mérito en el mercado','Mérito no mercado'],
 ['Campanha consistente: pode receber propostas de clubes superiores.','Consistent results: may receive offers from stronger clubs.','Resultados consistentes: puede recibir ofertas de clubes más fuertes.','Resultados consistentes: pode receber propostas de clubes superiores.'],
 ['Promoção exige resultados positivos e consistentes.','Promotion requires consistent positive results.','El ascenso requiere resultados positivos y constantes.','A promoção exige resultados positivos e consistentes.'],
 ['Após demissão, próximo clube deve ser de nível similar ou inferior.','After dismissal, the next club must be at a similar or lower level.','Tras un despido, el siguiente club debe ser de un nivel similar o inferior.','Depois de uma demissão, o próximo clube deve ser de nível semelhante ou inferior.'],
 ['Demissões consecutivas: recuperação em clubes de menor nível.','Repeated dismissals: rebuild at lower-level clubs.','Despidos consecutivos: recuperación en clubes de menor nivel.','Demissões consecutivas: recuperação em clubes de nível inferior.'],
 ['O mercado considera as conquistas e o histórico profissional.','The market considers achievements and coaching history.','El mercado considera los logros y la trayectoria profesional.','O mercado considera as conquistas e o historial profissional.'],
 ['Sem experiência de clube registrada nesta carreira.','No club-coaching experience recorded in this career.','Sin experiencia de club registrada en esta carrera.','Sem experiência em clubes registada nesta carreira.'],
 ['Último clube','Previous club','Último club','Último clube'],
 ['Nível do clube','Club level','Nivel del club','Nível do clube'],
 ['Nível','Level','Nivel','Nível'],
 ['Jogos no cargo','Matches in charge','Partidos al mando','Jogos ao comando'],
 ['Média de pontos recente','Recent points average','Media reciente de puntos','Média recente de pontos']
];
"""

def once(s,old,new,why):
 if s.count(old)!=1:raise RuntimeError(f'18.389 {why}: source mismatch, {s.count(old)}')
 return s.replace(old,new,1)

def patch(s):
 if MARK in s:raise RuntimeError('18.389 duplicate patch')
 for m in ('FUTBR_AI_COACH_MERIT_18389',):
  if m in s:raise RuntimeError('Old patch marker already exists')
 a='  function v172CoachScore(c){return (Number(c?.reputation)||0)+(Number(c?.ability)||0)*.42+Math.min(18,coachRating(c)*.012);}'
 s=once(s,a,ENGINE+'\n'+a,'shared AI coach merit function')
 old="""    const all=Object.values(s.coaches);let best=null,bestScore=-Infinity;
    for(let pass=0;pass<2&&!best;pass++)for(const c of all){
      if(!c||c.id===s.userCoachId||c.id===avoidId||c.clubId||c.nationalTeamCode)continue;
      if(pass===0&&v172CoachRecentlyLeft(s,c,t))continue;
      const sc=v172CoachScore(c)-Math.max(0,(Number(t.base)||60)-(Number(c.reputation)||55))*.15;
      if(sc>bestScore){best=c;bestScore=sc;}
    }
    if(!best)return null;"""
 new="""    const all=Object.values(s.coaches);let best=null,bestScore=-Infinity;
    for(const c of all){
      if(!c||c.id===s.userCoachId||c.id===avoidId||c.clubId||c.nationalTeamCode||
         v172CoachRecentlyLeft(s,c,t))continue;
      const fit=v18389CoachFit(s,t,c);
      if(!fit.ok)continue;
      if(fit.score>bestScore||fit.score===bestScore&&String(c.id)<String(best?.id)){
        best=c;bestScore=fit.score;
      }
    }
    // Do not appoint an implausible manager as a permanent emergency replacement.
    // The general market may later recruit a qualified, successful employed coach.
    if(!best)return null;"""
 s=once(s,old,new,'immediate vacancy replacement must respect merit')
 s=once(s,'    const c=coach(s,t);if(!c)return;\n    const fee=Math.max(0,Number(c.salary)||0)*2;',
        '    const c=coach(s,t);if(!c)return;\n    v18389RecordDismissal(s,t,c,reason);\n    const fee=Math.max(0,Number(c.salary)||0)*2;',
        'record last dismissal source level and form before resetting coach')
 s=once(s,"  function hireCoach(s,t,c,reason='Novo projeto'){\n    const from=",
        "  function hireCoach(s,t,c,reason='Novo projeto'){\n    if(!v18389CoachFit(s,t,c).ok)return false;\n    const from=",
        'active AI transfers require achievement')
 old="""    const free=Object.values(s.coaches).filter(c=>c&&c.id!==s.userCoachId&&!c.clubId&&!c.nationalTeamCode).sort((a,b)=>v172CoachScore(b)-v172CoachScore(a)||String(a.id).localeCompare(String(b.id)));
    const vacancies=s.teams.filter(t=>!t.coachId).sort((a,b)=>(Number(b.base)||0)-(Number(a.base)||0)||String(a.id).localeCompare(String(b.id)));
    for(const t of vacancies){
      if(!free.length)break;let ix=free.findIndex(c=>!v172CoachRecentlyLeft(s,c,t));if(ix<0)ix=0;const c=free.splice(ix,1)[0];if(!c)break;
      const fee=Math.max(0,Math.min(Number(t.balance)||0,Math.max(0,Number(c.salary)||0)*2));if(fee>0)ledger(s,t,'Contratação do técnico',-fee,c.name);startCoachJob(s,c,t,'Contratado após mudança no comando');
      s.coachMoves.unshift({year:s.year,day:s.day,name:c.name,coachId:c.id,from:null,fromName:'Sem clube',to:t.id,toName:t.name,fee,reason:'Contratado após mudança no comando'});
    }"""
 new="""    const marketPool18389=Object.values(s.coaches);
    const free=marketPool18389.filter(c=>c&&c.id!==s.userCoachId&&!c.clubId&&!c.nationalTeamCode);
    const vacancies=s.teams.filter(t=>!t.coachId).sort((a,b)=>(Number(b.base)||0)-(Number(a.base)||0)||String(a.id).localeCompare(String(b.id)));
    // Evaluate earned club-coach promotions only for vacancies with no qualified
    // free professional. Build this shortlist once; no full-world/player scan.
    const promotable=marketPool18389.filter(c=>c&&c.id!==s.userCoachId&&c.clubId&&
      !String(c.clubId).startsWith('__national__:')&&!c.nationalTeamCode&&
      Number(c.jobGames)>=12&&Array.isArray(c.recent)&&c.recent.length>=8);
    for(const t of vacancies){
      let ix=-1,bestScore=-Infinity;
      for(let i=0;i<free.length;i++){
        const c=free[i];if(v172CoachRecentlyLeft(s,c,t))continue;
        const fit=v18389CoachFit(s,t,c);if(!fit.ok)continue;
        if(fit.score>bestScore||fit.score===bestScore&&
           String(c.id)<String(free[ix]?.id)){ix=i;bestScore=fit.score;}
      }
      if(ix>=0){
        const c=free.splice(ix,1)[0],fee=Math.max(0,Math.min(Number(t.balance)||0,Math.max(0,Number(c.salary)||0)*2));
        if(fee>0)ledger(s,t,'Contratação do técnico',-fee,c.name);
        startCoachJob(s,c,t,'Contratado por currículo compatível');
        s.coachMoves.unshift({year:s.year,day:s.day,name:c.name,coachId:c.id,from:null,fromName:'Sem clube',to:t.id,toName:t.name,fee,reason:'Contratado por currículo compatível'});
        continue;
      }
      let promoted=null,promotedScore=-Infinity;
      for(const c of promotable){
        if(!c.clubId||c.id===s.userCoachId)continue;
        const fit=v18389CoachFit(s,t,c);
        if(!fit.ok||!fit.earned||fit.status!=='promocao')continue;
        if(fit.score>promotedScore){promoted=c;promotedScore=fit.score;}
      }
      if(promoted&&hireCoach(s,t,promoted,'Promoção por resultados e mérito esportivo')){
        const idx=promotable.indexOf(promoted);
        if(idx>=0)promotable.splice(idx,1);
      }
      // When nobody is qualified, leave the post open rather than falsifying
      // a Barcelona-sized appointment for a recently dismissed low-tier coach.
    }"""
 s=once(s,old,new,'market must assign jobs by actual career fit and results')
 bridge='window.GestorFC.render=render;\nwindow.GestorFC.fontSettings18376='
 if bridge in s:
  s=once(s,bridge,UI+'\n'+bridge,'coach merit shown in real career profile')
  s=once(s,'</body>',STYLE+'</body>','coach career merit styles')
 else:
  # Source archive pre-dates the 18.376 registration bridge. In the read-only
  # preflight fixture only, the shared coach UI is available in a later script.
  s=once(s,'</body>','<script id="futbr-ai-coach-merit-preflight-18389">'+UI+'</script>'+STYLE+'</body>','preflight coach career profile')
 local='for(const row of ROWS.concat(extraCalendarTranslations18375,extraNationalTranslations18388))add(row);'
 if local in s:
  s=once(s,local,LOCALE+'\nfor(const row of ROWS.concat(extraCalendarTranslations18375,extraNationalTranslations18388,extraCoachMeritTranslations18389))add(row);','translate merit labels offline')
 return s

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: fix_ai_coach_career_merit_18389.py <prepared-root>')
 root=Path(sys.argv[1]);path=root/'src/index.html'
 s=path.read_text(encoding='utf-8')
 if 'FUTBR_NATIONAL_PROFILE_COACH_LOCALE_18388' not in s:raise RuntimeError('18.388 required before 18.389')
 out=patch(s)
 for unit,name in [(ENGINE,'engine'),(UI,'profile UI'),(LOCALE,'locale')]:
  ck=subprocess.run(['node','--check','-'],input=unit,text=True,capture_output=True,timeout=40)
  if ck.returncode:raise RuntimeError('AI coach merit '+name+' invalid JS: '+ck.stderr[-2000:])
 path.write_text(out,encoding='utf-8')
 report={'ok':True,'version':'18.389.0',
  'aiClubHiringUsesVerifiedMerit':True,
  'recentlyDismissedNeverDirectToGiantFromWeakClub':True,
  'successfulCoachPromotionsAllowed':True,
  'userJobOfferRulesUnchanged':True,'noNewCoachPopulation':True,
  'dismissalResultPreserved':True,'oldSavesInferredFromJobs':True,'careerMeritVisible':True,'meritTranslations':4,
  'sourceSha256':hashlib.sha256(out.encode()).hexdigest()}
 (root/'ai-coach-merit-18389-install.json').write_text(
   json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
