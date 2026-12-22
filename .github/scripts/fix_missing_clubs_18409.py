"""Add independently verified club identities and first/second-tier memberships.
Player names are factual season snapshots; game ratings and adapted roles are estimates.
Original binary, old IDs, existing career files and the production updater remain unchanged.
"""
from pathlib import Path
from collections import defaultdict,Counter
import hashlib,json,sys,re,unicodedata
HERE=Path(__file__).resolve().parent
VERSION='18.409.0'
DEFS=json.loads((HERE/'clubs_18409.json').read_text(encoding='utf8'))
NEW=set(DEFS)
CRC=['x_crc_'+str(i) for i in range(8)]+['v18409_crc_escorpiones_de_belen','v18409_crc_inter_san_carlos']
BOL=['x_bol_'+str(i) for i in range(16) if i!=5]+['v18409_bol_abb']
ITA_A=['t'+str(i) for i in range(120,140)]
ITA_B=['t140','t141','t143','t144','t145','t147','t148','t150','t151','t152','t153','t154','t156','t158','t159','v58_ita_3_01','v58_ita_3_02','v58_ita_3_20','v58_ita_3_16','v18409_ita_hellas_verona']
ARCHIVE={'v691_crc_municipal-liberia_1mj89wn':'x_crc_9','v691_bol_c-d-jorge-wilstermann_14bueyy':'x_bol_5'}
GAME_SOURCE='https://www.legab.it/seriebkt/classifica'
# Must match the actual motor's prebuilt-initial rule for 20+ players.
ROLE_MIN={'GOL':2,'ZAG':3,'LAT':3,'VOL':2,'MEI':3,'ATA':3}
def assert_roster_roles(rows,club):
 counts=Counter(p[1] for p in rows)
 deficits={k:v-counts[k] for k,v in ROLE_MIN.items() if counts[k]<v}
 if deficits:raise RuntimeError(f'Elenco inicial incompleto: {club}: {deficits}; posições: {dict(counts)}')
 return dict(counts)
def sha(data):return hashlib.sha256(data).hexdigest()
def obj(s,a):
 start=s.index(a)+len(a);v,n=json.JSONDecoder().raw_decode(s[start:]);return v,start,start+n
def put(s,a,v):
 _,i,j=obj(s,a);return s[:i]+json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')+s[j:]
def rep(s,a,b,n=1):
 if s.count(a)!=n:raise RuntimeError('Expected '+str(n)+' anchors, found '+str(s.count(a))+': '+a[:180])
 return s.replace(a,b,n)
