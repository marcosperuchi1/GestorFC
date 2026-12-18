"""Initial 2026 Brazil and 2026/27 European memberships, with save-safe progression.
Exactly matched existing identities keep their original IDs; new squads use a season snapshot.
"""
from pathlib import Path
import hashlib, json, re, sys, unicodedata
VERSION='18.397.0'
MARK='FUTBR_COMPETITION_PYRAMID_18397'
# Existing names are explicit identity matches, not fuzzy searches. + means new catalog identity.
BRA_URL='https://www.cbf.com.br/futebol-brasileiro/noticias/campeonato-brasileiro-serie-d/a/cbf-divulga-grupos-da-serie-d-de-2026'
BRA_D=[
'Nacional-AM+|Manaus-AM+|Manauara-AM+|Grêmio Atlético Sampaio|Monte Roraima-RR+|São Raimundo-RR+',
'Independência Futebol Clube|Galvez Esporte Clube|Sport Clube Humaitá|Porto Velho-RO+|Guaporé-RO+|Araguaína',
'Gama|Brasiliense|Luverdense Esporte Clube|Primavera-MT+|Inhumas-GO+|Aparecidense',
'Capital-DF+|Ceilândia Esporte Clube|Mixto Esporte Clube|Operário Várzea-Grandense|União-MT+|Goiatuba-GO+',
'Trem Desportivo Clube|Oratório-AP+|Tuna Luso Brasileira|Águia de Marabá|Tocantinópolis Esporte Clube|Sociedade Imperatriz de Desportos',
'Sampaio Corrêa|Moto Club de São Luís|IAPE-MA+|Maracanã-CE+|Iguatu-CE+|Parnahyba Sport Club',
'Ferroviário|Tirol-CE+|FC Atlético Cearense|Altos|Piauí Esporte Clube|Fluminense Esporte Clube',
'ABC|América-RN|Laguna-RN+|Sousa Esporte Clube|Maguary-PE+|Central Sport Club',
'Retrô-PE+|Decisão-PE+|Serra Branca-PB+|Treze-PB+|Lagarto Futebol Clube|Sergipe-SE+',
'ASA|CSA|CSE|Jacuipense|Alagoinhas|Sociedade Desportiva Juazeirense',
'Uberlândia|Betim-MG+|CRAC|ABECAT-GO+|Operário Futebol Clube|Ivinhema Futebol Clube',
'Porto-BA+|Rio Branco|Vitória-ES+|Real Noroeste Capixaba Futebol Clube|Tombense-MG+|Democrata Futebol Clube',
'Madureira-RJ+|Portuguesa-RJ+|America-RJ|Portuguesa-SP|Água Santa|Pouso Alegre Futebol Clube',
'Nova Iguaçu Futebol Clube|Sampaio Corrêa-RJ+|Maricá-RJ+|XV de Piracicaba|Noroeste-SP+|Velo Clube-SP+',
'Cianorte|Futebol Clube Cascavel|Santa Catarina-SC+|Joinville|Guarany de Bagé-RS+|São Luiz-RS+',
'Blumenau-SC+|Marcílio Dias|São Joseense-PR+|Azuriz|São José|Brasil de Pelotas',
]
EU={
'eng':{
 1:'Manchester City|Arsenal|Liverpool|Chelsea|Manchester United|Tottenham Hotspur|Newcastle United|Aston Villa|Brighton & Hove Albion|Brentford|Crystal Palace|Everton|Fulham|AFC Bournemouth|Nottingham Forest|Leeds United|Sunderland|Coventry City|Ipswich Town|Hull City',
 2:'Middlesbrough|Wolverhampton Wanderers|Stoke City|West Bromwich Albion|Birmingham City|Swansea City|Southampton|Sheffield United|Queens Park Rangers|West Ham United|Bolton Wanderers|Norwich City|@wal:Wrexham A.F.C.|Portsmouth+|Blackburn Rovers|Cardiff City|Charlton Athletic+|Millwall|Lincoln City|Bristol City|Derby County|Watford|Burnley|Preston North End',
 3:'Huddersfield Town|Oxford United|Stockport County|Luton Town|Bradford City|Leicester City|Reading|Milton Keynes Dons|Sheffield Wednesday|Cambridge United|Leyton Orient+|Plymouth Argyle|Wycombe Wanderers+|Stevenage|Notts County|Wigan Athletic|Burton Albion|Mansfield Town|Doncaster Rovers|AFC Wimbledon+|Peterborough United|Bromley|Blackpool|Barnsley',
 4:'Salford City|Barnet+|Chesterfield+|Tranmere Rovers|Walsall+|Grimsby Town|Port Vale|Crewe Alexandra|York City+|Fleetwood Town|Exeter City|Gillingham|Cheltenham Town|Newport County|Accrington Stanley|Colchester United|Rochdale+|Shrewsbury Town+|Oldham Athletic+|Bristol Rovers|Northampton Town|Swindon Town|Crawley Town|Rotherham United+',
},
'ger':{
 1:'Bayern München|Borussia Dortmund|Bayer Leverkusen|RB Leipzig|Eintracht Frankfurt|VfB Stuttgart|SC Freiburg|Borussia Mönchengladbach|Werder Bremen|TSG Hoffenheim|Mainz 05|FC Augsburg|Union Berlin|Hamburger SV|FC Köln|Schalke 04|SC Paderborn|SV Elversberg',
 2:'VfL Wolfsburg|1. FC Heidenheim|FC St. Pauli|Hannover 96|Darmstadt 98|1. FC Kaiserslautern|Hertha BSC|1. FC Nürnberg|VfL Bochum|Karlsruher SC|Dynamo Dresden|Holstein Kiel|Arminia Bielefeld|1. FC Magdeburg|Eintracht Braunschweig|Greuther Fürth|Energie Cottbus|VfL Osnabrück',
 3:'Preußen Münster|Fortuna Düsseldorf|Rot-Weiss Essen|MSV Duisburg+|Hansa Rostock|SC Verl|Alemannia Aachen|Wehen Wiesbaden|Waldhof Mannheim|Viktoria Köln|FC Ingolstadt|Jahn Regensburg|VfB Stuttgart II|1. FC Saarbrücken|TSG Hoffenheim II|TSV Havelse|SV Meppen|Sonnenhof Großaspach|Fortuna Köln|Würzburger Kickers',
},
'fra':{
 1:'Paris Saint-Germain|AS Monaco|Marseille|Lyon|Lille|Lens|Rennes|Nice|Strasbourg|Brest|Toulouse|Auxerre|Angers|Le Havre|Lorient|Paris FC|Troyes|Le Mans',
 2:'Boulogne|Nancy|Clermont Foot|Reims|Dunkerque|Grenoble|Metz|Guingamp|Montpellier|Dijon|Nantes|Red Star|Pau FC|Annecy|Rodez|Laval|Sochaux|Saint-Étienne',
},
'esp':{
 1:'Real Madrid|Barcelona|Atlético de Madrid|Athletic Club|Villarreal|Real Betis|Real Sociedad|Sevilla|Valencia|Celta de Vigo|Osasuna|Getafe|Rayo Vallecano|Espanyol|Elche|Levante|Racing de Santander|Alavés|Deportivo La Coruña|Málaga',
 2:'AD Ceuta FC+|Albacete|Burgos|Cádiz|Castellón|Eldense+|Leganés|Tenerife|Sabadell|Celta Fortuna+|Córdoba|FC Andorra|Girona|Granada|Real Sociedad B+|Mallorca|Real Oviedo|Sporting Gijón|Valladolid|Eibar|Almería|Las Palmas',
},
'por':{
 1:'FC Porto|Benfica|Sporting CP|SC Braga|Vitória de Guimarães|Famalicão|Moreirense|Rio Ave|Gil Vicente|Santa Clara|Estoril Praia|Arouca|Nacional|Casa Pia|Estrela da Amadora|Académico de Viseu|Marítimo|FC Alverca',
 2:'Lusitânia de Lourosa|Benfica B|Sporting B|Penafiel|Académica de Coimbra|Tondela|Farense|União de Leiria|Portimonense|AVS|Vizela|Leixões|Torreense|Amarante|Felgueiras|FC Porto B|Chaves|Feirense',
},
'tur':{
 1:'Alanyaspor|Amedspor|Beşiktaş|Çaykur Rizespor|Çorum FK|Erzurumspor|Eyüpspor|Fenerbahçe|Galatasaray|Gaziantep FK|Gençlerbirliği|Göztepe|Başakşehir|Kasımpaşa|Kocaelispor|Konyaspor|Samsunspor|Trabzonspor',
 2:'Bursaspor|Kayserispor|Boluspor|Istanbulspor|Sivasspor|Bodrum FK|Vanspor|Bandırmaspor|Batman Petrolspor|Muğlaspor+|Mardin 1969 Spor+|Antalyaspor|Fatih Karagümrük|Esenler Erokspor|Pendikspor|Iğdır FK|Sarıyer|Ümraniyespor|Manisa FK|Keçiörengücü',
},
}
SOURCES={
'eng':'https://www.efl.com/competitions/',
'ger':'https://www.bundesliga.com/en/bundesliga/table/2026-2027',
'fra':'https://www.lfp.fr/',
'esp':'https://www.laliga.com/en-GB/laliga-hypermotion/standing',
'por':'https://www.ligaportugal.pt/equipa/424/fc-porto-b',
'tur':'https://www.tff.org/Default.aspx?pageID=142',
}
# Only clear duplicate identities among the reviewed Brazilian participants (archived, never erased).
BRA_DUPLICATE=['Associação Atlética Aparecidense','Agremiação Sportiva Arapiraquense','Centro Sportivo Alagoano','Esporte Clube Água Santa','Sociedade Esportiva do Gama','Ferroviário Atlético Clube','Paysandu Sport Club','Associação Olímpica de Itabaiana']
# The Campo Grande club's historical alias was incorrectly PR; the registered city identifies MS.
def key(s):return re.sub(r'[^a-z0-9]+','_',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('_')
def one(s,a,b,expected=1):
 n=s.count(a)
 if n!=expected:raise RuntimeError(f'Expected {expected} anchors, got {n}: {a[:100]}')
 return s.replace(a,b)
def update_catalog(w):
 clubs=w['clubs'];old_ids={c['id'] for c in clubs};new=[];moved=[];archived=[]
 def lookup(country,name):
  found=[x for x in clubs if x['country']==country and x['name']==name]
  if len(found)!=1:raise RuntimeError(f'Unambiguous club required: {country}:{name} ({len(found)})')
  return found[0]
 def add(country,name,division,url):
  ident='v18397_'+country+'_'+key(name)
  if ident in {c['id'] for c in clubs}:raise RuntimeError('New ID collision: '+ident)
  # Season data is joined by immutable catalog ID before serialization.
  rec=dict(id=ident,name=name,short=''.join(x[0] for x in name.split() if x)[:4].upper() if ' ' in name else name[:3].upper(),country=country,division=division,base=48 if country=='bra' else 57,color='#56738b',aliases=[name],balance=250000,capacity=3000,city='',crestVerified=False,stadiumEstimated=True,sourceClubCatalog=url)
  clubs.append(rec);new.append(ident);return rec
 def assign(t,co,d):
  if t['country']!=co or t['division']!=d:
   moved.append((t['id'],t['country'],t['division'],co,d))
   if t['country']!=co:t['associationCountry']=t['country']
   t['country']=co;t['division']=d
 def archive(t,reason):
  t['v18397Inactive']=True;t['v18397InactiveReason']=reason;archived.append(t['id'])
 for gi,line in enumerate(BRA_D,1):
  for si,name in enumerate(line.split('|'),1):
   t=add('bra',name[:-1],4,BRA_URL) if name.endswith('+') else lookup('bra',name)
   if t['division']!=4:raise RuntimeError('Brazil D identity not in candidate pool: '+name)
   t.update(v18397BrazilDGroup=gi,v18397BrazilDSlot=si,v18397CompetitionSource=BRA_URL)
   if name=='Operário Futebol Clube':t['aliases']=['Operário Futebol Clube','Operário-MS']
 for name in BRA_DUPLICATE:archive(lookup('bra',name),'Registro paralelo de participante já representado por outro ID; mantido para saves anteriores.')
 for co,levels in EU.items():
  original=[t for t in clubs if t['country']==co];used=set()
  for div,line in levels.items():
   for name in line.split('|'):
    if name.endswith('+'):t=add(co,name[:-1],div,SOURCES[co])
    elif name.startswith('@'):
     source,name=name[1:].split(':',1);t=lookup(source,name)
    else:t=lookup(co,name)
    if t['id'] in used:raise RuntimeError('Club used twice: '+name)
    used.add(t['id']);assign(t,co,div);t['v18397CompetitionSource']=SOURCES[co]
  # Preserve remaining real clubs in the modeled lower levels; these are adapted, not official regional lists.
  # Keep prior division wherever it still fits; then find room in the next modeled level (<=24).
  lower=[d for d in sorted({t['division'] for t in original}) if d>max(levels)]
  pool=sorted((t for t in original if t['id'] not in used),key=lambda t:(int(t['division']),t['name']))
  counts={d:0 for d in lower}
  for t in pool:
   if not lower:archive(t,'Fora das divisões nacionais modeladas nesta edição.');continue
   d0=max(min(lower),int(t['division']))
   poss=[d for d in lower if d>=d0 and counts[d]<24]
   if not poss:archive(t,'Fora da capacidade do cadastro regional adaptado; preservado para compatibilidade.');continue
   d=poss[0];assign(t,co,d);counts[d]+=1
   t['v18397AdaptedDivision']=True
 # Singleton modeled division has no opponents. Keep the identity; merge only at initial season setup.
 sole=lookup('sol','Southern United F.C.')
 assign(sole,'sol',3);sole['v18397AdaptedDivision']=True
 if not old_ids.issubset({c['id'] for c in clubs}) or len({c['id'] for c in clubs})!=len(clubs):raise RuntimeError('Catalog ID integrity')
 return dict(newClubIds=new,moved=moved,archivedIds=archived,originalClubCount=len(old_ids),originalIdsSha256=hashlib.sha256("\n".join(sorted(old_ids)).encode("utf8")).hexdigest())
from catalog_squads_18397 import integrate
def patch(html,root):
 prefix='const WorldCatalog = ';start=html.index(prefix)+len(prefix);end=html.index(';\n',start)
 w=json.loads(html[start:end]);report=update_catalog(w)
 html=integrate(html,w,report,root,one)
 start=html.index(prefix)+len(prefix);end=html.index(';\n',start)
 html=html[:start]+json.dumps(w,ensure_ascii=False,separators=(',',':'))+html[end:]
 code=r"""
  // FUTBR_COMPETITION_PYRAMID_18397
  // Membership changes are static initial-catalog changes, never imposed on a loaded career.
  function v18397OfficialDGroups(candidates){
    const groups=Array.from({length:16},()=>[]);
    for(const t of candidates){
      const g=Number(t.v18397BrazilDGroup),slot=Number(t.v18397BrazilDSlot);
      if(g>=1&&g<=16&&slot>=1&&slot<=6)groups[g-1].push(t);
    }
    if(groups.some(g=>g.length!==6||new Set(g.map(t=>Number(t.v18397BrazilDSlot))).size!==6))return null;
    const ids=groups.map(g=>g.sort((a,b)=>a.v18397BrazilDSlot-b.v18397BrazilDSlot).map(t=>t.id));
    return new Set(ids.flat()).size===96?ids:null;
  }
  function v18397MovementQuota(country,upperDiv,lowerDiv,upper,lower){
    if(country==='usa'&&Number(upperDiv)===1&&Number(lowerDiv)===2)return 0;
    if(upper<2||lower<2)return 0;
    const old=Math.min(4,Math.floor(upper/5),Math.floor(lower/5));
    // Adapted Fiji division 4 previously had no possible promotion.
    if(country==='fij'&&Number(upperDiv)===3&&Number(lowerDiv)===4)return Math.max(1,old);
    // Fixed-size English link totals; playoff spots are represented as direct promotion here.
    // A true promotion playoff and reserve-team restrictions are a separate rules update.
    const rule={eng:{'1:2:20:24':3,'2:3:24:24':3,'3:4:24:24':4},esp:{'1:2:20:22':3},ger:{'1:2:18:18':3,'2:3:18:20':3},fra:{'1:2:18:18':3},por:{'1:2:18:18':3},tur:{'1:2:18:20':3}};
    return rule[country]?.[[upperDiv,lowerDiv,upper,lower].join(':')]??old;
  }
  function v18397NormalizeSingleton(s){
    const lower=s.teams.filter(t=>t.country==='sol'&&Number(t.division)===4);
    const upper=s.teams.filter(t=>t.country==='sol'&&Number(t.division)===3);
    if(lower.length===1&&upper.length>=2){lower[0].division=3;lower[0].v18397AdaptedDivision=true;}
  }
"""
 html=one(html,'  function v661Official2026Selection(s,candidates){',code+'\n  function v661Official2026Selection(s,candidates){const official=v18397OfficialDGroups(candidates);if(official){const ids=official.flat();return {ids,sources:Object.fromEntries(ids.map(id=>[id,"cbf-2026"])),matched:96};}')
 html=one(html,'function v661BuildOfficialGroups2026(s,selected){const pool=selected.map(id=>team(s,id)).filter(Boolean),used=', 'function v661BuildOfficialGroups2026(s,selected){const exact=v18397OfficialDGroups(selected.map(id=>team(s,id)).filter(Boolean));if(exact)return exact;const pool=selected.map(id=>team(s,id)).filter(Boolean),used=')
 # Older saves retain their original club count; fresh careers exclude reserved records.
 html=one(html,'s.teams.length!==WorldCatalog.clubs.length','![WorldCatalog.clubs.length,WorldCatalog.clubs.length- '+str(len(report['newClubIds']))+',WorldCatalog.clubs.filter(t=>!t.v18397Inactive).length].includes(s.teams.length)')
 html=one(html,'s.teams=WorldCatalog.clubs.map(c=>({...copy(c),ticket:35','s.teams=WorldCatalog.clubs.filter(c=>!c.v18397Inactive).map(c=>({...copy(c),ticket:35')
 # Match start selectors (free and premium) and division list, not editor or crest metadata.
 for old in ['t=>t.country===country&&t.division===division','t=>t.country===c.value&&t.division===Number(d.value)','t=>t.country===c.value&&Number(t.division)===4']:
  html=one(html,'WorldCatalog.clubs.filter('+old+')','WorldCatalog.clubs.filter('+old+'&&!t.v18397Inactive&&(t.country!=="bra"||Number(t.division)!==4||!!t.v18397BrazilDGroup))')
 html=one(html,'WorldCatalog.clubs.filter(t=>t.country===id).map(t=>t.division)','WorldCatalog.clubs.filter(t=>t.country===id&&!t.v18397Inactive).map(t=>t.division)')
 html=one(html,'n=Math.min(4,Math.floor(upper.length/5),Math.floor(lower.length/5));links.push','n=v18397MovementQuota(c.id,divs[i],divs[i+1],upper.length,lower.length);links.push')
 html=one(html,'for(const link of m.links||[{upper:1,lower:2,up:m.up||[],down:m.down||[]}]){link.up.forEach','for(const link of m.links||[{upper:1,lower:2,up:m.up||[],down:m.down||[]}]){if(m.country==="usa"&&Number(link.upper)===1&&Number(link.lower)===2)continue;link.up.forEach')
 # Put the normalization at the actual calendar construction. Do not touch a loaded season.
 anchor='const days=[];s.teams.forEach(t=>{t.stats=freshStats();t.promoted=0;});for(const c of WorldCatalog.countries)'
 # Locally the obsolete v4 and actual v628 definitions share this prefix; target actual v628 via rounds expression.
 p=html.index('function v628DomesticLeagueRounds(ids)');before=html[:p];after=html[p:]
 after=one(after,anchor,'v18397NormalizeSingleton(s);'+anchor)
 after=one(after,"rounds=c.id==='usa'&&Number(div)===1?Array.from({length:38},()=>[]):v628DomesticLeagueRounds(leagueIds);","rounds=c.id==='bra'&&Number(div)>=3?[]:c.id==='usa'&&Number(div)===1?Array.from({length:38},()=>[]):v628DomesticLeagueRounds(leagueIds);")
 html=before+after
 return html,report

def main():
 root=Path(sys.argv[1]).resolve();path=root/'src/index.html';html=path.read_text(encoding='utf8')
 if MARK in html:raise RuntimeError('Already patched')
 html,report=patch(html,root)
 path.write_text(html,encoding='utf8')
 (root/'competition-pyramid-18397-install.json').write_text(json.dumps(dict(ok=True,version=VERSION,**report),ensure_ascii=False,indent=2),encoding='utf8')
 print('Catalog corrected:',len(report['newClubIds']),'clubs with professional rosters;',len(report['moved']),'reclassifications;',len(report['archivedIds']),'retained legacy records.')
if __name__=='__main__':main()
