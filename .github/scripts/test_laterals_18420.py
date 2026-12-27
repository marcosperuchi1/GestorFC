"""Regression of the actual engine/worker source, roster codec and transfer core."""
from pathlib import Path
import sys,subprocess,tempfile,json,hashlib
from normalize_laterals_18420 import MARK,decoder_patch

JS=r"""
const A=require('node:assert/strict'),E=require('./engine.cjs'),C=require('./core.cjs');
const roles=['LAT','LD','LE','RB','LB','RWB','LWB','lateral direito','lateral esquerdo','right-back','left back','fullback'];
for(const role of roles)A.equal(E.canonicalPosition(role),'LAT',role);
for(const role of ['GOL','ZAG','VOL','MEI','ATA','MD','ME','PD','PE','CA'])A.equal(E.canonicalPosition(role),role);
A.equal(E.canonicalPosition('not a position'),'not a position');
const s={seed:134,players:{},nextId:1};
const p=E.player(s,E.createPlayer(s,'LAT',73,24)),q=E.player(s,E.createPlayer(s,'LE',72,24));
A.equal(p.pos,'LAT');A.equal(p.naturalPosition,'LAT');A.equal(q.pos,'LAT');A.equal(q.naturalPosition,'LAT');
const old={...p,id:'old',pos:'LAT',naturalPosition:'LD',secondaryPositions:['LE','MD'],specificPosition:'LE'};
const old2={...q,id:'old2',pos:'LE',naturalPosition:'LB',secondaryPositions:['RB','ME'],editorOvr:93,custom:{identity:7}};
const before=JSON.stringify(old2.custom);E.normalizeLateral(old2);A.equal(old2.pos,'LAT');A.equal(old2.naturalPosition,'LAT');A.deepEqual(old2.secondaryPositions,['ME']);A.equal(old2.editorOvr,93);A.equal(JSON.stringify(old2.custom),before);
s.players[old.id]=old;s.players[old2.id]=old2;
E._testInfer(s,{roster:[p.id,q.id,old.id],academy:[old2.id]});
A.equal(old.naturalPosition,'LAT');A.equal(old.specificPosition,'LAT');A.deepEqual(old.secondaryPositions,['MD']);
const z=E.player(s,E.createPlayer(s,'ZAG',73,24));z.naturalPosition='ZAG';z.secondaryPositions=['LD','LE','VOL'];
E.normalizeLateral(z);A.deepEqual(z.secondaryPositions,['LAT','VOL']);A.equal(E.positionFit(z,'LAT'),.96);
const oldUnmigrated={...p,pos:'LE',naturalPosition:'LE',real:false,specificPositionEstimated:false};
for(const athlete of [p,q,old,old2,oldUnmigrated]){
 for(const role of ['LAT','LD','LE'])A.equal(E.positionFit(athlete,role),1);
 A.equal(E.roleQuality(athlete,'LD'),E.roleQuality(athlete,'LE'));
 A.equal(E.roleQuality(athlete,'LAT'),E.roleQuality(athlete,'LE'));
}
A(E.positionFit(p,'GOL')<1);
for(const [formation,slots] of Object.entries(E.LAYOUTS)){
 const sides=slots.filter(v=>v[0]==='LAT');A(!slots.some(v=>['LD','LE'].includes(v[0])));
 if(sides.length){A(sides.some(v=>v[1]<50)&&sides.some(v=>v[1]>50));}
 const team={tactics:{formation}};
 for(let i=0;i<slots.length;i++)A.equal(E.slotRole(team,i),slots[i][0]);
}
const drag={tactics:{formation:'4-3-3',positions:{1:[16,74],4:[84,74]}}};
A.equal(E.slotRole(drag,1),'LAT');A.equal(E.slotRole(drag,4),'LAT');
for(const [x,y] of [[12,60],[88,60],[12,50],[88,50]]){drag.tactics.positions[1]=[x,y];A.equal(E.slotRole(drag,1),'LAT');}
const team={tactics:{formation:'4-3-3'},roster:[p.id,q.id]};
for(const pos of ['GOL','ZAG','ZAG','VOL','MEI','MEI','ATA','ATA','ATA'])team.roster.push(E.createPlayer(s,pos,71,25));
const xi=E.chooseLineup(s,team).lineup;
A(Array.isArray(xi));A.equal(new Set(xi).size,11);const lat=E.LAYOUTS['4-3-3'].map((v,i)=>v[0]==='LAT'?xi[i]:null).filter(Boolean);
A.deepEqual(new Set(lat),new Set([p.id,q.id]));
const {decode,display}=require('./decoder.cjs');
const row=decode({_p:[['Player','LD',24,'BRA',81,0,'','','fixture',null,null,null,{naturalPosition:'LE',secondaryPositions:['RB','MD'],custom:{a:5}}, {game:'fixture',ovr:81},2,94]]}).players[0];
A.equal(row.pos,'LAT');A.equal(row.naturalPosition,'LAT');A.deepEqual(row.secondaryPositions,['MD']);A.equal(row.custom.a,5);A.equal(row.prebuiltSquad,'youth');A.equal(row.potential,94);A.equal(row.identityKey,'fixture');A.equal(row.ratingRef.ovr,81);
for(const v of roles)A.equal(display({pos:v,naturalPosition:'LE',real:false}),'LAT');
const original={name:'Fixture Verified Fullback',dob:'2000-01-01',pos:'LE',naturalPosition:'LD',secondaryPositions:['LE','MD'],natCode:'BRA',editorOvr:89,real:true,identityKey:'wikidata:Q123456789',skillOverride:{pace:87}};
const clubs=[{id:'a',name:'Club A',country:'bra'},{id:'b',name:'Club B',country:'bra'}];
const mem={a:{players:[original,...Array.from({length:11},(_,i)=>({name:'Fixture Backup '+i,pos:'ZAG',editorOvr:65}))]},b:{players:[]}},adapter={clubs,getRoster:id=>mem[id]};
const now=new Date('2026-12-27T12:00:00Z');
const plan=C.manualTransferPlan(adapter,'a','b',0,C.fingerprint(original),now);
const moved=plan.changed.b.players[0];A.equal(moved.pos,'LAT');A.equal(moved.naturalPosition,'LAT');A.equal(moved.editorOvr,89);A.equal(moved.skillOverride.pace,87);A.equal(original.pos,'LE');
const feed=C.importedTransferFeed({schemaVersion:1,sources:[{id:'official',name:'Fixture license',authorized:true,rightsReference:'Fixture license reference'}],transfers:[{id:'move1',sourceId:'official',confirmed:true,date:'2026-12-27',type:'permanent',fromClubId:'a',toClubId:'b',evidenceUrl:'https://example.invalid/fixture',player:{id:'athlete1',name:original.name,dob:original.dob,natCode:'BRA',pos:'RB',externalIds:{wikidata:'Q123456789'}}}]},clubs,now);
A.equal(feed.rosters[0].players[0].pos,'LAT');A.equal(C.canonicalPosition('LE'),'LAT');
console.log(JSON.stringify({ok:true,version:'18.420.0',legacyAliases:true,bothSidesFullFit:true,sameRoleQuality:true,formationGeometry:true,manualDrag:true,automaticLineup:true,generatedPlayers:true,oldSaveMigration:true,compactRosterDecoder:true,profileDisplay:true,manualTransfer:true,importedTransfer:true,otherPositionsPreserved:true}));
"""


