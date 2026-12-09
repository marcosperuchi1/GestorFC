"""FutBR 18.390: cascade all AI club coach vacancies caused by national teams.

Reads existing coach registry, reuses 18.389 merit rules and job histories.
Recruit from a compatible free pool first, then promote genuinely successful
club managers. Repeat in decreasing club level. Only as a last resort create
a low-reputation caretaker with an existing realistic fictional name.
"""
from pathlib import Path
import sys,json,hashlib,subprocess

ENGINE=r"""
  /* FUTBR_NATIONAL_COACH_VACANCIES_18390
     Immediate, bounded cascading club-manager replacement after national calls.
     No unearned superstar job; no multiple club roles; never recruit the human. */
  function v18390RepairClubVacancies(s,clubIds=null,reason='Reposição após convocação da seleção'){
    if(!s?.teams?.length||!s.coaches)return {filled:0,promoted:0,caretakers:0,remaining:0};
    if(s.v18390FillingCoaches)return {filled:0,promoted:0,caretakers:0,remaining:0,reentrant:true};
    s.v18390FillingCoaches=true;
    const audit={filled:0,promoted:0,caretakers:0,remaining:0};
    try{
      const byId=new Map(s.teams.map(t=>[String(t.id),t]));
      const queue=[],queued=new Set(),seen=new Set();
      function enqueue(id){
        if(id==null)return;
        const t=byId.get(String(id));
        if(!t||t.coachId||queued.has(String(id)))return;
        queued.add(String(id));queue.push(t);
      }
      if(Array.isArray(clubIds)&&clubIds.length){for(const id of clubIds)enqueue(id);}
      else for(const t of s.teams)if(!t.coachId)enqueue(t.id);
      queue.sort((a,b)=>(Number(b.base)||0)-(Number(a.base)||0)||String(a.id).localeCompare(String(b.id)));
      const registered=Object.values(s.coaches);
      let scans=0;
      while(queue.length&&scans++<=s.teams.length+20){
        const t=queue.shift(),key=String(t.id);queued.delete(key);
        if(t.coachId||seen.has(key))continue;
        seen.add(key);
        // A compatible, experienced unemployed professional is preferred.
        const free=v172FillCoachVacancy(s,t,null,reason);
        if(free){audit.filled++;continue;}
        // A successful manager may be hired by a clearly stronger club.
        // Promotions move upward only; source club vacancy is then enqueued.
        let best=null,bestFrom=null,bestScore=-Infinity;
        for(const c of registered){
          if(!c||!c.clubId||c.nationalTeamCode||String(c.id)===String(s.userCoachId))continue;
          const from=byId.get(String(c.clubId));
          if(!from||!from.coachId||String(from.coachId)!==String(c.id))continue;
          if((Number(t.base)||60)<=(Number(from.base)||60)+1)continue;
          const fit=v18389CoachFit(s,t,c);
          if(!fit.ok||!fit.earned||fit.status!=='promocao')continue;
          if(fit.score>bestScore){best=c;bestFrom=from;bestScore=fit.score;}
        }
        if(best&&hireCoach(s,t,best,'Promoção por mérito após convocação à seleção')){
          audit.filled++;audit.promoted++;
          if(bestFrom&&!bestFrom.coachId)enqueue(bestFrom.id);
          continue;
        }
        // Every club must have a manager. A caretaker is an interim role, not
        // a fictitious blockbuster transfer. Reuse free coaches if available.
        const unassigned=registered.filter(c=>c&&!c.clubId&&!c.nationalTeamCode&&
          String(c.id)!==String(s.userCoachId)&&!v172CoachRecentlyLeft(s,c,t));
        unassigned.sort((a,b)=>
          Math.abs((Number(a.reputation)||55)-(Number(t.base)||60))-
          Math.abs((Number(b.reputation)||55)-(Number(t.base)||60))||
          String(a.id).localeCompare(String(b.id)));
        let interim=unassigned[0];
        if(!interim){
          const nat=NAT_DEFAULT[t.country]||'UNK';
          interim=makeCoach(s,'Interino '+(t.short||t.name),nat,false,'',Math.min(70,Number(t.base)||60));
          registered.push(interim);
        }
        if(!interim)continue;
        interim.v18390Caretaker=true;
        startCoachJob(s,interim,t,'Interino até contratação definitiva');
        s.coachMoves??=[];
        s.coachMoves.unshift({year:s.year,day:s.day,name:interim.name,coachId:interim.id,
          from:null,fromName:'Sem clube',to:t.id,toName:t.name,fee:0,
          reason:'Comando interino após saída para seleção'});
        audit.caretakers++;audit.filled++;
      }
      audit.remaining=(Array.isArray(clubIds)&&clubIds.length?
        clubIds.map(id=>byId.get(String(id))).filter(t=>t&&!t.coachId).length:
        s.teams.filter(t=>!t.coachId).length);
      return audit;
    }finally{delete s.v18390FillingCoaches;}
  }
"""
UI=r"""
/* FUTBR_NATIONAL_COACH_CHAIN_UI_18390 */
const v18390NationalAssignBase=v641AssignNationalCoach;
v641AssignNationalCoach=function(s,code,c,reason){
 const former=(c?.clubId&&!String(c.clubId).startsWith('__national__:'))?String(c.clubId):null;
 const ok=v18390NationalAssignBase(s,code,c,reason);
 if(ok&&former&&typeof E.v18390RepairClubVacancies==='function'){
  const t=E.team(s,former);
  if(t&&!t.coachId)E.v18390RepairClubVacancies(s,[former],'Reposição imediata após saída para seleção');
 }
 return ok;
};
const v18390LeaveClubNationalBase=v640LeaveClubForNational;
v640LeaveClubForNational=function(s,code){
 const old=s?.coaches?.[s.userCoachId]?.clubId||null;
 const result=v18390LeaveClubNationalBase(s,code);
 if(old&&typeof E.v18390RepairClubVacancies==='function')
  E.v18390RepairClubVacancies(s,[old],'Reposição após saída do treinador usuário para seleção');
 return result;
};
const v18390NationalEnsureBase=v640EnsureState;
v640EnsureState=function(s=state){
 const root=v18390NationalEnsureBase(s);
 if(s?.teams?.length&&s?.coaches&&Object.keys(s.coaches).length>=Math.max(2,Math.floor(s.teams.length*.75))&&root&&!root.v18390ClubVacanciesRepaired&&
    typeof E.v18390RepairClubVacancies==='function'){
  root.v18390ClubVacanciesRepaired=true;
  const missing=s.teams.filter(t=>t&&!t.coachId).map(t=>t.id);
  if(missing.length)E.v18390RepairClubVacancies(s,missing,'Recuperação de clubes sem treinador em save anterior');
 }
 return root;
};
window.GestorFC=window.GestorFC||{};
window.GestorFC.coachChain18390={version:'18.390.0',repair:E.v18390RepairClubVacancies};
"""

