"""Reviewed 2026/27 squads and recover existing genuine transparent badges.
No changes to saved careers or original roster binary. Missing attributes remain unknown/estimated.
"""
from pathlib import Path
from collections import defaultdict,Counter
import json,re,sys,hashlib
from fix_missing_clubs_18409 import obj,put,norm,rep,sha
from fix_northwest_europe_18413 import NEW,newid
HERE=Path(__file__).resolve().parent
VERSION='18.414.0'
DEFS=json.loads((HERE/'club_rosters_18414.json').read_text(encoding='utf8'))
CRESTS=json.loads((HERE/'club_crests_18414.json').read_text(encoding='utf8'))
PALETTES={
 'telstar':['#ffffff','#233b66','#141414'],'jong_ajax':['#ffffff','#ce152d','#202020'],
 'jong_az':['#d71d29','#ffffff','#161616'],'jong_utrecht':['#e51d36','#ffffff','#171717'],
 'jong_psv':['#e32336','#ffffff','#d9b56a'],'lommel':['#156b38','#ffffff','#0a4225'],
 'club_nxt':['#222222','#1466ad','#ffffff'],'jong_genk':['#1461a8','#ffffff','#103669'],
 'jong_gent':['#2457a2','#ffffff','#182c56'],'lierse':['#f7d721','#141414','#ffffff'],
 'lokeren':['#ffffff','#141414','#f2cc20'],'patro_eisden':['#67378d','#ffffff','#171717'],
 'rfc_liege':['#a62033','#263e77','#ffffff'],'virton':['#22783f','#ffffff','#1b4729'],
 'francs_borains':['#167648','#ffffff','#1a432a'],'rsca_futures':['#673a8e','#ffffff','#201a38'],
 'hasselt':['#122d44','#1f633e','#ffffff'],'st_johnstone':['#1455a0','#ffffff','#d5ae55'],
 'stenhousemuir':['#76272e','#e8ae35','#ffffff'],'raith_rovers':['#17344d','#ffffff','#b82138'],
 'x_srb_6':['#cd2036','#ffffff','#232323'],'x_ukr_10':['#ad1c2b','#171717','#ffffff'],
 'x_rou_7':['#ba2940','#ffffff','#1a1a1a'],'x_hun_5':['#167abc','#ffffff','#c4a153'],
 'x_irl_4':['#b91830','#ffffff','#191919'],'x_irl_6':['#752338','#9dc9e6','#ffffff'],
 'x_irl_7':['#c72131','#ffffff','#161616'],'x_irl_9':['#166b38','#ffffff','#e62536'],
 'x_isl_7':['#146db0','#ffffff','#c69239'],'x_est_8':['#202020','#ffffff','#37a4d9'],
 'x_uae_1':['#b41d35','#2b7d49','#d2ac59'],
}
PARENTS={'jong_ajax':'t281','jong_az':'t283','jong_utrecht':'t285','jong_psv':'t280','club_nxt':'x_bel_0','jong_genk':'x_bel_3','jong_gent':'x_bel_4','rsca_futures':'x_bel_1'}
TARGETS={newid(ct,k):(k,reserve,base) for ct,rows in NEW.items() for k,name,short,div,a,b,base,reserve in rows}
assert set(DEFS)=={v[0] for v in TARGETS.values()}
# Names which appear for both a senior club and reserve: keep a single senior identity.
def playername(row):return norm(row[0])
def role(group,i):return {'G':'GOL','D':('ZAG' if i%2==0 else 'LAT'),'M':('VOL' if i%2==0 else 'MEI'),'F':'ATA'}[group]
# The existing engine requires this floor before and after the prebuilt
# squad split. Keep it strict; supply missing positions at build time.
MIN_ROLES={'GOL':2,'ZAG':3,'LAT':3,'VOL':2,'MEI':3,'ATA':3}
SMALL_ROSTER_MIN={'GOL':3,'ZAG':4,'LAT':4,'VOL':3,'MEI':4,'ATA':4}
SIBLING={'ZAG':'LAT','LAT':'ZAG','VOL':'MEI','MEI':'VOL'}
GROUP_ROLES={'D':{'ZAG','LAT'},'M':{'VOL','MEI'}}
NAME_POOLS={
 'ned':(('Milan','Joris','Niels','Daan','Sven','Timo','Bram','Koen'),('Vermeulen','Van Dijk','Bakker','De Wit','Van den Berg','Vos','Van Leeuwen','Smit')),
 'bel':(('Mathis','Jasper','Lucas','Bram','Simon','Elias','Mats','Wout'),('De Smet','Vandenberghe','Peeters','Verstraeten','Maes','Van Acker','Verbeek','De Clercq')),
 'sco':(('Alasdair','Callum','Ewan','Finlay','Jamie','Lewis','Ross','Fraser'),('McLeod','Douglas','Graham','Fraser','Stewart','Cameron','Reid','Duncan')),
}
NATIONS={'ned':'NED','bel':'BEL','sco':'SCO'}
def squad(p):
 if len(p)>14 and p[14]:return {2:'youth',3:'reserve',4:'free'}.get(int(p[14]),'senior')
 return (p[12] or {}).get('prebuiltSquad','senior') if len(p)>12 and isinstance(p[12],dict) else 'senior'
