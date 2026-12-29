"""Normalize ranking credit, not sporting titles: one league-season budget."""
from pathlib import Path
import sys,json,hashlib,base64
from optimize_runtime_18421 import apply_edits
from fix_split_title_history_18425 import verify_18425_inventory
from improve_trophies_18424 import gallery_helper as previous_gallery
from fix_career_start_preview_18394 import executable_inventory
VERSION='18.426.0'
PREDECESSOR='18.425.0'
PUBLISHED_PREDECESSOR_SHA256='facda4a7909ec3111e00b1a7cd20d05eade944fcc6d170d1b9ac2193429f58a1'
MARK='FUTBR_BALANCED_LEAGUE_RANK_18426'
KEYS={'cup:ned','cup:bel','cup:sco','cup:tur','cup:chi','cup:col','league:aut:1','league:sui:1','league:gre:1','league:den:1','league:swe:1','league:nor:1','league:par:1','league:per:1','league:bol:1','league:ven:1','league:crc:1','cup:uru'}
ENGINE=r"""
  /* FUTBR_BALANCED_LEAGUE_RANK_18426 */
  // Rankings are a separate projection. Keep all sporting titles and their
  // coach/player records, with a fixed league budget across the whole country.
  const v18426RankCtxCache=new WeakMap();
  function v18426RankParts(key){const m=/^league:([a-z]+):1(?::(apertura|clausura|intermedio|leaguecup))?$/.exec(v18425Key(key));return m?{ct:m[1],phase:m[2]||''}:null;}
  function v18426RankContext(s){
    const base=v18425Context(s),old=v18426RankCtxCache.get(s);
    if(old?.base===base&&old.day===s.day&&old.coaches===s.coaches&&old.world===s.worldHistory&&old.worldLength===(s.worldHistory||[]).length)return old;
    const ctx={base,day:s.day,coaches:s.coaches,world:s.worldHistory,worldLength:(s.worldHistory||[]).length,split:new Set(base.split),short:new Set(),claims:new Map()};
    const claim=(key,year,id)=>{
      key=v18425Key(key);year=Number(year);const p=v18426RankParts(key);if(!p||!Number.isFinite(year))return;
      const edition=year+'|'+p.ct;
      if(p.phase==='apertura'||p.phase==='clausura')ctx.split.add(edition);
      if(p.phase==='intermedio'){ctx.split.add(edition);ctx.short.add(edition);}
      if(id){const sig=year+'|'+key,prev=ctx.claims.get(sig),club=String(id);if(prev===undefined)ctx.claims.set(sig,club);else if(prev!==club)ctx.claims.set(sig,null);}
    };
    for(const r of Object.values(s.v18110LeagueTitles||{}))claim(r?.key,r?.year,r?.clubId);
    for(const r of s.v18322Champions||[])claim(r?.competition,r?.year,r?.champion);
    // Older careers may only preserve a coach's explicit phase title.
    for(const c of Object.values(s.coaches||{}))for(const r of c?.titles||[])claim(r?.key||r?.id,r?.year,r?.club||r?.clubId);
    for(const h of s.worldHistory||[])for(const r of h?.countries||[])claim('league:'+r.country+':1',h.year,r.champion);
    // The 2026 Uruguayan model has the Intermedio; subsequent models use a
    // separate league cup. Reserve all shares from the start of the season.
    if(ctx.split.has('2026|uru'))ctx.short.add('2026|uru');
    v18426RankCtxCache.set(s,ctx);return ctx;
  }
  function v18426RankShare(ctx,key,year){
    const p=v18426RankParts(key);if(!p)return null;
    if(p.phase==='leaguecup')return {category:'C',units:10,points:7};
    const edition=Number(year)+'|'+p.ct,split=ctx.split.has(edition)||!!p.phase;
    if(!split)return null; // historical one-table seasons keep their full value
    const two=v18425NoAnnual.has(p.ct),short=ctx.short.has(edition);
    let units=0;
    if(two)units=p.phase==='apertura'||p.phase==='clausura'?5:0;
    else if(!p.phase)units=4;
    else if(p.phase==='apertura'||p.phase==='clausura')units=short?2:3;
    else if(p.phase==='intermedio'&&short)units=2;
    return {category:'L',units,points:units};
  }
  function v18426RankingTitles(s,id,rows,ctx=null){
    if(!rows?.length)return [];
    ctx=ctx||v18426RankContext(s);const seen=new Set(),out=[];
    for(const r of rows){
      const key=v18425Key(String(r?.key||r?.id||'').toLowerCase()),year=Number(r?.year);
      if(!key||!Number.isFinite(year)||key.startsWith('promotion:'))continue;
      if(!v18425Allowed(s,key,year,id,ctx.base))continue;
      const sig=year+'|'+key;if(seen.has(sig))continue;
      const share=v18426RankShare(ctx,key,year);
      if(share){
        if(!share.units)continue;
        const official=ctx.base.official.get(sig);
        // An archived winner is authoritative. If only ambiguous legacy
        // claims exist, do not double-credit the same edition to two clubs.
        if(!official&&ctx.claims.has(sig)&&ctx.claims.get(sig)!==String(id))continue;
        if(!official&&share.category==='L'&&!v18426RankParts(key)?.phase&&year===Number(s.year)&&!s.seasonDone)continue;
        seen.add(sig);out.push({...r,key,points:share.points,rankCredit:share.units/10,rankCategory:share.category});
      }else{
        seen.add(sig);out.push({...r,key,rankCredit:1});
      }
    }
    return out;
  }
  function v18426EquivalentCount(rows){return Math.round((rows||[]).reduce((sum,r)=>sum+Math.round((Number(r.rankCredit??1)||0)*10),0))/10;}
"""
# Keep the raw title ledger (used by history/coach gallery) unweighted.
EDITS=[
("  /* FUTBR_SPLIT_TITLE_HISTORY_18425 */",ENGINE+"\n  /* FUTBR_SPLIT_TITLE_HISTORY_18425 */",'one shared ranking policy'),
("titleContext18425:v18425Context,", "rankingTitles18426:v18426RankingTitles,rankingContext18426:v18426RankContext,equivalentCount18426:v18426EquivalentCount,titleContext18425:v18425Context,",'export projection to real UI and worker'),
("titles=v633ClubTitleLedger(s,id,cycle),titlePoints=titles.reduce((n,x)=>n+(Number(x.points)||0),0),titleCount=titles.length,", "titles=v18426RankingTitles(s,id,v633ClubTitleLedger(s,id,cycle)),titlePoints=titles.reduce((n,x)=>n+(Number(x.points)||0),0),titleCount=v18426EquivalentCount(titles),",'engine coefficient and tiebreak'),
("const titles=record.index.get(row.id)||[];", "const titles=E.rankingTitles18426(s,row.id,record.index.get(row.id)||[]),equivalent=E.equivalentCount18426(titles);",'legacy incremental ranking projection'),
("cup,intl].join('|');","cup,intl,'rank18426'].join('|');",'legacy cache version'),
("Number(t.points)===titles[i].points))continue;","Number(t.points)===titles[i].points&&Number(t.rankCredit??1)===Number(titles[i].rankCredit??1)))continue;",'legacy cache credit'),
("Number(row.titleCount)===titles.length&&", "Number(row.titleCount)===equivalent&&",'legacy cache comparison'),
("row.titlePoints=points;row.titleCount=titles.length;", "row.titlePoints=points;row.titleCount=equivalent;",'legacy cache count'),
("history,finished,titles,(s.teams||[]).length].join('|');", "history,finished,titles,(s.teams||[]).length,Number(s.v18110TitleRevision)||0,(s.v18322Champions||[]).length].join('|');",'clean ranking cache recognizes newly won phases'),
("const titles=new Map(),unique=new Set(),perform=new Map();", "const titles=new Map(),unique=new Set(),perform=new Map(),rankCtx=E.rankingContext18426(s);",'clean ranking uses shared context'),
("const tkey=String(key||'').toLowerCase();\n  if(!tkey||tkey.startsWith('promotion:'))return;", "const tkey=E.titleKey18425(String(key||'').toLowerCase());\n  if(!tkey||tkey.startsWith('promotion:')||!E.titleAllowed18425(s,tkey,yr,club,rankCtx.base))return;",'clean ranking canonical phase identities'),
("a.push({year:yr,key:tkey,label:String(label||tkey),points});titles.set(club,a);", "a.push({year:yr,key:tkey,label:E.titleName18425(s,tkey,yr,String(label||tkey)),points});titles.set(club,a);",'clean ranking title labels'),
(" // Snapshot da carreira: historico por clube agregado em uma unica leitura.", " // Confirmed sporting archives complement coach records and annual summaries.\n for(const list of rankCtx.base.byClub.values())for(const r of list)addTitle(r.clubId,r.year,r.key,r.label,r);\n"+ " // Snapshot da carreira: historico por clube agregado em uma unica leitura.",'official phase winners in real ranking'),
("const ledger=titles.get(id)||[],titlePoints=ledger.reduce((total,x)=>total+Number(x.points||0),0);", "const ledger=E.rankingTitles18426(s,id,titles.get(id)||[],rankCtx),titlePoints=ledger.reduce((total,x)=>total+Number(x.points||0),0);",'real ranking fixed points'),
("titlePoints,titleCount:ledger.length,titles:ledger,", "titlePoints,titleCount:E.equivalentCount18426(ledger),titles:ledger,", 'real ranking equivalent count'),
("['L','Ligas nacionais'],","['L','Ligas equivalentes (1 por temporada)'],",'column definition'),
("title=\"Ligas nacionais no ciclo de quatro temporadas\"","title=\"Ligas equivalentes no ciclo de quatro temporadas · até 1 por campeonato e ano\"",'ranking header explanation'),
("function v183TitleCategory(row){\n const key=", "function v183TitleCategory(row){\n if(row?.rankCategory==='C'||row?.rankCategory==='L')return row.rankCategory;\n const key=",'independent league cup classification'),
("for(const t of titles){const k=v183TitleCategory(t);counts[k]++;detail[k].push((Number(t?.year)||'')+': '+String(t?.label||t?.name||t?.key||''));}", "for(const t of titles){const k=v183TitleCategory(t),credit=k==='L'?Number(t.rankCredit??1):1;counts[k]+=Math.round(credit*10);detail[k].push((Number(t?.year)||'')+': '+String(t?.label||t?.name||t?.key||'')+(k==='L'?' ('+nf.format(credit)+' L; '+nf.format(t.points||0)+' pts)':''));}",'fractional league display and detail'),
("${pending?'…':counts[k]}</span></td>`", "${pending?'…':nf.format(counts[k]/10)}</span></td>`",'format decimal equivalent count')
]
def asset_map():
 data={}
 for f in sorted(Path(__file__).parent.glob('trophy_assets_18426_*.json')):
  part=json.loads(f.read_text(encoding='utf8'));assert not set(data)&set(part);data.update(part)
 assert set(data)==KEYS,(set(data),KEYS)
 seen=set();total=0
 for key,v in data.items():
  assert v['src'].startswith('data:image/webp;base64,')
  b=base64.b64decode(v['src'].split(',',1)[1],validate=True)
  assert b[:4]==b'RIFF' and b[8:12]==b'WEBP' and len(b)<40000
  assert v['credit'] and v['kind'];sha=hashlib.sha256(b).hexdigest()
  assert sha not in seen;seen.add(sha);total+=len(b)
 assert total<500000
 return data
