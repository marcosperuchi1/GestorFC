"""FutBR 18.387: national-team trophy gallery and historical star badges in scorers.

Read-only UI patch. Saved national titles, player retirement snapshots, historical
statistics, club trophies, career files and ranking totals stay unchanged.
"""
from pathlib import Path
import hashlib, json, subprocess, sys

MARK="FUTBR_NATION_CUPS_RETIRED_STARS_18387"

STAR=r"""
/* FUTBR_RETIRED_STAR_SCORERS_18387
   Look up the retired player's immutable archived star flag even when the
   original player has been removed from the active global player catalogue. */
const v18387RetirementIndexes=new WeakMap();
function v18387RetirementSnapshot(s,id){
 if(!s||typeof s!=='object')return null;
 const records=Array.isArray(s.retirements)?s.retirements:[];
 let cache=v18387RetirementIndexes.get(s);
 if(!cache||cache.records!==records||cache.size!==records.length){
  const byId=new Map();
  for(const r of records)if(r?.id!=null)byId.set(String(r.id),r);
  cache={records,size:records.length,byId};
  v18387RetirementIndexes.set(s,cache);
 }
 return cache.byId.get(String(id))||null;
}
function v18387StarScorer(s,row){
 const id=String(row?.id??'');
 if(!id)return false;
 const live=s?.players?.[id],record=v18387RetirementSnapshot(s,id);
 const career=s?.allTimeStats?.[id];
 return live?.star===true||record?.profile?.star===true||
   record?.star===true||career?.star===true||row?.star===true;
}
function v18387ScorerStarTag(s,row){
 return v18387StarScorer(s,row)
  ?'<span class="star-badge v193-star-glyph v18387-legacy-star" title="Jogador estrela" aria-label="Jogador estrela">★</span>':'';
}
"""

NATIONAL=r"""
/* FUTBR_NATION_CUPS_RETIRED_STARS_18387
   Reuse club-profile tab/trophy classes and the saved national tournament
   winners. This is a read-only gallery, not a rebuild of competition history. */
let v18387NationalActiveCode='',v18387NationalActiveTab='squad';
function v18387NationHonors(code){
 const root=state?.v640National,t=root?.teams?.[code];
 if(!t)return [];
 const byEvent=new Map();
 function add(year,id,name){
  const y=Number(year),event=String(id||name||'').trim();
  if(!event||!Number.isFinite(y)||y<2026)return;
  const key=String(y)+'|'+event.toLocaleLowerCase('pt-BR');
  if(!byEvent.has(key))byEvent.set(key,{
   year:y,id:event,name:String(name||event).trim()
  });
 }
 for(const h of t.titles||[])if(h)add(h.year,h.id||h.key,h.name||h.label);
 for(const h of root.history||[])if(h&&String(h.champion)===String(code))
  add(h.year,h.id||h.key,h.name||root.competitions?.[h.id]?.name);
 return [...byEvent.values()].sort((a,b)=>b.year-a.year||
  a.name.localeCompare(b.name,'pt-BR'));
}
function v18387NationGallery(code){
 const root=state?.v640National,t=root?.teams?.[code],items=v18387NationHonors(code);
 if(!t)return '<div class="empty">Seleção não encontrada.</div>';
 const cards=items.map(h=>
  '<article class="v51-trophy-card v18387-national-trophy">'+
  '<div class="flex between"><span class="v51-cup">'+icon('trophy',21)+'</span>'+
  '<strong class="v51-trophy-count">1<span class="tiny muted">×</span></strong></div>'+
  '<h3>'+esc(h.name)+'</h3><span class="v51-trophy-category">TÍTULO DE SELEÇÃO</span>'+
  '<p class="v51-trophy-seasons">'+esc(String(h.year))+'</p>'+
  '<div class="v51-trophy-clubs"><span>'+v640Flag(code)+' '+esc(t.name)+'</span></div>'+
  '</article>').join('');
 return '<section class="v59-club-gallery v18387-nation-gallery">'+
  '<div class="v59-club-gallery-head"><div><h3>Galeria de troféus da seleção</h3>'+
  '<p>Conquistas desta carreira, com uma taça para cada edição vencida.</p></div>'+
  '<span class="pill warning">'+items.length+' taça(s)</span></div>'+
  (cards?'<div class="v51-trophy-grid">'+cards+'</div>':
    '<div class="v51-gallery-empty"><h3>Nenhuma taça conquistada</h3>'+
    '<p>Os títulos da seleção aparecerão aqui após a conquista.</p></div>')+
  '</section>';
}
const v18387PreviousNationProfile=v737NationalProfileHTML;
v737NationalProfileHTML=function(code){
 const original=v18387PreviousNationProfile(code);
 if(!original||!original.endsWith('</div>'))return original;
 const rosterStart=original.indexOf('<section class="panel v737-national-profile-roster">');
 if(rosterStart<0)return original;
 const nation=String(code);
 const tab=v18387NationalActiveCode===nation?v18387NationalActiveTab:'squad';
 const tabs='<nav class="v523-club-tabs v18387-nation-tabs" aria-label="Abas da ficha da seleção">'+
  [['squad','Elenco'],['trophies','Taças']].map(entry=>
   '<button type="button" data-v18387-nation-tab="'+entry[0]+'" data-v18387-nation-code="'+esc(nation)+'"'+
   ' class="'+(tab===entry[0]?'active':'')+'" aria-selected="'+(tab===entry[0]?'true':'false')+'">'+
   entry[1]+'</button>').join('')+'</nav>';
 const roster=original.slice(rosterStart,-6); // strip only outer profile wrapper
 const body=tab==='trophies'?v18387NationGallery(nation):roster;
 return original.slice(0,rosterStart)+tabs+
  '<div class="v523-club-content v18387-national-tab-content">'+body+'</div></div>';
};
const v18387PreviousOpenNational=v645OpenNationalProfile;
v645OpenNationalProfile=function(code){
 v18387NationalActiveCode=String(code);
 v18387NationalActiveTab='squad';
 return v18387PreviousOpenNational(code);
};
document.addEventListener('click',function(event){
 const target=event.target?.closest?.('[data-v18387-nation-tab]');
 if(!target)return;
 const scope=target.closest('.v645-national-modal');
 if(!scope)return;
 const code=target.getAttribute('data-v18387-nation-code');
 const tab=target.getAttribute('data-v18387-nation-tab');
 if(!code||!['squad','trophies'].includes(tab))return;
 v18387NationalActiveCode=code;v18387NationalActiveTab=tab;
 const root=scope.querySelector('.v645-national-profile');
 if(root)root.innerHTML=v737NationalProfileHTML(code);
 event.preventDefault();event.stopPropagation();
},true);
window.GestorFC=window.GestorFC||{};
window.GestorFC.nationalTrophiesAndHistoricalStars18387={
 version:'18.387.0',readOnly:true,
 trophyRows:v18387NationHonors,
 retiredStar:v18387StarScorer
};
"""

