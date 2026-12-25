/* FutBR Manager: pure, conservative roster reconciliation. No networking or career writes. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.FutBRRosterSyncCore=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
const PROVIDERS=new Set(['transfermarkt','apifootball','sportradar','opta','espn','wikipedia','wikidata','official','futbr']);
const POS=new Set(['GOL','ZAG','LAT','VOL','MEI','ATA']);
const clone=x=>JSON.parse(JSON.stringify(x)),fingerprint=x=>JSON.stringify(x);
const norm=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const fail=s=>{throw Error(s);};
function date(s){if(typeof s!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(s))return null;const d=new Date(s+'T12:00:00Z');return Number.isFinite(+d)&&d.toISOString().slice(0,10)===s?s:null;}
function ageAt(dob,asOf){if(!date(dob)||!date(asOf))return null;return Number(asOf.slice(0,4))-Number(dob.slice(0,4))-(asOf.slice(5)<dob.slice(5)?1:0);}
function safeAge(p,asOf){const a=ageAt(p.dob,asOf);return a!=null&&a>=14&&a<=55?a:null;}
const ts=s=>typeof s==='string'&&/^\d{4}-\d\d-\d\dT/.test(s)&&Number.isFinite(Date.parse(s));
const text=(s,n=120)=>typeof s==='string'&&s.trim().length>0&&s.length<=n&&!/[\u0000-\u001f<>]/.test(s);
const id=s=>typeof s==='string'&&/^[a-zA-Z0-9_:.\/-]{1,100}$/.test(s)&&!['__proto__','prototype','constructor'].includes(s);
function validate(feed,now=new Date()){
 if(!feed||typeof feed!=='object'||Array.isArray(feed)||feed.schemaVersion!==1)fail('Formato da atualiza\u00e7\u00e3o n\u00e3o reconhecido.');
 if(!id(feed.releaseId)||!Number.isSafeInteger(feed.revision)||feed.revision<1)fail('Identifica\u00e7\u00e3o de vers\u00e3o inv\u00e1lida.');
 if(!date(feed.asOf)||feed.asOf>now.toISOString().slice(0,10))fail('Data de refer\u00eancia inv\u00e1lida ou futura.');
 if(!ts(feed.publishedAt)||Date.parse(feed.publishedAt)>+now+300000)fail('Publica\u00e7\u00e3o com data inv\u00e1lida.');
 if(!ts(feed.expiresAt)||Date.parse(feed.expiresAt)<+now||Date.parse(feed.expiresAt)<=Date.parse(feed.publishedAt))fail('Atualiza\u00e7\u00e3o expirada. A base local foi preservada.');
 if(+now-Date.parse(feed.asOf+'T00:00:00Z')>32*86400000)fail('Fonte com mais de 31 dias de defasagem.');
 if(!Array.isArray(feed.sources)||!feed.sources.length||feed.sources.length>20)fail('Fontes ausentes.');
 const sources=new Map();for(const s of feed.sources){if(!s||!PROVIDERS.has(s.id)||!text(s.name)||!text(s.rightsReference,500)||s.authorized!==true||sources.has(s.id))fail('Fonte sem autoriza\u00e7\u00e3o registrada ou duplicada.');sources.set(s.id,s);}
 if(!Array.isArray(feed.clubs)||feed.clubs.length>1500||!Array.isArray(feed.rosters)||feed.rosters.length>4500)fail('Quantidade de clubes inv\u00e1lida.');
 const clubs=new Map();for(const c of feed.clubs){if(!c||!id(c.gameId)||!text(c.name)||!/^\w{2,8}$/.test(c.country||'')||clubs.has(c.gameId))fail('Mapeamento de clube inv\u00e1lido ou duplicado.');clubs.set(c.gameId,c);}
 let count=0;for(const r of feed.rosters){
  if(!r||!clubs.has(r.clubId)||!sources.has(r.sourceId)||!ts(r.observedAt)||Date.parse(r.observedAt)>+now+300000||Date.parse(r.observedAt)>Date.parse(feed.publishedAt)+300000)fail('Elenco sem identifica\u00e7\u00e3o de fonte, clube ou data v\u00e1lida.');
  if(!Array.isArray(r.players)||r.players.length>100)fail('Lista de jogadores inv\u00e1lida.');count+=r.players.length;if(count>60000)fail('Pacote acima do limite de jogadores.');
  if(r.complete!==true||r.status!=='ok')continue;
  for(const p of r.players){
   if(!p||!id(p.id)||!text(p.name,80))fail('Jogador sem nome ou identifica\u00e7\u00e3o v\u00e1lida.');
   if(p.dob!=null&&p.dob!==''&&!date(p.dob))fail('Nascimento inv\u00e1lido: '+p.name);
   if(p.wikiTitle!=null&&!text(p.wikiTitle,200))fail('Titulo Wikipedia invalido.');
   if(p.wikiLang!=null&&!['en','pt'].includes(p.wikiLang))fail('Idioma Wikipedia invalido.');
   if(p.wikiAliases!=null&&(!Array.isArray(p.wikiAliases)||p.wikiAliases.length>8||p.wikiAliases.some(x=>!text(x,200))))fail('Redirecionamentos Wikipedia invalidos.');
   if(p.fullName!=null&&!text(p.fullName))fail('Nome completo inv\u00e1lido.');
   if(p.aliases!=null&&(!Array.isArray(p.aliases)||p.aliases.length>8||p.aliases.some(n=>!text(n,100))))fail('Apelidos inv\u00e1lidos.');
   if(p.externalIds!=null){if(typeof p.externalIds!=='object'||Array.isArray(p.externalIds))fail('IDs externos inv\u00e1lidos.');for(const[k,v]of Object.entries(p.externalIds))if(!PROVIDERS.has(k)||!id(String(v)))fail('ID externo inv\u00e1lido.');}
   if(p.externalIds?.[r.sourceId]&&String(p.externalIds[r.sourceId])!==p.id)fail('IDs contradit\u00f3rios: '+p.name);
   for(const k of ['effectiveDate','endsAt'])if(p.membership?.[k]&&!date(p.membership[k]))fail('Data de v\u00ednculo inv\u00e1lida.');
   if(p.membership?.parentClubId&&!id(p.membership.parentClubId))fail('Clube propriet\u00e1rio inv\u00e1lido.');
   if(p.evidenceUrl){let u;try{u=new URL(p.evidenceUrl);}catch{fail('URL de evid\u00eancia inv\u00e1lida.');}if(u.protocol!=='https:'||u.username||u.password||u.href.length>500)fail('URL de evid\u00eancia n\u00e3o segura.');}
  }
 }
 return feed;
}
function names(p){return [...new Set([p.name,p.fullName,...(p.aliases||[])].filter(Boolean).map(norm).filter(Boolean))];}
function tokens(p){return [...new Set(names(p).filter(n=>n.split(' ').length>1).map(n=>n[0]+'|'+n.split(' ').at(-1)))];}
function wikiTitles(p){
 const lang=p.wikiLang||'en';const legacy=String(p.identityKey||'').startsWith('wiki:')?String(p.identityKey).slice(5):'';
 return [...new Set([p.wikiTitle,legacy,...(p.wikiAliases||[])].filter(x=>typeof x==='string'&&x.trim().length>0&&x.length<200).map(x=>'wikititle:'+lang+':'+x.replace(/_/g,' ').normalize('NFC').trim().toLowerCase()))];
}
function ids(p,r){
 const out=new Map();for(const[k,v]of Object.entries(p.externalIds||{}))if(PROVIDERS.has(k)&&v!=null&&String(v))out.set(k,String(v));
 for(const[k,v]of [['transfermarkt',p.transfermarktId],['espn',p.espnId],['apifootball',p.apiFootballId]])if(v)out.set(k,String(v));
 const m=String(p.identityKey||'').match(/^(espn|transfermarkt|apifootball|sportradar|opta|wikidata):(.+)$/);if(m)out.set(m[1],m[2]);
 // A naked legacy providerId is not globally unique. Namespace needs proven provenance.
 if(p.providerId&&/espn/i.test(String(r?.source||'')+' '+String(r?.coverage||'')))out.set('espn',String(p.providerId));
 return [...out].map(([k,v])=>k+':'+v).concat(wikiTitles(p));
}
function fictional(p,r){return p.real===false||p.fictional===true||p.supportFictional===true||p.isFictional===true||p.fallbackIdentity===true||/fictional|fallback/i.test(String(r?.coverage||''));}
function canonicalKey(p){if(p.providerId)return 'provider:'+p.providerId;if(p.identityKey)return 'identity:'+p.identityKey;return 'name:'+String(p.name||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase().replace(/\s+/g,' ');}
function add(m,k,v){if(k==null||k==='')return;const a=m.get(k)||[];a.push(v);m.set(k,a);}
const unique=a=>[...new Map(a.map(x=>[x.key,x])).values()];
function estimate(p,club,getRoster,asOf){const a=safeAge(p,asOf)||23;const ratings=(getRoster(club.id)?.players||[]).filter(x=>x.pos===p.pos).map(x=>Number(x.editorOvr)).filter(x=>Number.isFinite(x)&&x>=1).sort((a,b)=>a-b);const b=ratings.length?ratings[Math.floor(ratings.length/2)]:(Number(club.base)||60);return Math.max(35,Math.min(78,Math.round(b-6-(a<=19?5:a<=22?2:0))));}
async function buildPlan(feed,adapter,{signal,onProgress=()=>{},scope=()=>true}={}){
 validate(feed,adapter.now?new Date(adapter.now):new Date());
 const check=()=>{if(signal?.aborted)fail('Consulta cancelada. Nenhuma altera\u00e7\u00e3o aplicada.');};check();
 const clubs=adapter.clubs,clubMap=new Map(clubs.map(t=>[t.id,t])),described=new Map(feed.clubs.map(c=>[c.gameId,c]));
 const rows=[],issues=(feed.warnings||[]).map(w=>({type:'source-warning',message:w.message,clubId:w.clubId||'',sourceId:'wikipedia',name:''})),coverage=[],considered=new Set();
 const issue=(type,message,x=null)=>issues.push({type,message,name:x?.p?.name||'',clubId:x?.clubId||'',sourceId:x?.sourceId||'',playerId:x?.p?.id||''});
 for(const r of feed.rosters){
  check();const t=clubMap.get(r.clubId),d=described.get(r.clubId);if(t&&!scope(t))continue;considered.add(r.clubId);
  if(!t||t.country!==d?.country||norm(t.name)!==norm(d?.name)){issue('club','Clube n\u00e3o mapeado com seguran\u00e7a: '+(d?.name||r.clubId));coverage.push({clubId:r.clubId,status:'unmapped'});continue;}
  if(r.status!=='ok'||r.complete!==true||r.players.length<11||!r.players.some(p=>p.pos==='GOL')){issue('coverage','Elenco incompleto ou indispon\u00edvel: '+t.name);coverage.push({clubId:t.id,status:'incomplete',reason:r.reason||'Elenco incompleto',sourceId:r.sourceId,evidenceUrl:r.evidenceUrl||''});continue;}
  if(Date.parse(feed.publishedAt)-Date.parse(r.observedAt)>8*86400000){issue('stale','Consulta antiga da fonte: '+t.name);coverage.push({clubId:t.id,status:'stale'});continue;}
  if(Number(adapter.getRoster(t.id)?.futbrSync?.revision||0)>feed.revision){issue('rollback','Vers\u00e3o mais antiga que a base: '+t.name);coverage.push({clubId:t.id,status:'rollback'});continue;}
  coverage.push({clubId:t.id,status:'ok',sourceId:r.sourceId,players:r.players.length,evidenceUrl:r.evidenceUrl||'',observedAt:r.observedAt,rosterAsOf:r.rosterAsOf||null,reason:r.reason||''});
  for(const p of r.players){const x={p:{...p,externalIds:{...(p.externalIds||{}),[r.sourceId]:p.id}},clubId:t.id,sourceId:r.sourceId,observedAt:r.observedAt};x.ext=ids(x.p,r);
   if(p.membership?.confirmed!==true||p.membership.status!=='current'){issue('unconfirmed',p.reviewReason||'V\u00ednculo atual n\u00e3o confirmado.',x);continue;}
   if(p.membership.effectiveDate&&p.membership.effectiveDate>feed.asOf){issue('future','Transfer\u00eancia futura; jogador preservado.',x);continue;}
   if(!POS.has(p.pos)){issue('position','Posi\u00e7\u00e3o n\u00e3o confirmada.',x);continue;}
   rows.push(x);
  }
 }
 for(const t of clubs)if(scope(t)&&!considered.has(t.id))coverage.push({clubId:t.id,status:'not-covered'});
 // Group stable identities and exact name + birthday aliases across all input sources.
 const parent=rows.map((_,i)=>i),owner=new Map();const find=i=>{while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i];}return i;};
 for(let i=0;i<rows.length;i++){const x=rows[i],keys=[...x.ext,...(x.p.dob?names(x.p).map(n=>'name:'+n+'|'+x.p.dob):[])];for(const k of keys){if(owner.has(k))parent[find(i)]=find(owner.get(k));else owner.set(k,i);}}
 const groups=new Map();for(let i=0;i<rows.length;i++)add(groups,find(i),rows[i]);
 const canonical=[];for(const group of groups.values()){
  const destinations=new Set(group.map(x=>x.clubId)),dobs=new Set(group.map(x=>x.p.dob).filter(Boolean)),ext=[...new Set(group.flatMap(x=>x.ext))];const byProvider=new Map();for(const k of ext)if(!k.startsWith('wikititle:'))add(byProvider,k.split(':')[0],k);
  if(destinations.size>1||dobs.size>1||[...byProvider.values()].some(v=>v.length>1)){issue('source-conflict','Identidade, nascimento ou clube divergente entre registros; revisar.',group[0]);continue;}
  const rank=s=>s==='transfermarkt'?0:s==='official'?1:2;group.sort((a,b)=>rank(a.sourceId)-rank(b.sourceId)||Date.parse(b.observedAt)-Date.parse(a.observedAt));
  const x=clone(group[0]);x.ext=ext;x.sources=[...new Set(group.map(q=>q.sourceId))];x.p.externalIds=Object.assign({},...group.map(q=>q.p.externalIds));x.p.aliases=[...new Set(group.flatMap(q=>[q.p.name,...(q.p.aliases||[])]))].slice(0,8);if(!x.p.dob)x.p.dob=[...dobs][0]||'';canonical.push(x);
 }
 const wanted={ext:new Set(canonical.flatMap(x=>x.ext)),name:new Set(canonical.flatMap(x=>names(x.p))),dob:new Set(canonical.map(x=>x.p.dob).filter(Boolean)),token:new Set(canonical.flatMap(x=>tokens(x.p)))};
 const index={ext:new Map(),name:new Map(),dob:new Map(),token:new Map()};
 // Scan every club, but retain only candidate identity records. No second full world copy.
 for(let i=0;i<clubs.length;i++){check();const t=clubs[i],r=adapter.getRoster(t.id);let slot=-1;for(const p of r?.players||[]){slot++;if(!p?.name||fictional(p,r))continue;const pe=ids(p,r),pn=names(p),pt=tokens(p),pd=date(p.dob);if(!pe.some(k=>wanted.ext.has(k))&&!pn.some(k=>wanted.name.has(k))&&!(pd&&wanted.dob.has(pd))&&!pt.some(k=>wanted.token.has(k)))continue;const q={key:t.id+'#'+slot,clubId:t.id,slot,name:p.name,dob:pd||'',pos:p.pos,natCode:p.natCode||'',age:Number(p.age)||null,ext:pe,names:pn,tokens:pt};for(const k of pe)if(wanted.ext.has(k))add(index.ext,k,q);for(const k of pn)if(wanted.name.has(k))add(index.name,k,q);if(pd&&wanted.dob.has(pd))add(index.dob,pd,q);for(const k of pt)if(wanted.token.has(k))add(index.token,k,q);}
  if(i%32===0){onProgress({phase:'identity',done:i+1,total:clubs.length});await new Promise(r=>setTimeout(r,0));}
 }
 const gather=(map,keys)=>unique(keys.flatMap(k=>map.get(k)||[]));const operations=[],claimed=new Map(),newClaims=new Map();
 for(const x of canonical){
  check();const p=x.p;let candidates=gather(index.ext,x.ext),match=null,method='';
  if(candidates.length>1){issue('duplicate','Identidade j\u00e1 duplicada na base; revis\u00e3o obrigat\u00f3ria.',x);continue;}
  const exact=gather(index.name,names(p));
  if(candidates.length===1){match=candidates[0];method='stable-id';if(exact.some(q=>q.key!==match.key&&p.dob&&q.dob===p.dob)){issue('duplicate','Outro cadastro possui o mesmo nome e nascimento.',x);continue;}}
  else{
   const safe=exact.filter(q=>q.dob&&p.dob&&q.dob===p.dob&&(!q.natCode||q.natCode==='UNK'||!p.natCode||p.natCode===q.natCode));
   const bootstrap=exact.length===1?exact.filter(q=>!q.dob&&q.clubId===x.clubId&&q.pos===p.pos&&q.natCode===p.natCode&&/^[A-Z]{3}$/.test(q.natCode)&&q.natCode!=='UNK'&&q.age&&safeAge(p,feed.asOf)!=null&&Math.abs(q.age-safeAge(p,feed.asOf))<=1&&norm(p.name).split(' ').length>=2&&norm(p.name).length>=10):[];
   if(safe.length===1){match=safe[0];method='name-dob';}else if(bootstrap.length===1){match=bootstrap[0];method='same-club-composite';}
   else if(exact.length){issue('identity','Nome encontrado sem identidade inequ\u00edvoca; n\u00e3o criar outro jogador.',x);continue;}
   else{const close=unique([...gather(index.dob,[p.dob]),...gather(index.token,tokens(p)).filter(q=>(!q.natCode||q.natCode==='UNK'||q.natCode===p.natCode)&&(!q.age||Math.abs(q.age-(safeAge(p,feed.asOf)||q.age))<=2))]);if(close.length){issue('possible-duplicate','Poss\u00edvel atleta existente com outro nome; inclus\u00e3o bloqueada.',x);continue;}}
  }
  if(match){
   if(match.dob&&p.dob&&match.dob!==p.dob){issue('dob-conflict','Nascimento divergente da identidade existente.',x);continue;}
   if(x.ext.some(k=>!k.startsWith('wikititle:')&&match.ext.some(j=>j.split(':')[0]===k.split(':')[0]&&j!==k))){issue('id-conflict','IDs de uma mesma fonte n\u00e3o coincidem.',x);continue;}
   if(claimed.has(match.key)){claimed.get(match.key).blocked=true;issue('source-conflict','Mais de um registro tenta alterar a mesma identidade.',x);continue;}
   if(Number(adapter.getRoster(match.clubId)?.futbrSync?.revision||0)>feed.revision){issue('rollback','A origem j\u00e1 usa uma vers\u00e3o mais nova.',x);continue;}
  }else{
   if(safeAge(p,feed.asOf)==null||!/^[A-Z]{3}$/.test(p.natCode||'')||p.natCode==='UNK'){issue('incomplete-player','Novo jogador sem nascimento e nacionalidade completos.',x);continue;}
   const keys=[...x.ext,...names(p).map(n=>'n:'+n+'|'+p.dob),'birth:'+p.dob+'|'+p.natCode];const collisions=keys.map(k=>newClaims.get(k)).filter(Boolean);if(collisions.length){for(const o of collisions)o.blocked=true;issue('possible-duplicate','Novas identidades potencialmente repetidas; revisar antes de incluir.',x);continue;}
  }
  const prior=match?adapter.getRoster(match.clubId)?.players?.[match.slot]:null;const a=safeAge({dob:p.dob||prior?.dob},feed.asOf);if(p.dob&&a==null){issue('age','Idade fora do intervalo permitido.',x);continue;}
  const type=!match?'add':match.clubId!==x.clubId?'transfer':'update';
  const after=prior?clone(prior):{name:p.name,pos:p.pos,natCode:p.natCode,dob:p.dob,age:a,real:true,editorOvr:estimate(p,clubMap.get(x.clubId),adapter.getRoster,feed.asOf),ovrEstimated:true,positionEstimated:p.positionEstimated===true,ageEstimated:false,star:false,identityKey:x.ext[0]};
  if(p.wikiTitle){after.wikiTitle=p.wikiTitle;after.wikiLang=p.wikiLang||'en';after.wikiAliases=[...new Set([...(prior?.wikiAliases||[]),...(p.wikiAliases||[]),p.wikiTitle])].sort().slice(0,8);}
  after.externalIds={...(prior?.externalIds||{}),...p.externalIds};if(a!=null){after.dob=prior?.dob||p.dob;after.age=ageAt(after.dob,feed.asOf);after.ageEstimated=false;}if(!after.identityKey)after.identityKey=x.ext[0];
  const membership={status:'current',confirmed:true,type:['loan','permanent'].includes(p.membership.type)?p.membership.type:'unknown',clubId:x.clubId};for(const k of ['effectiveDate','parentClubId','endsAt'])if(p.membership[k])membership[k]=p.membership[k];after.realMembership=membership;
  if(!after.futbrUid)after.futbrUid=prior?.identityKey||x.ext[0];
  if(type==='update'&&fingerprint({...prior,syncProvenance:undefined})===fingerprint({...after,syncProvenance:undefined}))continue;
  after.syncProvenance={sourceIds:x.sources,sourceId:x.sourceId,playerId:p.id,evidenceUrl:p.evidenceUrl||'',profileUrl:p.profileUrl||'',wikidataUrl:p.wikidataUrl||'',profileRevision:p.profileRevision||null,license:x.sourceId==='wikipedia'?'CC BY-SA 4.0':'',observedAt:x.observedAt,releaseId:feed.releaseId,revision:feed.revision,asOf:feed.asOf,match:method||'new-verified'};
  const op={key:'op-'+operations.length,type,from:match?.clubId||null,to:x.clubId,slot:match?.slot??null,name:after.name,sourceId:x.sourceId,method:method||'new-verified',beforeAge:prior?.age??null,afterAge:after.age??null,ovr:after.editorOvr??null,estimated:!prior,before:prior?fingerprint(prior):null,after};operations.push(op);if(match)claimed.set(match.key,op);else for(const k of [...x.ext,...names(p).map(n=>'n:'+n+'|'+p.dob),'birth:'+p.dob+'|'+p.natCode])newClaims.set(k,op);
 }
 let safe=operations.filter(o=>!o.blocked),again=true;
 // Reject whole dependency groups until every remaining club still has a usable squad.
 while(again){again=false;const affected=new Map();for(const o of safe){add(affected,o.to,o);if(o.from&&o.from!==o.to)add(affected,o.from,o);}for(const[tid,ops]of affected){const initial=adapter.getRoster(tid)?.players||[],outs=ops.filter(o=>o.type==='transfer'&&o.from===tid),ins=ops.filter(o=>(o.type==='transfer'||o.type==='add')&&o.to===tid);const n=initial.length-outs.length+ins.length,g=initial.filter((p,i)=>p.pos==='GOL'&&!outs.some(o=>o.slot===i)).length+ins.filter(o=>o.after.pos==='GOL').length;if(n>60||(initial.length>=11&&n<11)||(initial.some(p=>p.pos==='GOL')&&!g)){const rejected=new Set(ops);safe=safe.filter(o=>!rejected.has(o));again=true;issue('squad-safety','Revisar altera\u00e7\u00f5es de '+clubMap.get(tid)?.name+': tamanho do elenco ou goleiro m\u00ednimo.');}}}
 const touched=[...new Set(safe.flatMap(o=>[o.from,o.to]).filter(Boolean))],before=Object.fromEntries(touched.map(id=>[id,fingerprint(adapter.getRoster(id)||null)]));onProgress({phase:'done',done:clubs.length,total:clubs.length});
 return {schemaVersion:1,releaseId:feed.releaseId,revision:feed.revision,asOf:feed.asOf,publishedAt:feed.publishedAt,expiresAt:feed.expiresAt,sources:feed.sources,attribution:feed.attribution||null,operations:safe,issues,coverage,touched,before,createdAt:new Date().toISOString(),summary:{transfers:safe.filter(o=>o.type==='transfer').length,added:safe.filter(o=>o.type==='add').length,updated:safe.filter(o=>o.type==='update').length,pending:issues.length,clubs:touched.length,covered:new Set(coverage.filter(x=>x.status==='ok').map(x=>x.clubId)).size,notCovered:coverage.filter(x=>x.status!=='ok').length}};
}
function stage(plan,adapter){
 const now=adapter.now?new Date(adapter.now):new Date();if(Date.parse(plan.expiresAt)<+now)fail('Pr\u00e9via expirada. Consulte novamente.');const changed={};
 for(const tid of plan.touched){const r=adapter.getRoster(tid)||null;if(fingerprint(r)!==plan.before[tid])fail('A base mudou depois da pr\u00e9via. Consulte novamente.');changed[tid]=r?clone(r):{players:[]};}
 for(const tid of plan.touched){const outs=new Set(plan.operations.filter(o=>o.type==='transfer'&&o.from===tid).map(o=>o.slot)),updates=new Map(plan.operations.filter(o=>o.type==='update'&&o.to===tid).map(o=>[o.slot,o])),r=changed[tid],old=r.players||[],removed=new Set(r.removedCanonicalKeys||[]);for(const i of outs){if(!old[i])fail('Origem desapareceu.');removed.add(canonicalKey(old[i]));}r.players=old.flatMap((p,i)=>outs.has(i)?[]:[updates.has(i)?clone(updates.get(i).after):p]);r.removedCanonicalKeys=[...removed];}
 for(const o of plan.operations)if(o.type==='transfer'||o.type==='add')changed[o.to].players.push(clone(o.after));
 for(const r of Object.values(changed)){r.futbrSync={authoritative:true,revision:plan.revision,releaseId:plan.releaseId,asOf:plan.asOf,appliedAt:now.toISOString()};r.fetchedAt=now.toISOString();r.status='verified-update';r.syncSource='FutBR Manager - atualiza\u00e7\u00e3o verificada';if(r.players.length>60)fail('Limite de jogadores ultrapassado.');const seen=new Set();for(const p of r.players){if(p.futbrUid){if(seen.has(p.futbrUid))fail('Identidade duplicada ap\u00f3s reconcilia\u00e7\u00e3o.');seen.add(p.futbrUid);}}}
 return changed;
}
return Object.freeze({validate,buildPlan,stage,norm,date,ageAt,ids,names,fingerprint,canonicalKey,clone});
});

/* FutBR 18.151: conservative, pure coach reconciliation. No career mutation. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory(require('./roster-sync-core.js'));else root.FutBRCoachSyncCore=factory(root.FutBRRosterSyncCore);})(typeof globalThis!=='undefined'?globalThis:this,function(C){
'use strict';
const copy=C.clone,fp=C.fingerprint,norm=C.norm;
const validText=s=>typeof s==='string'&&s.trim().length>=2&&s.length<=100&&!/[\x00-\x1f<>]/.test(s);
const stable=c=>C.ids(c,{}),names=c=>C.names(c);
const key=c=>c?.futbrUid||c?.identityKey||stable(c||{})[0]||('coach:'+norm(c?.name)+'|'+(c?.dob||'')+'|'+(c?.natCode||''));
const intersects=(a,b)=>a.some(v=>b.includes(v));
const conflict=(a,b)=>stable(a).some(k=>!k.startsWith('wikititle:')&&stable(b).some(j=>!j.startsWith('wikititle:')&&k.split(':')[0]===j.split(':')[0]&&k!==j));
function validateObservation(o,feed){
 const c=o?.coach;
 if(!c||!validText(c.name)||!c.externalIds||!stable(c).length)return false;
 if(!/^(en|pt):[1-9][0-9]*$/.test(c.externalIds.wikipedia||''))return false;
 if(!/^Q[1-9][0-9]*$/.test(c.externalIds.wikidata||''))return false;
 if(c.wikiLang&&!['en','pt'].includes(c.wikiLang))return false;
 if(c.wikiTitle&&!validText(c.wikiTitle))return false;
 if(c.aliases&&(!Array.isArray(c.aliases)||c.aliases.length>8||c.aliases.some(x=>!validText(x))))return false;
 if(c.dob&&!C.date(c.dob))return false;
 const age=C.ageAt(c.dob,feed.asOf);if(age!=null&&(age<18||age>90))return false;
 if(o.status!=='ok'||c.membership?.confirmed!==true||c.membership?.status!=='current'||c.membership?.role!=='head-coach')return false;
 if(c.membership.effectiveDate&&(!C.date(c.membership.effectiveDate)||c.membership.effectiveDate>feed.asOf))return false;
 if(c.membership.endsAt&&(!C.date(c.membership.endsAt)||c.membership.endsAt<=feed.asOf))return false;
 const observed=Date.parse(o.observedAt),published=Date.parse(feed.publishedAt);
 if(!Number.isFinite(observed)||observed>published+300000||published-observed>8*86400000)return false;
 for(const u of[c.profileUrl,c.evidenceUrl,c.wikidataUrl].filter(Boolean)){try{const x=new URL(u);if(x.protocol!=='https:'||!['en.wikipedia.org','pt.wikipedia.org','www.wikidata.org'].includes(x.hostname)||x.username||x.password)return false;}catch{return false;}}
 return true;
}
async function buildPlan(feed,adapter,{scope=()=>true,signal}={}){
 const check=()=>{if(signal?.aborted)throw new DOMException('Cancelado.','AbortError');};check();
 const cm=new Map(adapter.clubs.map(t=>[t.id,t])),fm=new Map(feed.clubs.map(t=>[t.gameId,t]));
 const operations=[],issues=[],observations=[],coverage=[];
 const issue=(type,o,message)=>issues.push({type:'coach-'+type,entity:'coach',clubId:o?.clubId||'',name:o?.coach?.name||'',message,sourceId:o?.sourceId||'wikipedia'});
 if(!Array.isArray(feed.coaches))return{operations,issues,coverage,touched:[],before:{},summary:{coaches:0,coachMoves:0,coachNew:0,coachPending:0,coachCovered:0},expiresAt:feed.expiresAt,revision:feed.revision,releaseId:feed.releaseId,asOf:feed.asOf};
 if(feed.coaches.length>1500)throw Error('Quantidade de tecnicos acima do limite.');
 for(const o of feed.coaches){check();const t=cm.get(o?.clubId),f=fm.get(o?.clubId);if(!t||!scope(t))continue;
  if(!f||f.country!==t.country||norm(f.name)!==norm(t.name)||!validateObservation(o,feed)||!(feed.sources||[]).some(x=>x.id===o.sourceId&&x.authorized===true)){
   issue('unconfirmed',o,o?.reason||'Tecnico nao confirmado; cadastro preservado.');coverage.push({clubId:t.id,status:'unconfirmed'});continue;}
  if(Number(adapter.getRoster(t.id)?.futbrSync?.revision||0)>feed.revision){issue('older',o,'Versao anterior; cadastro preservado.');continue;}
  coverage.push({clubId:t.id,status:'ok'});observations.push(o);
 }
 const entries=[];
 for(let i=0;i<adapter.clubs.length;i++){check();const t=adapter.clubs[i],r=adapter.getRoster(t.id);if(r?.coach?.name)entries.push({clubId:t.id,slot:-1,c:r.coach,active:true});for(const[cidx,c]of(r?.coachArchive||[]).entries())if(c?.name)entries.push({clubId:t.id,slot:cidx,c,active:false});if(i%64===0)await new Promise(r=>setTimeout(r,0));}
 const blocked=new Set();
 for(let i=0;i<observations.length;i++)for(let j=i+1;j<observations.length;j++){
  const a=observations[i],b=observations[j];if(a.clubId===b.clubId||intersects(stable(a.coach),stable(b.coach))||intersects(names(a.coach),names(b.coach))&&a.coach.dob&&a.coach.dob===b.coach.dob){blocked.add(a);blocked.add(b);}}
 const claimed=new Map();
 for(const o of observations){check();const p=o.coach;
  if(blocked.has(o)){issue('conflict',o,'Mais de um clube ou tecnico para a mesma identidade; preservado.');continue;}
  let exact=entries.filter(e=>intersects(stable(p),stable(e.c))),method='stable-id',match=null;
  // Archived observations of one identity are not new people. Prefer its active record.
  const active=exact.filter(e=>e.active);
  if(active.length>1){issue('duplicate',o,'Tecnico duplicado na base; alteracao bloqueada.');continue;}
  if(active.length===1)match=active[0];else if(exact.length){if(exact.some(e=>e.c.dob&&p.dob&&e.c.dob!==p.dob)){issue('identity',o,'Nascimento conflitante no arquivo.');continue;}match=exact[0];}
  const byName=entries.filter(e=>intersects(names(p),names(e.c)));
  if(!match){
   const full=norm(p.name).split(' ').length>=2&&norm(p.name).length>=9;
   const eligible=byName.filter(e=>!conflict(p,e.c)&&(!(p.dob&&e.c.dob)||p.dob===e.c.dob)&&
    ((p.dob&&e.c.dob===p.dob)||(!e.c.dob&&p.natCode!=='UNK'&&p.natCode===e.c.natCode&&(e.clubId===o.clubId&&e.active||full))));
   const unique=[...new Map(eligible.map(e=>[key(e.c),e])).values()];
   const employed=eligible.filter(e=>e.active);
   if(employed.length>1||unique.length>1){issue('duplicate',o,'Nomes coincidentes sem identidade unica.');continue;}
   if(unique.length===1){match=employed[0]||unique[0];method=p.dob&&match.c.dob?'name-dob':'name-nationality';}
   else if(byName.length){issue('identity',o,'Nome existente sem identificacao suficiente; nao criar copia.');continue;}
  }
  if(match&&(conflict(p,match.c)||p.dob&&match.c.dob&&p.dob!==match.c.dob)){issue('identity',o,'Identidade ou nascimento divergente.');continue;}
  if(match&&byName.some(e=>e.active&&e!==match&&e.c.dob===p.dob&&p.dob)){issue('duplicate',o,'Outro cadastro ativo com o mesmo nome e nascimento.');continue;}
  if(!match){
   if(C.ageAt(p.dob,feed.asOf)==null||!/^[A-Z]{3}$/.test(p.natCode||'')||p.natCode==='UNK'){issue('incomplete',o,'Novo tecnico sem nascimento e nacionalidade completos.');continue;}
   const tokens=norm(p.name).split(' ');
   const suspicious=entries.some(e=>e.c.dob===p.dob||(tokens.length>1&&norm(e.c.name).split(' ').at(-1)===tokens.at(-1)&&norm(e.c.name)[0]===tokens[0][0]&&e.c.natCode===p.natCode));
   if(suspicious){issue('possible-duplicate',o,'Possivel tecnico com nome diferente; inclusao bloqueada.');continue;}
  }
  if(match&&Number(adapter.getRoster(match.clubId)?.futbrSync?.revision||0)>feed.revision){issue('older',o,'Cadastro de origem mais recente; preservado.');continue;}
  const prior=match?.c,after=prior?copy(prior):{name:p.name,natCode:p.natCode,real:true,identityKey:'wikidata:'+p.externalIds.wikidata};
  after.real=true;delete after.generatedIdentity;
  after.externalIds={...(prior?.externalIds||{}),...p.externalIds};after.futbrUid=prior?.futbrUid||prior?.identityKey||'wikidata:'+p.externalIds.wikidata;
  after.wikiTitle=p.wikiTitle;after.wikiLang=p.wikiLang||'en';after.aliases=[...new Set([...(prior?.aliases||[]),...(p.aliases||[])])].sort().slice(0,8);
  if(p.natCode&&p.natCode!=='UNK'&&(!after.natCode||after.natCode==='UNK'||method==='stable-id'))after.natCode=p.natCode;
  if(p.dob||prior?.dob){after.dob=prior?.dob||p.dob;after.age=C.ageAt(after.dob,feed.asOf);after.ageEstimated=false;}
  after.clubId=o.clubId;after.realMembership={clubId:o.clubId,status:'current',confirmed:true,role:'head-coach',interim:p.membership.interim===true};
  if(p.membership.effectiveDate)after.realMembership.effectiveDate=p.membership.effectiveDate;
  if(prior&&match.active&&match.clubId===o.clubId&&fp({...prior,syncProvenance:undefined})===fp({...after,syncProvenance:undefined}))continue;
  after.syncProvenance={sourceId:o.sourceId,evidenceUrl:p.evidenceUrl||o.evidenceUrl||'',profileUrl:p.profileUrl||'',wikidataUrl:p.wikidataUrl||'',profileRevision:p.profileRevision||null,observedAt:o.observedAt,releaseId:feed.releaseId,revision:feed.revision,asOf:feed.asOf,license:'CC BY-SA 4.0',match:method};
  const op={entity:'coach',type:!match?'coach-add':match.active&&match.clubId!==o.clubId?'coach-transfer':'coach-update',name:after.name,from:match?.clubId||null,fromActive:match?.active||false,to:o.clubId,after,matchKey:prior?key(prior):key(after),before:prior?fp(prior):null,archiveSlot:match?.slot??null};
  if(claimed.has(op.matchKey)){claimed.get(op.matchKey).blocked=true;issue('conflict',o,'Mais de uma alteracao para a mesma pessoa.');continue;}
  operations.push(op);claimed.set(op.matchKey,op);
 }
 const safe=operations.filter(o=>!o.blocked),touched=[...new Set(safe.flatMap(o=>[o.from,o.to]).filter(Boolean))],before=Object.fromEntries(touched.map(id=>[id,fp(adapter.getRoster(id)||null)]));
 return{operations:safe,issues,coverage,touched,before,expiresAt:feed.expiresAt,revision:feed.revision,releaseId:feed.releaseId,asOf:feed.asOf,summary:{coaches:safe.length,coachMoves:safe.filter(o=>o.type==='coach-transfer').length,coachNew:safe.filter(o=>o.type==='coach-add').length,coachPending:issues.length,coachCovered:coverage.filter(x=>x.status==='ok').length}};
}
function stage(plan,adapter,changed={}){
 const now=adapter.now?new Date(adapter.now):new Date();if(Date.parse(plan.expiresAt)<+now)throw Error('Atualizacao expirada.');
 for(const id of plan.touched){if(fp(adapter.getRoster(id)||null)!==plan.before[id])throw Error('A base mudou; consulte novamente.');if(!changed[id])changed[id]=copy(adapter.getRoster(id)||{players:[]});}
 const opKeys=new Set(plan.operations.map(o=>o.matchKey));
 for(const id of plan.touched){const r=changed[id],out=plan.operations.find(o=>o.from===id&&o.fromActive&&o.to!==id),incoming=plan.operations.find(o=>o.to===id);
  // Keep replaced coaches in the initial database reserve instead of destroying their identity.
  const old=r.coach,archive=[...(r.coachArchive||[])];
  if(old&&incoming&&key(old)!==incoming.matchKey&&!opKeys.has(key(old)))archive.push({...copy(old),clubId:null,realMembership:{status:'unassigned',confirmed:false},lastClubId:id});
  r.coachArchive=[...new Map(archive.filter(c=>!opKeys.has(key(c))).map(c=>[key(c),c])).values()];
  if(out){r.coach=null;r.coachVacancy={reason:'verified-move',asOf:plan.asOf};}
 }
 for(const o of plan.operations){changed[o.to].coach=copy(o.after);delete changed[o.to].coachVacancy;}
 const seen=new Map();
 for(const t of adapter.clubs){const c=(changed[t.id]||adapter.getRoster(t.id))?.coach;if(!c)continue;const ids=stable(c);for(const k of ids){if(seen.has(k)&&opKeys.has(key(c)))throw Error('Tecnico duplicado apos atualizacao.');seen.set(k,t.id);}}
 for(const id of plan.touched){const r=changed[id];r.futbrSync={authoritative:true,revision:plan.revision,releaseId:plan.releaseId,asOf:plan.asOf,appliedAt:now.toISOString()};r.status='verified-update';r.fetchedAt=now.toISOString();}
 return changed;
}
return Object.freeze({buildPlan,stage,validateObservation,key,version:'1.0.0'});
});


/* FutBR Manager 18.151 - official Wikimedia APIs, read-only, no public proxy.
 * Normalized Wikipedia extracts: CC BY-SA 4.0. Wikidata structured data: CC0.
 * No HTML from a remote page is ever inserted in the game document.
 */
