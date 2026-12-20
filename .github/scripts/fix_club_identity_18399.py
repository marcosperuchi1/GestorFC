"""Stage 2.4A: explicit, reviewed catalog identities and 2026 first-tier memberships.
Preserve all IDs and do not mutate existing save data. No fuzzy runtime merges.
"""
from pathlib import Path
import json, hashlib, sys
from collections import Counter
AUDIT=Path(__file__).with_name('club_identity_audit_18399.json')
def digest(b):return hashlib.sha256(b).hexdigest()
def obj(s,anchor):
    assert s.count(anchor)>=1,anchor
    start=s.index(anchor)+len(anchor)
    value,n=json.JSONDecoder().raw_decode(s[start:])
    return value,start,start+n
def put(s,anchor,value):
    _,a,b=obj(s,anchor)
    return s[:a]+json.dumps(value,ensure_ascii=False,separators=(',',':'))+s[b:]
def replace(s,old,new):
    assert s.count(old)==1,old[:100]
    return s.replace(old,new,1)
def main():
    root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
    assert 'FUTBR_CLUB_IDENTITY_18399' not in s and 'FUTBR_CLUB_VISUALS_LOAN_VACATION_18398' in s
    audit=json.loads(AUDIT.read_text(encoding='utf8'))
    catalog,_,_=obj(s,'const WorldCatalog = ')
    by={t['id']:t for t in catalog['clubs']}
    ids=sorted(by);assert len(by)==len(catalog['clubs'])==5688
    before=sum(not t.get('v18397Inactive') for t in by.values());assert before==5677
    retired=set(audit['duplicates'])|set(audit['nonclubs'])
    assert len(retired)==145 and all(not by[i].get('v18397Inactive') for i in retired)
    for i,d in audit['duplicates'].items():
        t,k=by[i],by[d['keep']]
        assert t['name']==d['name'] and k['name']==d['keepName'],(i,k['name'])
        assert t['country']==k['country']==d['country'] and d['keep'] not in retired and not k.get('v18397Inactive')
        if d['addAlias']:
            k['aliases']=list(dict.fromkeys([*k.get('aliases',[]),t['name']]))
        else:
            # Correct corrupted labels in the inactive catalog record, not in saved histories.
            t['name'],t['short'],t['aliases']=k['name'],k['short'],[k['name']]
        t['v18397Inactive']=True
        t['v18397InactiveReason']='Identidade duplicada no catálogo inicial; ID preservado para compatibilidade.'
        t['v18399CanonicalClubId']=k['id']
    for i,name in audit['nonclubs'].items():
        t=by[i];assert t['name']==name
        t['v18397Inactive']=True;t['v18397InactiveReason']='Registro de competição, não de clube.'
    palettes={}
    for i,d in audit['renames'].items():
        t=by[i];assert t['name']==d['old']
        t.update(name=d['name'],short=d['short'],aliases=d['aliases'],v18399IdentitySource=d['source'])
        palettes[i]={'name':d['name'],'p':d['palette']}
    for i,pal in audit['paletteUpdates'].items():palettes[i]={'name':by[i]['name'],'p':pal}
    for i,d in palettes.items():
        t=by[i];t.update(color=d['p'][0],clubPalette=d['p'],clubPalette1864=d['p'])
    # Same franchise, contemporary name and existing contemporary roster, no new player import.
    inter=by['x_col_10'];inter.update(city='Bogotá',stadiumName='Metropolitano de Techo',
        stadiumEstimated=False,stadiumSource='DIMAYOR',crestVerified=False,fotmobId=by[audit['rosterReplacements']['x_col_10']]['fotmobId'])
    counts={};quotas={}
    for co,d in audit['firstTiers'].items():
        for i in d['up']:
            t=by[i];assert t['country']==co and t['division']>1 and not t.get('v18397Inactive')
            t['division']=1;t['v18399CompetitionSource']=d['source']
        for i in d['down']:
            t=by[i];assert t['country']==co and t['division']==1 and not t.get('v18397Inactive')
            t['division']=2;t['v18399CompetitionSource']=d['source']
        teams=[t for t in by.values() if t['country']==co and not t.get('v18397Inactive')]
        assert sorted(t['id'] for t in teams if t['division']==1)==d['firstTierIds']
        counts[co]=dict(Counter(t['division'] for t in teams))
        assert counts[co][1]==d['count']
        quotas[co]={f'1:2:{counts[co][1]}:{counts[co][2]}':d['quota']}
    after=sum(not t.get('v18397Inactive') for t in by.values());assert after==5532
    assert ids==sorted(t['id'] for t in catalog['clubs'])
    s=put(s,'const WorldCatalog = ',catalog)
    roster= root/'src/assets/data/rosters.v310.bin'
    roster_digest=digest(roster.read_bytes())
    index,_,_=obj(s,'const V310_ROSTER_INDEX=')
    bootstrap,_,_=obj(s,'const V310_BOOTSTRAP_ROSTERS=')
    for keep,old in audit['rosterReplacements'].items():
        assert keep not in bootstrap and old not in bootstrap and keep in index and old in index
        index[keep]=index[old]
    s=put(s,'const V310_ROSTER_INDEX=',index)
    anchor='function v18397MovementQuota(country,upperDiv,lowerDiv,upper,lower){'
    s=replace(s,anchor,'/* FUTBR_CLUB_IDENTITY_18399 */\n  function v18399ValidTeamCount(n){return [WorldCatalog.clubs.length,WorldCatalog.clubs.length-60,5677,WorldCatalog.clubs.filter(t=>!t.v18397Inactive).length].includes(n);}\n  '+anchor)
    old='![WorldCatalog.clubs.length,WorldCatalog.clubs.length- 60,WorldCatalog.clubs.filter(t=>!t.v18397Inactive).length].includes(s.teams.length)'
    s=replace(s,old,'!v18399ValidTeamCount(s.teams.length)')
    old="tur:{'1:2:18:20':3}};"
    s=replace(s,old,"tur:{'1:2:18:20':3},"+json.dumps(quotas,separators=(',',':'))[1:]+';')
    old='function authoritative(t){return explicit(t)||asPalette(V18398_CLUB_PALETTES[t?.id])'
    s=replace(s,old,'const V18399_IDENTITY_PALETTES='+json.dumps(palettes,ensure_ascii=False,separators=(',',':'))+';\nfunction authoritative(t){return explicit(t)||asPalette(V18399_IDENTITY_PALETTES[t?.id]?.name===t?.name?V18399_IDENTITY_PALETTES[t.id].p:null)||asPalette(V18398_CLUB_PALETTES[t?.id])')
    p.write_text(s,encoding='utf8')
    report=dict(ok=True,version='18.399.0',activeBefore=before,activeAfter=after,allClubIdsSha256=digest('\n'.join(ids).encode()),duplicatesArchived=len(audit['duplicates']),nonclubsArchived=len(audit['nonclubs']),countriesWithDeduplication=len(set(v['country'] for v in audit['duplicates'].values())),deferredDuplicates=len(audit['deferredDuplicates']),leagueCounts=counts,movementQuotas=quotas,rosterBinarySha256=roster_digest,acceptedTeamCounts=[5532,5628,5677,5688])
    (root/'club-identity-18399-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