# Fixtures use the actual historical decoder and consolidated V2 decoder
# shapes. The V2 regression previously escaped the lightweight preflight.
DECODER_V1="function v310DecodeCompactRoster(r){\n if(!r||typeof r!=='object')return r;const x={...r},A=x._p||[];delete x._p;\n x.players=A.map(v=>{const p={name:v[0],pos:v[1],age:v[2],natCode:v[3],editorOvr:v[4]},f=v[5]||0;if(f&1)p.positionEstimated=true;if(f&2)p.ageEstimated=true;if(f&4)p.ovrEstimated=true;if(v[6])p.dob=v[6];if(v[7])p.providerId=v[7];if(v[8])p.identityKey=v[8];if(v[13])p.ratingRef=v[13];else if(v[9]!=null){const q={game:'efootball27',source:V310_ROSTER_SOURCES[v[9]]||'',ovr:v[10]};if(v[11])q.average=true;p.ratingRef=q}if(v[12])Object.assign(p,v[12]);return p});return x;\n}"
DECODER_V2="function v310DecodeCompactRoster(r){\n if(!r||typeof r!=='object')return r;const x={...r},A=x._p||[];delete x._p;\n x.players=A.map(v=>{const p={name:v[0],pos:v[1],age:v[2],natCode:v[3],editorOvr:v[4]},f=v[5]||0;if(f&1)p.positionEstimated=true;if(f&2)p.ageEstimated=true;if(f&4)p.ovrEstimated=true;if(v[6])p.dob=v[6];if(v[7])p.providerId=v[7];if(v[8])p.identityKey=v[8];if(v[13])p.ratingRef=v[13];else if(v[9]!=null){const q={game:'efootball27',source:V310_ROSTER_SOURCES[v[9]]||'',ovr:v[10]};if(v[11])q.average=true;p.ratingRef=q}if(v[12])Object.assign(p,v[12]);if(v[14])p.prebuiltSquad=({2:'youth',3:'reserve',4:'free'})[Number(v[14])]||'senior';if(v[15]!=null)p.potential=Number(v[15]);return p});return x;\n}"