(function(root){
'use strict';
const VERSION=2,TTL=24*60*60*1000,DAY=86400000;
const API={en:'https://en.wikipedia.org/w/api.php',pt:'https://pt.wikipedia.org/w/api.php',wd:'https://www.wikidata.org/w/api.php'};
const LICENSE={name:'CC BY-SA 4.0',url:'https://creativecommons.org/licenses/by-sa/4.0/',attribution:'Wikipedia contributors; extraction and normalization by FutBR Manager. No endorsement.'};
const n=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const titleKey=s=>String(s||'').replace(/_/g,' ').normalize('NFC').trim().toLowerCase();
const clubKey=s=>n(s).replace(/\b(football|futebol|futbol|soccer|club|clube|fc|cf|sc|se|cr|afc|ac|fbpa|de|do|da)\b/g,' ').replace(/\s+/g,' ').trim();
const clean=s=>String(s||'').replace(/<!--[^]*?-->/g,'').replace(/<ref\b[^]*?<\/ref>|<ref[^>]*\/>/gi,'').replace(/\[\[([^\]|]+)\|([^\]]+)\]\]/g,'$2').replace(/\[\[([^\]]+)\]\]/g,'$1').replace(/<[^>]*>/g,' ').replace(/\{\{[^]*?\}\}/g,' ').replace(/\s+/g,' ').trim();
const abort=()=>new DOMException('Consulta cancelada.','AbortError');
function check(signal){if(signal?.aborted)throw abort();}
function delay(ms,signal){check(signal);return new Promise((resolve,reject)=>{const stop=()=>{clearTimeout(t);reject(abort());};const t=setTimeout(()=>{signal?.removeEventListener('abort',stop);resolve();},ms);signal?.addEventListener('abort',stop,{once:true});});}
const qids=(e,k)=>(e?.claims?.[k]||[]).filter(x=>x.rank!=='deprecated').map(x=>x.mainsnak?.datavalue?.value?.id).filter(Boolean);
function dobValue(e){const values=(e?.claims?.P569||[]).filter(x=>x.rank!=='deprecated').map(x=>x.mainsnak?.datavalue?.value).filter(v=>v?.precision===11&&String(v.calendarmodel).endsWith('/Q1985727')).map(v=>String(v.time).slice(1,11));return new Set(values).size===1?values[0]:'';}
function field(text,keys){for(const key of keys){const m=text.match(new RegExp('\\|\\s*'+key+'\\s*=\\s*([^\\n]*)','i'));if(m)return m[1].trim();}return '';}
function dobText(text){const f=field(text,['birth_date','data_nascimento','nascimento']);let m=f.match(/\{\{\s*(?:birth[ _]date(?:[ _]and[ _]age)?|bda|dni|dnie|data de nascimento)\s*\|([^]*?)\}\}/i);if(m){const a=m[1].split('|').map(x=>x.trim()).filter(x=>/^\d+$/.test(x));if(a.length>=3&&/^\d{4}$/.test(a[0]))return `${a[0]}-${a[1].padStart(2,'0')}-${a[2].padStart(2,'0')}`;}m=f.match(/\b(\d{4})-(\d{2})-(\d{2})\b/);return m?m[0]:'';}
function position(text,group){const s=n(clean(field(text,['position','posicao','posi\u00e7\u00e3o'])));if(/goalkeeper|goleiro|guarda redes/.test(s))return{pos:'GOL',estimated:false};if(/right back|left back|full back|wing back|lateral/.test(s))return{pos:'LAT',estimated:false};if(/centre back|center back|zagueiro|defesa central/.test(s))return{pos:'ZAG',estimated:false};if(/defensive midfielder|holding midfielder|volante|medio defensivo/.test(s))return{pos:'VOL',estimated:false};if(/striker|forward|winger|atacante|avancado|ponta/.test(s))return{pos:'ATA',estimated:false};if(/midfielder|meia|medio/.test(s))return{pos:'MEI',estimated:!(/central|attacking|ofensiv/.test(s))};return{pos:({GK:'GOL',G:'GOL',DF:'ZAG',D:'ZAG',MF:'MEI',M:'MEI',FW:'ATA',F:'ATA',GOL:'GOL',ZAG:'ZAG',LAT:'LAT',VOL:'VOL',MEI:'MEI',ATA:'ATA'})[group]||'',estimated:!['GK','G','GOL'].includes(group)};}
function wikiLink(href,lang){try{const u=new URL(href,`https://${lang}.wikipedia.org`);if(u.origin!==`https://${lang}.wikipedia.org`||!u.pathname.startsWith('/wiki/'))return '';const t=decodeURIComponent(u.pathname.slice(6));return /[:#]/.test(t)||/^(File|Special|Template|Category|Help):/i.test(t)?'':t.replace(/_/g,' ');}catch{return '';}}
function parseSquad(html,lang){
 const doc=new DOMParser().parseFromString(html,'text/html');doc.querySelectorAll('script,style,iframe,object,embed,link').forEach(x=>x.remove());
 const players=[],warnings=[],seen=new Set();let active=false,found=false,sectionDate='',currentLevel=9,rosterText='';
 for(const el of doc.querySelectorAll('h2,h3,h4,h5,table,p,div.hatnote')){
  if(/^H[2345]$/.test(el.tagName)){
   const s=n(el.textContent.replace(/\[edit\]|\[editar\]/g,'')),level=Number(el.tagName[1]);
   if(/out on loan|loaned out|emprestados|cedidos|reserves|youth|under 2|under 1|former|notable|women|feminino|honours|records|staff|management|manager|season|statistics|retired|academy|tecnica|comissao/.test(s)){active=false;continue;}
   if(/^(current squad|first team squad|first team|senior squad|professional squad|squad|players|elenco|elenco atual|plantel|plantel atual|jogadores|equipa principal)$/.test(s)){active=true;found=true;currentLevel=level;continue;}
   if(level<=currentLevel)active=false;continue;
  }
  if(!active)continue;
  if(el.tagName!=='TABLE'){
   const txt=el.textContent.trim();if(txt.length<600)rosterText+=' '+txt;
   const d=el.querySelector('.asofdate,.bday,time[datetime]');if(d){const m=(d.getAttribute('datetime')||d.textContent).match(/\d{4}-\d{2}-\d{2}/);if(m)sectionDate=m[0];}
   continue;
  }
  for(const tr of el.querySelectorAll('tr')){
   if(tr.closest('table')!==el)continue;const cells=[...tr.children].filter(x=>x.tagName==='TD');if(cells.length<3)continue;
   const txt=c=>{const z=c.cloneNode(true);z.querySelectorAll('.sortkey,.reference,sup,[style*="display:none"],[style*="display: none"]').forEach(x=>x.remove());return z.textContent.trim().toUpperCase().replace(/[^A-Z]/g,'');};
   const pi=cells.findIndex(c=>/^(GK|DF|MF|FW|G|D|M|F|GOL|ZAG|LAT|VOL|MEI|ATA)$/.test(txt(c)));if(pi<0)continue;
   const national=cells[pi+1],nameCell=cells[pi+2];if(!national||!nameCell)continue;
   const link=[...nameCell.querySelectorAll('a[href]')].find(a=>wikiLink(a.getAttribute('href'),lang));
   const title=link?wikiLink(link.getAttribute('href'),lang):'';const name=(link?.textContent||nameCell.textContent).replace(/\[[^\]]*\]/g,'').replace(/\([^)]*\)/g,'').trim();
   if(!title||name.length<2||name.length>80){warnings.push('Linha sem pagina individual: '+name.slice(0,80));continue;}
   if(seen.has(titleKey(title))){warnings.push('Identidade repetida na tabela: '+name);continue;}seen.add(titleKey(title));
   const nation=[national.textContent,...[...national.querySelectorAll('[title],img')].flatMap(a=>[a.getAttribute('title'),a.getAttribute('alt')])].filter(Boolean).map(x=>x.replace(/^Flag of /i,'').trim());
   players.push({name,title,group:txt(cells[pi]),nation,loan:/on loan from|emprestado (?:pelo|por)|cedido (?:pelo|por)/i.test(nameCell.textContent)});
  }
 }
 if(!found||players.length<11||players.length>60||!players.some(p=>['GK','G','GOL'].includes(p.group)))throw Error('Elenco principal nao reconhecido com seguranca.');
 // Explicit old roster dates are meaningful; a recent page edit alone is not.
 if(!sectionDate){const m=rosterText.match(/(?:As of|Updated(?: to)?|Atualizado em)\s*(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})/i);if(m){const months='january february march april may june july august september october november december'.split(' ');sectionDate=`${m[3]}-${String(months.indexOf(m[2].toLowerCase())+1).padStart(2,'0')}-${m[1].padStart(2,'0')}`;}}
 return{players,warnings,sectionDate};
}
const COUNTRIES={bra:['Q155'],eng:['Q145','Q21','Q25'],esp:['Q29'],ita:['Q38'],ger:['Q183'],fra:['Q142','Q235'],por:['Q45'],ned:['Q55'],arg:['Q414'],tur:['Q43'],usa:['Q30','Q16'],mex:['Q96'],ksa:['Q851']};
function validateClub(entity,t){
 if(!entity||!entity.id)throw Error('Clube sem identidade Wikidata.');
 if(t.wikidataId&&/^Q\d+$/.test(t.wikidataId)&&entity.id!==t.wikidataId)throw Error('Identidade do clube divergente do cadastro.');
 const desc=Object.values(entity.descriptions||{}).map(x=>x.value).join(' ');
 if(!qids(entity,'P641').includes('Q2736')&&!qids(entity,'P31').some(x=>['Q476028','Q15944511','Q847017','Q7210356'].includes(x))&&!/football|soccer|futebol|futbol/i.test(desc))throw Error('A pagina encontrada nao confirma um clube de futebol.');
 const country=qids(entity,'P17');if(COUNTRIES[t.country]&&(!country.length||!country.some(x=>COUNTRIES[t.country].includes(x))))throw Error('Pais do clube nao confirmado: revisao do mapeamento necessaria.');
}
function currentClub(text,t,title,entity,clubQ,asOf){
 const f=field(text,['currentclub','clubeatual','clube_atual','clube atual']);
 if(f){const links=[...f.matchAll(/\[\[([^\]|]+)(?:\|[^\]]+)?\]\]/g)].map(x=>x[1]);const options=links.length?links:[clean(f)];const keys=new Set([title,t.name,...(t.aliases||[])].map(clubKey));return options.some(x=>keys.has(clubKey(x)))?'confirmed':'conflict';}
 // A Wikidata membership without an end date is not, on its own, proof of a current club.
 return 'unknown';
}