def norm(s):return re.sub(r'[^a-z0-9]+','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
def key(row):return (norm(row[0]),row[3])
def patch_catalog(cat):
 by={t['id']:t for t in cat['clubs']}
 assert len(by)==5688 and sum(not t.get('v18397Inactive') for t in by.values())==5532
 assert not NEW.intersection(by)
 old=set(by);targets={}
 for id,c in DEFS.items():
  # Reuse a pre-existing exact club identity (including recognised aliases) if present.
  names={norm(c['name']),*map(norm,c['aliases'])}
  existing=[t for t in by.values() if t['country']==c['country'] and not t.get('v18397Inactive') and (norm(t.get('name','')) in names or any(norm(a) in names for a in t.get('aliases',[])))]
  assert len(existing)<=1,(c['name'],[t['id'] for t in existing])
  if existing:target=existing[0]['id'];targets[id]=target
  else:target=id;targets[id]=id
  p=c['palette'];t=dict(id=id,name=c['name'],short=c['short'],country=c['country'],division=c['division'],base=c['base'],city=c['city'],stadiumName=c['stadium'],capacity=c['capacity'],stadiumEstimated=False,stadiumSource=c['source'],color=p[0],clubPalette=p,clubPalette1864=p,clubPaletteSource1864=c['colors'],aliases=[c['name'],*c['aliases']],balance=2500000,crestVerified=False,playerDerivedOvr=True,playerDerivedOvrVersion='18.409-season',catalogStatus='Elenco de referência; funções específicas, atributos e finanças estimados; escudo não confirmado.',sourceClubCatalog=c['source'],v18409Club=True)
  if target==id:cat['clubs'].append(t);by[id]=t
  else:
   # Preserve the current identity and any verified crest or financial fields.
   prev=by[target];prev['division']=c['division'];prev['v18409Club']=True;prev.update(clubPalette=p,clubPalette1864=p,color=p[0])
 for id in ['x_crc_8','x_crc_9','x_bol_5']:
  assert by[id]['division']==1 and not by[id].get('v18397Inactive')
  by[id]['division']=2;by[id]['v18397AdaptedDivision']=True
 for id,canonical in ARCHIVE.items():
  if id not in by or by[id].get('v18397Inactive'):continue
  assert by[id]['country']==by[canonical]['country']
  by[id].update(v18397Inactive=True,v18397InactiveReason='Mesmo clube que o cadastro principal; ID histórico preservado.',v18399CanonicalClubId=canonical)
 # Italy's first tier already matched the official participants. Move only explicit IDs in tier two.
 for t in cat['clubs']:
  if t['country']=='ita' and t['division']==2 and t['id'] not in {targets.get(id,id) for id in ITA_B}:
   t['division']=3;t['v18397AdaptedDivision']=True
  elif t['id'] in {targets.get(id,id) for id in ITA_B}:
   t['division']=2;t['v18409CompetitionSource']=GAME_SOURCE
 for ct,d,expected in [('crc',1,CRC),('bol',1,BOL),('ita',1,ITA_A),('ita',2,ITA_B)]:
  assert {t['id'] for t in cat['clubs'] if t['country']==ct and t['division']==d and not t.get('v18397Inactive')}=={targets.get(id,id) for id in expected},(ct,d)
 assert set(by)==old|{id for id in targets.values() if id not in old}
 return by,old,targets
def patch_rosters(bootstrap,index,raw,by,targets):
 # The existing index uses JS UTF-16 offsets, verified by the predecessor gate.
 assert len(raw.encode('utf-16-le'))==2*len(raw)
 records={}
 lookup=defaultdict(list)
 for id,(off,n) in index.items():
  if id not in by or (by[id].get('v18397Inactive') and id not in ARCHIVE) or id in bootstrap:continue
  r=json.loads(raw[off:off+n]);records[id]=r
  for i,row in enumerate(r.get('_p',[])):
   if len(row)<9 or len(row)<4 or not isinstance(row[0],str):continue
   if len(row)>12 and isinstance(row[12],dict) and row[12].get('supportFictional'):continue
   lookup[key(row)].append((id,i,row))
 moves=[];deletes=defaultdict(set);inserted=set();newrows={};deferred=[]
 for preferred,c in DEFS.items():
  id=targets[preferred];rows=[]
  for line in c['players'].split(';'):
   name,role,str_age,nat=line.split('|');age=int(str_age);k=(norm(name),nat)
   assert 15<=age<=50 and role in ['GOL','ZAG','LAT','VOL','MEI','ATA'] and re.fullmatch('[A-Z]{3}',nat) and k not in inserted
   inserted.add(k)
   hits=[(tid,i,row) for tid,i,row in lookup[k] if isinstance(row[2],(int,float)) and abs(row[2]-age)<=4]
   if not hits and lookup[k]:
    candidates=lookup[k]
    if len(candidates)==1 and (candidates[0][2][5]&2 or str(candidates[0][2][8]).startswith('wiki:') and norm(str(candidates[0][2][8]).split(':',1)[1]).startswith(norm(name))):hits=candidates
    else:
     # Do not fabricate an identity when the known record has conflicting age.
     deferred.append({'player':name,'club':id,'reason':'age conflict'});continue
   # Same name, nationality and close age within the same season. If two
   # distinct provider identities collide, don't guess: skip and report.
   keys={x[2][8] for x in hits if x[2][8]}
   if len(keys)>1:
    # Rows bearing different IDs can be duplicated upstream. Prefer a single
    # exact age only if it is unambiguous; never silently merge them.
    exact=[h for h in hits if h[2][2]==age]
    if len(exact)==1:hits=exact
    else:
     deferred.append({'player':name,'club':id,'reason':'multiple identities'});continue
   if hits:
    tid,i,row=min(hits,key=lambda h:(not bool(h[2][8]),abs(h[2][2]-age),h[0],h[1]))
    nr=list(row)+[None]*max(0,13-len(row));nr[0]=name
    # The old roster row can carry an obsolete or previously estimated position.
    # Use the curated role for this club's new-season roster; keep identity, age,
    # rating, nationality and all other data. Changed roles remain explicitly estimated.
    if nr[1]!=role:
     nr[1]=role;nr[5]=int(nr[5] or 0)|1
    nr[8]=nr[8] or 'v18409:'+norm(name)+':'+nat
    meta=dict(nr[12] or {});meta.update(real=True);meta.pop('supportFictional',None);meta.pop('initialFiller',None);nr[12]=meta
    for ft,fi,fr in hits:
     if ft==tid and fi==i or fr[8] and fr[8]==row[8] or fr[:5]==row[:5]:
      if ft not in targets.values():deletes[ft].add(fi)
      moves.append({'player':name,'from':ft,'to':id,'identity':nr[8]})
   else:
    rating=max(42,min(80,c['base']+(sum(map(ord,name))%7)-3-(2 if age<22 else 0)))
    nr=[name,role,age,nat,rating,5|(2 if c.get('ageEstimated') else 0),None,None,'v18409:'+norm(name)+':'+nat,None,None,None,{'real':True,'ovrEstimated':True}]
   rows.append(nr)
  assert len(rows)>=20 and len({p[8] for p in rows})==len(rows)
  assert_roster_roles(rows,c['name'])
  newrows[id]={'_p':rows,'status':'source','source':c.get('rosterSource',c['source']),'coverage':'season-roster+game-ovr-estimate','prebuiltInitial':True,'note':'Factual, public season roster snapshot (source attribution above). Ratings and some roles/ages are game estimates.','coach':{'name':c['coach'],'natCode':c['coachNat'],'real':True,'source':c.get('coachSource',c['source'])}}
 # Overlay only donor rosters with players moved. Original data file is unchanged.
 for tid,indices in deletes.items():
  r=records[tid];r['_p']=[p for i,p in enumerate(r['_p']) if i not in indices]
  assert r['_p'],tid
  if tid in bootstrap:raise RuntimeError('Unexpected earlier bootstrap override '+tid)
  bootstrap[tid]=r
 bootstrap.update(newrows)
 ids=[p[8] for r in newrows.values() for p in r['_p']]
 assert len(ids)==len(set(ids))
 return moves,sorted(deletes),{k:len(v['_p']) for k,v in newrows.items()},deferred
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert 'FUTBR_MEXICO_COSTA_RICA_18408' in s and 'FUTBR_MISSING_CLUBS_18409' not in s
 cat,_,_=obj(s,'const WorldCatalog = ');by,old,targets=patch_catalog(cat)
 bootstrap,_,_=obj(s,'const V310_BOOTSTRAP_ROSTERS=');assert len(bootstrap)==60
 index,_,_=obj(s,'const V310_ROSTER_INDEX=')
 binpath=root/'src/assets/data/rosters.v310.bin';raw=binpath.read_bytes();digest=sha(raw)
 moves,donors,counts,deferred=patch_rosters(bootstrap,index,raw.decode('utf8'),by,targets)
 s=put(s,'const WorldCatalog = ',cat);s=put(s,'const V310_BOOTSTRAP_ROSTERS=',bootstrap)
 # The previous version loads both indexed and bootstrap records lazily.
 # Deduplicate index keys because a donor club now has an overlay.
 s=rep(s,'keys=Object.keys(V310_ROSTER_INDEX).concat(Object.keys(V310_BOOTSTRAP_ROSTERS));','keys=[...new Set([...Object.keys(V310_ROSTER_INDEX),...Object.keys(V310_BOOTSTRAP_ROSTERS)])];')
 s=rep(s,"function v18399ValidTeamCount(n){return [WorldCatalog.clubs.length,WorldCatalog.clubs.length-60,5677,WorldCatalog.clubs.filter(t=>!t.v18397Inactive).length].includes(n);}","/* FUTBR_MISSING_CLUBS_18409 */\n  function v18399ValidTeamCount(n){return [5532,5628,5677,5688,WorldCatalog.clubs.length,WorldCatalog.clubs.filter(t=>!t.v18397Inactive).length].includes(n);}")
 s=rep(s,"const rule={eng:","const rule={ita:{'1:2:20:20':3},eng:")
 s=rep(s,".map(g=>g.map(i=>'x_bol_'+i));",".map(g=>g.map(i=>i===5?"+json.dumps(targets['v18409_bol_abb'])+":'x_bol_'+i));",2)
 s=rep(s,"if(club.id.startsWith('v18397_')&&roster.coverage==='season-roster+game-ovr-estimate')continue;","if((club.id.startsWith('v18397_')||club.v18409Club)&&roster.coverage==='season-roster+game-ovr-estimate')continue;")
 s=rep(s,"if(rp.ovrEstimated&&String(rp.identityKey||'').startsWith('v18397:'))p.ovrEstimated=true;","if(rp.ovrEstimated&&/^v(?:18397|18409):/.test(String(rp.identityKey||'')))p.ovrEstimated=true;")
 p.write_text(s,encoding='utf8')
 report=dict(ok=True,version=VERSION,newClubIds=sorted(set(by)-old),targetIds=targets,legacyIdsSha256=sha('\n'.join(sorted(old)).encode()),rosterBinarySha256=digest,rosterCounts=counts,rosterRoles={id:assert_roster_roles(bootstrap[id]['_p'],by[id]['name']) for id in targets.values()},donorOverrides=donors,moves=moves,archivedAliases=ARCHIVE,serieA=ITA_A,serieB=[targets.get(id,id) for id in ITA_B],crc=[targets.get(id,id) for id in CRC],bol=[targets.get(id,id) for id in BOL],activeClubs=sum(not t.get('v18397Inactive') for t in by.values()),totalClubs=len(by),deferredPlayerIdentities=deferred)
 (root/'missing-clubs-18409-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({**report,'moves':len(moves)},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
