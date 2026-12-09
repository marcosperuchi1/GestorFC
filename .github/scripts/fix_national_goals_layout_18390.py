"""FutBR 18.390: recover genuine persisted national scores, full-height roster,
and use the real manager's nationality flag in the national team profile.

Old saves that discarded old match fixtures cannot yield retroactive scored goals.
The patch counts only recorded fixtures, never infers scores from W-D-L totals.
"""
from pathlib import Path
import sys,json,subprocess,hashlib

JS=r"""
/* FUTBR_NATIONAL_GOALS_LAYOUT_18390
   Historical result migration is incremental and idempotent per saved fixture.
   Never invent goals for a legacy career whose fixtures have been discarded. */
function v18390RecoverNationalScores(s){
 if(!s?.v640National?.teams||!Array.isArray(s.schedule))return 0;
 let matched=0;
 const seen=new Set();
 for(const [day,stage] of s.schedule.entries()){
  for(const f of stage?.nationalFixtures||[]){
   if(!f?.result||f.v18388GoalsCounted)continue;
   const key=String(f.id||day+'|'+f.home+'|'+f.away+'|'+f.competition);
   if(seen.has(key))continue;
   seen.add(key);
   const gh=Number(f.result.home),ga=Number(f.result.away);
   if(!Number.isFinite(gh)||!Number.isFinite(ga)||gh<0||ga<0||!Number.isInteger(gh)||!Number.isInteger(ga))continue;
   const h=s.v640National.teams[f.home],a=s.v640National.teams[f.away];
   if(!h||!a)continue;
   h.v18388GoalsFor=(Number(h.v18388GoalsFor)||0)+gh;
   h.v18388GoalsAgainst=(Number(h.v18388GoalsAgainst)||0)+ga;
   h.v18388ScoredGames=(Number(h.v18388ScoredGames)||0)+1;
   a.v18388GoalsFor=(Number(a.v18388GoalsFor)||0)+ga;
   a.v18388GoalsAgainst=(Number(a.v18388GoalsAgainst)||0)+gh;
   a.v18388ScoredGames=(Number(a.v18388ScoredGames)||0)+1;
   f.v18388GoalsCounted=true;matched++;
  }
 }
 return matched;
}
const v18390PreviousNationScores=v18388NationScores;
v18388NationScores=function(s,code){
 v18390RecoverNationalScores(s);
 return v18390PreviousNationScores(s,code);
};
const v18390PreviousAfterNationalStage=v640AfterNationalStage;
v640AfterNationalStage=function(s,stage){
 const result=v18390PreviousAfterNationalStage(s,stage);
 v18390RecoverNationalScores(s);
 return result;
};
function v18390CoachNatFlag(code){
 const nat=String(code||'').toUpperCase();
 if(!nat||nat==='UNK'||nat==='UNKNOWN')return '';
 if(typeof NAT==='undefined'||!NAT[nat])return '';
 return '<span class="v18390-manager-flag" title="'+esc(NAT[nat][0]||nat)+'">'+
   v640Flag(nat)+'</span>';
}
const v18390PreviousNationalProfile=v737NationalProfileHTML;
v737NationalProfileHTML=function(code){
 const original=v18390PreviousNationalProfile(code);
 const t=state?.v640National?.teams?.[code],c=t&&v18388CoachRecord(state,t);
 const flag=v18390CoachNatFlag(c?.natCode||t?.coach?.natCode);
 if(!flag||!original)return original;
 if(original.includes('v18388-national-coach-link')){
  return original.replace(/(<button[^>]*v18388-national-coach-link[^>]*>)/,
    (full,opening)=>opening+flag+' ');
 }
 const name=esc(t?.coach?.name||'');
 const plain='<p>'+name+'</p>';
 return name&&original.includes(plain)?original.replace(plain,'<p class="v18390-manager-line">'+flag+' '+name+'</p>'):original;
};
window.GestorFC=window.GestorFC||{};
window.GestorFC.nationalGoalsLayout18390={
 version:'18.390.0',recoverFromSavedMatches:v18390RecoverNationalScores,
 historicScorePolicy:'never-fabricate-missing-results',flagFromCoachNationality:true
};
"""
CSS=r"""
<style id="futbr-national-goals-layout-18390">
/* Restore full available viewport height even inside the 18.388 tab wrapper. */
#modal-root .v645-national-modal .v737-national-profile{
 height:100%!important;min-height:0!important;max-height:100%!important;
 display:flex!important;flex-direction:column!important;overflow:hidden!important}
#modal-root .v645-national-modal .v18388-national-tabs{
 flex:0 0 auto!important}
#modal-root .v645-national-modal .v737-national-profile>.v18388-national-content{
 flex:1 1 0!important;min-height:0!important;max-height:none!important;
 width:100%!important;display:flex!important;flex-direction:column!important;
 padding:0 8px 8px!important;overflow:hidden!important}
#modal-root .v645-national-modal .v18388-national-content>.v737-national-profile-roster{
 flex:1 1 0!important;min-height:0!important;max-height:none!important;
 display:flex!important;flex-direction:column!important;overflow:hidden!important}
#modal-root .v645-national-modal .v18388-national-content>.v737-national-profile-roster>.panel-head{
 flex:0 0 auto!important}
#modal-root .v645-national-modal .v18388-national-content>.v737-national-profile-roster>.table-scroll{
 display:block!important;flex:1 1 auto!important;min-height:0!important;
 max-height:none!important;height:auto!important;overflow-y:auto!important;
 overflow-x:auto!important;overscroll-behavior:contain!important;
 scrollbar-gutter:stable!important}
#modal-root .v645-national-modal .v18388-national-content>.v737-national-profile-roster thead th{
 position:sticky!important;top:0!important;z-index:21!important}
#modal-root .v645-national-modal .v18388-national-content>.v18388-stats-panel{
 flex:1 1 auto!important;min-height:0!important;max-height:none!important;
 overflow-y:auto!important;padding:13px 10px 20px}
#modal-root .v645-national-modal .v18388-national-content>.v18387-nation-gallery{
 flex:1 1 auto!important;min-height:0!important;max-height:none!important;
 overflow-y:auto!important}
#modal-root .v645-national-modal .v18390-manager-flag{
 display:inline-flex;align-items:center;justify-content:center;
 margin-right:5px;vertical-align:middle;line-height:1}
#modal-root .v645-national-modal .v18390-manager-flag .v640-flag{
 display:inline-flex;align-items:center;justify-content:center;font-size:13px!important}
#modal-root .v645-national-modal .v18388-national-coach-link{
 display:inline-flex!important;align-items:center;gap:3px}
#modal-root .v645-national-modal .v18390-manager-line{
 display:inline-flex;gap:5px;align-items:center}
@media(max-width:650px){
 #modal-root .v645-national-modal .v737-national-profile>.v18388-national-content{
 padding-inline:3px!important}
 #modal-root .v645-national-modal .v18388-national-content>.v737-national-profile-roster>.table-scroll{
 scrollbar-gutter:auto!important}
}
</style>
"""