def role_counts(rows,senior_only=False):
 return Counter(p[1] for p in rows if not senior_only or squad(p)=='senior')
def missing_roles(rows,senior_only=False):
 # With >=20 rows the actual game uses the professional minimum; below it
 # the legacy larger floor applies until the squad reaches 20 records.
 counts=role_counts(rows,senior_only)
 limits=MIN_ROLES if len(rows)>=20 else SMALL_ROSTER_MIN
 return {pos:n-counts[pos] for pos,n in limits.items() if counts[pos]<n}
def fill_prebuilt(id,rows,base,country,source_groups,taken_names):
 """Only adapt positions explicitly marked estimated inside the same broad
 source group; keep established positions intact. Prebuild any remaining
 small shortage using the game's standard fictional-support metadata."""
 adjustments=[]
 for pos,need in missing_roles(rows,True).items():
  other=SIBLING.get(pos)
  if not other:continue
  limits=MIN_ROLES if len(rows)>=20 else SMALL_ROSTER_MIN
  for _ in range(need):
   counts=role_counts(rows,True)
   if counts[other]<=limits[other]:break
   candidates=[p for p in rows if p[1]==other and (p[5] or 0)&1 and squad(p)=='senior' and pos in GROUP_ROLES.get(source_groups.get(norm(p[0])),set())]
   if not candidates:break
   p=candidates[-1];p[1]=pos;p[12]['v18414RoleBalanced']=True
   adjustments.append({'player':p[0],'from':other,'to':pos})
 support=[]
 # At least twenty records; the selected target is then always the standard
 # professional floor. Each added row reduces a shortage, never a real row.
 for pos,n in (MIN_ROLES if len(rows)>=20 else SMALL_ROSTER_MIN).items():
  for j in range(max(0,n-role_counts(rows,True)[pos])):
   first,last=NAME_POOLS[country]
   name=next(a+' '+b for a in first for b in last if norm(a+' '+b) not in taken_names)
   taken_names.add(norm(name))
   key='v18414-support:'+id+':'+pos+':'+str(j+1)
   ovr=max(35,min(72,base-5))
   rows.append([name,pos,22+(len(support)%5),NATIONS[country],ovr,7,None,None,key,None,None,None,{'real':False,'supportFictional':True,'initialFiller':True,'prebuiltSquad':'senior','localized':True,'nationalityKnown':True,'ovrEstimated':True,'v18414Support':True},None,None,ovr+3])
   support.append({'player':name,'position':pos,'identity':key})
 assert not missing_roles(rows,True),(id,missing_roles(rows,True))
 return adjustments,support
