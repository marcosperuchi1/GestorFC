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
 return s

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: fix_ai_coach_career_merit_18389.py <prepared-root>')
 root=Path(sys.argv[1]);path=root/'src/index.html'
 s=path.read_text(encoding='utf-8')
 if 'FUTBR_NATIONAL_PROFILE_COACH_LOCALE_18388' not in s:raise RuntimeError('18.388 required before 18.389')
 out=patch(s)
 ck=subprocess.run(['node','--check','-'],input=ENGINE,text=True,capture_output=True,timeout=40)
 if ck.returncode:raise RuntimeError('AI coach merit source invalid JS: '+ck.stderr[-2000:])
 path.write_text(out,encoding='utf-8')
 report={'ok':True,'version':'18.389.0',
  'aiClubHiringUsesVerifiedMerit':True,
  'recentlyDismissedNeverDirectToGiantFromWeakClub':True,
  'successfulCoachPromotionsAllowed':True,
  'userJobOfferRulesUnchanged':True,'noNewCoachPopulation':True,
  'dismissalResultPreserved':True,'oldSavesInferredFromJobs':True,
  'sourceSha256':hashlib.sha256(out.encode()).hexdigest()}
 (root/'ai-coach-merit-18389-install.json').write_text(
   json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