// Restrict football-biography fields to the first infobox, respecting nested templates.
function infoboxFields(text){
 const start=text.search(/\{\{\s*(?:Infobox football biography|Info\/Futebolista|Info\/Treinador|Infobox football manager)\b/i);if(start<0)return {};
 const fields={};let depth=0,link=0,part='',begun=false;
 const store=()=>{const m=part.match(/^\s*([^=\n]+)\s*=([^]*)$/);if(m){const k=n(m[1]).replace(/ /g,''),v=m[2].trim();fields[k]=fields[k]&&fields[k]!==v?'':v;}part='';};
 for(let i=start;i<text.length;i++){const c=text.slice(i,i+2);
  if(c==='{{'){depth++;if(begun)part+=c;i++;continue;}
  if(c==='}}'){depth--;if(depth===0){store();break;}if(begun)part+=c;i++;continue;}
  if(c==='[['){link++;if(begun)part+=c;i++;continue;}if(c===']]'){link=Math.max(0,link-1);if(begun)part+=c;i++;continue;}
  if(text[i]==='|'&&depth===1&&!link){if(begun)store();begun=true;continue;}if(begun)part+=text[i];
 }
 return fields;
}
function coachCandidate(html,lang){
 const doc=new DOMParser().parseFromString(html,'text/html'),box=doc.querySelector('table.infobox');if(!box)return null;
 const candidates=[];
 for(const row of box.querySelectorAll('tr')){if(row.closest('table')!==box)continue;const label=row.querySelector('th'),cell=row.querySelector('td');if(!label||!cell)continue;
  const header=n(label.textContent.replace(/\[[^\]]*\]/g,''));if(!/^(manager|head coach|headcoach|coach|tecnico|treinador|treinador a|treinador principal|tecnico principal)$/.test(header))continue;
  const c=cell.cloneNode(true);c.querySelectorAll('sup,.reference,del,s,script,style').forEach(x=>x.remove());
  const links=[...c.querySelectorAll('a[href]')].map(a=>({title:wikiLink(a.getAttribute('href'),lang),name:a.textContent.trim()})).filter(x=>x.title&&x.name.length>=2);
  const unique=[...new Map(links.map(x=>[titleKey(x.title),x])).values()];
  if(unique.length!==1)return null;const item=unique[0];if(/assistant|auxiliar|president|director|diretor/i.test(c.textContent))return null;
  candidates.push({...item,interim:/interim|caretaker|interino|provisorio/i.test(n(c.textContent))});
 }
 return candidates.length===1?candidates[0]:null;
}
function managerCurrent(text,t,title,asOf){
 const f=infoboxFields(text),cf=f.currentclub||f.clubeatual||f.equipeatual||'',keys=new Set([title,t.name,...(t.aliases||[])].map(clubKey));
 const matches=v=>{const links=[...String(v).matchAll(/\[\[([^\]|]+)(?:\|[^\]]+)?\]\]/g)].map(x=>x[1]);return(links.length?links:[clean(v).replace(/\([^)]*\)/g,'')]).some(x=>keys.has(clubKey(x)));};
 let open=[],future=false,uncertain=false,endedHere=false;
 for(const[k,value]of Object.entries(f)){const m=k.match(/^(?:managerclubs|clubescomotreinador|clubestreinador|treinadorclubes)(\d+)$/);if(!m)continue;
  const y=f['manageryears'+m[1]]||f['anoscomotreinador'+m[1]]||f['anostreinador'+m[1]]||f['treinadoranos'+m[1]]||'';
  const years=clean(y).replace(/[\u2010-\u2015\u2212]/g,'-').trim();
  const active=years.match(/^(\d{4})\s*-\s*(present|current|atual|atualidade|presente)?\s*$/i);
  if(active){if(Number(active[1])>Number(asOf.slice(0,4))){if(matches(value))future=true;continue;}open.push({value,year:active[1]});}
  else if(matches(value)&&/^\d{4}\s*-\s*\d{4}$/.test(years))endedHere=true;
  else if(matches(value)&&(!years||!/\d{4}\s*-\s*\d{4}/.test(years)))uncertain=true;
 }
 if(future)return{status:'future'};
 if(open.length>1)return{status:'conflict'};
 if(open.length&&(!matches(open[0].value)||cf&&!matches(cf)))return{status:'conflict'};
 const role=/\b(manager|head coach|coach|tecnico|treinador|caretaker|interim|interino)\b/.test(n(clean(cf)));
 if(open.length===1&&matches(open[0].value))return{status:'confirmed',interim:/interim|caretaker|interino/.test(n(open[0].value+' '+cf))};
 if(cf&&role&&endedHere)return{status:'conflict'};
 if(cf&&role&&!uncertain)return{status:matches(cf)?'confirmed':'conflict',interim:/interim|caretaker|interino/.test(n(cf))};
 return{status:'unknown'};
}
async function createFeed(options){
 const {clubs,signal,onProgress=()=>{},wikiTitles={},natCode=()=> 'UNK',cache={version:VERSION,clubs:{}},saveCache=async()=>{},fetchImpl=root.fetch.bind(root)}=options;
 const now=options.now?new Date(options.now):new Date(),asOf=now.toISOString().slice(0,10),batch=clubs.filter(options.scope||(()=>true));
 if(!batch.length)throw Error('Nenhum clube selecionado.');if(batch.length>1500)throw Error('Selecione uma associacao ou as grandes ligas para limitar a consulta.');
 let lastRequest=0,failures=0;const entityCache=new Map();const store=cache.version===VERSION&&cache.clubs&&typeof cache.clubs==='object'?cache:{version:VERSION,clubs:{}};
 async function request(site,params){
  check(signal);const url=new URL(API[site]);url.search=new URLSearchParams({format:'json',formatversion:'2',origin:'*',maxlag:'5',...params}).toString();
  for(let attempt=0;attempt<3;attempt++){
   await delay(Math.max(0,300-(Date.now()-lastRequest)),signal);lastRequest=Date.now();const ctrl=new AbortController(),stop=()=>ctrl.abort(),timer=setTimeout(stop,20000);signal?.addEventListener('abort',stop,{once:true});
   let wait=0;
   try{
    const r=await fetchImpl(url.href,{signal:ctrl.signal,credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',headers:{'Api-User-Agent':'FutBRManager/18.151 (https://futbrmanager.com.br; roster updater)'}});
    if(r.status===429||r.status===503){const h=r.headers.get('Retry-After'),seconds=Number(h),stamp=Date.parse(h||'');wait=h?(Number.isFinite(seconds)?seconds*1000:Math.max(0,stamp-Date.now())):1500*2**attempt;if(!Number.isFinite(wait))wait=3000;if(wait>60000||attempt===2)throw Error('Wikimedia temporariamente ocupada. Tente novamente mais tarde.');await r.body?.cancel();}
    else{
     if(!r.ok)throw Error('Wikimedia HTTP '+r.status);if(Number(r.headers.get('Content-Length')||0)>8*1024*1024)throw Error('Resposta acima do limite seguro.');
     const reader=r.body?.getReader();let raw='',size=0;if(reader){const dec=new TextDecoder();for(;;){const z=await reader.read();if(z.done)break;size+=z.value.byteLength;if(size>8*1024*1024){await reader.cancel();throw Error('Resposta acima do limite seguro.');}raw+=dec.decode(z.value,{stream:true});}raw+=dec.decode();}else raw=await r.text();
     const j=JSON.parse(raw);if(j.error?.code==='maxlag'||j.error?.code==='ratelimited'){if(attempt===2)throw Error('Wikimedia ocupada; consulta adiada.');wait=1500*2**attempt;}else if(j.error)throw Error('Wikimedia: '+String(j.error.code).slice(0,60));else return j;
    }
   }catch(e){check(signal);if(e.name==='AbortError')throw Error('Tempo limite ao consultar Wikimedia.');throw e;}
   finally{clearTimeout(timer);signal?.removeEventListener('abort',stop);}if(wait)await delay(wait,signal);
  }
 }
 async function entities(ids){const missing=[...new Set(ids)].filter(x=>!entityCache.has(x));for(let i=0;i<missing.length;i+=40){const j=await request('wd',{action:'wbgetentities',ids:missing.slice(i,i+40).join('|'),props:'claims|labels|aliases|descriptions|sitelinks',languages:'en|pt',sitefilter:'enwiki|ptwiki',redirects:'yes'});for(const[k,v]of Object.entries(j.entities||{}))entityCache.set(k,v);}return Object.fromEntries(ids.map(id=>[id,entityCache.get(id)]));}
 const feed={schemaVersion:1,releaseId:'wiki-'+now.getTime(),revision:now.getTime(),asOf,publishedAt:now.toISOString(),expiresAt:new Date(+now+7*DAY).toISOString(),sources:[{id:'wikipedia',name:'Wikipedia / APIs Wikimedia',authorized:true,rightsReference:'CC BY-SA 4.0; attribution and normalized extracts included',license:LICENSE},{id:'wikidata',name:'Wikidata',authorized:true,rightsReference:'CC0 1.0 - Wikidata structured data'}],clubs:batch.map(t=>({gameId:t.id,name:t.name,country:t.country})),rosters:[],coaches:[],warnings:[],attribution:LICENSE};
 for(let i=0;i<batch.length;i++){
  check(signal);const t=batch[i],inputTitle=wikiTitles[t.id]||t.wikiTitle||t.name,cacheKey=t.id+'|'+inputTitle+'|'+(t.wikidataId||'');onProgress({phase:'wiki',done:i,total:batch.length,club:t.name,message:'Consultando '+t.name+' ('+(i+1)+'/'+batch.length+')'});
  const c=store.clubs[cacheKey];if(c&&+now-Date.parse(c.fetchedAt)<TTL&&+now>=Date.parse(c.fetchedAt)&&(c.roster?.status==='ok'||c.coach?.status==='ok')){feed.rosters.push(JSON.parse(JSON.stringify(c.roster)));if(c.coach)feed.coaches.push(JSON.parse(JSON.stringify(c.coach)));continue;}
  try{
   let lang='en',title=inputTitle,clubEntity;
   if(/^Q\d+$/.test(t.wikidataId||'')){const ent=await entities([t.wikidataId]);clubEntity=ent[t.wikidataId];validateClub(clubEntity,t);title=clubEntity.sitelinks?.enwiki?.title||clubEntity.sitelinks?.ptwiki?.title;if(!title)throw Error('Clube sem pagina em ingles ou portugues.');lang=clubEntity.sitelinks?.enwiki?'en':'pt';}
   const meta=await request(lang,{action:'query',titles:title,redirects:'1',prop:'pageprops|info',inprop:'url'});const page=meta.query?.pages?.[0];if(!page||page.missing||page.pageprops?.disambiguation!=null)throw Error('Pagina do clube ausente ou ambigua.');title=page.title;const clubQ=page.pageprops?.wikibase_item;if(!clubQ)throw Error('Pagina do clube sem identidade Wikidata.');
   if(!clubEntity)clubEntity=(await entities([clubQ]))[clubQ];validateClub(clubEntity,t);
   const doc=await request(lang,{action:'parse',pageid:String(page.pageid),prop:'text|revid',disableeditsection:'1',disablelimitreport:'1'});if(!doc.parse?.revid)throw Error('Pagina sem identificacao da revisao.');
   const html=doc.parse.text?.['*']||doc.parse.text,observedAt=new Date().toISOString(),evidenceUrl=`https://${lang}.wikipedia.org/w/index.php?oldid=${doc.parse.revid}`;
   const candidate=coachCandidate(html,lang);let squad,rosterError='';
   try{squad=parseSquad(html,lang);if(squad.sectionDate&&((Date.parse(asOf)-Date.parse(squad.sectionDate))>120*DAY||squad.sectionDate>asOf))throw Error('Data do elenco antiga ou futura.');}
   catch(e){squad={players:[],warnings:[],sectionDate:''};rosterError=e.message;}
   const people=[...squad.players,...(candidate?[candidate]:[])];
   const profiles=new Map(),redirects=new Map(),items={};
   for(let k=0;k<people.length;k+=20){
    const j=await request(lang,{action:'query',titles:people.slice(k,k+20).map(p=>p.title).join('|'),redirects:'1',prop:'pageprops|revisions',rvslots:'main',rvprop:'content|ids|timestamp'});
    for(const x of [...(j.query?.normalized||[]),...(j.query?.redirects||[])])redirects.set(titleKey(x.from),titleKey(x.to));
    for(const p of j.query?.pages||[])if(!p.missing&&p.pageprops?.disambiguation==null)profiles.set(titleKey(p.title),p);
   }
   const profileIds=[...new Set([...profiles.values()].map(p=>p.pageprops?.wikibase_item).filter(x=>/^Q\d+$/.test(x||'')))];
   try{Object.assign(items,await entities(profileIds));}catch(e){check(signal);feed.warnings.push({clubId:t.id,message:'Complemento Wikidata indisponivel. Nascimentos ausentes permanecem pendentes.'});}
   const players=[];
   for(const row of squad.players){
    let key=titleKey(row.title);for(let h=0;h<6&&redirects.has(key);h++)key=redirects.get(key);const p=profiles.get(key),entity=items[p?.pageprops?.wikibase_item],rev=p?.revisions?.[0],text=rev?.slots?.main?.content||rev?.slots?.main?.['*']||'',bad=[];
    if(!p||!rev?.revid){players.push({id:'missing-'+players.length,name:row.name,pos:position('',row.group).pos,membership:{confirmed:false,status:'unknown'},reviewReason:'Pagina individual ausente ou ambigua.'});continue;}
    const d1=dobText(text),d2=dobValue(entity);let dob=d1||d2;if(d1&&d2&&d1!==d2){bad.push('Nascimento divergente entre Wikipedia e Wikidata.');dob='';}
    if(dob&&!root.FutBRRosterSyncCore.date(dob)){bad.push('Data de nascimento invalida.');dob='';}
    const membership=currentClub(text,t,title,entity,clubQ,asOf);if(membership!=='confirmed')bad.push(membership==='conflict'?'Clube da ficha individual diverge do elenco.':'Ficha individual sem clube atual confirmado.');
    let nat='UNK';for(const x of row.nation){const a=natCode(x);if(a&&a!=='UNK'){nat=a;break;}}
    const pos=position(text,row.group),aliases=[...new Set([clean(field(text,['fullname','full_name','nomecompleto','nome_completo'])),...(entity?.aliases?.en||[]).map(x=>x.value),...(entity?.aliases?.pt||[]).map(x=>x.value)].filter(x=>x.length>1&&x.length<100&&!/[<>|{}]/.test(x)))].slice(0,8);
    players.push({id:lang+':'+p.pageid,name:row.name,aliases,dob,natCode:nat,pos:pos.pos,positionEstimated:pos.estimated,wikiTitle:p.title,wikiLang:lang,wikiAliases:[...new Set([row.title,p.title])],externalIds:{wikipedia:lang+':'+p.pageid,...(entity?.id?{wikidata:entity.id}:{})},membership:{confirmed:bad.length===0,status:bad.length?'unknown':'current',type:row.loan?'loan':'unknown'},evidenceUrl,profileUrl:`https://${lang}.wikipedia.org/w/index.php?oldid=${rev.revid}`,wikidataUrl:entity?.id?'https://www.wikidata.org/wiki/'+entity.id:'',profileRevision:rev.revid,profileModifiedAt:rev.timestamp||'',wikidataRevision:entity?.lastrevid||null,reviewReason:bad.join(' ')});
   }
   const coachObservation={clubId:t.id,sourceId:'wikipedia',status:'unconfirmed',observedAt,evidenceUrl,reason:'Tecnico atual nao confirmado.'};
   if(candidate){
    try{
     let key=titleKey(candidate.title);for(let h=0;h<6&&redirects.has(key);h++)key=redirects.get(key);
     const p=profiles.get(key),entity=items[p?.pageprops?.wikibase_item],rev=p?.revisions?.[0],text=rev?.slots?.main?.content||rev?.slots?.main?.['*']||'';
     if(!p||!rev?.revid||!entity?.id)throw Error('Ficha individual do tecnico incompleta.');
     if(!qids(entity,'P31').includes('Q5'))throw Error('Identidade pessoal do tecnico nao confirmada.');
     const clubAliases=[...(t.aliases||[]),...Object.values(clubEntity.labels||{}).map(x=>x.value),...Object.values(clubEntity.sitelinks||{}).map(x=>x.title)];
     const membership=managerCurrent(text,{...t,aliases:clubAliases},title,asOf);if(membership.status!=='confirmed')throw Error('Vinculo do tecnico nao confirmado na ficha individual.');
     const d1=dobText(text),d2=dobValue(entity);if(d1&&d2&&d1!==d2)throw Error('Nascimento do tecnico divergente.');const dob=d1||d2;
     if(dob&&!root.FutBRRosterSyncCore.date(dob))throw Error('Nascimento do tecnico invalido.');
     const countries=await entities(qids(entity,'P27'));let nat='UNK';
     for(const country of Object.values(countries)){for(const label of Object.values(country?.labels||{})){const code=natCode(label.value);if(code&&code!=='UNK'){nat=code;break;}}if(nat!=='UNK')break;}
     const fields=infoboxFields(text),aliases=[...new Set([clean(fields.fullname||fields.nomecompleto||''),...(entity.aliases?.en||[]).map(x=>x.value),...(entity.aliases?.pt||[]).map(x=>x.value)].filter(x=>x.length>1&&x.length<=100&&!/[<>|{}]/.test(x)))].slice(0,8);
     coachObservation.status='ok';delete coachObservation.reason;
     coachObservation.coach={name:candidate.name,aliases,dob,natCode:nat,wikiTitle:p.title,wikiLang:lang,externalIds:{wikipedia:lang+':'+p.pageid,wikidata:entity.id},membership:{confirmed:true,status:'current',role:'head-coach',interim:candidate.interim||membership.interim===true},evidenceUrl,profileUrl:`https://${lang}.wikipedia.org/w/index.php?oldid=${rev.revid}`,wikidataUrl:'https://www.wikidata.org/wiki/'+entity.id,profileRevision:rev.revid};
    }catch(e){check(signal);coachObservation.reason=e.message;}
   }
   feed.coaches.push(coachObservation);
   const roster={clubId:t.id,sourceId:'wikipedia',status:rosterError?'unavailable':'ok',complete:!rosterError,observedAt,players,evidenceUrl,pageRevision:doc.parse.revid,clubQid:clubQ,pageModifiedAt:page.touched||'',rosterAsOf:squad.sectionDate||null,license:LICENSE,...(rosterError?{reason:rosterError}:{})};
   feed.rosters.push(roster);for(const message of squad.warnings)feed.warnings.push({clubId:t.id,message});store.clubs[cacheKey]={fetchedAt:observedAt,roster,coach:coachObservation};failures=0;
   // Bounded cache: no remote HTML, only normalized observations, at most 500 clubs.
   const keys=Object.keys(store.clubs);if(keys.length>500)keys.sort((a,b)=>Date.parse(store.clubs[a].fetchedAt)-Date.parse(store.clubs[b].fetchedAt)).slice(0,keys.length-500).forEach(k=>delete store.clubs[k]);
   try{await saveCache(store);}catch{feed.warnings.push({clubId:t.id,message:'Cache nao salvo; nenhum elenco do jogo foi alterado.'});}
  }catch(e){check(signal);if(!feed.coaches.some(x=>x.clubId===t.id))feed.coaches.push({clubId:t.id,sourceId:'wikipedia',status:'unconfirmed',observedAt:new Date().toISOString(),reason:e.message});feed.rosters.push({clubId:t.id,sourceId:'wikipedia',status:'unavailable',complete:false,observedAt:new Date().toISOString(),players:[],reason:e.message});failures++;if(failures>=5&&/fetch|network|HTTP (403|429|5)|ocupada|Tempo limite/i.test(e.message)){feed.warnings.push({message:'Consulta interrompida apos falhas consecutivas da fonte.'});break;}}
 }
 check(signal);feed.publishedAt=new Date().toISOString();feed.expiresAt=new Date(Date.now()+7*DAY).toISOString();onProgress({phase:'wiki-done',done:feed.rosters.length,total:batch.length,message:'Coleta concluida; verificando identidades.'});return root.FutBRRosterSyncCore.validate(feed);
}
root.FutBRWikimedia=Object.freeze({createFeed,coachCandidate,managerCurrent,infoboxFields,parseSquad,dobText,dobValue,position,validateClub,currentClub,version:VERSION,license:LICENSE,titleKey,clubKey});
})(typeof globalThis!=='undefined'?globalThis:this);


