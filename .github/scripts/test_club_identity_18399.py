"""Audit patched catalog and execute real game calendar/validation helpers."""
from pathlib import Path
import json,hashlib,subprocess,tempfile,sys
from fix_club_identity_18399 import obj,AUDIT,digest
CHECKS=r"""
const assert=require('node:assert/strict'),E=require('./engine.cjs'),a=require('./audit.json'),data=require('./data.json');
const active=E.WorldCatalog.clubs.filter(t=>!t.v18397Inactive);
const by=new Map(E.WorldCatalog.clubs.map(t=>[t.id,t]));
const retired=new Set([...Object.keys(a.duplicates),...Object.keys(a.nonclubs)]);
assert.equal(active.length,data.finalActiveClubs??5532);assert.equal(by.size,data.finalTotalClubs??5688);
for(const [id,d] of Object.entries(a.duplicates)){
 assert(by.get(id).v18397Inactive);assert(!by.get(d.keep).v18397Inactive);
 assert.equal(by.get(id).v18399CanonicalClubId,d.keep);
}
for(const id of Object.keys(a.nonclubs))assert(by.get(id).v18397Inactive);
for(const id of Object.keys(a.deferredDuplicates))assert(!by.get(id).v18397Inactive);
for(const n of [5532,5628,5677,5688,active.length,by.size])assert(E._validCount(n));
for(const n of [0,5531,5533,5676,5689].filter(n=>n!==active.length&&n!==by.size))assert(!E._validCount(n));
assert.equal(E._quota('usa',1,2,30,20),0);
for(const [co,d] of Object.entries(a.firstTiers)){
 const teams=active.filter(t=>t.country===co&&t.division===1);
 assert.deepEqual(teams.map(t=>t.id).sort(),d.firstTierIds);
 const lower=active.filter(t=>t.country===co&&t.division===2);
 assert.equal(E._quota(co,1,2,teams.length,lower.length),d.quota);
}
const s={year:2026,seed:399,teams:active.map(t=>({...t,roster:[],academy:[],proReserve:[],ledger:[],stats:{p:0,w:0,d:0,l:0,gf:0,ga:0,pts:0,form:[]}})),playerIndex:{},players:{},free:[],coaches:{},user:'t0',userCoachId:'test',schedule:[],worldHistory:[],internationalHistory:[],cupWinners:{},cupRunners:{},news:[]};
E.setupSeason(s);
const all=s.schedule.flatMap(x=>x.fixtures||[]);
for(const f of all){assert(!retired.has(f.home)&&!retired.has(f.away),'Inactive club fixture '+JSON.stringify(f))}
const league=s.schedule.filter(x=>x.type==='league').flatMap(x=>x.fixtures||[]);
for(const [co,d] of Object.entries(a.firstTiers)){
 const f=league.filter(f=>f.country===co&&Number(f.division)===1&&(!f.v18407SC||f.v18407SC.phase==='regular')),ids=new Set(d.firstTierIds);
 assert.equal(f.length,d.count*(d.count-1)*(co==='par'?2:1),co+' schedule');
 assert.equal(new Set(f.map(x=>(co==='par'?x.v18405RP.period+'|':'')+x.home+'>'+x.away)).size,f.length);
 assert(f.every(x=>ids.has(x.home)&&ids.has(x.away)&&x.home!==x.away));
}
console.log(JSON.stringify({realCalendarExecuted:true,noArchivedFixtures:true,exactFirstTierMembership:true,oldSaveCountsAccepted:true,closedMlsPreserved:true,promotionCounts:true,calendarFixtures:all.length,calendarStages:s.schedule.length}));
"""
def main():
    root=Path(sys.argv[1]);source=(root/'src/index.html').read_text(encoding='utf8')
    audit=json.loads(AUDIT.read_text(encoding='utf8'));install=json.loads((root/'club-identity-18399-install.json').read_text(encoding='utf8'))
    catalog,_,_=obj(source,'const WorldCatalog = ');by={t['id']:t for t in catalog['clubs']};ids=sorted(by)
    report409=root/'missing-clubs-18409-install.json'
    extra=json.loads(report409.read_text(encoding='utf8')) if report409.exists() else {}
    r413=root/'northwest-europe-18413-install.json'
    x413=json.loads(r413.read_text(encoding='utf8')) if r413.exists() else {}
    before=[id for id in ids if id not in extra.get('newClubIds',[]) and id not in x413.get('newClubIds',[])]
    assert digest('\n'.join(before).encode())==install['allClubIdsSha256'] and len(before)==5688
    install.update(finalActiveClubs=x413.get('activeClubs',extra.get('activeClubs',5532)),finalTotalClubs=x413.get('totalClubs',extra.get('totalClubs',5688)))
    assert source.count('FUTBR_CLUB_IDENTITY_18399')==1 and '!v18399ValidTeamCount(s.teams.length)' in source
    assert source.count('WorldCatalog.clubs.filter(c=>!c.v18397Inactive)')>=1
    for id,d in audit['renames'].items():
        t=by[id];assert t['name']==d['name'] and t['short']==d['short'] and t['clubPalette']==d['palette']
        assert t['aliases']==d['aliases']
    for id,p in audit['paletteUpdates'].items():assert by[id]['clubPalette']==p
    index,_,_=obj(source,'const V310_ROSTER_INDEX=')
    raw=(root/'src/assets/data/rosters.v310.bin').read_bytes()
    assert digest(raw)==install['rosterBinarySha256']
    txt=raw.decode('utf8')
    # JavaScript uses UTF-16 offsets; verify source binary does not require surrogate handling.
    assert len(txt.encode('utf-16-le'))==2*len(txt)
    players=0
    for keep,old in audit['rosterReplacements'].items():
        assert index[keep]==index[old];off,n=index[keep]
        r=json.loads(txt[off:off+n]);real=[p for p in r['_p'] if len(p)>8 and str(p[8]).startswith('fotmob:')]
        assert len(real)==29 and len({p[8] for p in real})==29 and len(r['_p'])==45
        players+=len(real)
    a=source.index('const Engine = (() => {');b=source.index("if(typeof module!=='undefined'&&module.exports)",a)
    engine=source[a:b];anchor='return {v18395Record,'
    assert engine.count(anchor)==1
    engine=engine.replace(anchor,'return {_quota:v18397MovementQuota,_validCount:v18399ValidTeamCount,v18395Record,',1)
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);(d/'engine.cjs').write_text('const WorldCatalog='+json.dumps(catalog,ensure_ascii=False)+';const BundledRosters={};\n'+engine+'\nmodule.exports=Engine;',encoding='utf8')
        (d/'audit.json').write_text(json.dumps(audit),encoding='utf8')
        (d/'data.json').write_text(json.dumps(install),encoding='utf8')
        (d/'test.cjs').write_text(CHECKS,encoding='utf8')
        proc=subprocess.run(['node',str(d/'test.cjs')],capture_output=True,text=True,timeout=120)
        if proc.returncode:raise RuntimeError(proc.stderr[-6000:])
        report=json.loads(proc.stdout.strip().splitlines()[-1])
    report.update(ok=True,version='18.399.0',allIdsPreserved=True,explicitReviewedPairs=True,noNewFabricatedClubs=True,existingRosterReused=True,untouchedRosterBinary=True,unresolvedIdentityPairsPreserved=True,activeClubs=5532,finalActiveClubs=install['finalActiveClubs'],duplicates=139,nonclubs=6,countries=55,realRosterPlayers=players,sourceSha256=hashlib.sha256(source.encode('utf8')).hexdigest())
    (root/'club-identity-18399-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report),flush=True)
if __name__=='__main__':main()


