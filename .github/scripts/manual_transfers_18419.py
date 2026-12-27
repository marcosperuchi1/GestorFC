"""18.419: safe manual base transfers and authorized incremental file feeds.
No career data or game rating model is modified. Integrate into the existing
exclusive-lock + atomic override and undo path, not a new storage system.
"""
from pathlib import Path
import json,hashlib,sys
VERSION='18.419.0'
CORE_MARK='FUTBR_MANUAL_TRANSFERS_18419_CORE'
UI_MARK='FUTBR_MANUAL_TRANSFERS_18419_UI'
CORE=r"""
/* FUTBR_MANUAL_TRANSFERS_18419_CORE */
const v18419Id=()=>typeof crypto.randomUUID==='function'?crypto.randomUUID():Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('');
function v18419SamePlayer(a,b,ar,br){
 if(a.futbrUid&&a.futbrUid===b.futbrUid)return true;
 const ae=ids(a,ar),be=ids(b,br);
 if(ae.some(x=>be.includes(x)))return true;
 const sameName=names(a).some(n=>names(b).includes(n));
 if(!sameName)return false;
 if(v18418DistinctVerifiedIds(ae,be))return false;
 return !date(a.dob)||!date(b.dob)||a.dob===b.dob;
}
function manualTransferPlan(adapter,from,to,slot,expected,now=new Date()){
 const clubs=new Map(adapter.clubs.map(c=>[c.id,c]));
 if(!clubs.has(from)||!clubs.has(to)||from===to)fail('Selecione dois clubes ativos e diferentes.');
 const origin=adapter.getRoster(from),dest=adapter.getRoster(to);
 if(!Array.isArray(origin?.players)||!Number.isInteger(slot)||slot<0||slot>=origin.players.length)fail('O jogador não está mais neste elenco.');
 const p=origin.players[slot];
 if(fingerprint(p)!==expected)fail('O jogador mudou. Reabra a lista antes de transferir.');
 const dr=dest||{players:[]};
 if(!Array.isArray(dr.players))fail('Elenco de destino inválido.');
 if(dr.players.length>=60)fail('Elenco de destino cheio (60 jogadores).');
 if(dr.players.some(q=>v18419SamePlayer(p,q,origin,dr)))fail('O jogador já está cadastrado no clube de destino.');
 if(origin.players.length<=11)fail('Mantenha pelo menos 11 jogadores no clube de origem.');
 if(p.pos==='GOL'&&origin.players.filter(q=>q.pos==='GOL').length===1)fail('O clube de origem precisa manter um goleiro.');
 const at=now.toISOString(),releaseId='manual-'+v18419Id(),revision=Math.max(+now,Number(origin.futbrSync?.revision||0)+1,Number(dr.futbrSync?.revision||0)+1);
 const after=clone(p);
 if(Object.hasOwn(after,'clubId'))after.clubId=to;
 after.realMembership={status:'current',confirmed:false,type:'manual',clubId:to,effectiveDate:at.slice(0,10)};
 after.futbrManualTransfer={from,to,at,date:at.slice(0,10)};
 const plan={schemaVersion:1,releaseId,revision,asOf:at.slice(0,10),expiresAt:new Date(+now+86400000).toISOString(),touched:[from,to],before:{[from]:fingerprint(origin),[to]:fingerprint(dest||null)},operations:[{type:'transfer',from,to,slot,after,name:p.name,before:fingerprint(p),method:'manual'}]};
 const changed=stage(plan,{...adapter,now:at});
 for(const r of Object.values(changed)){r.status='manual-transfer';r.syncSource='Transferência manual FutBR Manager';r.futbrSync={...r.futbrSync,manual:true};}
 // A player returning to an earlier club must not retain its old removal mark.
 const key=canonicalKey(p);
 changed[to].removedCanonicalKeys=(changed[to].removedCanonicalKeys||[]).filter(k=>k!==key);
 return {plan,changed};
}
function importedTransferFeed(input,clubs,now=new Date()){
 if(!input||input.schemaVersion!==1||!Array.isArray(input.sources)||!input.sources.length||!Array.isArray(input.transfers)||!input.transfers.length||input.transfers.length>10000)fail('Arquivo de movimentações inválido.');
 const at=now.toISOString(),today=at.slice(0,10),clubMap=new Map(clubs.map(c=>[c.id,c])),sources=new Map();
 for(const s of input.sources){
  if(!s||s.authorized!==true||!PROVIDERS.has(s.id)||!text(s.name)||!text(s.rightsReference,500)||sources.has(s.id))fail('Fonte sem autorização ou referência de licença.');
  sources.set(s.id,{id:s.id,name:s.name,authorized:true,rightsReference:s.rightsReference});
 }
 const latest=new Map(),eventIds=new Map();
 for(const x of input.transfers){
  if(!x||!id(x.id)||!sources.has(x.sourceId)||x.confirmed!==true||!date(x.date)||x.date>today||+now-Date.parse(x.date+'T00:00:00Z')>366*86400000)fail('Movimentação sem confirmação, fonte ou data válida.');
  if(!clubMap.has(x.fromClubId)||!clubMap.has(x.toClubId)||x.fromClubId===x.toClubId)fail('Clube de origem ou destino inválido: '+String(x.id));
  if(!x.player||!id(x.player.id)||!text(x.player.name,80)||!date(x.player.dob)||!POS.has(x.player.pos)||!/^[A-Z]{3}$/.test(x.player.natCode)||x.player.natCode==='UNK')fail('Identidade do atleta incompleta: '+String(x.id));
  if(!text(x.evidenceUrl,500))fail('Informe evidência para cada transferência.');
  const u=new URL(x.evidenceUrl);if(u.protocol!=='https:'||u.username||u.password)fail('Evidência deve usar HTTPS.');
  if(!['permanent','loan','return'].includes(x.type))fail('Tipo de movimentação inválido: '+String(x.id));
  const ekey=x.sourceId+':'+x.id,serialized=fingerprint(x);
  if(eventIds.has(ekey)){if(eventIds.get(ekey)!==serialized)fail('Movimentações conflitantes com o mesmo ID.');continue;}
  eventIds.set(ekey,serialized);
  const stable=x.player.externalIds?.wikidata;
  const key=/^Q[1-9]\d*$/.test(String(stable||''))?'wikidata:'+stable:x.sourceId+':'+x.player.id;
  const old=latest.get(key);
  if(old&&old.date===x.date&&(old.toClubId!==x.toClubId||old.fromClubId!==x.fromClubId))fail('Movimentações conflitantes no mesmo dia.');
  if(!old||x.date>old.date)latest.set(key,x);
 }
 const rosters=new Map(),described=new Map();
 for(const x of latest.values()){
  const src=clubMap.get(x.fromClubId),dest=clubMap.get(x.toClubId);
  for(const c of [src,dest])described.set(c.id,{gameId:c.id,name:c.name,country:c.country});
  const key=[x.sourceId,x.fromClubId,x.toClubId].join('|');
  if(!rosters.has(key))rosters.set(key,{clubId:dest.id,outboundFrom:src.id,sourceId:x.sourceId,status:'partial',complete:false,observedAt:at,players:[],evidenceUrl:x.evidenceUrl});
  const p=clone(x.player);if(p.externalIds?.[x.sourceId]&&String(p.externalIds[x.sourceId])!==p.id)fail('Identidade externa contraditória.');p.externalIds={...(p.externalIds||{}),[x.sourceId]:p.id};
  p.evidenceUrl=x.evidenceUrl;p.membership={status:'current',confirmed:true,effectiveDate:x.date,type:x.type==='loan'?'loan':'permanent'};
  if(x.type==='loan')p.membership.parentClubId=src.id;
  rosters.get(key).players.push(p);
 }
 const feed={schemaVersion:1,releaseId:'import-'+v18419Id(),revision:+now,asOf:today,publishedAt:at,expiresAt:new Date(+now+86400000).toISOString(),sources:[...sources.values()],clubs:[...described.values()],rosters:[...rosters.values()],coaches:[],warnings:[]};
 return validate(feed,now);
}
"""
UI=r"""
/* FUTBR_MANUAL_TRANSFERS_18419_UI */
let v18419ManualRoot=null;
const v18419ClubLabel=t=>t.name+' · '+countryName(t.country)+' · '+(Number(t.division)||1)+'ª divisão';
async function v18419Transfer(from,to,slot,expected){
 guard();if(S.busy)throw Error('Aguarde a atualização em andamento.');
 S.busy=true;S.committing=true;
 try{
  await lock(async()=>{
   guard();
   const disk=await dbRead(V240_ROSTER_OVERRIDE_KEY)||{},meta=await dbRead(KEY)||{generation:0,history:[]};
   const a=adapter(),live={...a,getRoster:id=>disk[id]?.futbrSync?.authoritative?disk[id]:a.getRoster(id)};
   const {plan,changed}=Core.manualTransferPlan(live,from,to,slot,expected);
   const now=new Date().toISOString(),summary={clubs:2,players:1,transfers:1,added:0,updated:0,coaches:0,pending:0};
   const entry={id:crypto.randomUUID(),at:now,releaseId:plan.releaseId,revision:plan.revision,asOf:plan.asOf,sources:[],...summary,type:'manual-transfer',name:plan.operations[0].name,from,to};
   const result=await transaction(disk,meta.generation,(d,m)=>{
    const before={},after={},memoryBefore={};
    for(const id of plan.touched){before[id]=Object.hasOwn(d,id)?d[id]:null;after[id]=Core.fingerprint(changed[id]);memoryBefore[id]=Core.clone(live.getRoster(id)||null);}
    const newMeta={generation:Number(m.generation||0)+1,history:[entry,...(m.history||[])].slice(0,20)};
    return {disk:{...d,...changed},meta:newMeta,undo:{before,after,memoryBefore,generation:newMeta.generation,releaseId:entry.releaseId,entry}};
   });
   for(const[id,r]of Object.entries(changed)){rosterCache[id]=r;v310RosterOverrides[id]=r;}
   S.meta=result.meta;S.history=S.meta.history;S.result=null;S.error='';S.status='Pronto para atualizar';S.phase='idle';resetWorker();
  });
 }finally{S.busy=false;S.committing=false;paint();}
}
async function v18419OpenManual(preselected=''){
 try{guard();if(S.busy||v18419ManualRoot?.isConnected)return;await restore();await v310StartRosterLoad();guard();}
 catch(e){toast(String(e.message),'warn');return;}
 if(v18419ManualRoot?.isConnected)return;
 const clubs=adapter().clubs.slice().sort((a,b)=>a.name.localeCompare(b.name,'pt-BR')),byId=new Map(clubs.map(t=>[t.id,t]));
 const r=document.createElement('div');r.id='fbrmanual-root';r.setAttribute('role','dialog');r.setAttribute('aria-modal','true');r.setAttribute('aria-labelledby','fbrmanual-title');
 r.innerHTML=`<section class="fbrmanual-panel"><header><div><h2 id="fbrmanual-title">Transferir jogadores</h2><p>Edite a base de novas carreiras, sem alterar jogos salvos.</p></div><button type="button" class="btn" data-fbrmanual="close">Fechar</button></header>
 <div class="fbrmanual-body"><section><h3>Clube de origem</h3><div class="fbrmanual-filters"><label>País<select data-m-country="from"></select></label><label>Buscar clube<input type="search" data-m-search="from" placeholder="Nome do clube"></label><label>Clube<select data-m-club="from"></select></label></div></section>
 <section data-m-list><h3>Elenco</h3><div class="fbrmanual-scroll"><table><thead><tr><th scope="col">Jogador</th><th scope="col">Pos.</th><th scope="col">Idade</th><th scope="col">OVR</th><th scope="col">Transferência</th></tr></thead><tbody data-m-players></tbody></table></div></section>
 <section data-m-destination hidden><h3 data-m-selected></h3><div class="fbrmanual-filters"><label>País<select data-m-country="to"></select></label><label>Buscar clube<input type="search" data-m-search="to" placeholder="Nome do clube"></label><label>Clube de destino<select data-m-club="to"></select></label></div><div class="fbrmanual-actions"><button type="button" class="btn" data-fbrmanual="cancel">Cancelar</button><button type="button" class="btn primary" data-fbrmanual="confirm">Confirmar transferência</button></div></section>
 <p data-m-status role="status" aria-live="polite"></p></div></section>`;
 document.body.appendChild(r);v18419ManualRoot=r;
 const q=s=>r.querySelector(s),pick=(x,k)=>q('[data-m-'+k+'="'+x+'"]'),status=q('[data-m-status]'),from=pick('from','club'),to=pick('to','club');
 let chosen=null,busy=false;
 const countries=[...new Set(clubs.map(t=>t.country))].sort((a,b)=>countryName(a).localeCompare(countryName(b),'pt-BR'));
 for(const x of ['from','to']){const el=pick(x,'country');el.replaceChildren(...countries.map(c=>new Option(countryName(c),c)));}
 const init=byId.get(preselected)||byId.get(chosenClub())||clubs[0];if(init)pick('from','country').value=init.country;
 function fill(x,prefer=''){
  const query=Core.norm(pick(x,'search').value),country=pick(x,'country').value,el=pick(x,'club'),old=prefer||el.value;
  const rows=clubs.filter(t=>t.country===country&&(x!=='to'||t.id!==from.value)&&(!query||Core.norm(t.name+' '+t.short).includes(query)));
  el.replaceChildren(new Option('Selecione o clube',''),...rows.map(t=>new Option(v18419ClubLabel(t),t.id)));
  if(rows.some(t=>t.id===old))el.value=old;else if(x==='from'&&rows.length===1)el.value=rows[0].id;
  if(x==='to')q('[data-fbrmanual="confirm"]').disabled=!chosen||!el.value||busy;
 }
 function cancel(){chosen=null;q('[data-m-destination]').hidden=true;q('[data-m-list]').hidden=false;}
 function players(){
  cancel();const tbody=q('[data-m-players]'),roster=adapter().getRoster(from.value);tbody.replaceChildren();
  for(const [slot,p]of (roster?.players||[]).entries()){
   const tr=document.createElement('tr');for(const val of [p.name,p.pos,p.age??'—',p.editorOvr??'—']){const td=document.createElement('td');td.textContent=String(val??'—');tr.append(td);}
   const td=document.createElement('td'),b=document.createElement('button');b.type='button';b.className='btn small';b.dataset.fbrmanual='transfer';b.dataset.slot=slot;b.textContent='Transferir jogador';td.append(b);tr.append(td);tbody.append(tr);
  }
  if(!tbody.children.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=5;td.textContent=from.value?'Este clube não possui jogadores cadastrados.':'Selecione o clube de origem.';tr.append(td);tbody.append(tr);}
 }
 fill('from',init?.id||'');players();
 r.addEventListener('input',e=>{const x=e.target.dataset.mSearch;if(x&&!busy){fill(x);if(x==='from')players();}});
 r.addEventListener('change',e=>{if(busy)return;let x=e.target.dataset.mCountry;if(x){pick(x,'search').value='';fill(x);if(x==='from')players();}else if(e.target===from)players();else if(e.target===to)q('[data-fbrmanual="confirm"]').disabled=!to.value||!chosen;});
 function close(){if(busy)return;r.remove();v18419ManualRoot=null;try{if(root?.isConnected)root.querySelector('[data-fbrsync="manual"]').focus();else showData();}catch{}}
 r.addEventListener('click',async e=>{
  const b=e.target.closest('[data-fbrmanual]');if(!b||b.disabled||busy)return;
  if(b.dataset.fbrmanual==='close'){close();return;}
  if(b.dataset.fbrmanual==='cancel'){cancel();return;}
  if(b.dataset.fbrmanual==='transfer'){
   const slot=Number(b.dataset.slot),p=adapter().getRoster(from.value)?.players?.[slot];if(!p)return;
   chosen={from:from.value,slot,expected:Core.fingerprint(p),name:p.name};
   q('[data-m-selected]').textContent='Destino de '+p.name+' · '+byId.get(from.value)?.name;
   q('[data-m-list]').hidden=true;q('[data-m-destination]').hidden=false;
   pick('to','country').value=byId.get(from.value).country;pick('to','search').value='';to.value='';fill('to');status.textContent='';pick('to','search').focus();return;
  }
  if(b.dataset.fbrmanual==='confirm'&&chosen&&to.value){
   const c=chosen,dest=to.value;busy=true;for(const el of r.querySelectorAll('button,input,select'))el.disabled=true;
   status.textContent='Salvando transferência...';
   try{await v18419Transfer(c.from,dest,c.slot,c.expected);players();status.textContent=c.name+' transferido para '+byId.get(dest).name+'.';}
   catch(err){status.textContent=String(err.message||err);}
   finally{busy=false;for(const el of r.querySelectorAll('button,input,select'))el.disabled=false;q('[data-fbrmanual="confirm"]').disabled=!chosen||!to.value;}
  }
 });
 r.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();if(!busy)chosen?cancel():close();}trap(r,e);});
 from.focus();
}
async function v18419Import(){
 if(S.busy)return;guard();
 const input=document.createElement('input');input.type='file';input.accept='.json,application/json';input.hidden=true;root.appendChild(input);input.addEventListener('cancel',()=>input.remove(),{once:true});
 input.addEventListener('change',async()=>{
  const file=input.files?.[0];input.remove();if(!file)return;
  try{
   if(file.size>12*1024*1024)throw Error('Arquivo acima de 12 MB.');
   if(!window.confirm('Confirme que você possui autorização para usar os dados desta fonte e que as movimentações são confirmadas. As alterações serão aplicadas apenas às novas carreiras.'))return;
   const payload=JSON.parse(await file.text()),feed=Core.importedTransferFeed(payload,adapter().clubs);
   // Imported transfers apply only the provided identities; no roster scan of
   // unrelated clubs and no network process or unauthorized provider scraping.
   await consult(feed);
  }catch(e){S.error=String(e.message||e);paint();}
 },{once:true});input.click();
}
function v18419Template(){
 const c=adapter().clubs,from=c.find(x=>x.id===chosenClub())||c[0],to=c.find(x=>x.id!==from?.id&&x.country===from?.country)||c[1];
 const template={schemaVersion:1,sources:[{id:'official',name:'Fonte autorizada',authorized:false,rightsReference:'Informe a autorização/licença'}],transfers:[{id:'identificador-da-movimentacao',sourceId:'official',confirmed:false,date:new Date().toISOString().slice(0,10),type:'permanent',fromClubId:from?.id,toClubId:to?.id,evidenceUrl:'https://exemplo.invalid/comunicado',player:{id:'id-do-fornecedor',name:'Nome do jogador',dob:'2000-01-01',natCode:'BRA',pos:'ATA',externalIds:{wikidata:'Q000'}}}]};
 downloadFile('FutBR_modelo_movimentacoes.json',JSON.stringify(template,null,2),'application/json');
}
const v18419Style=document.createElement('style');
v18419Style.textContent=`
.fbrsync-primary{flex-wrap:wrap}\n#fbrmanual-root{position:fixed;inset:0;z-index:2147483000;display:grid;place-items:center;background:rgba(0,0,0,.68);padding:14px}
#fbrmanual-root .fbrmanual-panel{width:min(100%,980px);max-height:92vh;display:flex;flex-direction:column;background:var(--panel,#20292f);border:1px solid var(--line,#66717a);color:var(--text,#fff);border-radius:18px;overflow:hidden;box-shadow:0 16px 60px #0007}
#fbrmanual-root header{display:flex;align-items:center;justify-content:space-between;padding:16px 20px;border-bottom:1px solid var(--line,#66717a);gap:16px}
#fbrmanual-root header h2,#fbrmanual-root h3{margin:0 0 8px}
#fbrmanual-root header p{margin:0;color:var(--muted,#c5c5c5)}
#fbrmanual-root .fbrmanual-body{display:flex;flex-direction:column;gap:16px;overflow:auto;min-height:0;padding:16px 20px}
#fbrmanual-root .fbrmanual-filters{display:grid;grid-template-columns:minmax(100px,1fr) minmax(120px,1fr) minmax(180px,2fr);gap:10px}
#fbrmanual-root label{display:flex;flex-direction:column;gap:5px;min-width:0}
#fbrmanual-root input,#fbrmanual-root select{width:100%;min-width:0;box-sizing:border-box}
#fbrmanual-root .fbrmanual-scroll{max-height:52vh;overflow:auto;border:1px solid var(--line,#66717a);border-radius:9px}
#fbrmanual-root table{width:100%;border-collapse:collapse}
#fbrmanual-root td,#fbrmanual-root th{padding:8px;text-align:left;border-bottom:1px solid var(--line,#66717a)}
#fbrmanual-root .fbrmanual-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:14px}
#fbrmanual-root [hidden]{display:none!important}
#fbrmanual-root [data-m-status]{min-height:1.3em;margin:0}
@media(max-width:650px){#fbrmanual-root .fbrmanual-filters{grid-template-columns:1fr}#fbrmanual-root td,#fbrmanual-root th{font-size:11px;padding:5px}}
`;document.head.appendChild(v18419Style);
"""

