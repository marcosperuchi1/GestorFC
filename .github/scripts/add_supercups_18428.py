"""Add ten simulated supercups to the native engine's existing preseason dates."""
from pathlib import Path
import sys,json,hashlib
VERSION='18.428.0'
PREDECESSOR='18.427.0'
PUBLISHED_PREDECESSOR_SHA256='97d726fce51efb9135dd44ba17d3237ca81281a923a81baeaac29e25a68bad7f'
MARK='FUTBR_SUPERCUPS_18428'
# Calendar adaptations: the game has one annual season. Italy uses the
# confirmed 2026/27 single match; Turkey uses its announced last four-club
# edition (2027 in our calendar) then returns to its single-game format.
# Spain preserves four clubs. No invented previous-season results.
ENGINE=r"""
  /* FUTBR_SUPERCUPS_18428 */
  const V18428_SUPERCUPS=[
    ['eng','supercup_eng','FA Community Shield','FA','league',true],
    ['esp','supercup_esp','Supercopa da Espanha','RFEF','four',true],
    ['ita','supercup_ita','Supercoppa Italiana','FIGC','cup',true],
    ['ger','supercup_ger','Supercopa da Alemanha','DFL','league',false],
    ['fra','supercup_fra','Trophée des Champions','LFP','league',true],
    ['por','supercup_por','Supertaça Cândido de Oliveira','FPF','cup',true],
    ['ned','supercup_ned','Johan Cruyff Shield','KNVB','league',false],
    ['bel','supercup_bel','Supercopa da Bélgica','RBFA','cup',false],
    ['tur','supercup_tur','Supercopa da Turquia','TFF','turkey',true]
  ];
  function v18428Tie(a,b){return {a,b,score:[0,0],winner:null,results:[]};}
  function v18428Previous(s,ct){
    const year=Number(s.year)-1,valid=id=>!!id&&team(s,id)?.country===ct;
    const world=(s.worldHistory||[]).find(h=>Number(h?.year)===year);
    const row=world?.countries?.find(r=>r.country===ct);
    const archive=key=>{
      const rows=(s.v18322Champions||[]).filter(r=>Number(r?.year)===year&&r.competition===key);
      if(!rows.length)return null;
      const champions=new Set(rows.map(r=>r.champion).filter(Boolean)),runners=new Set(rows.map(r=>r.runner||r.runnerUp).filter(Boolean));
      return {champion:champions.size===1?[...champions][0]:null,runner:runners.size===1?[...runners][0]:null};
    };
    const league=archive('league:'+ct+':1'),cup=archive('cup:'+ct);
    // Archived results only; conflicts between the two sources are not
    // resolved by club strength or random draw.
    const choose=(a,b)=>a&&b&&a!==b?null:valid(a||b)?a||b:null;
    const champion=choose(row?.champion,league?.champion),cupWinner=choose(row?.cup,cup?.champion);
    if(!champion||!cupWinner)return null;
    let leagueRunner=choose(row?.leagueRunnerUp,league?.runner),cupRunner=choose(row?.cupRunner,cup?.runner);
    const prev=s.previousPlacements?.[ct]||[];
    // previousPlacements is the prior season's ordered table. For older
    // saves, the exact-year position snapshot is an independent fallback.
    const snapshot=(s.v652ClubPerformanceHistory||[]).find(h=>Number(h?.year)===year);
    const archivedOrder=Object.entries(snapshot?.clubs||{}).filter(([id,r])=>valid(id)&&Number(r?.division)===1&&Number(r?.leaguePos)>0).sort((a,b)=>Number(a[1].leaguePos)-Number(b[1].leaguePos)).map(([id])=>id);
    const trustworthy=order=>Array.isArray(order)&&order.length>=2&&order[0]===champion&&(!leagueRunner||order[1]===leagueRunner)&&new Set(order).size===order.length;
    const order=(trustworthy(prev)?prev:trustworthy(archivedOrder)?archivedOrder:[]).filter(valid);
    if(!leagueRunner&&order[1])leagueRunner=order[1];
    if(leagueRunner===champion)leagueRunner=null;
    if(cupRunner===cupWinner)cupRunner=null;
    return {champion,cupWinner,leagueRunner,cupRunner,order};
  }
  function v18428NationalPlan(s,rule){
    const [ct,id,name,conf,mode,neutral]=rule,p=v18428Previous(s,ct);
    if(!p)return null;
    const {champion:L,cupWinner:C,leagueRunner:l2,cupRunner:c2,order}=p;
    let pairs,qualification;
    if(mode==='four'){
      // RFEF: keep both cup finalists, fill two league places in table order.
      if(!c2||!l2)return null;
      const league=[...new Set([L,l2,...order])].filter(x=>x!==C&&x!==c2).slice(0,2);
      if(league.length!==2)return null;
      pairs=[[C,league[1]],[c2,league[0]]];
      qualification='Finalistas da Copa do Rei e dois melhores da liga ainda não classificados. Semifinais e final em jogo único.';
    }else if(mode==='turkey'&&Number(s.year)===2027){
      if(!l2||!c2)return null;
      // TFF: league winner x cup runner, cup winner x league runner.
      // Merge duplicate places, prioritising the two champions. Fill only
      // with the next actually ranked first-division teams.
      const fill=[...new Set([L,C,l2,c2,...order])].filter(Boolean);
      const unique=fill.slice(0,4);
      if(unique.length!==4)return null;
      if(L===C){pairs=[[L,c2],[l2,unique.find(x=>x!==L&&x!==c2&&x!==l2)]];}
      else{
        const used=new Set([L,C]),take=id=>{const pick=id&&!used.has(id)?id:unique.find(x=>!used.has(x));if(pick)used.add(pick);return pick;};
        // Reserve distinct finalists before giving a vacant berth to a
        // higher ranked league club.
        const left=c2!==L&&c2!==C?c2:null,right=l2!==L&&l2!==C&&l2!==left?l2:null;
        if(left)used.add(left);if(right)used.add(right);
        const a=left||take(null),b=right||take(null);pairs=[[L,a],[C,b]];
      }
      // Both cup finalists and both league leaders may coincide; the
      // remaining places are filled strictly from the archived league order.
      if(pairs.some(pair=>pair.some(x=>!x))||new Set(pairs.flat()).size!==4){
        if(L===C&&l2===c2&&unique.length===4)pairs=[[L,c2],[unique[2],unique[3]]];
        else return null;
      }
      qualification='Campeão e vice da liga, campeão e vice da copa; vagas repetidas seguem a classificação da liga. Semifinais e final em jogo único.';
    }else{
      const fallback=mode==='league'?l2:c2,rival=L===C?fallback:C;
      if(!rival||rival===L)return null;
      pairs=[ct==='ger'?[rival,L]:[L,rival]];
      qualification='Campeão nacional x campeão da copa. Em caso de dobradinha, disputa o vice '+(mode==='league'?'da liga':'da copa')+'. Partida única.';
    }
    const ids=pairs.flat();
    if(ids.some(x=>!x||team(s,x)?.country!==ct)||new Set(ids).size!==ids.length)return null;
    return {id,name,conf,ct,neutral,ids,pairs,qualification};
  }
  function v18428UEFAPlan(s){
    const prev=Number(s.year)-1;
    const winner=id=>{
      const rows=(s.internationalHistory||[]).filter(r=>Number(r.year)===prev&&r.id===id);
      const champions=[...new Set(rows.map(r=>r.champion).filter(Boolean))];
      return champions.length===1&&team(s,champions[0])?champions[0]:null;
    };
    const a=winner('ucl'),b=winner('uel');
    if(!a||!b||a===b)return null;
    return {id:'uefa_supercup',name:'UEFA Super Cup',conf:'UEFA',ct:null,neutral:true,ids:[a,b],pairs:[[a,b]],qualification:'Campeões da Champions League e da Europa League da temporada anterior. Partida única.'};
  }
  function v18428AddDates(s,dates){
    if(Number(s.year)<=2026)return dates;
    const national=V18428_SUPERCUPS.map(rule=>v18428NationalPlan(s,rule)).filter(Boolean),uefa=v18428UEFAPlan(s);
    const plans=[...national,...(uefa?[uefa]:[])];
    if(!plans.length)return dates;
    // Existing Supercopa Rei and Recopa dates are unchanged. Occupancy
    // includes all potential finalists, so a future UEFA finalist cannot
    // inadvertently be assigned twice on the same jornada.
    const occupied=dates.map(d=>new Set(s.competitions[d.competition]?.participants||[]));
    function place(plan,phase,after=-1){
      let index=after+1;
      while(index<dates.length&&plan.ids.some(id=>occupied[index].has(id)))index++;
      if(index===dates.length){
        dates.push({type:'supercup',round:0,label:'Supercopas europeias',fixtures:[]});
        occupied.push(new Set());
      }
      const d=dates[index];d.v18428Stages??=[];d.v18428Stages.push({id:plan.id,phase});
      if(!String(d.label).includes('Supercopas europeias'))d.label+=' / Supercopas europeias';
      for(const id of plan.ids)occupied[index].add(id);
      return index;
    }
    for(const plan of plans){
      if(s.competitions[plan.id])throw Error('Supercopa já criada: '+plan.id);
      const c=newCompetition(s,plan.id,plan.name,plan.conf,'supercup',plan.ids);
      c.v18428Supercup=true;c.v18428Neutral=plan.neutral;c.qualification=plan.qualification+' Calendário adaptado à pré-temporada anual.';
      // Empty actions are intentional, as for Supercopa Rei and Recopa:
      // the continental scheduler must not generate these games again.
      // The native bracket uses rounds when there are no actions.
      if(plan.pairs.length===2){
        c.rounds.sf=plan.pairs.map(([a,b])=>v18428Tie(a,b));
        c.rounds.final=[v18428Tie(null,null)];
        const semi=place(plan,'sf');place(plan,'final',semi);
      }else{
        c.rounds.final=plan.pairs.map(([a,b])=>v18428Tie(a,b));place(plan,'final');
      }
    }
    dates.forEach((d,i)=>d.v18428Order=i);
    return dates;
  }
  function v18428Prepare(s,d){
    const additions=[],used=new Set(s.competitions[d.competition]?.participants||[]);
    // Reject inconsistent or incomplete stages before mutating a fixture.
    for(const {id,phase} of d.v18428Stages||[]){
      const c=s.competitions[id];
      if(!c?.v18428Supercup||!['sf','final'].includes(phase))throw Error('Supercopa: etapa não reconhecida');
      let ties=c.rounds[phase];
      if(phase==='final'&&c.rounds.sf?.length){
        const winners=c.rounds.sf.map(t=>t.winner);
        if(winners.length!==2||!winners[0]||!winners[1]||winners[0]===winners[1])throw Error(c.name+': semifinal ainda não concluída');
        const previous=ties?.[0];
        if(previous?.a||previous?.b){if(previous.a!==winners[0]||previous.b!==winners[1])throw Error(c.name+': final conflitante');}
        else ties=[v18428Tie(...winners)];
      }
      if(!ties?.length)throw Error(c.name+': confronto ausente');
      const fixtures=[];
      for(const [i,tie] of ties.entries()){
        const {a,b}=tie;
        if(!a||!b||a===b||!team(s,a)||!team(s,b)||used.has(a)||used.has(b)||!c.participants.includes(a)||!c.participants.includes(b))throw Error(c.name+': calendário de supercopas conflitante');
        used.add(a);used.add(b);
        const key='SC'+s.year+'-'+id+'-'+phase+'-'+i;
        const existing=d.fixtures.find(f=>f.id===key);
        if(existing){
          if(existing.home!==a||existing.away!==b||existing.competition!==id||existing.phase!==phase)throw Error(c.name+': partida já gravada com outro confronto');
        }else fixtures.push({id:key,home:a,away:b,competition:id,country:'international',division:null,phase,tieIndex:i,leg:1,legs:1,knockout:true,aggregate:[0,0],final:phase==='final',neutral:c.v18428Neutral,result:null});
      }
      additions.push({c,phase,ties,fixtures});
    }
    for(const x of additions){x.c.rounds[x.phase]=x.ties;d.fixtures.push(...x.fixtures);}
  }
"""
NAMES={'supercup_eng':'FA Community Shield','supercup_esp':'Supercopa da Espanha','supercup_ita':'Supercoppa Italiana','supercup_ger':'Supercopa da Alemanha','supercup_fra':'Trophée des Champions','supercup_por':'Supertaça Cândido de Oliveira','supercup_ned':'Johan Cruyff Shield','supercup_bel':'Supercopa da Bélgica','supercup_tur':'Supercopa da Turquia','uefa_supercup':'UEFA Super Cup'}
# Exact native anchors. No new executable script or transport is added.
EDITS=[
 ("  function v511SetupSupercups(s){const p=v511PreviousSupercupTeams(s),dates=[];",ENGINE+"\n  function v511SetupSupercups(s){const p=v511PreviousSupercupTeams(s),dates=[];",'native worker-safe supercup rules'),
 ("    return dates;\n  }\n  function v628SpreadRounds", "    return v18428AddDates(s,dates);\n  }\n  function v628SpreadRounds",'extend existing preseason'),
 ("    d.prepared=true;\n    if(d.type==='supercup'){const c=s.competitions[d.competition];", "    if(d.type==='supercup'&&d.v18428Stages?.length)v18428Prepare(s,d);\n    d.prepared=true;\n    if(d.type==='supercup'){const c=s.competitions[d.competition];",'native per-competition match preparation'),
 ("if(d.type==='supercup')return -9+(Number(d.round)||0)*.35;", "if(d.type==='supercup')return -9+(Number(d.v18428Order??d.round)||0)*.35;",'chronological shared preseason dates'),
 ("const prize=c.id==='cwc'?250000000:", "const prize=c.v18428Supercup?Math.round((c.id==='uefa_supercup'?6000000:2500000)*financeFactor58(t)):c.id==='cwc'?250000000:",'modest independent simulated prizes'),
 ("awardCoach(s,t,c.id,c.name,c.id==='cwc'?350:c.id==='icup'?220:150);", "awardCoach(s,t,c.id,c.name,c.v18428Supercup?(c.id==='uefa_supercup'?80:50):c.id==='cwc'?350:c.id==='icup'?220:150);",'coach credit distinct from continental majors'),
 ("if(c.id!=='mls')s.internationalHistory.unshift({year:s.year,id:c.id,name:c.name,champion:c.champion,points});", "if(c.id!=='mls'){const r={year:s.year,id:c.id,name:c.name,champion:c.champion,points};if(c.v18428Supercup){const tie=c.rounds.final[0];r.runner=r.runnerUp=tie.a===c.champion?tie.b:tie.a;r.points={};}s.internationalHistory.unshift(r);}",'save actual champion and runner-up, title-only rank points'),
 ("function v652CompetitionPoints(c){\n    const points={};","function v652CompetitionPoints(c){\n    if(c?.v18428Supercup)return {};\n    const points={};",'no extra performance coefficient'),
 ("if(key==='recopa')return 7;\n    if(key==='supercopa_bra')return 4;","if(key==='recopa'||key==='uefa_supercup')return 7;\n    if(key==='supercopa_bra'||key.startsWith('supercup_'))return 4;",'engine supercup title weights'),
 ("if(k==='recopa')return 7;if(k==='supercopa_bra')return 4;", "if(k==='recopa'||k==='uefa_supercup')return 7;if(k==='supercopa_bra'||k.startsWith('supercup_'))return 4;",'incremental rank title weights'),
 ("if(cat==='R')return k.includes('supercopa')?4:7;", "if(cat==='R')return k.includes('supercopa')||k.startsWith('supercup_')?4:7;",'active ranking R category weights'),
 ("if(!c||c.id==='mls')continue;const points={};","if(!c||c.id==='mls'||c.v18428Supercup)continue;const points={};",'legacy live rank no extra match points'),
 ("V51_CUPS.supercopa_bra='Supercopa Rei';", "V51_CUPS.supercopa_bra='Supercopa Rei';Object.assign(V51_CUPS,"+json.dumps(NAMES,ensure_ascii=False,separators=(',',':'))+");",'lasting names for trophy and historical selectors'),
 ("return state?.competitions?.[key]?.name||String(key||'Competição').toUpperCase();", "return state?.competitions?.[key]?.name||((String(key).startsWith('supercup_')||key==='uefa_supercup')?V51_CUPS[key]:null)||String(key||'Competição').toUpperCase();",'stable historical supercup names even if current edition absent'),
 ("championName:v18322ClubName(s,h.champion),runner:null,runnerName:'',scorers:[],legacy:true};", "championName:v18322ClubName(s,h.champion),runner:(String(h.id).startsWith('supercup_')||h.id==='uefa_supercup')?teamId(h.runnerUp||h.runner):null,runnerName:(String(h.id).startsWith('supercup_')||h.id==='uefa_supercup')&& (h.runnerUp||h.runner)?v18322ClubName(s,h.runnerUp||h.runner):'',scorers:[],legacy:true};",'preserve known vice in history fallback'),
 ("if(String(record.key)==='supercopa_bra'){x.name='Supercopa Rei';x.type='cup';}", "if(String(record.key)==='supercopa_bra'||String(record.key).startsWith('supercup_')){x.name=V51_CUPS[record.key]||x.name;x.type='cup';}",'national supercup trophies in domestic category')
]
def patch(source,reverse=False):
 from optimize_runtime_18421 import apply_edits
 return apply_edits(source,EDITS,reverse)
