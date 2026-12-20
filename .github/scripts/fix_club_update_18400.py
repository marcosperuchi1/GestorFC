"""Correct single-club refresh, independent coach coverage and verified appointments.
Keep player reconciliation/transaction/undo unchanged. Stage 2.4B participant audit.
"""
from pathlib import Path
import json,hashlib,sys
from collections import Counter
DATA=Path(__file__).with_name('club_update_verified_18400.json')
def obj(s,anchor):
    p=s.index(anchor)+len(anchor);v,n=json.JSONDecoder().raw_decode(s[p:]);return v,p,p+n
def rep(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a));return s.replace(a,b,1)
def main():
    root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
    assert 'FUTBR_CLUB_IDENTITY_18399' in s and 'FUTBR_CLUB_UPDATE_18400' not in s
    data=json.loads(DATA.read_text(encoding='utf8'));cat,a,b=obj(s,'const WorldCatalog = ')
    by={t['id']:t for t in cat['clubs']};original=sorted(by);assert len(by)==5688 and sum(not t.get('v18397Inactive') for t in by.values())==5532
    counts={};quotas={}
    for co,d in data['firstTiers'].items():
        for id in d['up']:
            t=by[id];assert t['country']==co and t['division']>1 and not t.get('v18397Inactive')
            t.update(division=1,v18400CompetitionSource=d['source'],v18400FormatAdapted=True)
        for id in d['down']:
            t=by[id];assert t['country']==co and t['division']==1 and not t.get('v18397Inactive')
            t.update(division=2,v18400CompetitionSource=d['source'],v18400FormatAdapted=True)
        for id in d.get('lowerPromoted',[]):
            t=by[id];assert t['country']==co and t['division']>2 and not t.get('v18397Inactive')
            t.update(division=2,v18400CompetitionSource=d['lowerSource'],v18400FormatAdapted=True)
        for id in d.get('lowerRelegated',[]):
            t=by[id];assert t['country']==co and t['division']==2
            t.update(division=3,v18400FormatAdapted=True)
        active=[t for t in by.values() if t['country']==co and not t.get('v18397Inactive')]
        assert sorted(t['id'] for t in active if t['division']==1)==sorted(d['firstTierIds'])
        for t in active:
            if t['division']==1:t.update(v18400CompetitionSource=d['source'],v18400FormatAdapted=True)
        counts[co]=dict(Counter(t['division'] for t in active))
        quotas[co]={'1:2:'+str(counts[co][1])+':'+str(counts[co][2]):d['movementQuota']}
    assert all(n>=5 for v in counts.values() for n in v.values())
    assert original==sorted(by)
    s=s[:a]+json.dumps(cat,ensure_ascii=False,separators=(',',':'))+s[b:]
    s=rep(s,'"uru":{"1:2:16:11":3}};','"uru":{"1:2:16:11":3},'+json.dumps(quotas,separators=(',',':'))[1:]+';')
    # The official appointment is a narrowly scoped signed-release factual record, not scraped licensed data.
    marker='/* FutBR 18.151: conservative, pure coach reconciliation. No career mutation. */'
    official=json.dumps(data['verifiedAppointments'],ensure_ascii=False,separators=(',',':'))
    s=rep(s,marker,'/* FUTBR_CLUB_UPDATE_18400 */\nconst V18400_CONFIRMED_APPOINTMENTS=Object.freeze('+official+');\n'+marker)
    s=rep(s,"function validateObservation(o,feed){\n const c=o?.coach;", """function v18400Official(o,feed){
 const row=V18400_CONFIRMED_APPOINTMENTS[o?.clubId],c=o?.coach;
 if(!row||o.sourceId!=='official'||!c||!C.date(feed.asOf)||feed.asOf<row.confirmedDate||feed.asOf>row.validUntil)return null;
 if(o.observedAt!==row.reviewedAt||c.name!==row.name||c.dob!==row.dob||c.natCode!==row.natCode||c.externalIds?.futbr!==row.identity||c.evidenceUrl!==row.evidenceUrl||c.profileUrl!==row.profileUrl||c.membership?.effectiveDate!==row.confirmedDate||o.evidenceUrl!==row.evidenceUrl)return null;
 return row;
}
function validateObservation(o,feed){
 const c=o?.coach,official=v18400Official(o,feed);
 if(o?.sourceId==='official'&&!official)return false;""")
    s=rep(s,"if(!/^(en|pt):[1-9][0-9]*$/.test(c.externalIds.wikipedia||''))return false;\n if(!/^Q[1-9][0-9]*$/.test(c.externalIds.wikidata||''))return false;","if(!official&&(!/^(en|pt):[1-9][0-9]*$/.test(c.externalIds.wikipedia||'')||!/^Q[1-9][0-9]*$/.test(c.externalIds.wikidata||'')))return false;")
    s=rep(s,"published-observed>8*86400000","published-observed>(official?15:8)*86400000")
    s=rep(s,"!['en.wikipedia.org','pt.wikipedia.org','www.wikidata.org'].includes(x.hostname)","!['en.wikipedia.org','pt.wikipedia.org','www.wikidata.org',...(official?['www.flamengo.com.br','auf.org.uy','www.auf.org.uy']:[])].includes(x.hostname)")
    s=rep(s,"const entries=[];\n for(let i=0;i<adapter.clubs.length;i++)","const entries=[];\n for(let i=0;observations.length&&i<adapter.clubs.length;i++)")
    # Signed announcement identifies the existing coach's former club and exact name; repairs legacy wrong nationality without adding a clone.
    old="""  const byName=entries.filter(e=>intersects(names(p),names(e.c)));
  if(!match){"""
    new="""  const byName=entries.filter(e=>intersects(names(p),names(e.c))),official=v18400Official(o,feed);
  if(!match&&official){
   const prior=byName.filter(e=>e.active&&e.clubId===official.formerClub&&norm(e.c.name)===norm(official.name)&&!conflict(p,e.c)&&(!e.c.dob||e.c.dob===p.dob));
   const other=byName.filter(e=>e.active&&e.clubId!==official.formerClub);
   if(prior.length===1&&!other.length){match=prior[0];method='official-former-club';}
  }
  if(!match){"""
    s=rep(s,old,new)
    s=rep(s,"identityKey:'wikidata:'+p.externalIds.wikidata","identityKey:stable(p)[0]")
    s=rep(s,"after.real=true;delete after.generatedIdentity;","after.real=true;delete after.generatedIdentity;if(official){after.source=p.evidenceUrl;after.fetchedAt=o.observedAt;}")
    s=rep(s,"after.futbrUid=prior?.futbrUid||prior?.identityKey||'wikidata:'+p.externalIds.wikidata;","after.futbrUid=prior?.futbrUid||prior?.identityKey||stable(p)[0];if(!after.identityKey)after.identityKey=after.futbrUid;")
    s=rep(s,"||method==='stable-id'))after.natCode=p.natCode;","||method==='stable-id'||method==='official-former-club'||official))after.natCode=p.natCode;")
    s=rep(s,"license:'CC BY-SA 4.0',match:method};\n  const op={entity:'coach'","license:official?'Fatos de comunicado oficial e registro da federacao':'CC BY-SA 4.0',match:method};\n  const op={entity:'coach'")
    s=rep(s,"for(let i=0;i<clubs.length;i++){check();const t=clubs[i],r=adapter.getRoster(t.id);","for(let i=0;canonical.length&&i<clubs.length;i++){check();const t=clubs[i],r=adapter.getRoster(t.id);")
    # Live queries stay primary. Reuse only complete results; explicit single-club refresh bypasses even fresh cache.
    s=rep(s,"if(c&&+now-Date.parse(c.fetchedAt)<TTL&&+now>=Date.parse(c.fetchedAt)&&(c.roster?.status==='ok'||c.coach?.status==='ok'))","if(!options.force&&c&&+now-Date.parse(c.fetchedAt)<TTL&&+now>=Date.parse(c.fetchedAt)&&c.roster?.status==='ok'&&c.coach?.status==='ok')")
    # Process coach separately, prior to players; unavailable individual player profiles never abort the coach pipeline.
    s=rep(s,"const people=[...squad.players,...(candidate?[candidate]:[])];","const people=[...(candidate?[candidate]:[]),...squad.players];")
    s=rep(s,"for(let k=0;k<people.length;k+=20){\n    const j=await request(lang,{action:'query',titles:people.slice(k,k+20).map(p=>p.title).join('|')","for(let k=0;k<people.length;){\n    const chunk=people.slice(k,k+(candidate&&k===0?1:20));k+=chunk.length;try{const j=await request(lang,{action:'query',titles:chunk.map(p=>p.title).join('|')")
    s=rep(s,"for(const p of j.query?.pages||[])if(!p.missing&&p.pageprops?.disambiguation==null)profiles.set(titleKey(p.title),p);\n   }","for(const p of j.query?.pages||[])if(!p.missing&&p.pageprops?.disambiguation==null)profiles.set(titleKey(p.title),p);\n    }catch(e){check(signal);feed.warnings.push({clubId:t.id,message:'Ficha individual indisponivel: '+e.message});}\n   }")
    # Fetch the coach's Wikidata entity independently if the bulk profile fetch partly failed.
    s=rep(s,"const p=profiles.get(key),entity=items[p?.pageprops?.wikibase_item],rev=p?.revisions?.[0],text=rev?.slots?.main?.content||rev?.slots?.main?.['*']||'';\n     if(!p||!rev?.revid||!entity?.id)","const p=profiles.get(key),qid=p?.pageprops?.wikibase_item,entity=items[qid]||(qid?(await entities([qid]))[qid]:null),rev=p?.revisions?.[0],text=rev?.slots?.main?.content||rev?.slots?.main?.['*']||'';\n     if(!p||!rev?.revid||!entity?.id)")
    # Supplement failed primary coach lookup with the club's other verified language.
    old='   feed.coaches.push(coachObservation);\n   const roster='
    new="""   if(coachObservation.status!=='ok'){
    try{
     const alt=lang==='en'?'pt':'en',altTitle=clubEntity.sitelinks?.[alt+'wiki']?.title;
     if(altTitle){
      const m=await request(alt,{action:'query',titles:altTitle,redirects:'1',prop:'pageprops|info'}),pg=m.query?.pages?.[0];
      if(!pg||pg.missing||pg.pageprops?.wikibase_item!==clubQ)throw Error('Identidade alternada do clube nao confirmada.');
      const d=await request(alt,{action:'parse',pageid:String(pg.pageid),prop:'text|revid',disableeditsection:'1'}),cc=coachCandidate(d.parse?.text?.['*']||d.parse?.text||'',alt);
      if(!cc||!d.parse?.revid)throw Error('Tecnico nao localizado no idioma alternativo.');
      const rr=await request(alt,{action:'query',titles:cc.title,redirects:'1',prop:'pageprops|revisions',rvslots:'main',rvprop:'content|ids|timestamp'}),pp=rr.query?.pages?.[0],qq=pp?.pageprops?.wikibase_item,rv=pp?.revisions?.[0];
      const entity=qq?(await entities([qq]))[qq]:null,text=rv?.slots?.main?.content||rv?.slots?.main?.['*']||'';
      if(!entity||!qids(entity,'P31').includes('Q5')||!rv?.revid)throw Error('Ficha alternativa do tecnico incompleta.');
      const aliases=[...(t.aliases||[]),...Object.values(clubEntity.labels||{}).map(x=>x.value),...Object.values(clubEntity.sitelinks||{}).map(x=>x.title)];
      const mem=managerCurrent(text,{...t,aliases},pg.title,asOf);
      if(mem.status!=='confirmed')throw Error('Vinculo alternativo nao confirmado.');
      const d1=dobText(text),d2=dobValue(entity),dob=d1||d2;
      if(d1&&d2&&d1!==d2||dob&&!root.FutBRRosterSyncCore.date(dob))throw Error('Nascimento divergente.');
      const countries=await entities(qids(entity,'P27'));let nat='UNK';
      for(const country of Object.values(countries)){for(const label of Object.values(country?.labels||{})){const code=natCode(label.value);if(code&&code!=='UNK'){nat=code;break;}}if(nat!=='UNK')break;}
      const url='https://'+alt+'.wikipedia.org/w/index.php?oldid='+d.parse.revid;
      Object.assign(coachObservation,{status:'ok',evidenceUrl:url,coach:{name:cc.name,aliases:[],dob,natCode:nat,wikiTitle:pp.title,wikiLang:alt,externalIds:{wikipedia:alt+':'+pp.pageid,wikidata:entity.id},membership:{confirmed:true,status:'current',role:'head-coach',interim:cc.interim||mem.interim===true},evidenceUrl:url,profileUrl:'https://'+alt+'.wikipedia.org/w/index.php?oldid='+rv.revid,wikidataUrl:'https://www.wikidata.org/wiki/'+entity.id,profileRevision:rv.revid}});delete coachObservation.reason;
     }
    }catch(e){check(signal);coachObservation.reason+=' / '+e.message;}
   }
   feed.coaches.push(coachObservation);
   const roster="""
    s=rep(s,old,new)
    # Official fact fallback is applied *after* fetch, including on network errors; no stale certificate.
    anchor=" check(signal);feed.publishedAt=new Date().toISOString();feed.expiresAt=new Date(Date.now()+7*DAY).toISOString();"
    s=rep(s,anchor,""" check(signal);
 for(const t of batch){
  const v=V18400_CONFIRMED_APPOINTMENTS[t.id];if(!v||t.name!==v.club||t.country!==v.country||asOf<v.confirmedDate||asOf>v.validUntil||Date.parse(v.reviewedAt)>+now+300000)continue;
  const existing=feed.coaches.find(o=>o.clubId===t.id);
  // A different, independently verified successor after the recorded appointment is not overwritten.
  if(existing?.status==='ok'&&n(existing.coach?.name)!==n(v.name)&&!v.replaced.some(x=>n(x)===n(existing.coach?.name))){feed.warnings.push({clubId:t.id,message:'Comunicado oficial e ficha atual divergem; preservada a observacao mais recente da outra identidade.'});continue;}
  if(!feed.sources.some(x=>x.id==='official'))feed.sources.push({id:'official',name:'Comunicados oficiais e registro AUF (fatos pontuais verificados)',authorized:true,rightsReference:'Registro factual de contratacao publicado pelo clube; referencia de identidade AUF; sem reproducao do texto.'});
  const o={clubId:t.id,sourceId:'official',status:'ok',observedAt:v.reviewedAt,evidenceUrl:v.evidenceUrl,coach:{name:v.name,aliases:v.aliases,dob:v.dob,natCode:v.natCode,externalIds:{futbr:v.identity},membership:{confirmed:true,status:'current',role:'head-coach',effectiveDate:v.confirmedDate},evidenceUrl:v.evidenceUrl,profileUrl:v.profileUrl}};
  feed.coaches=feed.coaches.filter(x=>x.clubId!==t.id);feed.coaches.push(o);
 }
 check(signal);feed.publishedAt=new Date().toISOString();feed.expiresAt=new Date(Date.now()+7*DAY).toISOString();""")
    # Actual UI must wait for native local base; exclude inactive records from all scans and choices.
    s=rep(s,"const adapter=()=>({clubs:WorldCatalog.clubs,getRoster:id=>rosterCache[id]});","const adapter=()=>({clubs:WorldCatalog.clubs.filter(t=>!t.v18397Inactive),getRoster:id=>rosterCache[id]??BundledRosters[id]});")
    s=rep(s,"function eligible(t){if(S.scope==='club')", "function eligible(t){if(t.v18397Inactive)return false;if(S.scope==='club')")
    s=rep(s,"WorldCatalog.clubs.find(t=>t.country===dataCountry&&Number(t.division)===1)?.id","WorldCatalog.clubs.find(t=>!t.v18397Inactive&&t.country===dataCountry&&Number(t.division)===1)?.id")
    s=rep(s,"clubs:WorldCatalog.clubs,scope:eligible,wikiTitles:TITLE_CANDIDATES,natCode,cache,signal","clubs:WorldCatalog.clubs.filter(t=>!t.v18397Inactive),scope:eligible,force:S.scope==='club',wikiTitles:TITLE_CANDIDATES,natCode,cache,signal")
    s=rep(s,"await restore();check();const feed=await requestFeed(S.controller.signal);check();","await restore();check();await v310StartRosterLoad();check();const feed=await requestFeed(S.controller.signal);check();")
    s=rep(s,"summary.checked=feed.clubs.length;summary.unavailable=feed.clubs.length-covered.size;","""summary.checked=feed.clubs.length;summary.unavailable=feed.clubs.length-covered.size;
  summary.coachUnverified=feed.clubs.filter(t=>!coachPlan.coverage.some(c=>c.clubId===t.gameId&&c.status==='ok')).length;
  summary.rosterUnverified=feed.clubs.filter(t=>!playerPlan.coverage.some(c=>c.clubId===t.gameId&&c.status==='ok')).length;
  if(S.scope==='club'){
   const obs=feed.coaches.find(c=>c.clubId===chosenClub());
   summary.coachName=obs?.status==='ok'?obs.coach?.name||'':'';
   summary.coachChanged=coachPlan.operations.some(o=>o.to===chosenClub());
   summary.coachSource=obs?.sourceId==='official'?'comunicado oficial do clube':'Wikimedia';
   summary.coachReason=coachPlan.issues.find(x=>x.clubId===chosenClub())?.message||'';
  }""")
    s=rep(s,"setPhase(covered.size?'nochange':'unavailable',covered.size?'Nenhuma altera\\u00e7\\u00e3o confirmada':'N\\u00e3o foi poss\\u00edvel verificar os clubes');","setPhase(!covered.size?'unavailable':summary.pending||summary.coachUnverified||summary.rosterUnverified?'unconfirmed':'nochange',!covered.size?'N\\u00e3o foi poss\\u00edvel verificar os clubes':summary.pending||summary.coachUnverified||summary.rosterUnverified?'Consulta parcial - nenhuma alteração aplicada':'Base atualizada: nenhuma mudança necessária');")
    s=rep(s,"summary.pending||summary.unavailable?'partial':'done'","summary.pending||summary.unavailable||summary.coachUnverified||summary.rosterUnverified?'partial':'done'")
    s=rep(s," if(S.phase==='partial'||S.phase==='nochange')return", """ if(['partial','done','nochange','unconfirmed','unavailable'].includes(S.phase)&&S.result&&S.scope==='club'){
  const r=S.result,coach=r.coachName?(r.coachReason&&!r.coachChanged?'Fonte indica '+r.coachName+', mas a alteração não foi aplicada: '+r.coachReason+'. ':(r.coachChanged?'Técnico atualizado: ':'Técnico confirmado: ')+r.coachName+' ('+r.coachSource+'). '):'Técnico não confirmado. '+(r.coachReason?r.coachReason+' ':'');
  return coach+(r.rosterUnverified?'Elenco não confirmado; base anterior preservada.':r.players?r.players+' alteração(ões) de jogadores.':'Nenhuma mudanca confirmada de jogadores.');
 }
 if(S.phase==='unconfirmed')return 'Dados incompletos; nenhuma mudança aplicada. Tente novamente.';
 if(S.phase==='partial'||S.phase==='nochange')return""")
    s=rep(s,"WorldCatalog.clubs.filter(t=>t.country===dataCountry).map(t=>`<option value=\"${esc(t.id)}\" ${t.id===chosenClub()","WorldCatalog.clubs.filter(t=>t.country===dataCountry&&!t.v18397Inactive).map(t=>`<option value=\"${esc(t.id)}\" ${t.id===chosenClub()")
    s=rep(s,"['en.wikipedia.org','pt.wikipedia.org','www.wikidata.org'].includes(u.hostname)","['en.wikipedia.org','pt.wikipedia.org','www.wikidata.org','www.flamengo.com.br','www.auf.org.uy','auf.org.uy'].includes(u.hostname)")
    s=rep(s,"Este atualizador n\\u00e3o importa imagens nem textos de biografias.","Este atualizador n\\u00e3o importa imagens nem textos de biografias. Fatos pontuais de contrata\\u00e7\\u00e3o podem ser verificados em comunicados oficiais e registros federativos, com as respectivas fontes.")
    s=rep(s,"window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'1.2.0'","window.FutBRRosterSync=Object.freeze({open,restore,credits,version:'1.3.0'")
    s=rep(s,"window.GestorFC.rosterSync={version:'1.2.0',directWikimediaApi:true","window.GestorFC.rosterSync={version:'1.3.0',officialVerifiedAppointments:true,independentCoachCoverage:true,directWikimediaApi:true")
    p.write_text(s,encoding='utf8')
    result=dict(ok=True,version='18.400.0',counts=counts,quotas=quotas,active=5532,clubIdsSha256=hashlib.sha256('\n'.join(original).encode()).hexdigest(),verifiedAppointments=list(data['verifiedAppointments']),rosterBytesSha256=hashlib.sha256((root/'src/assets/data/rosters.v310.bin').read_bytes()).hexdigest())
    (root/'club-update-18400-install.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result))
if __name__=='__main__':main()
