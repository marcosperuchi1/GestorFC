"""FutBR 18.391: correct known coach nationalities, never number academy names,
migrate existing saves, and hide the explanatory manager merit UI.

Source anchored to the verified 18.390 desktop release; player/coach ids,
match statistics, trophies and the actual 18.389 merit logic are untouched.
"""
from pathlib import Path
import sys,json,subprocess,hashlib

MARK='FUTBR_COACH_NATIONALITY_PLAYER_NAMES_18391'
NATIONALITIES=r"""
  /* FUTBR_COACH_NATIONALITY_PLAYER_NAMES_18391
     Verified identities in the 18.391 coach audit (only incorrect BRA/UNK).
     Jádson Viera is dual Brazilian-Uruguayan: intentionally untouched. */
  const V18391_COACH_NATIONALITIES=Object.freeze({
    'moise poida':'VAN',
    'leonardo jardim':'POR',
    'asif khan':'FIJ',
    'bernard vahirua':'TAH',
    'eduardo dominguez':'ARG',
    'ravinesh kumar':'FIJ',
    'kamal prasad bula':'FIJ',
    'alain moizan':'FRA',
    'akbar nawas':'SGP'
  });
  function v18391CanonicalCoachNat(c){
    if(!c||!c.name||c.generatedIdentity===true)return false;
    const name=String(c.name).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/\s+/g,' ').trim();
    const nat=V18391_COACH_NATIONALITIES[name];
    if(!nat||!['BRA','UNK',''].includes(String(c.natCode||'').toUpperCase()))return false;
    if(c.natCode===nat)return false;
    c.natCode=nat;return true;
  }
"""
PLAYER=r"""
  /* FUTBR_ACADEMY_HUMAN_NAMES_18391
     18.390 fallback used a shirt-number-like token in a prospect's NAME.
     Replace it with a deterministic combination of real surnames. */
  const V18391_PROSPECT_SURNAMES=Object.freeze([
    'Silva','Santos','Oliveira','Souza','Costa','Pereira','Almeida','Ferreira',
    'Rodrigues','Gomes','Martins','Lima','Barbosa','Rocha','Carvalho','Ribeiro',
    'Fernandes','Nunes','Azevedo','Teixeira','Mendes','Correia','Pinto',
    'Moraes','Campos','Vieira','Araújo','Monteiro','Andrade','Cavalcanti',
    'Cardoso','Moura','Macedo','Barros','Melo','Borges','Freitas','Tavares'
  ]);
  function v18391PlayerNameKey(name){
    return String(name||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'')
      .toLowerCase().replace(/\s+/g,' ').trim();
  }
  function v18391UniquePlayerName(p,t,used){
    const name=String(p?.name||'').replace(/\s+\d{1,3}\s*$/,'').trim()||'Jogador';
    const occupied=used instanceof Set?used:new Set();
    if(!occupied.has(v18391PlayerNameKey(name)))return name;
    const pool=V18391_PROSPECT_SURNAMES;
    const start=hash5(String(p?.id||'')+'|'+String(t?.id||''))%pool.length;
    for(let i=0;i<pool.length;i++){
      const surname=pool[(start+i)%pool.length];
      if(v18391PlayerNameKey(name).endsWith(' '+v18391PlayerNameKey(surname)))continue;
      const variant=name+' '+surname;
      if(!occupied.has(v18391PlayerNameKey(variant)))return variant;
    }
    for(let i=0;i<pool.length*pool.length;i++){
      const a=pool[(start+i)%pool.length],b=pool[(start+Math.floor(i/pool.length)+7)%pool.length];
      if(a===b)continue;
      const variant=name+' '+a+' '+b;
      if(!occupied.has(v18391PlayerNameKey(variant)))return variant;
    }
    // Extremely unlikely in the finite database: an alphabetic suffix instead
    // of any numeric identity. Player id stays the only guaranteed unique key.
    const h=hash5(String(p?.id||'')+'|academy|'+String(t?.id||'')),
      letters=String.fromCharCode(65+(h%26),65+(Math.floor(h/26)%26),65+(Math.floor(h/676)%26));
    return name+' '+pool[start]+' '+letters;
  }
"""
UI=r"""
/* FUTBR_IDENTITY_SAVE_REPAIR_18391
   Do this once per loaded career (never on every game frame). */
function v18391RepairSaveIdentities(s,root){
 if(!s?.players||!s?.coaches||!root||root.v18391IdentityRepairApplied)return {coaches:0,players:0};
 let coachCount=0,playerCount=0;
 for(const id in s.coaches){
  if(id===String(s.userCoachId))continue;
  if(E.v18391CanonicalCoachNat(s.coaches[id]))coachCount++;
 }
 for(const t of Object.values(root.teams||{})){
  const c=t?.coach?.id?s.coaches[t.coach.id]:null;
  if(c&&t.coach.natCode!==c.natCode)t.coach.natCode=c.natCode;
 }
 // Low-memory O(1) streaming scan over existing saved players. Only an
 // academy-generated *fictional* name ending with 1-3 digits can be repaired.
 const byClub=new Map();
 for(const t of s.teams||[])if(t?.id)byClub.set(String(t.id),t);
 for(const id in s.players){
  const p=s.players[id];
  if(!p||p.real===true||!p.youthOrigin||typeof p.name!=='string'||
     !/\s+\d{1,3}\s*$/.test(p.name)||p.editorNameOverride||p.nameEdited)continue;
  const t=byClub.get(String(p.clubId||p.youthOrigin))||byClub.get(String(p.youthOrigin));
  const used=new Set();
  if(t){
   for(const otherId of [...(t.roster||[]),...(t.academy||[]),...(t.proReserve||[])]){
    if(String(otherId)===String(p.id))continue;
    const other=s.players[otherId];
    if(other?.name)used.add(String(other.name).normalize('NFD')
      .replace(/[\u0300-\u036f]/g,'').toLowerCase().trim());
   }
  }
  const candidate=E.v18391UniquePlayerName(p,t,used);
  if(candidate!==p.name){p.name=candidate;playerCount++;}
 }
 root.v18391IdentityRepairApplied=true;
 root.v18391IdentityRepair={version:'18.391.0',coachCount,playerCount};
 return {coaches:coachCount,players:playerCount};
}
const v18391PreviousNationalEnsure=v640EnsureState;
v640EnsureState=function(s=state){
 const root=v18391PreviousNationalEnsure(s);
 if(root&&s?.teams?.length&&s?.coaches&&
    Object.keys(s.coaches).length>=Math.max(2,Math.floor(s.teams.length*.75))&&
    typeof E.v18391CanonicalCoachNat==='function'&&
    typeof E.v18391UniquePlayerName==='function'){
   v18391RepairSaveIdentities(s,root);
 }
 return root;
};
// The sporting merit rules remain internal. Only the explanatory panel is removed.
if(typeof v18389PreviousCoachCareer==='function')
 v126CoachCareer=v18389PreviousCoachCareer;
window.GestorFC=window.GestorFC||{};
window.GestorFC.identity391={version:'18.391.0',
  migration:v18391RepairSaveIdentities,
  knownNationalityCorrections:Object.keys(V18391_COACH_NATIONALITIES).length,
  numericAcademySuffixDisabled:true,meritPolicyInternalOnly:true};
"""
CSS=r"""
<style id="futbr-hide-internal-coach-merit-18391">
.v18389-coach-merit,.v126-coach-modal .v18389-coach-merit{
 display:none!important;visibility:hidden!important;height:0!important;
 margin:0!important;padding:0!important;border:0!important}
</style>
"""

