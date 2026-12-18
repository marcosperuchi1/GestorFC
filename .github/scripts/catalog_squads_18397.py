"""FutBR 18.397. Read the reviewed season snapshot at build time only."""
from pathlib import Path
import json, re, hashlib, struct, base64

HERE=Path(__file__).resolve().parent
def read_catalog():
    return json.loads((HERE/'clubs_18397.json').read_text(encoding='utf-8'))
def js(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
def checked_image(raw):
    if not 300<len(raw)<=1500000:
        raise ValueError('Invalid image length')
    if raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR' and raw[-8:-4]==b'IEND':
        w,h=struct.unpack('>II',raw[16:24]);ext='png'
    elif raw.startswith(b'\xff\xd8') and raw.rstrip().endswith(b'\xff\xd9'):
        i=2
        while i+9<len(raw):
            if raw[i]!=255: raise ValueError('Invalid JPEG marker')
            tag=raw[i+1];size=int.from_bytes(raw[i+2:i+4],'big')
            if size<2:raise ValueError('Invalid JPEG segment')
            if tag in [192,193,194,195]:
                h,w=struct.unpack('>HH',raw[i+5:i+9]);break
            i+=size+2
        else: raise ValueError('Missing image size')
        ext='jpg'
    elif raw[0:4]==b'RIFF' and raw[8:12]==b'WEBP' and int.from_bytes(raw[4:8],'little')+8==len(raw):
        if raw[12:16]==b'VP8X':
            w,h=(int.from_bytes(raw[i:i+3],'little')+1 for i in (24,27))
        elif raw[12:16]==b'VP8 ':
            w,h=(v&16383 for v in struct.unpack('<HH',raw[26:30]))
        elif raw[12:16]==b'VP8L':
            bits=int.from_bytes(raw[21:25],'little');w=1+(bits&16383);h=1+((bits>>14)&16383)
        else: raise ValueError('Unsupported WebP')
        ext='webp'
    else:raise ValueError('Badge did not return a PNG, JPEG or WebP')
    if min(w,h)<32 or max(w,h)>4096:raise ValueError('Invalid dimensions')
    return ext
def assets(root,clubs):
    encoded=json.loads((HERE/'crests_18397.json').read_text(encoding='utf-8'))
    if set(encoded)!=set(clubs):raise ValueError('Badge IDs differ from the reviewed catalog')
    out=root/'src/assets/crests/v18397'
    out.mkdir(parents=True,exist_ok=True)
    found={}
    for tid,c in clubs.items():
        if not re.fullmatch('v18397_[a-z0-9_]+',tid):raise ValueError('Invalid asset id')
        raw=base64.b64decode(encoded[tid],validate=True)
        ext=checked_image(raw);rel='assets/crests/v18397/'+tid+'.'+ext
        (root/'src'/rel).write_bytes(raw)
        link=c['crest']
        found[tid]=dict(source=link,url=rel,status='offline',offlineAsset=True,sha256=hashlib.sha256(raw).hexdigest())
    if len({x['sha256'] for x in found.values()})!=len(clubs):raise RuntimeError('Repeated badge content')
    return found

def integrate(html,w,report,root,one):
    clubs=read_catalog()
    if len(clubs)!=60 or set(clubs)!=set(report['newClubIds']):raise RuntimeError('Club roster/catalog mismatch')
    badges=assets(root,clubs)
    rosters={};identities=set()
    for team in w['clubs']:
        tid=team['id']
        if tid not in clubs:continue
        c=clubs[tid]
        if c['name']!=team['name']:raise ValueError(tid)
        team.update(base=c['base'],playerDerivedOvr=True,playerDerivedOvrVersion='18.397-season',crestVerified=True,
                    catalogStatus='Elenco profissional da temporada de referência. OVR estimado pelo FutBR. Estádio estimado.')
        if c.get('cbf'):team['v18397CbfId']=c['cbf']
        team.pop('v18397ProvisionalRoster',None)
        rows=[]
        for p in c['players']:
            if p['id'] in identities or not p['src'].startswith('https://'):raise ValueError('Repeated or unsourced '+p['name'])
            identities.add(p['id'])
            if not (14<=p['age']<=50 and 35<=p['ovr']<=95 and re.fullmatch('[A-Z]{3}',p['nat'])):raise ValueError(p['name'])
            flags=4 | int(p['estimatedRole'])
            meta={'real':True,'ovrEstimated':True}
            if p['assumedNation']:meta['nationalityEstimated']=True
            rows.append([p['name'],p['role'],p['age'],p['nat'],p['ovr'],flags,None,None,'v18397:'+p['id'],None,None,None,meta])
        rosters[tid]={'_p':rows,'status':'source','source':c['sources'][0],'coverage':'season-roster+game-ovr-estimate','prebuiltInitial':True,
                      'note':'Temporada 2026 ou 2026/27. Amostra de profissionais do clube na temporada. OVR estimado, com posições adaptadas quando necessário.'}
    # Existing saves, original binary, GZIP mirror and the user's portable overrides stay intact.
    html=one(html,'const V310_BOOTSTRAP_ROSTERS={};','const V310_BOOTSTRAP_ROSTERS='+js(rosters)+';')
    html=one(html,'const bounds=V310_ROSTER_INDEX[id];if(!bounds)return null;', 'const bounds=V310_ROSTER_INDEX[id];if(!bounds&&!V310_BOOTSTRAP_ROSTERS[id])return null;')
    html=one(html,'const V310_ROSTER_INDEX=${rindex};','const V310_ROSTER_INDEX=${rindex};const V310_BOOTSTRAP_ROSTERS=${JSON.stringify(V310_BOOTSTRAP_ROSTERS)};')
    html=one(html,'keys=Object.keys(V310_ROSTER_INDEX);','keys=Object.keys(V310_ROSTER_INDEX).concat(Object.keys(V310_BOOTSTRAP_ROSTERS));')
    html=one(html,'const x=V310_ROSTER_INDEX[id];if(!x)return undefined;let r;try{r=v310DecodeCompactRoster(JSON.parse(raw.slice(x[0],x[0]+x[1])));',
             'const x=V310_ROSTER_INDEX[id],extra=V310_BOOTSTRAP_ROSTERS[id];if(!x&&!extra)return undefined;let r;try{r=v310DecodeCompactRoster(extra||JSON.parse(raw.slice(x[0],x[0]+x[1])));')
    html=one(html,'Object.prototype.hasOwnProperty.call(V310_ROSTER_INDEX,p)','(Object.prototype.hasOwnProperty.call(V310_ROSTER_INDEX,p)||Object.prototype.hasOwnProperty.call(V310_BOOTSTRAP_ROSTERS,p))',2)
    html=one(html,'p.nationalityKnown=p.natCode!==\'UNK\';p.dob=String(rp.dob',"""p.nationalityKnown=p.natCode!=='UNK'&&!rp.nationalityEstimated;if(rp.nationalityEstimated)p.nationalityEstimated=true;if(rp.ovrEstimated&&String(rp.identityKey||'').startsWith('v18397:'))p.ovrEstimated=true;p.dob=String(rp.dob""")
    # These new ratings use the existing distribution for the same division.
    # Avoid applying the legacy blanket division penalty twice.
    html=one(html,"if(!roster||!Array.isArray(roster.players))continue;",
             "if(!roster||!Array.isArray(roster.players))continue;\n      if(club.id.startsWith('v18397_')&&roster.coverage==='season-roster+game-ovr-estimate')continue;")
    html=one(html,'const v300CrestOverrides=Object.create(null),v300CrestCache=new Map();','const v300CrestOverrides=Object.create(null),v300CrestCache=new Map(),v18397SeasonCrests='+js(badges)+';')
    html=one(html," const origin=V1875_CREST_ALIASES[id];"," if(!v1894PortableCrestDeleted.has(id)&&v18397SeasonCrests[id])return v18397SeasonCrests[id];\n const origin=V1875_CREST_ALIASES[id];")
    html=one(html,"Object.prototype.hasOwnProperty.call(V300_CREST_INDEX,p)||","Object.prototype.hasOwnProperty.call(v18397SeasonCrests,p)||Object.prototype.hasOwnProperty.call(V300_CREST_INDEX,p)||",2)
    html=one(html,"...Object.keys(V300_CREST_INDEX),...Object.keys(V1875_CREST_ALIASES)","...Object.keys(v18397SeasonCrests),...Object.keys(V300_CREST_INDEX),...Object.keys(V1875_CREST_ALIASES)")
    report.update(realPlayerRecords=len(identities),bundledBadges=len(badges),badgeReferences=len(badges),reviewOnly=False)
    return html
