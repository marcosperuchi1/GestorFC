"""Repair the live Wikimedia player update path without changing simulated careers.
Roster tables, individual profiles, explicit dated club membership, and safe
identity matching are independent from coaches. Positive evidence only: never
delete a real player merely because a web table omitted that player.
"""
from pathlib import Path
import hashlib,json,sys

VERSION='18.418.0'
MARK='FUTBR_REAL_PLAYER_ROSTER_UPDATES_18418'
PARSER=r"""
/* FUTBR_REAL_PLAYER_ROSTER_UPDATES_18418 */
function v18418PositionGroup(x){
 const s=n(String(x||'').replace(/\[[^\]]*\]/g,''));
 if(/^(gk|g|gol|gr|gl|goalkeeper|goleiro|guarda redes|guardaredes|portero)$/.test(s))return 'GOL';
 if(/^(lat|lateral|laterais|right back|left back|full back|ld|le|rb|lb|wb|rwb|lwb)$/.test(s))return 'LAT';
 if(/^(df|d|def|z|zag|defender|defesa|defensor|zagueiro|centre back|center back|cb|dc)$/.test(s))return 'ZAG';
 if(/^(vol|v|volante|medio defensivo|defensive midfielder|dm|cdm)$/.test(s))return 'VOL';
 if(/^(mf|m|mei|mc|me|md|meia|medio|midfielder|midfield|meio campista|cm|am|cam)$/.test(s))return 'MEI';
 if(/^(fw|f|ata|a|at|av|att|atacante|avancado|forward|striker|delantero|ponta|winger|st|cf|rw|lw)$/.test(s))return 'ATA';
 return '';
}
function v18418Cell(c){
 const z=c.cloneNode(true);z.querySelectorAll('.sortkey,.reference,sup,.mw-editsection,[style*="display:none"],[style*="display: none"]').forEach(x=>x.remove());
 return z.textContent.replace(/\s+/g,' ').trim();
}
function v18418Header(x){
 const v=n(x);
 if(/^(player|players|player name|name|nome|nome do jogador|jogador|jogadores|atleta|footballer|futebolista)$/.test(v))return 'name';
 if(/^(pos|position|positions|posicao|posicoes|functie|role)$/.test(v))return 'pos';
 if(/^(nat|nation|nationality|nacionalidade|pais|country|national team|selecao)$/.test(v))return 'nat';
 return '';
}
function parseSquad(html,lang){
 const doc=new DOMParser().parseFromString(html,'text/html');doc.querySelectorAll('script,style,iframe,object,embed,link').forEach(x=>x.remove());
 const players=[],warnings=[],seen=new Set();
 let active=false,found=false,sectionDate='',currentLevel=9,rosterText='',recognized=0;
 for(const el of doc.querySelectorAll('h2,h3,h4,h5,table,p,div.hatnote')){
  if(/^H[2345]$/.test(el.tagName)){
   const s=n(el.textContent.replace(/\[edit\]|\[editar\]/g,'')),level=Number(el.tagName[1]);
   if(/out on loan|loaned out|emprestados|cedidos|reserves|youth|under 2|under 1|former|notable|women|feminino|honours|records|staff|management|manager|statistics|retired|academy|tecnica|comissao|transferencias|transfers|ex jogadores|ex atletas|historico/.test(s)){active=false;continue;}
   if(/^(current squad|first team squad|first team|senior squad|professional squad|squad|players|playing squad|elenco|elenco atual|elenco profissional|plantel|plantel atual|plantel principal|jogadores|equipa principal|equipe principal|plantilla|plantilla actual)(?: de \d{4})?$/.test(s)){
    active=true;found=true;currentLevel=level;continue;
   }
   if(level<=currentLevel)active=false;continue;
  }
  if(!active)continue;
  if(el.tagName!=='TABLE'){
   const txt=el.textContent.trim();if(txt.length<600)rosterText+=' '+txt;
   const d=el.querySelector('.asofdate,time[datetime]');
   if(d){const m=(d.getAttribute('datetime')||d.textContent).match(/\d{4}-\d{2}-\d{2}/);if(m)sectionDate=m[0];}
   continue;
  }
  let header={};
  for(const tr of el.querySelectorAll('tr')){
   if(tr.closest('table')!==el)continue;
   const cells=[...tr.children].filter(x=>x.tagName==='TD'||x.tagName==='TH');if(cells.length<2)continue;
   if(cells.filter(c=>c.tagName==='TH').length>=2){
    const h={};let col=0;
    for(const c of cells){const k=v18418Header(v18418Cell(c));if(k)h[k]=col;col+=Math.max(1,Number(c.getAttribute('colspan'))||1);}
    if(h.name!=null&&h.pos!=null){header=h;recognized++;}
    continue;
   }
   let pi=header.pos;
   if(pi==null||!v18418PositionGroup(v18418Cell(cells[pi]||document.createElement('td'))))pi=cells.findIndex(c=>!!v18418PositionGroup(v18418Cell(c)));
   if(pi<0)continue;
   const group=v18418PositionGroup(v18418Cell(cells[pi]));
   // Known template fallback (No., Pos., Nation, Player), or labelled columns
   // of the Portuguese templates. Do not confuse the country flag with a name.
   let ni=header.name,nt=header.nat;
   if(ni==null){if(cells[pi+2]){ni=pi+2;nt=pi+1;}else continue;}
   if(ni===pi||!cells[ni])continue;
   const nameCell=cells[ni],national=nt!=null?cells[nt]:null;
   const stripped=nameCell.cloneNode(true);stripped.querySelectorAll('sup,.reference,.sortkey,small,del,s,span[style*="display:none"]').forEach(x=>x.remove());
   const links=[...stripped.querySelectorAll('a[href]')].map(a=>({title:wikiLink(a.getAttribute('href'),lang),name:v18418Cell(a)})).filter(a=>a.title&&a.name.length>=2&&!/^(loan|emprestado|cedido|capitao|captain)$/i.test(a.name));
   const link=links[0],name=(link?.name||v18418Cell(stripped)).replace(/\[[^\]]*\]/g,'').replace(/\([^)]*\)/g,'').trim(),title=link?.title||name;
   if(!name||name.length<2||name.length>80||!/[\p{L}]/u.test(name)||/[:#<>]/.test(title)||!link&&header.name==null){warnings.push('Linha sem identidade individual: '+name.slice(0,80));continue;}
   if(seen.has(titleKey(title)))continue;seen.add(titleKey(title));
   const nation=national?[v18418Cell(national),...[...national.querySelectorAll('[title],img')].flatMap(a=>[a.getAttribute('title'),a.getAttribute('alt')])].filter(Boolean).map(x=>x.replace(/^Flag of |^Bandeira (?:de|do|da) /i,'').trim()):[];
   players.push({name,title,group,nation,unlinked:!link,loan:/on loan from|emprestado (?:pelo|por)|cedido (?:pelo|por)/i.test(n(nameCell.textContent))});
  }
 }
 if(!found||players.length>60||players.length<3||(!recognized&&!players.some(p=>p.group==='GOL')))throw Error('Elenco principal nao reconhecido com seguranca.');
 // Date labels are scoped to the roster, not historic tables or biography dates.
 if(!sectionDate){
  const m=rosterText.match(/(?:As of|Updated(?: to)?|Atualizado em|Atualizado a|Atualizado até)\s*(\d{1,2})\s+(?:de\s+)?([\p{L}]+)\s+(?:de\s+)?(\d{4})/iu);
  if(m){const k=n(m[2]),months=['january janeiro','february fevereiro','march marco','april abril','may maio','june junho','july julho','august agosto','september setembro','october outubro','november novembro','december dezembro'],i=months.findIndex(x=>x.split(' ').includes(k));
   if(i>=0)sectionDate=m[3]+'-'+String(i+1).padStart(2,'0')+'-'+m[1].padStart(2,'0');}
 }
 const complete=players.length>=11&&players.some(p=>p.group==='GOL');
 return {players,warnings,sectionDate,complete};
}
"""
MEMBERSHIP=r"""
function v18418Refs(value){
 const links=[...String(value||'').matchAll(/\[\[([^\]|#]+)(?:\|[^\]]+)?\]\]/g)].map(x=>x[1]);
 return links.length?links:[clean(value).replace(/\([^)]*\)/g,'').trim()].filter(Boolean);
}
function v18418Profile(text){
 const f=infoboxFields(text),cf=f.currentclub||f.clubeatual||f.equipeatual||f.clubatual||f.clube||'';
 const periods=[];
 for(const [k,v] of Object.entries(f)){
  const m=k.match(/^(clubs|clubes|equipes|teams)(\d+)$/);if(!m||!v)continue;
  const ix=m[2],years=clean(f['years'+ix]||f['anos'+ix]||f['clubesanos'+ix]||f['equipesanos'+ix]||f['clubesyears'+ix]||'').replace(/[\u2010-\u2015\u2212]/g,'-').trim();
  const open=years.match(/^(\d{4})\s*-\s*(?:present|current|atual|presente|atualidade)?\s*$/i),closed=years.match(/^(\d{4})(?:\s*-\s*(\d{4}))?$/);
  periods.push({refs:v18418Refs(v),open:!!open,year:Number(open?.[1]||closed?.[1]||0),end:Number(closed?.[2]||closed?.[1]||0)});
 }
 return {fields:f,explicit:v18418Refs(cf),periods};
}
function v18418QDate(statement,prop){
 const values=(statement?.qualifiers?.[prop]||[]).filter(v=>v.snaktype==='value').map(x=>x.datavalue?.value).filter(v=>v?.precision>=9&&String(v.calendarmodel||'').endsWith('/Q1985727')).map(v=>{
  const q=String(v.time||'').slice(1,11);if(!/^\d{4}-\d\d-\d\d$/.test(q))return null;
  return q.slice(0,4)+'-'+(v.precision>=10?q.slice(5,7):'01')+'-'+(v.precision>=11?q.slice(8,10):'01');
 }).filter(Boolean);
 return new Set(values).size===1?values[0]:'';
}
function v18418ClubClaims(entity,asOf){
 const rows=[];
 for(const s of entity?.claims?.P54||[]){
  const q=s.mainsnak?.datavalue?.value?.id,start=v18418QDate(s,'P580'),end=v18418QDate(s,'P582');
  if(s.rank==='deprecated'||!/^Q[1-9]\d*$/.test(q||'')||!start||start>asOf||(s.qualifiers?.P582?.length&&!end))continue;
  rows.push({q,start,end,active:!end||end>asOf});
 }
 // A lone undated/open membership is not evidence. Use the most recent dated
 // spell and reject several simultaneous, differently dated open teams.
 const eligible=rows.filter(r=>r.active).sort((a,b)=>b.start.localeCompare(a.start));
 const newest=eligible[0]?.start||'';
 return {current:[...new Set(eligible.filter(r=>r.start===newest).map(r=>r.q))],former:[...new Set(rows.filter(r=>!r.active||r.start<newest).map(r=>r.q))]};
}
function v18418ClubMatch(refs,t,title){
 const keys=new Set([title,t.name,t.wikiTitle,...(t.aliases||[])].filter(Boolean).map(clubKey).filter(Boolean));
 return refs.some(x=>keys.has(clubKey(x))&&clubKey(x).length>=3);
}
function v18418ProfileMembership(text,t,title,asOf){
 const p=v18418Profile(text),matches=refs=>v18418ClubMatch(refs,t,title),year=Number(asOf.slice(0,4)),future=p.periods.some(x=>x.year>year&&matches(x.refs)),active=p.periods.filter(x=>x.open&&x.year&&x.year<=year),last=Math.max(0,...active.map(x=>x.year)),latest=active.filter(x=>x.year===last);
 if(future&&!p.explicit.some(x=>matches([x])))return 'future';
 if(p.explicit.length&&!matches(p.explicit))return 'conflict';
 if(latest.length&&!latest.some(x=>matches(x.refs)))return 'conflict';
 if(p.explicit.length&&matches(p.explicit))return 'confirmed';
 if(latest.length===1&&matches(latest[0].refs))return 'confirmed';
 if(p.periods.some(x=>x.end&&x.end<=year&&matches(x.refs)))return 'ended';
 return 'unknown';
}
function currentClub(text,t,title,entity,clubQ,asOf){
 const profile=v18418ProfileMembership(text,t,title,asOf),q=v18418ClubClaims(entity,asOf).current;
 if(['conflict','future','ended'].includes(profile))return profile;
 if(profile==='confirmed')return 'confirmed';
 if(q.length&&(!q.includes(clubQ)||q.length>1))return 'conflict';
 // The current club's fresh first-team listing is the other independent
 // observation; a structured dated membership supplements missing infoboxes.
 if(q.length===1&&q[0]===clubQ)return 'confirmed';
 return 'unknown';
}
"""
OBSERVE=r"""
 async function v18418Profiles(lang,rows){
  const profiles=new Map(),redirects=new Map(),items={};
  for(let k=0;k<rows.length;k+=20){
   check(signal);const chunk=rows.slice(k,k+20);
   try{const j=await request(lang,{action:'query',titles:chunk.map(p=>p.title).join('|'),redirects:'1',prop:'pageprops|revisions',rvslots:'main',rvprop:'content|ids|timestamp'});
    for(const x of [...(j.query?.normalized||[]),...(j.query?.redirects||[])])redirects.set(titleKey(x.from),titleKey(x.to));
    for(const p of j.query?.pages||[])if(!p.missing&&p.pageprops?.disambiguation==null)profiles.set(titleKey(p.title),p);
   }catch(e){check(signal);}
  }
  const ids=[...new Set([...profiles.values()].map(p=>p.pageprops?.wikibase_item).filter(x=>/^Q\d+$/.test(x||'')))];
  try{Object.assign(items,await entities(ids));}catch(e){check(signal);}
  return {profiles,redirects,items};
 }
 function v18418FindProfile(row,profiles,redirects){
  let key=titleKey(row.title);for(let h=0;h<6&&redirects.has(key);h++)key=redirects.get(key);return profiles.get(key);
 }
 function v18418Aliases(t,entity){
  return {...t,aliases:[...(t.aliases||[]),...Object.values(entity?.labels||{}).map(x=>x.value),...Object.values(entity?.sitelinks||{}).map(x=>x.title)]};
 }
 function v18418ValidDate(squad){
  if(squad.sectionDate&&(!root.FutBRRosterSyncCore.date(squad.sectionDate)||Date.parse(asOf)-Date.parse(squad.sectionDate)>120*DAY||squad.sectionDate>asOf))throw Error('Data do elenco antiga ou futura.');
 }
 async function v18418Observe(squad,t,title,clubEntity,lang,profiles,redirects,items,evidenceUrl){
  const people=Object.values(items).filter(Boolean),countries={};
  try{Object.assign(countries,await entities([...new Set(people.flatMap(e=>qids(e,'P27')))]));}catch(e){check(signal);}
  const players=[],target=v18418Aliases(t,clubEntity);
  for(const row of squad.players){
   const p=v18418FindProfile(row,profiles,redirects),entity=items[p?.pageprops?.wikibase_item],rev=p?.revisions?.[0],text=rev?.slots?.main?.content||rev?.slots?.main?.['*']||'',bad=[];
   if(!p||!rev?.revid||!Number.isSafeInteger(p.pageid)||p.pageid<=0){
    players.push({id:'missing-'+players.length,name:row.name,pos:row.group,membership:{confirmed:false,status:'unknown'},reviewReason:'Pagina individual ausente ou ambigua.'});continue;
   }
   const fields=infoboxFields(text),claims=qids(entity,'P31');
   if(claims.length&&!claims.includes('Q5')||!claims.length&&!Object.keys(fields).length)bad.push('Identidade pessoal nao confirmada.');
   const aliases=[...new Set([clean(fields.fullname||fields.nomecompleto||fields.nome||''),p.title.replace(/\s*\([^)]*\)\s*$/,''),...(entity?.aliases?.en||[]).map(x=>x.value),...(entity?.aliases?.pt||[]).map(x=>x.value),...Object.values(entity?.labels||{}).map(x=>x.value)].filter(x=>x.length>1&&x.length<100&&!/[<>|{}]/.test(x)))].slice(0,8);
   if(row.unlinked&&!aliases.some(x=>n(x)===n(row.name)))bad.push('Nome sem link nao foi identificado com seguranca.');
   const d1=dobText(text),d2=dobValue(entity);let dob=d1||d2;if(d1&&d2&&d1!==d2){bad.push('Nascimento divergente entre Wikipedia e Wikidata.');dob='';}
   if(dob&&!root.FutBRRosterSyncCore.date(dob)){bad.push('Nascimento invalido.');dob='';}
   const membership=currentClub(text,target,title,entity,clubEntity.id,asOf);
   if(membership!=='confirmed')bad.push(membership==='conflict'?'Clube da ficha individual diverge do elenco.':membership==='future'?'Vinculo futuro.':membership==='ended'?'Vinculo anterior encerrado.':'Vinculo atual nao confirmado.');
   let nat='UNK';
   for(const x of row.nation||[]){const a=natCode(x);if(a&&a!=='UNK'){nat=a;break;}}
   if(nat==='UNK'){
    const found=new Set();for(const q of qids(entity,'P27'))for(const l of Object.values(countries[q]?.labels||{})){const code=natCode(l.value);if(code&&code!=='UNK')found.add(code);}
    if(found.size===1)nat=[...found][0];
   }
   const pos=position(text,row.group),info=v18418Profile(text),priorRefs=[...new Set([...info.periods.filter(x=>x.end||!x.open).flatMap(x=>x.refs),...v18418ClubClaims(entity,asOf).former].filter(x=>typeof x==='string'&&x.length<=200))].slice(0,50);
   const out={id:lang+':'+p.pageid,name:row.name,aliases,dob,natCode:nat,pos:pos.pos||row.group,positionEstimated:pos.estimated,wikiTitle:p.title,wikiLang:lang,wikiAliases:[...new Set([row.title,p.title])],externalIds:{wikipedia:lang+':'+p.pageid,...(entity?.id?{wikidata:entity.id}:{})},membership:{confirmed:bad.length===0,status:bad.length?'unknown':'current',type:row.loan?'loan':'unknown'},previousClubRefs:priorRefs,evidenceUrl,profileUrl:'https://'+lang+'.wikipedia.org/w/index.php?oldid='+rev.revid,wikidataUrl:entity?.id?'https://www.wikidata.org/wiki/'+entity.id:'',profileRevision:rev.revid,profileModifiedAt:rev.timestamp||'',wikidataRevision:entity?.lastrevid||null,reviewReason:bad.join(' ')};
   players.push(out);
  }
  return players;
 }
 async function v18418AlternateRoster(t,entity,lang){
  const alt=lang==='en'?'pt':'en',altTitle=entity.sitelinks?.[alt+'wiki']?.title;
  if(!altTitle)return null;
  const m=await request(alt,{action:'query',titles:altTitle,redirects:'1',prop:'pageprops|info'}),page=m.query?.pages?.[0];
  if(!page||page.missing||page.pageprops?.wikibase_item!==entity.id)throw Error('Identidade alternada do clube nao confirmada.');
  const doc=await request(alt,{action:'parse',pageid:String(page.pageid),prop:'text|revid',disableeditsection:'1',disablelimitreport:'1'});
  if(!doc.parse?.revid)throw Error('Revisao do elenco alternativo ausente.');
  const squad=parseSquad(doc.parse.text?.['*']||doc.parse.text,alt);v18418ValidDate(squad);
  const url='https://'+alt+'.wikipedia.org/w/index.php?oldid='+doc.parse.revid,pr=await v18418Profiles(alt,squad.players);
  const players=await v18418Observe(squad,t,page.title,entity,alt,pr.profiles,pr.redirects,pr.items,url);
  return {squad,players,evidenceUrl:url,pageRevision:doc.parse.revid,pageModifiedAt:page.touched||'',lang:alt};
 }

 async function v18418Departures(t,roster,lang,clubEntity,allClubs){
  // A single-club refresh must also discover actual departures. Absence in
  // the published list is only a lookup hint, never grounds for deletion.
  if(!options.force||typeof options.getRoster!=='function'||!roster.complete||
     roster.players.filter(p=>p.membership?.confirmed).length<Math.ceil(roster.players.length*.65))return [];
  const rosterNames=new Set(roster.players.flatMap(p=>[p.name,...(p.aliases||[])]).map(n)),rosterIds=new Set(roster.players.map(p=>p.externalIds?.wikidata).filter(Boolean));
  const prior=(options.getRoster(t.id)?.players||[]).filter(p=>p?.name&&p.real!==false&&!p.fictional&&!p.supportFictional&&!p.isFictional&&!p.fallbackIdentity&&
    !rosterIds.has(p.externalIds?.wikidata||'')&&![p.name,...(p.aliases||[])].some(x=>rosterNames.has(n(x))));
  const candidates=prior.map(p=>{
   const wikiLang=['en','pt'].includes(p.wikiLang)?p.wikiLang:lang;
   const title=p.wikiTitle||(String(p.identityKey||'').startsWith('wiki:')?String(p.identityKey).slice(5):'')||p.name;
   return {p,title,lang:wikiLang,unlinked:!p.wikiTitle&&!String(p.identityKey||'').startsWith('wiki:')};
  }).filter(x=>x.title&&x.title.length<200&&(x.p.externalIds?.wikidata||x.p.wikiTitle||n(x.p.name).split(' ').length>=2)).slice(0,32);
  const linked=[];
  for(const language of ['en','pt']){
   const group=candidates.filter(x=>x.lang===language);if(!group.length)continue;
   const pr=await v18418Profiles(language,group),verified=[];
   for(const x of group){
    const page=v18418FindProfile(x,pr.profiles,pr.redirects),entity=pr.items[page?.pageprops?.wikibase_item],rev=page?.revisions?.[0],text=rev?.slots?.main?.content||rev?.slots?.main?.['*']||'';
    if(!entity?.id||!rev?.revid||!qids(entity,'P31').includes('Q5'))continue;
    const oldQ=x.p.externalIds?.wikidata||(/^wikidata:Q\d+$/.test(x.p.identityKey||'')?x.p.identityKey.slice(9):'');
    if(oldQ&&oldQ!==entity.id)continue;
    if(!oldQ){
     const known=new Set([x.p.name,...(x.p.aliases||[])].map(n)),candidateNames=[page.title.replace(/\s*\([^)]*\)$/,''),...Object.values(entity.labels||{}).map(x=>x.value),...(entity.aliases?.en||[]).map(x=>x.value),...(entity.aliases?.pt||[]).map(x=>x.value)].map(n);
     const dob=dobText(text)||dobValue(entity);
     if(!candidateNames.some(name=>known.has(name))||!x.p.dob||x.p.dob!==dob)continue;
    }
    const current=v18418ClubClaims(entity,asOf).current;
    if(current.length!==1||current[0]===clubEntity.id)continue;
    verified.push({...x,page,entity,rev,text,destination:current[0]});
   }
   const destEntities=await entities([...new Set(verified.map(x=>x.destination))]);
   for(const x of verified){
    const q=destEntities[x.destination];if(!q?.id)continue;
    let candidates=allClubs.filter(c=>c.id!==t.id&&c.wikidataId===q.id);
    if(!candidates.length){
     const qnames=new Set([...Object.values(q.labels||{}).map(x=>x.value),...Object.values(q.sitelinks||{}).map(x=>x.title)].map(n));
     candidates=allClubs.filter(c=>c.id!==t.id&&!c.wikidataId&&[c.name,c.wikiTitle,...(c.aliases||[])].filter(Boolean).some(v=>qnames.has(n(v))));
    }
    if(candidates.length!==1)continue;
    const dest=candidates[0],title=q.sitelinks?.[language+'wiki']?.title||dest.wikiTitle||dest.name,target=v18418Aliases(dest,q);
    try{validateClub(q,dest);}catch(e){continue;}
    // Require both the biography and the dated structured membership to
    // independently identify the exact destination.
    if(v18418ProfileMembership(x.text,target,title,asOf)!=='confirmed')continue;
    const url='https://'+language+'.wikipedia.org/w/index.php?oldid='+x.rev.revid;
    const observed=await v18418Observe({players:[{name:x.p.name,title:x.title,group:x.p.pos,nation:[x.p.natCode],unlinked:x.unlinked}]},dest,title,q,language,pr.profiles,pr.redirects,pr.items,url);
    const player=observed[0];if(!player?.membership?.confirmed)continue;
    player.previousClubRefs=[...new Set([...(player.previousClubRefs||[]),t.name,clubEntity.id])].slice(0,50);
    linked.push({club:dest,roster:{clubId:dest.id,outboundFrom:t.id,sourceId:'wikipedia',status:'partial',complete:false,observedAt:new Date().toISOString(),players:[player],evidenceUrl:url,license:LICENSE}});
   }
  }
  return linked;
 }
"""
# Core helper for identity migration; intentionally requires historical references
# for a legacy player whose date of birth is missing and who changes clubs.
CORE=r"""
// A fuzzy first-initial/surname match is not evidence of duplicate identity
// when both records already have different, valid, unambiguous Wikidata IDs.
// This is a negative filter ONLY for the fuzzy search; it never establishes
// a transfer and never overrides a conflicting stable ID or exact name.
function v18418DistinctVerifiedIds(a,b){
 const qids=ext=>[...new Set(ext.filter(k=>/^wikidata:Q[1-9]\d*$/.test(k)))];
 const qa=qids(a),qb=qids(b);
 return qa.length===1&&qb.length===1&&qa[0]!==qb[0]&&!a.some(k=>b.includes(k));
}
function v18418RoleCompatible(a,b,estimated){
 if(a===b)return true;if(!estimated)return false;
 return ['ZAG','LAT'].includes(a)&&['ZAG','LAT'].includes(b)||['VOL','MEI'].includes(a)&&['VOL','MEI'].includes(b);
}
function v18418FormerClub(p,t){
 if(!t)return false;const refs=(p.previousClubRefs||[]).map(x=>String(x));
 if(t.wikidataId&&refs.includes(t.wikidataId))return true;
 const keys=new Set([t.name,t.wikiTitle,...(t.aliases||[])].filter(Boolean).map(norm));
 return refs.some(x=>!/^Q\d+$/.test(x)&&norm(x).length>=5&&keys.has(norm(x)));
}
"""
def once(s,a,b,label):
 if s.count(a)!=1:raise RuntimeError(f'18.418 {label}: expected 1, got {s.count(a)}')
 return s.replace(a,b,1)
