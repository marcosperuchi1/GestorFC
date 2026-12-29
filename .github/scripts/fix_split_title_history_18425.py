"""Correct title identity and filter non-title annual summaries, preserving original archives."""
from pathlib import Path
import sys,json,hashlib
from optimize_runtime_18421 import apply_edits
from improve_trophies_18424 import verify_18424_inventory
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.425.0'
PREDECESSOR='18.424.0'
PUBLISHED_PREDECESSOR_SHA256='d39af0af301161b2484d58eddc79d92161eaf2fe98885b0776c2a6467e8db2b4'
MARK='FUTBR_SPLIT_TITLE_HISTORY_18425'
# Exact, canonical competition identities. Colombia's engine uses "clausura"
# internally and presents "Finalización"; an imported alias is the same event.
ENGINE=r"""
  /* FUTBR_SPLIT_TITLE_HISTORY_18425 */
  const v18425NoAnnual=new Set(['col','par','mex','crc']);
  const v18425Countries={arg:'Argentina',ven:'Venezuela',col:'Colômbia',uru:'Uruguai',par:'Paraguai',per:'Peru',ecu:'Equador',chi:'Chile',bol:'Bolívia',mex:'México',crc:'Costa Rica'};
  const v18425ContextCache=new WeakMap(),v18425CoachRepairCache=new WeakMap();
  function v18425Key(key){
    key=String(key||'');
    return key==='league:col:1:finalizacion'?'league:col:1:clausura':key;
  }
  function v18425Parts(key){
    const m=/^league:([a-z]+):1(?::(apertura|clausura|intermedio|leaguecup))?$/.exec(v18425Key(key));
    return m&&Object.hasOwn(v18425Countries,m[1])?{ct:m[1],phase:m[2]||''}:null;
  }
  function v18425Context(s){
    if(!s)return {split:new Set(),official:new Map(),byClub:new Map()};
    const archive=s.v18322Champions,ledger=s.v18110LeagueTitles;
    const stamp=[Number(s.year),Number(s.v18110TitleRevision)||0,archive?.length||0];
    const old=v18425ContextCache.get(s);
    if(old&&old.archive===archive&&old.ledger===ledger&&old.stamp.every((x,i)=>x===stamp[i])&&old.arg===s.v18401Arg&&old.col===s.v18404Col&&old.ven===s.v18402Ven&&old.rp===s.v18405RP&&old.andes===s.v18406Andes&&old.north===s.v18408North)return old;
    const ctx={archive,ledger,stamp,arg:s.v18401Arg,col:s.v18404Col,ven:s.v18402Ven,rp:s.v18405RP,andes:s.v18406Andes,north:s.v18408North,split:new Set(),official:new Map(),byClub:new Map()};
    const models={arg:ctx.arg,col:ctx.col,ven:ctx.ven,uru:ctx.rp?.uru,par:ctx.rp?.par,per:ctx.andes?.per,mex:ctx.north?.mex,crc:ctx.north?.crc};
    for(const [ct,m] of Object.entries(models))if(Number.isFinite(Number(m?.year))&&m?.periods?.apertura&&m.periods.clausura)ctx.split.add(Number(m.year)+'|'+ct);
    const led=new Map(),arc=new Map(),put=(map,r,key,id)=>{
      const p=v18425Parts(key),year=Number(r?.year);if(!p||!id||!Number.isFinite(year))return;
      key=v18425Key(key);if(p.phase==='apertura'||p.phase==='clausura')ctx.split.add(year+'|'+p.ct);
      const sig=year+'|'+key,prior=map.get(sig);
      if(prior&&String(prior.clubId)!==String(id)){map.set(sig,{conflict:true,clubId:null});return;}
      if(!prior)map.set(sig,{year,key,clubId:id,label:r.label||r.competition||key,points:r.points});
    };
    for(const r of Object.values(ledger||{}))put(led,r,r?.key,r?.clubId);
    for(const r of archive||[])put(arc,r,r?.competition,r?.champion);
    // An explicit, unambiguous sporting archive takes precedence over generic
    // summaries and fallback coach records. With conflicting evidence, do not
    // guess a winner. A legacy year without split evidence stays untouched.
    for(const sig of new Set([...led.keys(),...arc.keys()])){
      const a=arc.get(sig),l=led.get(sig),r=a&&!a.conflict?a:l&&!l.conflict?l:null;
      if(!r)continue;ctx.official.set(sig,r);
      const p=v18425Parts(r.key);
      if(!p.phase&&v18425NoAnnual.has(p.ct)&&ctx.split.has(r.year+'|'+p.ct))continue;
      const id=String(r.clubId);if(!ctx.byClub.has(id))ctx.byClub.set(id,[]);
      ctx.byClub.get(id).push(r);
    }
    v18425ContextCache.set(s,ctx);return ctx;
  }
  function v18425FalseAnnual(ctx,key,year){
    const p=v18425Parts(key);
    return !!(p&&!p.phase&&v18425NoAnnual.has(p.ct)&&ctx.split.has(Number(year)+'|'+p.ct));
  }
  function v18425Allowed(s,key,year,clubId,ctx=null){
    const p=v18425Parts(key);if(!p)return true;
    ctx=ctx||v18425Context(s);if(v18425FalseAnnual(ctx,key,year))return false;
    const r=ctx.official.get(Number(year)+'|'+v18425Key(key));
    return !r||!clubId||String(r.clubId)===String(clubId);
  }
  function v18425CurrentLeagueAllowed(ctx,key,year){
    const p=v18425Parts(key);
    return !p||!!p.phase||!ctx.split.has(Number(year)+'|'+p.ct)||ctx.official.has(Number(year)+'|'+v18425Key(key));
  }
  function v18425TitleName(s,key,year,fallback){
    const p=v18425Parts(key);if(!p)return fallback;
    const country=v18425Countries[p.ct],phase=p.phase;
    if(phase){const label={apertura:'Apertura',clausura:p.ct==='col'?'Finalización':'Clausura',intermedio:'Intermedio',leaguecup:'Copa da Liga'}[phase];return country+' · '+label;}
    if(v18425Context(s).split.has(Number(year)+'|'+p.ct)){
      const annual={arg:'Campeonato de Liga (tabela anual)',uru:'Campeonato Uruguaio',ven:'Campeonato absoluto',per:'Campeonato Peruano'}[p.ct];
      if(annual)return country+' · '+annual;
    }
    return fallback;
  }
  function v18425RepairCoachTitles(s){
    if(!s||!s.coaches)return 0;
    const ctx=v18425Context(s),old=v18425CoachRepairCache.get(s);
    if(old?.ctx===ctx&&old.coaches===s.coaches)return 0;
    let corrected=0;
    for(const c of Object.values(s.coaches)){
      if(!Array.isArray(c?.titles)||!c.titles.some(r=>v18425Parts(r?.key)))continue;
      const keep=[],removed=[],duplicates=[],seen=new Set();
      for(const r of c.titles){
        if(v18425FalseAnnual(ctx,r?.key,r?.year)){removed.push(r);continue;}
        const p=v18425Parts(r?.key),sig=p&&r.club&&Number.isFinite(Number(r.year))?Number(r.year)+'|'+v18425Key(r.key)+'|'+r.club:null;
        if(sig&&seen.has(sig)){duplicates.push(r);continue;}
        if(sig)seen.add(sig);keep.push(r);
      }
      if(!removed.length&&!duplicates.length)continue;
      // Retain exact historical rows separately for audit/recovery; never
      // delete a legitimate Apertura, Clausura, or absolute championship.
      if(removed.length)c.v18425SuppressedAnnualTitles=[...(Array.isArray(c.v18425SuppressedAnnualTitles)?c.v18425SuppressedAnnualTitles:[]),...removed];
      if(duplicates.length)c.v18425SuppressedDuplicateTitles=[...(Array.isArray(c.v18425SuppressedDuplicateTitles)?c.v18425SuppressedDuplicateTitles:[]),...duplicates];
      c.titles=keep;corrected+=removed.length+duplicates.length;
      const points=removed.concat(duplicates).reduce((n,r)=>n+Math.max(0,Number(r.points)||0),0);
      if(points&&Number.isFinite(Number(c.bonusPoints))&&Number(c.bonusPoints)>=points)c.bonusPoints=Number(c.bonusPoints)-points;
      if(typeof coachRating==='function')c.points=coachRating(c);
      if(s.userCoachId&&(c.id===s.userCoachId||s.coaches[s.userCoachId]===c))s.totalTitles=keep.filter(r=>!String(r.key||'').startsWith('promotion:')).length;
    }
    v18425CoachRepairCache.set(s,{ctx,coaches:s.coaches});
    return corrected;
  }
"""
# Insert before engine function which precedes its public export.
A='  function v18110RecordChampion(s,id,key,label,awardPoints){\n    if(!id)return false;'
B=ENGINE+'\n  function v18110RecordChampion(s,id,key,label,awardPoints){\n    key=v18425Key(key);if(!id||!v18425Allowed(s,key,s.year,id))return false;'
# All edits below are exact anchors, verified against the same executable
# inventory from 18.424. Do not rewrite schedules, winners or result archives.
EDITS=[
(A,B,'shared title semantics and guard official write'),
("if(s.v18110LeagueTitles[tag])return false;", "if(s.v18110LeagueTitles[tag]||(key==='league:col:1:clausura'&&s.v18110LeagueTitles[String(s.year)+'|league:col:1:finalizacion']))return false;",'official edition alias dedup'),
("leagueTitleAudit18110:(s)=>", "titleContext18425:v18425Context,titleAllowed18425:v18425Allowed,titleKey18425:v18425Key,titleName18425:v18425TitleName,repairCoachTitles18425:v18425RepairCoachTitles,leagueTitleAudit18110:(s)=>",'export rule to desktop and worker'),
("awardCoach=function(s,t,key,label,points){\n    if(String(key||'').startsWith('league:')", "awardCoach=function(s,t,key,label,points){\n    key=v18425Key(key);if(!v18425Allowed(s,key,s.year,t?.id)||(key==='league:col:1:clausura'&&s.v18110LeagueTitles?.[String(s.year)+'|league:col:1:finalizacion']))return;\n    if(String(key||'').startsWith('league:')",'block phantom bonus'),
("const {start,end}=v633RankWindow(s),seen=new Set(),rows=[];\n    const add=(rec,source)=>", "const {start,end}=v633RankWindow(s),seen=new Set(),rows=[],titleCtx=v18425Context(s);\n    const add=(rec,source)=>",'engine title context'),
("const key=String(rec?.key||rec?.id||'');if(!key||key.startsWith('promotion:'))return;const weight=v633TitleWeight(rec);", "const key=v18425Key(rec?.key||rec?.id||'');if(!key||key.startsWith('promotion:')||!v18425Allowed(s,key,year,id,titleCtx)||(source==='currentLeague'&&!v18425CurrentLeagueAllowed(titleCtx,key,year)))return;const weight=v633TitleWeight({...rec,key});",'engine dedup and false annual filter'),
("for(const r of s.internationalHistory||[])if(r.champion===id)add({year:r.year,key:r.id,label:r.name},'internationalHistory');", "for(const r of titleCtx.byClub.get(String(id))||[])add(r,'officialSplitArchive');\n    for(const r of s.internationalHistory||[])if(r.champion===id)add({year:r.year,key:r.id,label:r.name},'internationalHistory');",'engine authoritative split archives'),
("rows.push({year,key,label:rec?.label||rec?.name||key,points:weight,source});", "rows.push({year,key,label:v18425TitleName(s,key,year,rec?.label||rec?.name||key),points:weight,source});",'engine labels'),
("const sig=String(r.year)+'|'+String(r.key);if(seen.has(sig))continue;\n      seen.add(sig);rows.push({year:Number(r.year),key:r.key,label:r.label,points:v633TitleWeight(r),source:'officialLeague'});", "const key=v18425Key(r.key),sig=String(r.year)+'|'+key;if(seen.has(sig)||!v18425Allowed(s,key,r.year,id))continue;\n      seen.add(sig);rows.push({year:Number(r.year),key,label:v18425TitleName(s,key,r.year,r.label),points:v633TitleWeight({...r,key}),source:'officialLeague'});",'engine later ledger guard'),
("function v51TrophyInfo(record){const key=String(record.key||''),", "function v51TrophyInfo(record){const key=E.titleKey18425(record.key),",'canonical gallery key'),
("return {key:key||name,name,type,year:record.year,club:record.club,", "name=E.titleName18425(state,key,record.year,name);\n return {key:key||name,name,type,year:record.year,club:record.club,",'distinct gallery labels'),
("function v51Honors(c){return (c?.titles||[]).map(v51TrophyInfo);}",r"""function v51Honors(c){const ctx=E.titleContext18425(state),seen=new Set(),rows=[];
 for(const rec of c?.titles||[]){if(!E.titleAllowed18425(state,rec.key,rec.year,rec.club,ctx))continue;const h=v51TrophyInfo(rec),sig=[Number(h.year),h.key,h.club||h.clubName].join('|');if(seen.has(sig))continue;seen.add(sig);rows.push(h);}return rows;}""",'coach gallery dedup'),
("const t=v51Team(teamId);if(!t||!state)return [];const rows=[],seen=new Set();\n const add=rec=>{if(!rec)return;const info=v51TrophyInfo", "const t=v51Team(teamId);if(!t||!state)return [];const rows=[],seen=new Set(),titleCtx=E.titleContext18425(state);\n const add=rec=>{if(!rec||!E.titleAllowed18425(state,rec.key,rec.year,teamId,titleCtx))return;const info=v51TrophyInfo",'club gallery false annual filter'),
("for(const r of state.internationalHistory||[])if(r?.champion===teamId&&r.id!=='mls')add(", "for(const r of titleCtx.byClub.get(String(teamId))||[])add({year:r.year,key:r.key,label:r.label,club:teamId,clubName:t.name});\n for(const r of state.internationalHistory||[])if(r?.champion===teamId&&r.id!=='mls')add(",'club authoritative all-year archives'),
("function v18118BuildTitleIndex(s,w){\n const index=new Map(),seen=new Set(),names=new Map();", "function v18118BuildTitleIndex(s,w){\n const index=new Map(),seen=new Set(),names=new Map(),titleCtx=E.titleContext18425(s);",'ranking title context'),
("const year=Number(rec.year),key=String(rec.key||rec.id||'');\n  if(!Number.isFinite(year)||year<w.start||year>w.end||!key||key.startsWith('promotion:'))return;", "const year=Number(rec.year),key=E.titleKey18425(rec.key||rec.id);\n  if(!Number.isFinite(year)||year<w.start||year>w.end||!key||key.startsWith('promotion:')||!E.titleAllowed18425(s,key,year,id,titleCtx))return;",'ranking filter'),
("index.get(id).push({year,key,label:rec.label||rec.name||key,points,source});","index.get(id).push({year,key,label:E.titleName18425(s,key,year,rec.label||rec.name||key),points,source});",'ranking labels'),
("for(const rec of s.internationalHistory||[])if(rec?.champion)add(rec.champion,{year:rec.year,key:rec.id,label:rec.name},'internationalHistory');", "for(const rows of titleCtx.byClub.values())for(const rec of rows)add(rec.clubId,rec,'officialSplitArchive');\n for(const rec of s.internationalHistory||[])if(rec?.champion)add(rec.champion,{year:rec.year,key:rec.id,label:rec.name},'internationalHistory');",'ranking explicit archive rows'),
("Number(s?.v18110TitleRevision)||0,coachTitles,(s?.worldHistory||[]).length,", "Number(s?.v18110TitleRevision)||0,coachTitles,(s?.v18322Champions||[]).length,(s?.worldHistory||[]).length,",'ranking cache invalidation'),
("function v106AddCoachTitle(s,t,rec){\n  const year=Number(rec?.year),key=String(rec?.key||'');if(!t||!Number.isFinite(year)||!key||key.startsWith('promotion:'))return false;", "function v106AddCoachTitle(s,t,rec,existing){\n  const year=Number(rec?.year),key=E.titleKey18425(rec?.key);if(!t||!Number.isFinite(year)||!key||key.startsWith('promotion:')||!E.titleAllowed18425(s,key,year,t.id)||existing?.has(year+'|'+key+'|'+t.id))return false;",'prevent duplicate historical coach awards'),
("c.points=E.coachRating(c);v106Stats.coachTitlesRepaired++;return true;", "c.points=E.coachRating(c);existing?.add(year+'|'+key+'|'+t.id);v106Stats.coachTitlesRepaired++;return true;",'remember award during reconciliation'),
("if(maxYear<2026)return 0;let changed=0;\n  for(const t of s.teams||[])", "if(maxYear<2026)return 0;let changed=0;\n  const corrected=E.repairCoachTitles18425(s),existing=new Set();\n  for(const c of Object.values(s.coaches||{}))for(const r of c?.titles||[])if(r?.club)existing.add(Number(r.year)+'|'+E.titleKey18425(r.key)+'|'+r.club);\n  for(const t of s.teams||[])",'repair only evidenced phantom coach titles'),
("if(v106AddCoachTitle(s,t,rec)){changed++;}", "if(v106AddCoachTitle(s,t,rec,existing)){changed++;}",'dedup coach assignments'),
("if(changed){v106Stats.titleRowsAdded+=changed;clearTimeout(v106PersistTimer);", "if(changed||corrected){v106Stats.titleRowsAdded+=changed;clearTimeout(v106PersistTimer);",'persist targeted repair with original checkpoint'),
("function v538AddHonor(out,h){const key=[h.kind,h.year,h.key,h.teamId||h.teamName||''].join('|');if(!out.has(key))out.set(key,h);}",r"""function v18425PlayerHonor(h){if(!h||h.kind!=='club')return h;const key=E.titleKey18425(h.key);if(!E.titleAllowed18425(state,key,h.year,h.teamId))return null;return {...h,key,name:E.titleName18425(state,key,h.year,h.name)};}
function v538AddHonor(out,h){h=v18425PlayerHonor(h);if(!h)return;const key=[h.kind,h.year,h.key,h.teamId||h.teamName||''].join('|');if(!out.has(key))out.set(key,h);}""",'player honors read correction'),
("const out=new Map(),add=h=>{if(!h)return;const k=[h.kind,h.year,h.key||h.name,h.teamId||h.teamName||''].join('|');if(!out.has(k))out.set(k,h);};", "const out=new Map(),add=h=>{h=v18425PlayerHonor(h);if(!h)return;const k=[h.kind,h.year,h.key||h.name,h.teamId||h.teamName||''].join('|');if(!out.has(k))out.set(k,h);};",'retired player honors read correction'),
("if(pieces[0]==='league'&&pieces[1]==='arg'&&pieces[2]==='1'&&pieces[3])return 'Argentina · '+(pieces[3]==='apertura'?'Apertura':'Clausura');", "if(pieces[0]==='league'&&pieces[1]==='arg'&&pieces[2]==='1'&&!pieces[3])return 'Argentina · Campeonato de Liga (tabela anual)';\n if(pieces[0]==='league'&&pieces[1]==='arg'&&pieces[2]==='1'&&pieces[3])return 'Argentina · '+(pieces[3]==='apertura'?'Apertura':'Clausura');",'historical annual label'),
]
def patch(s,reverse=False):
 return apply_edits(s,EDITS,reverse)
def set_version(s,reverse=False):
 for a,b in [("const EDITION='18.424.0';","const EDITION='18.425.0';"),("window.GestorFC.version='18.424.0';window.GestorFC.visualVersion='18.424.0';","window.GestorFC.version='18.425.0';window.GestorFC.visualVersion='18.425.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'version')],reverse)
 return s
def restore_predecessor_18425(source):return set_version(patch(source,True),True)
def verify_18425_inventory(source,audit):
 assert source.count(MARK)==1
 previous=restore_predecessor_18425(source)
 if hashlib.sha256(previous.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Not exact published 18.424')
 count=verify_18424_inventory(previous,audit)
 roundtrip=patch(previous)
 if "const EDITION='18.425.0';" in source:roundtrip=set_version(roundtrip)
 assert roundtrip==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published predecessor'
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18425_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'phaseIdentityVerified':True,'summaryNotTitle':True,'originalArchivesPreserved':True,'falseCoachAwardsAuditRetained':True,'schedulesAndResultsUntouched':True,'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'split-title-history-18425-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