def patch_rosters(bootstrap,index,raw,by):
 assert len(raw.encode('utf-16-le'))==2*len(raw)
 records={};lookup=defaultdict(list);taken_names={norm(p[0]) for c in DEFS.values() for p in c["players"]}
 for id in set(index)|set(bootstrap):
  if id in bootstrap:r=bootstrap[id]
  else:
   off,n=index[id]
   try:r=json.loads(raw[off:off+n])
   except Exception:continue
  records[id]=r
  for i,p in enumerate(r.get('_p',[])):
   if len(p)<9 or not isinstance(p[0],str):continue
   taken_names.add(playername(p))
   meta=p[12] if len(p)>12 and isinstance(p[12],dict) else {}
   if meta.get('real') is False or meta.get('supportFictional') or meta.get('initialFiller'):continue
   lookup[playername(p)].append((id,i,p))
 active=lambda id:id in by and not by[id].get('v18397Inactive')
 claims=defaultdict(set)
 for id,(k,reserve,base) in TARGETS.items():
  for p in DEFS[k]['players']:claims[playername(p)].add(id)
 rows={};deferred=[];moves=[];deletions=defaultdict(set);claimed=set();identities=set()
 for id,(k,reserve,base) in sorted(TARGETS.items(),key=lambda kv:kv[1][1]):
  result=[];c=DEFS[k]
  for i,(name,group,age,nat) in enumerate(c['players']):
   n=norm(name);others=claims[n]-{id}
   if n in claimed or any(not TARGETS[x][1] for x in others) and (reserve or len([x for x in claims[n] if not TARGETS[x][1]])>1):
    deferred.append(dict(player=name,club=id,reason='shared or conflicting squad registration'));continue
   allhits=lookup[n];live=[h for h in allhits if active(h[0])]
   # An active first-team player also listed for its reserves stays in the first team.
   if reserve and live:
    deferred.append(dict(player=name,club=id,reason='already in active roster; avoid duplicating reserve registration'));continue
   matches=[h for h in allhits if (not nat or h[2][3] in (nat,'UNK')) and (age is None or not isinstance(h[2][2],(int,float)) or abs(h[2][2]-age)<=3)]
   if allhits and not matches or len({h[0] for h in live})>1:
    deferred.append(dict(player=name,club=id,reason='ambiguous identity'));continue
   if live and (not nat and age is None or not any(h in matches for h in live)):
    deferred.append(dict(player=name,club=id,reason='existing identity without sufficient corroborating metadata'));continue
   match=None
   if live:
    # Preserve previous freshly curated bootstraps and donors rather than blindly relocating.
    donor=live[0][0]
    if donor in bootstrap or len(records[donor].get('_p',[]))-len(deletions[donor])<=19:
     deferred.append(dict(player=name,club=id,reason='existing curated or short squad'));continue
    if len(live)!=1:
     deferred.append(dict(player=name,club=id,reason='multiple live rows'));continue
    match=live[0]
    # A transfer must not reduce a previously consolidated donor below its
    # existing role floor, including after its prebuilt squad split.
    remaining=[p for n,p in enumerate(records[donor]['_p']) if n!=match[1] and n not in deletions[donor]]
    if records[donor].get('prebuiltInitial') and (missing_roles(remaining) or missing_roles(remaining,True)):
     deferred.append(dict(player=name,club=id,reason='preserve donor prebuilt positional depth'));continue
   elif matches:
    # Missing catalog IDs retained in the historic raw roster index can supply
    # age/rating/position/nationality where the identity is unique.
    unique={h[2][8] or (h[2][0],h[2][3],h[2][2]) for h in matches}
    if len(unique)==1 or len(matches)==1:match=matches[0]
   if match:
    donor,idx,old=match;nr=list(old)+[None]*max(0,13-len(old));nr[0]=name
    if nr[1] not in ('GOL','ZAG','LAT','VOL','MEI','ATA'):nr[1]=role(group,i);nr[5]=(nr[5] or 0)|1
    if not isinstance(nr[2],(int,float)) or not 15<=nr[2]<=50:nr[2]=age if age is not None else (19 if reserve else 25);nr[5]=(nr[5] or 0)|2
    if not re.fullmatch('[A-Z]{3}',str(nr[3])):nr[3]=nat or 'UNK'
    nr[8]=nr[8] or 'v18414:'+n
    nr[12]=dict(nr[12] or {});nr[12].update(real=True,v18414Source=c['source'],v18414ReusedIdentity=True,prebuiltSquad='senior')
    if len(nr)>14:nr[14]=None
    nr[12].pop('supportFictional',None);nr[12].pop('initialFiller',None)
    if nr[8] in identities:
     deferred.append(dict(player=name,club=id,reason='identity already claimed'));continue
    if active(donor):deletions[donor].add(idx);moves.append(dict(player=name,origin=donor,destination=id,identity=nr[8]))
   else:
    # Source supplies broad position, no invented nationality; ages/OVR explicitly estimated.
    ratedAge=age if age is not None else (18+(sum(map(ord,name))%4) if reserve else 23+(sum(map(ord,name))%7))
    rating=max(39,min(77,base+sum(map(ord,name))%7-3-(2 if ratedAge<22 else 0)))
    nr=[name,role(group,i),ratedAge,nat or 'UNK',rating,5|(2 if age is None else 0),None,None,'v18414:'+n,None,None,None,{'real':True,'ovrEstimated':True,'nationalityEstimated':not bool(nat),'v18414Source':c['source']}]
   assert nr[8] not in identities
   identities.add(nr[8]);claimed.add(n);result.append(nr)
  assert len(result)>=18 and all(p[12]['real'] for p in result),(id,len(result))
  real_count=len(result)
  adjustments,support=fill_prebuilt(id,result,base,by[id]['country'],{norm(p[0]):p[1] for p in c['players']},taken_names)
  rows[id]={'_p':result,'status':'source','source':c['source'],'coverage':'season-roster+game-ovr-estimate','prebuiltInitial':True,'v18414RealCount':real_count,'v18414RoleAdjustments':adjustments,'v18414Support':support,'note':'Jogadores identificados em listas públicas 2026/27. Idades, posições específicas e OVR sem confirmação são estimativas do jogo. Nacionalidade não confirmada permanece UNK. Registros compartilhados não são duplicados. Complementos de posição são fictícios, identificados e preparados no build.'}
  if c.get('secondarySource'):rows[id]['secondarySource']=c['secondarySource']
 for donor,indices in deletions.items():
  if not indices:continue
  assert donor not in bootstrap
  r=dict(records[donor]);r['_p']=[x for i,x in enumerate(r['_p']) if i not in indices];assert len(r['_p'])>=19
  bootstrap[donor]=r
 bootstrap.update(rows)
 return rows,moves,sorted(d for d,v in deletions.items() if v),deferred