def once(s,a,b,label):
 if s.count(a)!=1:raise RuntimeError(f'18.419 {label}: expected one, got {s.count(a)}')
 return s.replace(a,b,1)
def patch_core(s):
 if CORE_MARK in s:raise RuntimeError('Already patched 18.419 core')
 # Core exists in one main script only, before coach reconciliation.
 a=s.index('/* FutBR Manager: pure, conservative roster reconciliation.'); b=s.index('/* FutBR 18.151: conservative, pure coach reconciliation.',a)
 c=s[a:b]
 c=once(c,'return Object.freeze({validate,buildPlan,stage,norm,date,ageAt,ids,names,fingerprint,canonicalKey,clone});',CORE+'\nreturn Object.freeze({validate,buildPlan,stage,norm,date,ageAt,ids,names,fingerprint,canonicalKey,clone,manualTransferPlan,importedTransferFeed});','manual and import core')
 c=once(c,"if(x.outboundFrom&&(!match||match.clubId!==x.outboundFrom||match.clubId===x.clubId))", "if(x.outboundFrom&&match?.clubId===x.clubId)continue;\n  if(x.outboundFrom&&(!match||match.clubId!==x.outboundFrom||match.clubId===x.clubId))",'already applied transfer ignored')
 c=once(c,'const prior=match?adapter.getRoster(match.clubId)?.players?.[match.slot]:null;','''const prior=match?adapter.getRoster(match.clubId)?.players?.[match.slot]:null;
  if(match&&match.clubId!==x.clubId){
   const manual=prior?.futbrManualTransfer,observed=date(p.membership?.effectiveDate),previous=date(prior?.realMembership?.effectiveDate);
   if(manual?.to===match.clubId&&(!observed||observed<=manual.date)){issue('manual-preserved','Transferência manual preservada; falta vínculo posterior confirmado.',x);continue;}
   if(previous&&observed&&observed<=previous){issue('stale-movement','Movimentação anterior ou conflitante com vínculo já registrado.',x);continue;}
  }''','manual and dated transfer protection')
 c=once(c,"for(const o of plan.operations)if(o.type==='transfer'||o.type==='add')changed[o.to].players.push(clone(o.after));", "for(const o of plan.operations)if(o.type==='transfer'||o.type==='add'){const r=changed[o.to];r.players.push(clone(o.after));const key=canonicalKey(o.after);r.removedCanonicalKeys=(r.removedCanonicalKeys||[]).filter(k=>k!==key);}",'return to former club restores canonical key')
 c=once(c,'after.realMembership=membership;', "if(prior?.realMembership?.clubId===x.clubId&&!membership.effectiveDate&&prior.realMembership.effectiveDate)membership.effectiveDate=prior.realMembership.effectiveDate;after.realMembership=membership;",'keep most recent effective date')
 return s[:a]+c+s[b:]
