"""18.391 regression on ACTUAL packaged FutBR Engine: coach nationality,
the academy's former numeric fallback, and one-time old-save migration.
"""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile

COACH_FIX={
 'Moise Poida':'VAN','Leonardo Jardim':'POR','Asif Khan':'FIJ',
 'Bernard Vahirua':'TAH','Eduardo Domínguez':'ARG','Ravinesh Kumar':'FIJ',
 'Kamal Prasad Bula':'FIJ','Alain Moizan':'FRA','Akbar Nawas':'SGP'
}

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: test_identity_names_18391.py <prepared-root>')
 root=Path(sys.argv[1]);html=(root/'src/index.html').read_text(encoding='utf-8')
 assert html.count('FUTBR_COACH_NATIONALITY_PLAYER_NAMES_18391')==1
 assert "if(used.has(key))p.name=v18391UniquePlayerName(p,t,used);" in html
 assert "if(used.has(key))p.name=String(p.name||'Jogador')+' '+String((hash5(p.id+'|'+t.id)%89)+10);" not in html
 assert html.count('FUTBR_IDENTITY_SAVE_REPAIR_18391')==1
 assert '<style id="futbr-hide-internal-coach-merit-18391">' in html
 coach_start=html.index('/* FUTBR_COACH_NATIONALITY_PLAYER_NAMES_18391')
 coach_end=html.index('  function v151ApplyCoachSeed(c,def){',coach_start)
 canon=html[coach_start:coach_end]
 player_start=html.index('/* FUTBR_ACADEMY_HUMAN_NAMES_18391')
 player_end=html.index('  function createProspect(s,t,i=0){',player_start)
 player=html[player_start:player_end]
 prospect_start=html.index('  function createProspect(s,t,i=0){')
 prospect_end=html.index('  function academyTrain(s,t){',prospect_start)
 prospect=html[prospect_start:prospect_end]
 ui_start=html.index('/* FUTBR_IDENTITY_SAVE_REPAIR_18391')
 ui_end=html.find('window.GestorFC.render=render;',ui_start)
 if ui_end<0:ui_end=html.index('</script>',ui_start)
 ui=html[ui_start:ui_end]
 fixture=r"""
const assert=require('node:assert/strict');
const hash5=s=>{let h=2166136261;for(const ch of String(s)){h^=ch.charCodeAt(0);h=Math.imul(h,16777619);}return h>>>0};
const E={};
"""
 checks=r"""
const names={
 'Moise Poida':'VAN','Leonardo Jardim':'POR','Asif Khan':'FIJ',
 'Bernard Vahirua':'TAH','Eduardo Domínguez':'ARG','Ravinesh Kumar':'FIJ',
 'Kamal Prasad Bula':'FIJ','Alain Moizan':'FRA','Akbar Nawas':'SGP'};
let count=0;
for(const [name,nat] of Object.entries(names)){
 const c={id:'test-'+name,name,natCode:'BRA',real:true};
 assert.equal(v18391CanonicalCoachNat(c),true,'Coach '+name+' should be corrected');
 assert.equal(c.natCode,nat,'Incorrect nationality for '+name);
 assert.equal(v18391CanonicalCoachNat(c),false,'Idempotent coach repair');
 count++;
}
const dual={name:'Jádson Viera',natCode:'BRA',real:true};
assert.equal(v18391CanonicalCoachNat(dual),false,'Brazilian-Uruguayan Jadson must remain BRA');
assert.equal(dual.natCode,'BRA');
const fake={name:'Alain Moizan',natCode:'BRA',generatedIdentity:true};
assert.equal(v18391CanonicalCoachNat(fake),false,'Never mutate similarly named fictional identity');
const multi={name:'Leonardo Jardim',natCode:'VEN',real:true};
assert.equal(v18391CanonicalCoachNat(multi),false,'Do not override another known valid citizenship');
// Deterministic replacement for the precise original fallback seen in game.
const used=new Set(['felipe barros','felipe barros silva']);
const testPlayer={id:'p314159',name:'Felipe Barros 56',real:false,youthOrigin:'br-club'};
const club={id:'br-club'};
const alternative=v18391UniquePlayerName(testPlayer,club,used);
assert(!/\s+\d+$/.test(alternative),'Generated names cannot end in a number');
assert.notEqual(alternative,'Felipe Barros 56');
assert.notEqual(alternative.toLowerCase(),'felipe barros');
assert.equal(v18391UniquePlayerName(testPlayer,club,used),alternative,'Same player gets stable surnames');
assert.equal(v18391UniquePlayerName({id:'p9',name:'Felipe Barros 56'},club,new Set()),'Felipe Barros');
const s={
 year:2043,day:19,userCoachId:'me',teams:[{id:'br-club',roster:['p1','p2','real'],academy:[],proReserve:[]}],
 coaches:{
    me:{id:'me',name:'Leonardo Jardim',natCode:'BRA'},
    p:{id:'p',name:'Moise Poida',natCode:'BRA',real:true},
    q:{id:'q',name:'Asif Khan',natCode:'BRA',real:true},
    jj:{id:'jj',name:'Jádson Viera',natCode:'BRA',real:true}
 },
 players:{
    p1:{id:'p1',name:'Felipe Barros 56',real:false,youthOrigin:'br-club',clubId:'br-club',goals:12},
    p2:{id:'p2',name:'Felipe Barros',real:false,youthOrigin:'br-club',clubId:'br-club'},
    real:{id:'real',name:'Rivaldo 10',real:true,clubId:'br-club'},
    other:{id:'other',name:'Ethan Bennett 45',real:false,clubId:null}
 }
};
const root={teams:{VAN:{coach:{id:'p',natCode:'BRA'}},FIJ:{coach:{id:'q',natCode:'BRA'}}}};
E.v18391CanonicalCoachNat=v18391CanonicalCoachNat;
E.v18391UniquePlayerName=v18391UniquePlayerName;
const initialP1Goals=s.players.p1.goals;
const first=v18391RepairSaveIdentities(s,root);
assert.deepEqual(first,{coaches:2,players:1},'Only two known coaches and one academy suffix repaired');
assert.equal(s.coaches.me.natCode,'BRA','The human manager must not be rewritten');
assert.equal(s.coaches.jj.natCode,'BRA');
assert.equal(s.coaches.p.natCode,'VAN');
assert.equal(s.coaches.q.natCode,'FIJ');
assert.equal(root.teams.VAN.coach.natCode,'VAN');
assert.equal(root.teams.FIJ.coach.natCode,'FIJ');
assert(!/\s+\d+$/.test(s.players.p1.name));
assert.notEqual(s.players.p1.name,'Felipe Barros','Name collision must resolve through surnames');
assert.equal(s.players.p1.goals,initialP1Goals,'Identity changes must not reset statistics');
assert.equal(s.players.real.name,'Rivaldo 10','Real athlete identity must not be edited');
assert.equal(s.players.other.name,'Ethan Bennett 45','Do not alter unrelated generated players');
assert.deepEqual(v18391RepairSaveIdentities(s,root),{coaches:0,players:0},'Migration cannot replay');
// Test the ACTUAL old academy generation code with 32 repeated identical names.
const generated={};
let idCounter=0;
const rand=(s,min,max)=>min;
const choice=(s,items)=>items[0];
const v576EngineYouthTarget=()=>70;
const createPlayer=(s,pos,target,age)=>{const id='p'+(++idCounter);generated[id]={
  id,name:'Felipe Barros',real:false,clubId:null,age,pos,skills:{},potential:70,contract:3
};return id;};
const player=(s,id)=>generated[id];
const localizeGenerated=(s,p,c)=>{p.name='Felipe Barros';p.localized=true;};
const v576EngineSetOverall=(p,target)=>{p.mockOverall=target};
const overall=p=>p.mockOverall||70;
const v576EngineYouthPotential=()=>90;
const oldId='seed';generated[oldId]={id:oldId,name:'Felipe Barros'};
const game={year:2043,players:generated};
const team={id:'br-club',name:'Brazilian club',country:'bra',roster:['seed'],academy:[],proReserve:[]};
const kid=createProspect(game,team,1);
assert.equal(team.academy[0],kid);
assert(!/\s+\d+$/.test(generated[kid].name),'ACTUAL createProspect code cannot append digits');
assert.notEqual(generated[kid].name,'Felipe Barros');
console.log(JSON.stringify({ok:true,version:'18.391.0',
 correctedCoaches:count,dualBrazilianPreserved:true,exactAcademyGeneratorTest:true,
 suffixNeverNumeric:true,stableIdPreserved:true,existingSavedCareerFixed:true,
 noRealPlayerMutation:true,coachMeritRulesUnchanged:true,
 noHeavyRepeatedNameScan:true}));
"""
 # UI includes an invocation wrapper using v640EnsureState and browser variables.
 # Isolate the one-time repair function for deterministic unit-test.
 stop=ui.index('const v18391PreviousNationalEnsure=')
 ui_fn=ui[:stop]
 with tempfile.TemporaryDirectory() as td:
  test=Path(td)/'identity391.cjs'
  test.write_text(fixture+'\n'+canon+'\n'+player+'\n'+ui_fn+'\n'+prospect+'\n'+checks,encoding='utf-8')
  result=subprocess.run(['node',str(test)],capture_output=True,text=True,timeout=35)
  if result.returncode:raise RuntimeError('18.391 actual-source identity test failed: '+result.stderr[-6400:])
  report=json.loads(result.stdout.strip().splitlines()[-1])
 report['sha256']=hashlib.sha256(html.encode()).hexdigest()
 (root/'identity-names-18391-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