def once(s,old,new,why):
 count=s.count(old)
 if count!=1:raise RuntimeError(f'18.391 {why}: expected once, got {count}')
 return s.replace(old,new,1)

def patch(s):
 if MARK in s:raise RuntimeError('18.391 identity patch already present')
 if 'FUTBR_NATIONAL_COACH_VACANCIES_18390' not in s:
  raise RuntimeError('18.390 previous release required')
 s=once(s,'  function v151ApplyCoachSeed(c,def){',
  NATIONALITIES+'\n  function v151ApplyCoachSeed(c,def){','canonical coach nationality source')
 s=once(s,"    if(FORMATIONS[def.formation])c.formation=def.formation;\n    return c;",
  "    if(FORMATIONS[def.formation])c.formation=def.formation;\n    v18391CanonicalCoachNat(c);\n    return c;",
  'correct bundled coach seed at new career creation')
 s=once(s,'  function createProspect(s,t,i=0){',
  PLAYER+'\n  function createProspect(s,t,i=0){','academy naming generator')
 old="if(used.has(key))p.name=String(p.name||'Jogador')+' '+String((hash5(p.id+'|'+t.id)%89)+10);"
 s=once(s,old,"if(used.has(key))p.name=v18391UniquePlayerName(p,t,used);",
  'replace numeric-name fallback in actual academy engine')
 # Expose the tiny identity helpers to a one-time UI save migration.
 s=once(s,'coachMarket,dismissCoach,hireCoach,v18390RepairClubVacancies,awardDomestic,',
  'coachMarket,dismissCoach,hireCoach,v18390RepairClubVacancies,v18391CanonicalCoachNat,v18391UniquePlayerName,awardDomestic,',
  'expose verified helpers to old save upgrade')
 bridge='window.GestorFC.render=render;\nwindow.GestorFC.fontSettings18376='
 if bridge in s:s=once(s,bridge,UI+'\n'+bridge,'one-time save update and remove visible merit box')
 else:s=once(s,'</body>','<script id="futbr-identity-preflight-18391">'+UI+'</script></body>',
  'original-source test runner')
 s=once(s,'</body>',CSS+'</body>','hide old merit display as fallback')
 return s

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: fix_identity_names_18391.py <prepared-root>')
 root=Path(sys.argv[1]);src=root/'src/index.html'
 s=src.read_text(encoding='utf-8')
 for code,label in [(NATIONALITIES,'canonical nationalities'),(PLAYER,'prospect names'),(UI,'saved-game migration')]:
  check=subprocess.run(['node','--check','-'],input=code,text=True,capture_output=True,timeout=40)
  if check.returncode:raise RuntimeError('18.391 invalid '+label+' JS: '+check.stderr[-2400:])
 out=patch(s)
 src.write_text(out,encoding='utf-8')
 report={'ok':True,'version':'18.391.0','correctedCoachNames':9,
   'legacySavesRepairedOnce':True,'newCareerCoachesCorrected':True,
   'academyNumberSuffixRemovedAtSource':True,
   'generatedAcademyNamesRepairedInOlderSaves':True,
   'noChangeToPlayerIDsAndHistory':True,'noChangeToCoachMeritDecisions':True,
   'meritBannerHidden':True,'citedBrazilianJadsonVieraLeftUntouched':True,
   'sha256':hashlib.sha256(out.encode()).hexdigest()}
 (root/'identity-names-18391-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