def patch(s):
 s=patch_core(s)
 a=s.index('/* FutBR Manager 18.151: one-button club updates, native atomic backup. */');b=s.index('/* FutBR Manager 18.152: ONE palette authority',a)
 u=s[a:b]
 u=once(u,'async function consult(){','async function consult(importedFeed=null){\n if(S.busy)return;S.importing=!!importedFeed;','optional imported source')
 u=once(u,'const feed=await requestFeed(S.controller.signal);check();','const feed=importedFeed||await requestFeed(S.controller.signal);check();','read approved feed without network')
 u=once(u,'const playerPlan=await Core.buildPlan(feed,adapter(),{scope:eligible,signal:S.controller.signal});check();','const importIds=new Set(importedFeed?.clubs.map(c=>c.gameId)||[]);const scope=importedFeed?t=>importIds.has(t.id):eligible;\n  const playerPlan=await Core.buildPlan(feed,adapter(),{scope,signal:S.controller.signal});check();','all clubs referenced by imported file')
 u=once(u,'const coachPlan=await Coaches.buildPlan(feed,adapter(),{scope:eligible,signal:S.controller.signal});check();','const coachPlan=await Coaches.buildPlan(feed,adapter(),{scope,signal:S.controller.signal});check();','preserve coaches')
 u=once(u,"if(S.scope==='club'){\n   const obs=", "if(S.scope==='club'&&!importedFeed){\n   const obs=", 'club detail scope')
 u=once(u,"  S.plan={playerPlan,coachPlan,touched", "  if(importedFeed){summary.coachUnverified=0;summary.rosterUnverified=0;summary.unavailable=0;}\n  S.plan={playerPlan,coachPlan,touched",'incremental status')
 u=once(u,"  if(!touched.length){S.result=summary;", "  if(importedFeed&&!touched.length){S.result=summary;setPhase(summary.pending?'unconfirmed':'nochange',summary.pending?'Movimentações pendentes de confirmação':'Movimentações já aplicadas');}\n  else if(!touched.length){S.result=summary;",'idempotent status')
 u=once(u,"function detail(){","function detail(){\n if(S.importing&&S.result&&['partial','done','nochange','unconfirmed'].includes(S.phase))return (S.result.playersFound||0)+' movimentações encontradas; '+(S.result.playerTransfers||0)+' transferências aplicadas; '+(S.result.pending||0)+' pendências. Carreiras salvas preservadas.';",'import detail')
 u=once(u,"const originalDataPage=v694DataPage;",UI+'\nconst originalDataPage=v694DataPage;','manual modal in game scope')
 u=once(u,'data-action="fbrsync-open">Atualizar clubes</button>','data-action="fbrsync-open">Atualizar clubes</button><button type="button" class="btn small" data-action="fbrmanual-open">Transferir jogadores</button>','database button')
 u=once(u,"act=function(el){if(el?.dataset?.action==='fbrsync-credits')", "act=function(el){if(el?.dataset?.action==='fbrmanual-open'){void v18419OpenManual(el.dataset.team||'');return true;}if(el?.dataset?.action==='fbrsync-credits')",'database routing')
 # Add both actions inside the updater itself, not to an existing game screen.
 u=once(u,'<button class="btn danger" data-fbrsync="cancel" hidden>Cancelar</button>','<button class="btn danger" data-fbrsync="cancel" hidden>Cancelar</button><button type="button" class="btn" data-fbrsync="manual">Transferir jogadores</button><button type="button" class="btn" data-fbrsync="import">Importar movimentações</button><button type="button" class="btn small ghost" data-fbrsync="template">Modelo JSON</button>','updater manual and import controls')
 u=once(u,'const actions={consult,undo,cancel:', 'const actions={consult:()=>consult(),undo,manual:()=>v18419OpenManual(S.scope===\'club\'?chosenClub():\'\'),import:v18419Import,template:v18419Template,cancel:','updater routing')
 u=once(u,"root.querySelector('[data-fbrsync-status]').textContent=S.status;", "for(const key of ['manual','import','template']){const b=root.querySelector('[data-fbrsync=\"'+key+'\"]');if(b)b.disabled=S.busy;}\n root.querySelector('[data-fbrsync-status]').textContent=S.status;",'disable concurrent operations')
 # Keep legacy public interface and add the new capability without removing it.
 u=once(u,"window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'1.4.0'", "window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'1.4.0',openManual:v18419OpenManual",'manual API')
 return s[:a]+u+s[b:]
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=patch(p.read_text(encoding='utf8'));p.write_text(s,encoding='utf8')
 report={'ok':True,'version':VERSION,'manualBaseTransfers':True,'authorizedIncrementalImport':True,'sourceSha256':hashlib.sha256(s.encode()).hexdigest()}
 (root/'manual-transfers-18419-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