def gallery_helper():
 return """
// FUTBR_TROPHY_GALLERY_18426: compact offline illustrations.
const v18426TrophyAssets="""+json.dumps(asset_map(),ensure_ascii=False,separators=(',',':'))+r""";
const v18426PreviousPhoto=v59TrophyPhoto;
function v18426TrophyKey(g){
 const key=v18424TrophyKey(g);
 const m=key.match(/^(league:(?:par|per|ven|crc):1):(?:apertura|clausura)$/);
 return m?m[1]:key==='league:col:1:clausura'?'league:col:1':key;
}
v59TrophyPhoto=function(g){
 const key=v18426TrophyKey(g),entry=v18426TrophyAssets[key];
 if(!Object.hasOwn(v18426TrophyAssets,key))return v18426PreviousPhoto(key==='league:col:1'?{...g,key}:g);
 const credit=`<details class="v18423-image-credit" style="position:absolute;z-index:5;left:6px;top:5px;max-width:calc(100% - 12px);font-size:10px;text-align:left;color:white"><summary aria-label="Créditos da imagem" title="Créditos da imagem" style="cursor:pointer;list-style:none;display:grid;place-items:center;width:18px;height:18px;border-radius:50%;background:#0008;color:#fff9;font-weight:700">ⓘ</summary><div style="margin-top:3px;max-height:76px;overflow:auto;max-width:250px;background:#101c18f5;padding:6px;border-radius:6px;line-height:1.35"><strong>${esc(entry.credit)}</strong><br>${esc(entry.kind)}</div></details>`;
 return `<div class="v59-trophy-photo v510-trophy-real ${esc(g.type||'other')}"><img src="${entry.src}" alt="Réplica artística da taça ${esc(g.name)}" loading="lazy" decoding="async">${credit}<span class="v510-trophy-source">RÉPLICA</span></div>`;
};
"""
def patch(s,reverse=False):
 anchor=previous_gallery()
 return apply_edits(s,EDITS+[(anchor,anchor+gallery_helper(),'18 more original offline trophy artworks')],reverse)
def set_version(s,reverse=False):
 for a,b in [("const EDITION='18.425.0';","const EDITION='18.426.0';"),("window.GestorFC.version='18.425.0';window.GestorFC.visualVersion='18.425.0';","window.GestorFC.version='18.426.0';window.GestorFC.visualVersion='18.426.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'version')],reverse)
 return s
def restore_predecessor_18426(source):return set_version(patch(source,True),True)
def verify_18426_inventory(source,audit):
 assert source.count(MARK)==1
 previous=restore_predecessor_18426(source)
 if hashlib.sha256(previous.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Not exact published 18.425')
 count=verify_18425_inventory(previous,audit)
 roundtrip=patch(previous)
 if "const EDITION='18.426.0';" in source:roundtrip=set_version(roundtrip)
 assert roundtrip==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published predecessor'
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18426_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'fixedLeagueSeasonBudget':True,'actualTitleHistoryPreserved':True,'rankOnlyProjection':True,'newTrophies':len(asset_map()),'offlineTrophies':True,'sourceSha256':hashlib.sha256(result.encode()).hexdigest()}
 (root/'balanced-ranking-gallery-18426-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