def between(s,a,b,repl,label):
 start=s.index(a);end=s.index(b,start+len(a))
 if s.count(a)!=1:raise RuntimeError(f'18.418 {label}: ambiguous anchor')
 return s[:start]+repl+'\n'+s[end:]

def patch(s,fixture=False):
 if MARK in s:raise RuntimeError('Already installed 18.418')
 # Reconcile partial but positively verified observations, not empty or stale lists.
 s=once(s,"||/fictional|fallback/i.test(String(r?.coverage||''));","||p.real!==true&&/fictional|fallback/i.test(String(r?.coverage||''));",'real player inside a mixed roster')
 s=once(s,"if(r.complete!==true||r.status!=='ok')continue;","if(!['ok','partial'].includes(r.status))continue;",'validate partial observations')
 s=once(s,"if(p.evidenceUrl){let u;","if(p.previousClubRefs!=null&&(!Array.isArray(p.previousClubRefs)||p.previousClubRefs.length>50||p.previousClubRefs.some(x=>!text(x,200))))fail('Historico de clubes invalido.');\n   if(p.evidenceUrl){let u;",'validate previous clubs')
 s=once(s,"if(r.status!=='ok'||r.complete!==true||r.players.length<11||!r.players.some(p=>p.pos==='GOL'))", "if(!['ok','partial'].includes(r.status)||!r.players.length)",'process proven partial rows')
 s=once(s,"coverage.push({clubId:t.id,status:'ok',sourceId:r.sourceId,players:r.players.length,","coverage.push({clubId:t.id,status:r.status==='ok'&&r.complete===true&&r.players.length>=11&&r.players.some(p=>p.pos==='GOL')?'ok':'partial',sourceId:r.sourceId,players:r.players.length,confirmedPlayers:r.players.filter(p=>p.membership?.confirmed===true&&p.membership.status==='current').length,", 'accurate coverage')
 s=once(s,"function estimate(p,club,getRoster,asOf){",CORE+"\nfunction estimate(p,club,getRoster,asOf){",'identity helper')
 old="const bootstrap=exact.length===1?exact.filter(q=>!q.dob&&q.clubId===x.clubId&&q.pos===p.pos&&q.natCode===p.natCode&&/^[A-Z]{3}$/.test(q.natCode)&&q.natCode!=='UNK'&&q.age&&safeAge(p,feed.asOf)!=null&&Math.abs(q.age-safeAge(p,feed.asOf))<=1&&norm(p.name).split(' ').length>=2&&norm(p.name).length>=10):[];"
 new="const bootstrap=exact.length===1?exact.filter(q=>!q.dob&&v18418RoleCompatible(q.pos,p.pos,p.positionEstimated===true)&&q.natCode===p.natCode&&/^[A-Z]{3}$/.test(q.natCode)&&q.natCode!=='UNK'&&q.age&&safeAge(p,feed.asOf)!=null&&Math.abs(q.age-safeAge(p,feed.asOf))<=1&&norm(p.name).split(' ').length>=2&&norm(p.name).length>=10&&(q.clubId===x.clubId||v18418FormerClub(p,clubMap.get(q.clubId)))):[];"
 s=once(s,old,new,'legacy transfer matching')
 s=once(s,"match=bootstrap[0];method='same-club-composite';","match=bootstrap[0];method=match.clubId===x.clubId?'same-club-composite':'verified-former-club-composite';",'legacy transfer provenance')
 s=once(s,"if(t&&!scope(t))continue;considered.add(r.clubId);","if(t&&!scope(t)&&!(r.outboundFrom&&clubMap.has(r.outboundFrom)&&scope(clubMap.get(r.outboundFrom))))continue;considered.add(r.clubId);",'linked outgoing scope')
 s=once(s,"x.ext=ids(x.p,r);","x.ext=ids(x.p,r);if(r.outboundFrom)x.outboundFrom=r.outboundFrom;",'outgoing operation source')
 s=once(s,"const prior=match?adapter.getRoster(match.clubId)?.players?.[match.slot]:null;","if(x.outboundFrom&&(!match||match.clubId!==x.outboundFrom||match.clubId===x.clubId)){issue('outgoing-identity','Saída não aplicada sem identidade exata na origem.',x);continue;}\n  const prior=match?adapter.getRoster(match.clubId)?.players?.[match.slot]:null;",'only move a verified existing player')
 s=once(s,"if(!Array.isArray(r.players)||r.players.length>100)","if(r.outboundFrom!=null&&(!clubs.has(r.outboundFrom)||r.outboundFrom===r.clubId||r.status!=='partial'||r.complete===true))fail('Vinculo de saida invalido.');\n  if(!Array.isArray(r.players)||r.players.length>100)",'validate linked outgoing observations')
 # A shared day of birth alone does not indicate identity. Retain conservative
 # name similarity checks; stable and exact-name matches remain authoritative.
 s=once(s,"...gather(index.dob,[p.dob]),...gather(index.token,tokens(p)).filter", "...gather(index.dob,[p.dob]).filter(q=>q.names.some(n=>names(p).includes(n))||q.tokens.some(k=>tokens(p).includes(k))),...gather(index.token,tokens(p)).filter",'avoid false matching birthday-only')
 # Exclude identity-proven distinct players from the approximate result only.
 s=once(s,"))]);if(close.length){issue('possible-duplicate',","))]).filter(q=>!v18418DistinctVerifiedIds(x.ext,q.ext));if(close.length){issue('possible-duplicate',",'allow demonstrably distinct similar names')
 old="...names(p).map(n=>'n:'+n+'|'+p.dob),'birth:'+p.dob+'|'+p.natCode"
 if s.count(old)!=2:raise RuntimeError('18.418 expected two new-identity claim keys')
 s=s.replace(old,"...names(p).map(n=>'n:'+n+'|'+p.dob)")
 # Wikipedia and Wikidata are both established providers. Multiple language
 # Wikipedia page IDs represent distinct pages; compare IDs in one language.
 s=once(s,"if(x.ext.some(k=>!k.startsWith('wikititle:')&&match.ext.some(j=>j.split(':')[0]===k.split(':')[0]&&j!==k)))",
  "if(x.ext.some(k=>!k.startsWith('wikititle:')&&match.ext.some(j=>j.split(':')[0]===k.split(':')[0]&&(!k.startsWith('wikipedia:')||j.split(':')[1]===k.split(':')[1])&&j!==k)))",'cross-language identities')
 # Retain both linguistic wiki titles, and never replace the original OVR/skills.
 s=once(s,"after.externalIds={...(prior?.externalIds||{}),...p.externalIds};if(a!=null)","after.externalIds={...(prior?.externalIds||{}),...p.externalIds};if(prior?.externalIds?.wikidata&&p.externalIds?.wikidata===prior.externalIds.wikidata&&!after.identityKey)after.identityKey='wikidata:'+p.externalIds.wikidata;if(a!=null)",'preserve identifiers')
 # Existing adapter: replace only player reader and membership functions. The
 # coach updater and its explicit official appointment path remain untouched.
 s=between(s,'function wikiLink(href,lang){','function parseSquad(html,lang){',r"""function wikiLink(href,lang){try{
 const base='https://'+lang+'.wikipedia.org',u=new URL(href,base+'/wiki/');
 if(u.origin!==base||!u.pathname.startsWith('/wiki/')||u.hash)return '';
 const t=decodeURIComponent(u.pathname.slice(6));return /[:#]/.test(t)||/^(File|Special|Template|Category|Help):/i.test(t)?'':t.replace(/_/g,' ');
 }catch{return '';}}""",'wiki article URLs')
 s=between(s,'function parseSquad(html,lang){','const COUNTRIES=',PARSER,'parser')
 s=between(s,'function currentClub(text,t,title,entity,clubQ,asOf){','// Restrict football-biography fields',MEMBERSHIP,'membership')
 s=once(s,"const VERSION=2,TTL=24*60*60*1000,DAY=86400000;","const VERSION=3,TTL=24*60*60*1000,DAY=86400000;",'bypass stale incomplete cache')
 s=once(s," const feed={schemaVersion:1,releaseId:'wiki-'","\n"+OBSERVE+"\n const feed={schemaVersion:1,releaseId:'wiki-'",'independent roster pipeline')
 s=once(s,"const meta=await request(lang,{action:'query',titles:title,redirects:'1',prop:'pageprops|info',inprop:'url'});const page=meta.query?.pages?.[0];if(!page||page.missing||page.pageprops?.disambiguation!=null)throw Error('Pagina do clube ausente ou ambigua.');", """let meta=await request(lang,{action:'query',titles:title,redirects:'1',prop:'pageprops|info',inprop:'url'}),page=meta.query?.pages?.[0];
   if((!page||page.missing||page.pageprops?.disambiguation!=null||!page.pageprops?.wikibase_item)&&!clubEntity&&lang==='en'){
    lang='pt';title=t.name;meta=await request(lang,{action:'query',titles:title,redirects:'1',prop:'pageprops|info',inprop:'url'});page=meta.query?.pages?.[0];
   }
   if(!page||page.missing||page.pageprops?.disambiguation!=null)throw Error('Pagina do clube ausente ou ambigua.');""",'alternate club identity')
 s=once(s,"try{squad=parseSquad(html,lang);if(squad.sectionDate&&((Date.parse(asOf)-Date.parse(squad.sectionDate))>120*DAY||squad.sectionDate>asOf))throw Error('Data do elenco antiga ou futura.');}","try{squad=parseSquad(html,lang);v18418ValidDate(squad);}",'date validation')
 a=s.index("   const players=[];\n   for(const row of squad.players){",s.index('async function createFeed(options)'))
 b=s.index('   const coachObservation=',a)
 s=s[:a]+"""   let players=await v18418Observe(squad,t,title,clubEntity,lang,profiles,redirects,items,evidenceUrl);
   let rosterEvidence=evidenceUrl,rosterRevision=doc.parse.revid,rosterModified=page.touched||'',rosterLanguage=lang;
   const confirmed=rows=>rows.filter(p=>p.membership?.confirmed===true).length;
   // Portuguese teams frequently have an incomplete English page, and vice
   // versa. Fetch the verified other-language club page when needed.
   if(rosterError||!squad.complete||confirmed(players)<Math.ceil(players.length*.80)){
    try{
     const alt=await v18418AlternateRoster(t,clubEntity,lang);
     if(alt&&((!squad.complete&&alt.squad.complete&&confirmed(alt.players)>=confirmed(players))||confirmed(alt.players)>confirmed(players))){
      squad=alt.squad;players=alt.players;rosterEvidence=alt.evidenceUrl;rosterRevision=alt.pageRevision;rosterModified=alt.pageModifiedAt;rosterLanguage=alt.lang;rosterError='';
     }
    }catch(e){check(signal);feed.warnings.push({clubId:t.id,message:'Elenco no idioma alternativo: '+e.message});}
   }
"""+s[b:]
 s=once(s,"const roster={clubId:t.id,sourceId:'wikipedia',status:rosterError?'unavailable':'ok',complete:!rosterError,observedAt,players,evidenceUrl,pageRevision:doc.parse.revid,clubQid:clubQ,pageModifiedAt:page.touched||'',rosterAsOf:squad.sectionDate||null,license:LICENSE,...(rosterError?{reason:rosterError}:{})};",
 "const roster={clubId:t.id,sourceId:'wikipedia',status:rosterError?'unavailable':squad.complete&&confirmed(players)===players.length?'ok':'partial',complete:!rosterError&&!!squad.complete,observedAt,players,evidenceUrl:rosterEvidence,pageRevision:rosterRevision,clubQid:clubQ,pageModifiedAt:rosterModified,rosterAsOf:squad.sectionDate||null,license:LICENSE,...(rosterError?{reason:rosterError}:{})};",'publish roster evidence')
 s=once(s,"feed.rosters.push(roster);for(const message of squad.warnings)","""feed.rosters.push(roster);
   try{
    const departures=await v18418Departures(t,roster,rosterLanguage,clubEntity,clubs);
    for(const d of departures){
     if(!feed.clubs.some(c=>c.gameId===d.club.id))feed.clubs.push({gameId:d.club.id,name:d.club.name,country:d.club.country,linkedDestination:true});
     const existing=feed.rosters.find(r=>r.clubId===d.club.id&&r.outboundFrom===t.id);
     if(existing)existing.players.push(...d.roster.players);else feed.rosters.push(d.roster);
    }
   }catch(e){check(signal);feed.warnings.push({clubId:t.id,message:'Saídas não confirmadas: '+e.message});}
   for(const message of squad.warnings)""",'outgoing lookup and evidence')
 if not fixture:
  s=once(s,"force:S.scope==='club',wikiTitles:TITLE_CANDIDATES,natCode,cache,signal","force:S.scope==='club',wikiTitles:TITLE_CANDIDATES,natCode,cache,signal,getRoster:id=>rosterCache[id]??BundledRosters[id]",'native roster lookup for departures')
  s=once(s,"const cache=await dbRead(WIKICACHE)||{version:2,clubs:{}};","const cache=await dbRead(WIKICACHE)||{version:3,clubs:{}};",'cache new schema')
  s=once(s,"summary.checked=feed.clubs.length;summary.unavailable=feed.clubs.length-covered.size;","""const selected=feed.clubs.filter(c=>!c.linkedDestination);
  summary.checked=selected.length;summary.unavailable=selected.filter(c=>!covered.has(c.gameId)).length;
  summary.playersFound=feed.rosters.reduce((n,r)=>n+(r.players?.length||0),0);
  summary.playersConfirmed=feed.rosters.reduce((n,r)=>n+(r.players||[]).filter(p=>p.membership?.confirmed===true&&p.membership?.status==='current').length,0);
  summary.playersPending=Math.max(0,summary.playersFound-summary.playersConfirmed);
  summary.playerTransfers=playerPlan.operations.filter(x=>x.type==='transfer').length;
  summary.playerAdditions=playerPlan.operations.filter(x=>x.type==='add').length;
  summary.playerCorrections=playerPlan.operations.filter(x=>x.type==='update').length;""",'player counts')
  s=once(s,"summary.coachUnverified=feed.clubs.filter(t=>!coachPlan.coverage","summary.coachUnverified=feed.clubs.filter(t=>!t.linkedDestination&&!coachPlan.coverage",'selected coach coverage')
  s=once(s,"summary.rosterUnverified=feed.clubs.filter(t=>!playerPlan.coverage","summary.rosterUnverified=feed.clubs.filter(t=>!t.linkedDestination&&!playerPlan.coverage",'selected roster coverage')
  s=once(s,"return coach+(r.rosterUnverified?'Elenco não confirmado; base anterior preservada.':r.players?r.players+' alteração(ões) de jogadores.':'Nenhuma mudanca confirmada de jogadores.');",
  """const counts='Jogadores: '+(r.playersConfirmed||0)+' confirmados de '+(r.playersFound||0)+' encontrados. '+(r.playerTransfers||0)+' transferências, '+(r.playerAdditions||0)+' inclusões e '+(r.playerCorrections||0)+' correções.';
  return coach+(r.rosterUnverified?'Elenco não confirmado integralmente; somente vínculos comprovados foram aplicados. ':'')+counts+(r.playersPending?' '+r.playersPending+' vínculo(s) pendente(s).':'');""",'meaningful roster detail')
  s=once(s,"if(S.phase==='unconfirmed')return 'Dados incompletos; nenhuma mudança aplicada. Tente novamente.';",
  """if(S.result&&['partial','done','nochange','unconfirmed'].includes(S.phase)){const r=S.result;return (r.rosterUnverified?'Alguns elencos estão incompletos. ':'')+(r.playersConfirmed||0)+' de '+(r.playersFound||0)+' jogadores confirmados; '+(r.playerTransfers||0)+' transferências, '+(r.playerAdditions||0)+' inclusões e '+(r.playerCorrections||0)+' correções. '+(r.playersPending?'Vínculos pendentes preservados.':'');}
 if(S.phase==='unconfirmed')return 'Dados incompletos; nenhuma mudança aplicada. Tente novamente.';""",'all scopes results')
  s=once(s,"window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'1.3.0'","window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'1.4.0'",'updater version')
  s=once(s,"window.GestorFC.rosterSync={version:'1.3.0',","window.GestorFC.rosterSync={version:'1.4.0',playerRosterUpdates18418:true,",'runtime bridge')
 return s

def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 for m in ('FUTBR_CLUB_UPDATE_18400','FUTBR_DISK_FIRST_RETURN_18417','FUTBR_PERMANENT_SALE_OFFERS_18417'):
  if m not in s:raise RuntimeError('Missing '+m)
 out=patch(s);p.write_text(out,encoding='utf8')
 report={'ok':True,'version':VERSION,'sourceSha256':hashlib.sha256(out.encode()).hexdigest(),'independentPlayerRoster':True,'alternateLanguageRoster':True,'positiveMembershipOnly':True,'preservedCareerAndEditorAttributes':True,'distinctVerifiedIdentityGuard':True}
 (root/'player-roster-updates-18418-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