def patch_catalog(cat,rows):
 by={t['id']:t for t in cat['clubs']}
 palettes={}
 for id,(k,reserve,base) in TARGETS.items():
  t=by[id];p=PALETTES[k];palettes[id]=p
  n=rows[id]['v18414RealCount']
  t.update(v18414Roster=True,playerDerivedOvr=True,playerDerivedOvrVersion='18.414-season',catalogStatus=f'Elenco de referência 2026/27: {n} jogadores reais identificados. Atributos não confirmados estimados ou desconhecidos; complemento simulado se necessário.',sourceClubRoster=rows[id]['source'],clubPalette=p,clubPalette1864=p,color=p[0],clubPaletteSource1864='Cores tradicionais do clube; tonalidades aproximadas para a interface.')
 for id,r in CRESTS.items():
  if id not in by or by[id].get('v18397Inactive'):raise RuntimeError('Crest target missing '+id)
  t=by[id];assert norm(t['name'])==norm(r['identity']) and t['country']==r['country']
  p=PALETTES.get(id) or palettes[id];palettes[id]=p
  t.update(color=p[0],clubPalette=p,clubPalette1864=p,clubPaletteSource1864='Paleta revisada com escudo de referência; tonalidades aproximadas.',crestVerified=True,crestSource=r['source'],v18414CrestRecovered=True,v18414AffiliationBadge=r['affiliation'])
 return palettes
def patch_crest_lookup(s,badge_records):
 """Preserve the complete existing resolver, including its portable-cache
 and manual-override implementation. The earlier 18.414 implementation
 incorrectly depended on an internal line from an obsolete resolver."""
 js=lambda v:json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
 prefix='/* FUTBR_CLUB_ROSTERS_CRESTS_18414 */\nconst V18414_REAL_CRESTS='+js(badge_records)+';\n'
 prefix+='''function v18414PreferRecovered(id,current){
  const recovered=Object.prototype.hasOwnProperty.call(V18414_REAL_CRESTS,id)?V18414_REAL_CRESTS[id]:null;
  if(!recovered||v1894PortableCrestDeleted.has(id))return current;
  // Keep any existing genuine or manually supplied image, including file URLs.
  if(current&&(current.data||current.url)&&!current.synthetic&&(current.manual||!current.generatedOnce))return current;
  return recovered;
 }
 function v300CrestRecord(id){return v18414PreferRecovered(id,v18414BaseCrestRecord(id));}
 function v18414BaseCrestRecord(id){'''
 s=rep(s,'function v300CrestRecord(id){',prefix)
 # Display/cache resolution must still use the historical manual/timestamp
 # ordering and offline asset support. Only replace its final generic result.
 s=rep(s,'function v53Record(id){','''function v53Record(id){return v18414PreferRecovered(id,v18414BaseDisplayCrest(id));}
 function v18414BaseDisplayCrest(id){''')
 # Existing 18.397 proxy intercepts membership and enumeration. Extend the
 # same known hooks so recovered IDs are visible to all consumers.
 s=rep(s,'Object.prototype.hasOwnProperty.call(v18397SeasonCrests,p)||','Object.prototype.hasOwnProperty.call(V18414_REAL_CRESTS,p)||Object.prototype.hasOwnProperty.call(v18397SeasonCrests,p)||',2)
 s=rep(s,'...Object.keys(v18397SeasonCrests),...Object.keys(V300_CREST_INDEX),','...Object.keys(V18414_REAL_CRESTS),...Object.keys(v18397SeasonCrests),...Object.keys(V300_CREST_INDEX),')
 return s