DECODER_CHECK=r"""
const A=require('node:assert/strict');
const row=['Fixture fullback','LD',24,'BRA',81,7,'2002-01-02','source-id','identity',null,null,null,{naturalPosition:'LE',secondaryPositions:['LB','MD'],custom:{a:5},star:true},{game:'fixture',ovr:89},2,94];
for (const [file,v2] of [['./v1.cjs',false],['./v2.cjs',true]]) {
 const decode=require(file),old=require(file.replace('.cjs','-before.cjs'));
 const out=decode({_p:[row]}).players[0],baseline=old({_p:[row]}).players[0];
 A.equal(out.pos,'LAT');A.equal(out.naturalPosition,'LAT');A.deepEqual(out.secondaryPositions,['MD']);
 const unchanged={...out,pos:baseline.pos,naturalPosition:baseline.naturalPosition,secondaryPositions:baseline.secondaryPositions};
 A.deepEqual(unchanged,baseline,'Fields other than positions changed');
 if(v2){A.equal(out.prebuiltSquad,'youth');A.equal(out.potential,94);}
 A.equal(out.ratingRef.ovr,89);A.equal(out.identityKey,'identity');A.equal(out.custom.a,5);A.equal(out.star,true);
 const nonlat=[...row];nonlat[1]='ZAG';nonlat[12]={naturalPosition:'ZAG',secondaryPositions:['VOL']};
 A.deepEqual(decode({_p:[nonlat]}),old({_p:[nonlat]}));
}
console.log(JSON.stringify({ok:true,legacyCompactDecoder:true,consolidatedV2Decoder:true,prebuiltSquadAndPotentialPreserved:true}));
"""

def preflight():
 with tempfile.TemporaryDirectory() as tmp:
  d=Path(tmp)
  for name,decoder in [('v1',DECODER_V1),('v2',DECODER_V2)]:
   for suffix,code in [('-before',decoder),('',decoder_patch(decoder))]:
    (d/(name+suffix+'.cjs')).write_text('const V310_ROSTER_SOURCES=[];\n'+code+'\nmodule.exports=v310DecodeCompactRoster;',encoding='utf8')
  (d/'checks.cjs').write_text(DECODER_CHECK,encoding='utf8')
  r=subprocess.run(['node',str(d/'checks.cjs')],capture_output=True,text=True,encoding='utf8',timeout=45)
  if r.returncode:raise RuntimeError(r.stderr[-5000:])
  print(r.stdout.strip(),flush=True)

def main():
 preflight()
 if sys.argv[1]=='--preflight':return
 root=Path(sys.argv[1]).resolve()
 source=(root/'src/index.html').read_text(encoding='utf8') if root.is_dir() else root.read_text(encoding='utf8')
 assert source.count(MARK)==1
 a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
 cat=json.JSONDecoder().raw_decode(source.split('const WorldCatalog = ',1)[1])[0]
 engine=source[a:b].replace('slotRole,slotCoords,positionFit,roleQuality,','_testInfer:inferPositions,slotRole,slotCoords,positionFit,roleQuality,',1)
 a=source.index('/* FutBR Manager: pure, conservative roster reconciliation.');b=source.index('/* FutBR 18.151: conservative, pure coach reconciliation.',a)
 core=source[a:b]
 a=source.index('function v310DecodeCompactRoster');b=source.index('/*V310_BUNDLED_START*/',a)
 decode=source[a:b]
 a=source.index('function v5Role(p)');b=source.index('function v5FitClass',a)
 display=source[a:b]
 with tempfile.TemporaryDirectory() as tmp:
  d=Path(tmp);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(cat,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;',encoding='utf8')
  (d/'core.cjs').write_text(core,encoding='utf8')
  (d/'decoder.cjs').write_text("const E=require('./engine.cjs'),V310_ROSTER_SOURCES=[];\n"+decode+display+'\nmodule.exports={decode:v310DecodeCompactRoster,display:v5Role};',encoding='utf8')
  (d/'test.cjs').write_text(JS,encoding='utf8')
  r=subprocess.run(['node','--max-old-space-size=4096',str(d/'test.cjs')],capture_output=True,text=True,encoding='utf8',timeout=150)
  if r.returncode:raise RuntimeError(r.stderr[-5000:]+'\n'+r.stdout[-1000:])
  report=json.loads(r.stdout.strip().splitlines()[-1]);report['sourceSha256']=hashlib.sha256(source.encode()).hexdigest()
  if root.is_dir():(root/'laterals-18420-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
  print(json.dumps(report),flush=True)
if __name__=='__main__':main()