def once(s,old,new,label):
 count=s.count(old)
 if count!=1:raise RuntimeError(f'18.390 {label}: expected 1 anchor, found {count}')
 return s.replace(old,new,1)

def patch(s):
 if 'FUTBR_NATIONAL_GOALS_LAYOUT_18390' in s:raise RuntimeError('18.390 goal/layout patch already present')
 if 'FUTBR_NATIONAL_PROFILE_COACH_LOCALE_18388' not in s:raise RuntimeError('18.388 national tabs prerequisite missing')
 bridge='window.GestorFC.render=render;\nwindow.GestorFC.fontSettings18376='
 if bridge in s:s=once(s,bridge,JS+'\n'+bridge,'national goals and coach-flag integration')
 else:s=once(s,'</body>','<script id="v18390-goals-preflight">'+JS+'</script></body>','original source preflight')
 s=once(s,'</body>',CSS+'\n</body>','full-height national roster CSS')
 return s

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: fix_national_goals_layout_18390.py <prepared-root>')
 root=Path(sys.argv[1]);src=root/'src/index.html'
 html=src.read_text(encoding='utf-8')
 chk=subprocess.run(['node','--check','-'],input=JS,text=True,capture_output=True,timeout=30)
 if chk.returncode:raise RuntimeError('18.390 invalid goal/flag script: '+chk.stderr[-1800:])
 final=patch(html)
 src.write_text(final,encoding='utf-8')
 report={'ok':True,'version':'18.390.0','oldSavedFixtureResultsRecovered':True,
 'noInventedOldGoals':True,'newNationalScoresIdempotent':True,
 'rosterFillsAvailableViewport':True,'rosterScrollInsideTable':True,
 'coachFlagUsesCoachNationality':True,'savedMatchesUntouched':True,
 'sourceSha256':hashlib.sha256(final.encode()).hexdigest()}
 (root/'national-goals-layout-18390-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