def set_version(s,reverse=False):
 from optimize_runtime_18421 import apply_edits
 for a,b in [("const EDITION='18.427.0';","const EDITION='18.428.0';"),("window.GestorFC.version='18.427.0';window.GestorFC.visualVersion='18.427.0';","window.GestorFC.version='18.428.0';window.GestorFC.visualVersion='18.428.0';")]:
  if (b if reverse else a) in s:s=apply_edits(s,[(a,b,'version')],reverse)
 return s
def restore_predecessor_18428(source):return set_version(patch(source,True),True)
def verify_18428_inventory(source,audit):
 from add_lower_division_trophies_18427 import verify_18427_inventory
 from fix_career_start_preview_18394 import executable_inventory
 assert source.count(MARK)==1
 previous=restore_predecessor_18428(source)
 if hashlib.sha256(previous.encode('utf8')).hexdigest()!=PUBLISHED_PREDECESSOR_SHA256:raise RuntimeError('Not exact published 18.427')
 count=verify_18427_inventory(previous,audit)
 roundtrip=patch(previous)
 if "const EDITION='18.428.0';" in source:roundtrip=set_version(roundtrip)
 assert roundtrip==source
 before,after=executable_inventory(previous),executable_inventory(source)
 assert [(x['attrs'],x['id'],x['main']) for x in before]==[(x['attrs'],x['id'],x['main']) for x in after] and len(after)==count
 return count
def main():
 root=Path(sys.argv[1]);p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert hashlib.sha256(s.encode('utf8')).hexdigest()==PUBLISHED_PREDECESSOR_SHA256,'Not exact published predecessor'
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
 result=patch(s);assert patch(result,True)==s and verify_18428_inventory(result,audit)==128
 p.write_text(result,encoding='utf8')
 report={'ok':True,'version':VERSION,'exactPredecessorVerified':True,'tenCompetitions':len(NAMES),'nativeEngine':True,'sharedPreseason':True,'preservedAssets':True,'noRetroactiveMigration':True,'titleOnlyRankPoints':True,'sourceSha256':hashlib.sha256(result.encode('utf8')).hexdigest()}
 (root/'supercups-18428-install.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