def once(s,old,new,label):
 n=s.count(old)
 if n!=1:raise RuntimeError(f'18.390 {label}: expected once, found {n}')
 return s.replace(old,new,1)

def patch(s):
 if 'FUTBR_NATIONAL_COACH_VACANCIES_18390' in s:raise RuntimeError('18.390 duplicate manager patch')
 if 'FUTBR_AI_COACH_MERIT_18389' not in s:raise RuntimeError('18.389 merit logic required')
 s=once(s,'  function v172CoachScore(c){',ENGINE+'\n  function v172CoachScore(c){','AI manager implementation')
 s=once(s,'coachMarket,dismissCoach,hireCoach,awardDomestic,',
  'coachMarket,dismissCoach,hireCoach,v18390RepairClubVacancies,awardDomestic,','export manager transition')
 old="if(from&&!from.coachId)v172FillCoachVacancy(s,from,c.id,'Reposição após saída do treinador');"
 new="""if(from&&!from.coachId){
      v172FillCoachVacancy(s,from,c.id,'Reposição após saída do treinador');
      if(!from.coachId&&!s.v18390FillingCoaches)
        v18390RepairClubVacancies(s,[from.id],'Reposição imediata após promoção de técnico');
    }"""
 s=once(s,old,new,'engine poaching chain')
 # During the fast original-source preflight the final UI bridge is not yet
 # present. The desktop build has it. Test both without silently skipping.
 bridge='window.GestorFC.render=render;\nwindow.GestorFC.fontSettings18376='
 if bridge in s:s=once(s,bridge,UI+'\n'+bridge,'national AI manager lifecycle hooks')
 else:s=once(s,'</body>','<script id="v18390-preflight">'+UI+'</script></body>','original archive preflight')
 return s

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: fix_national_coach_vacancies_18390.py <prepared-root>')
 root=Path(sys.argv[1]);src=root/'src/index.html'
 html=src.read_text(encoding='utf-8')
 for unit,name in [(ENGINE,'engine'),(UI,'national lifecycle')]:
  res=subprocess.run(['node','--check','-'],input=unit,text=True,capture_output=True,timeout=30)
  if res.returncode:raise RuntimeError('18.390 invalid '+name+' JavaScript '+res.stderr[-1600:])
 patched=patch(html)
 src.write_text(patched,encoding='utf-8')
 report={'ok':True,'version':'18.390.0','automaticClubReplacement':True,
 'poachChainMonotonicallyDownward':True,'qualifiedFreeCoachesPreferred':True,
 'meritBasedPromotionsOnly':True,'priorSaveVacanciesRepairedOnce':True,
 'userAndNationalCoachesProtected':True,'lastResortLocalCaretaker':True,
 'noInfiniteChurn':True,'sourceSha256':hashlib.sha256(patched.encode()).hexdigest()}
 (root/'national-coach-vacancies-18390-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