STYLE=r"""
<style id="futbr-nation-trophies-retired-stars-18387">
#modal-root .v18387-nation-tabs{display:flex;flex-wrap:wrap;gap:6px}
#modal-root .v18387-national-tab-content{min-height:0}
#modal-root .v18387-nation-gallery{padding:12px;overflow:auto;max-height:58vh}
#modal-root .v18387-nation-gallery .v51-trophy-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
#modal-root .v18387-national-trophy{min-width:0}
#modal-root .v18387-national-trophy .v51-trophy-clubs span{display:inline-flex;align-items:center;gap:6px}
.v615-ranking-scroll .v18387-legacy-star{margin-left:5px;vertical-align:middle;color:var(--gold,#e9c779)}
@media(max-width:950px){#modal-root .v18387-nation-gallery .v51-trophy-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:580px){#modal-root .v18387-nation-gallery .v51-trophy-grid{grid-template-columns:minmax(0,1fr)}}
</style>
"""

def once(text,old,new,label):
 count=text.count(old)
 if count!=1:raise RuntimeError(f'{label}: unique original anchor required, found {count}')
 return text.replace(old,new,1)

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: apply_national_trophies_retired_stars_18387.py <prepared-project>')
 root=Path(sys.argv[1]).resolve()
 file=root/'src/index.html'
 s=file.read_text(encoding='utf-8')
 if MARK in s:raise RuntimeError('18.387 national trophies patch already installed')
 for mark in ('FUTBR_NONBLOCKING_STARTUP_18386','FUTBR_PLAYER_TROPHIES_GROUPED_18384',
              'FUTBR_SCORER_IDENTITY_18379','function v737NationalProfileHTML(code)',
              'function v18220ScorersContent(s=state,f=v18220Filter())'):
  if mark not in s:raise RuntimeError('18.387 requires original feature '+mark)
 start=s.index('/* FUTBR_SCORERS_IN_SCOPE_18220_START */')
 end=s.index('/* FUTBR_SCORERS_IN_SCOPE_18220_END */',start)
 before,block,after=s[:start],s[start:end],s[end:]
 needle="'+player+'</td><td>'+v18220NationHTML"
 replacement="'+player+v18387ScorerStarTag(s,row)+'</td><td>'+v18220NationHTML"
 block=once(block,needle,replacement,'scorer name cell')
 block=once(block,'/* FUTBR_SCORERS_IN_SCOPE_18220_START */',
  '/* FUTBR_SCORERS_IN_SCOPE_18220_START */\\n'+STAR,'scorer source insertion')
 s=before+block+after
 bridge='window.GestorFC.render=render;\\nwindow.GestorFC.fontSettings18376='
 s=once(s,bridge,NATIONAL+'\\n'+bridge,'national UI bridge')
 s=once(s,'</body>',STYLE+'\\n</body>','gallery CSS')
 if s.count(MARK)!=1:raise RuntimeError('18.387 UI marker duplicated or missing')
 for code,label in [(STAR,'scorers star'),(NATIONAL,'national trophy gallery')]:
  check=subprocess.run(['node','--check','-'],input=code,text=True,capture_output=True,timeout=30)
  if check.returncode:raise RuntimeError('Invalid '+label+' JS: '+check.stderr[-1800:])
 file.write_text(s,encoding='utf-8')
 report={'ok':True,'version':'18.387.0','readOnlyUI':True,
  'nationalTitlesUseSavedWinningTeams':True,'nationalHistoryFallback':True,
  'oneTrophyPerCompetitionEdition':True,'clubTrophyGridReused':True,
  'retiredStarsUseArchivedProfile':True,'allTimeStarFallback':True,
  'retirementsAndCareerStatsUntouched':True,'sourceSha256':hashlib.sha256(s.encode()).hexdigest()}
 (root/'nation-trophies-stars-18387-install.json').write_text(
  json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