def patch_palette_lookup(s,palettes):
 """Insert the new lookup immediately after the existing explicit preference.
 Preserve the entire remainder of the authoritative resolver, including the
 18.399 identity/name guard and any later fallback maps."""
 js=json.dumps(palettes,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
 prefix='function authoritative(t){return explicit(t)||'
 return rep(s,prefix,'const V18414_CLUB_PALETTES='+js+';\n'+prefix+'asPalette(V18414_CLUB_PALETTES[t?.id])||')
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert 'FUTBR_NORTHWEST_EUROPE_18413' in s and 'FUTBR_CLUB_ROSTERS_CRESTS_18414' not in s
 cat,*_=obj(s,'const WorldCatalog = ');by={t['id']:t for t in cat['clubs']}
 boot,*_=obj(s,'const V310_BOOTSTRAP_ROSTERS=');index,*_=obj(s,'const V310_ROSTER_INDEX=')
 raw=(root/'src/assets/data/rosters.v310.bin').read_bytes()
 rows,moves,donors,deferred=patch_rosters(boot,index,raw.decode('utf8'),by)
 palettes=patch_catalog(cat,rows)
 s=put(s,'const WorldCatalog = ',cat);s=put(s,'const V310_BOOTSTRAP_ROSTERS=',boot)
 s=rep(s,"if((club.id.startsWith('v18397_')||club.v18409Club)&&roster.coverage==='season-roster+game-ovr-estimate')continue;","if((club.id.startsWith('v18397_')||club.v18409Club||club.v18414Roster)&&roster.coverage==='season-roster+game-ovr-estimate')continue;")
 s=rep(s,"/^v(?:18397|18409):/.test(String(rp.identityKey||''))","/^v(?:18397|18409|18414):/.test(String(rp.identityKey||''))")
 # Keep the existing crest lookup intact; only decorate its output.
 badge_records={id:dict(data=r['data'],source=r['source'],verified=True,synthetic=False,autoDownloaded=True,manual=False,status='offline',v18414Recovered=True,affiliation=r['affiliation']) for id,r in CRESTS.items()}
 s=patch_crest_lookup(s,badge_records)
 s=patch_palette_lookup(s,palettes)
 p.write_text(s,encoding='utf8')
 r=dict(ok=True,version=VERSION,rosterCounts={id:x['v18414RealCount'] for id,x in rows.items()},realPlayers=sum(x['v18414RealCount'] for x in rows.values()),totalRosterCounts={id:len(x['_p']) for id,x in rows.items()},supportPlayers={id:x['v18414Support'] for id,x in rows.items()},roleAdjustments={id:x['v18414RoleAdjustments'] for id,x in rows.items()},unknownNationality=sum(p[3]=='UNK' for x in rows.values() for p in x['_p'] if p[12]['real']),estimatedAge=sum(bool(p[5]&2) for x in rows.values() for p in x['_p'] if p[12]['real']),donorOverrides=donors,moves=moves,deferred=deferred,palettes=sorted(palettes),recoveredCrests=sorted(CRESTS),replacedSyntheticCrests=[id for id,r in CRESTS.items() if r['originalSynthetic']],affiliationBadges=[id for id,r in CRESTS.items() if r['affiliation']],rosterBinarySha256=sha(raw),catalogIdsSha256=sha('\n'.join(sorted(by)).encode()),sources={id:x['source'] for id,x in rows.items()})
 (root/'club-rosters-crests-18414-install.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({k:v for k,v in r.items() if k not in ['moves','deferred','sources']},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
