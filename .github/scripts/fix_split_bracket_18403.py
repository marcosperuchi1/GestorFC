"""Render league playoffs with the existing mirrored cup bracket, without altering saves or fixtures."""
import hashlib,json,sys
from pathlib import Path

UI=r"""
/* FUTBR_SPLIT_CUP_BRACKET_18403 */
// Adapt split-season data to the existing cup UI, retaining the original tie
// indices for details and the exact engine topology, even before teams qualify.
function v18403SplitBracket(ct,M,period){
 const P=M.periods[period],ven=ct==='ven',scope='split:'+ct+':'+period,meta=ven?'v18402VEN':'v18401AR';
 const kinds=ven?['qf','sf','final']:['r16','qf','sf','final'],refs=new Map();
 for(const [day,d] of (state.schedule||[]).entries())for(const f of d.fixtures||[]){
  const x=f[meta];if(x?.period!==period||!kinds.includes(x.phase)||x.tie==null)continue;
  const k=x.phase+':'+x.tie;if(!refs.has(k))refs.set(k,[]);refs.get(k).push({f,day});
 }
 const stages=kinds.map(phase=>{
  const count=v222StageCount(phase),legs=ven?2:1;
  const nodes=Array.from({length:count},(_,index)=>{
   const t=P.ties?.[phase]?.[index],actualRefs=refs.get(phase+':'+index)||[];
   const a=t?.a||t?.home||null,b=t?.b||t?.away||null;
   const fixtures=actualRefs.map(x=>({...x,f:{...x.f}}));
   // Compact live snapshots and older saves can have results before schedule
   // hydration. Recover displayed scores, not fabricated playable fixtures.
   const results=ven?(t?.results||[]):t?.result?[t.result]:[];
   for(const [i,result] of results.entries()){
    const leg=i+1,existing=fixtures.find(x=>(Number(x.f.leg)||1)===leg);
    if(existing){if(!existing.f.result)existing.f.result=result;continue;}
    const home=legs===2&&leg===1?b:a,away=home===a?b:a;
    fixtures.push({f:{home,away,leg,legs,result},day:-1});
   }
   const played=fixtures.filter(x=>!!x.f.result).length,latest=results.at(-1)||fixtures.filter(x=>x.f.result).at(-1)?.f.result;
   const score=played?(ven?t?.score:t?.result?[t.result.home,t.result.away]:null):null;
   // Only open match details for real calendar fixtures; placeholders never
   // link to synthetic IDs or an unknown date.
   const actual=!!(a&&b&&actualRefs.length&&fixtures.every(x=>x.day>=0));
   return {id:scope+':'+phase+':'+index,phase,index,a,b,legs,fixtures,played,score,winner:t?.winner||null,pens:Array.isArray(latest?.pens)?latest.pens:null,actual,pendingCount:1};
  });
  return {key:phase,title:v222StageLabel(phase),count,legs,nodes,v18403Split:ct};
 });
 return {scope,title:(ven?'Venezuela':'Argentina')+' · '+M.year+' · '+(period==='apertura'?'Apertura':'Clausura'),champion:P.champion,stages};
}
function v18403TreeOrder(spec){
 const arg=spec.stages.final.v18403Split==='arg';
 const order=arg?{r16:[0,7,3,4,1,6,2,5],qf:[0,3,1,2],sf:[0,1],final:[0]}:{qf:[0,1,2,3],sf:[0,1],final:[0]};
 const tree={r16:[],qf:[],sf:[],final:[]};
 for(const [k,indices] of Object.entries(order))if(spec.stages[k]){
  const nodes=v222PendingNodes(spec.stages[k],k);tree[k]=indices.map(i=>({...nodes[i]}));
 }
 // Propagate only confirmed winners, never provisional standings. Preserve
 // actual home/away order once the engine has created the next match.
 for(const [from,to] of [['r16','qf'],['qf','sf'],['sf','final']]){
  if(!tree[from].length)continue;
  tree[to].forEach((n,i)=>{if(!n.a)n.a=tree[from][2*i]?.winner||null;if(!n.b)n.b=tree[from][2*i+1]?.winner||null;});
 }
 return tree;
}
const v18403BaseBracketModel=v51BracketModel;
v51BracketModel=function(scope){
 const m=/^split:(arg|ven):(apertura|clausura)$/.exec(String(scope||''));
 if(m){const M=v18402Model(m[1]);return M?.periods?.[m[2]]?v18403SplitBracket(m[1],M,m[2]):null;}
 return v18403BaseBracketModel(scope);
};
function v18403PlayoffBoard(ct,M,period,absolute){
 const model=v18403SplitBracket(ct,M,period);
 return '<div class="v18403-bracket-scroll"><div class="v18403-cup-body">'+v222ClassicBracket(model,model.scope,false,true)+'</div>'+ (absolute?'<div class="v18403-absolute">'+absolute+'</div>':'')+'</div>';
}
"""
CSS=r"""
<style id="futbr-split-cup-bracket-18403">
.v18403-bracket-scroll{flex:1 1 auto;min-height:0;min-width:0;display:flex;flex-direction:column;overflow:auto}
.v18403-cup-body{flex:1 0 auto;min-height:560px;min-width:0;display:flex;flex-direction:column}
.v18403-cup-body>.v222-bracket-board{height:auto!important;flex:1 1 auto;min-height:560px!important;min-width:0}
.v18403-cup-body>.v222-start-r16{min-width:1060px!important}
.v18403-cup-body>.v222-start-qf{min-width:760px!important}
.v18403-absolute{flex:0 0 auto;padding:8px;max-width:540px;width:100%;margin:0 auto}
.v18402-split-panel .v18403-expand{white-space:nowrap}
</style>
"""

def replace(s,a,b):
 assert s.count(a)==1, f'Expected one anchor ({s.count(a)}): {a[:120]}'
 return s.replace(a,b,1)

def main():
 root=Path(sys.argv[1]).resolve();p=root/'src/index.html';s=p.read_text(encoding='utf8')
 binary=root/'src/assets/data/rosters.v310.bin';digest=hashlib.sha256(binary.read_bytes()).hexdigest()
 # Same renderer as cups (including fullscreen and click handlers).
 s=replace(s,'function v222TreeOrder(spec){','function v222TreeOrder(spec){\n if(spec.stages.final?.v18403Split)return v18403TreeOrder(spec);')
 s=replace(s,'function v18402SplitPage(ct,M){',UI+'\nfunction v18402SplitPage(ct,M){')
 a="""+tabs+'</div></div>';"""
 b="""+tabs+(phase==='playoffs'&&(!ven||M.format!=='quadrangular')?'<button type="button" class="btn small secondary v18403-expand" data-v59-action="open-bracket" data-scope="split:'+ct+':'+period+'">Expandir</button>':'')+'</div></div>';"""
 s=replace(s,a,b)
 a="""    content='<div class="v216-mls-playoffs">'+quad+'<div class="v18402-bracket" style="--v18402-columns:'+Math.min(4,stages.length+(absolute?1:0))+'">'+stages.map(([k,n])=>v18402Stage(n,P.ties[k]||[])).join('')+absolute+'</div></div>';"""
 s=replace(s,a,"""    if(!ven||M.format!=='quadrangular')content=v18403PlayoffBoard(ct,M,period,absolute);
    else """+a.lstrip())
 s=replace(s,'</head>',CSS+'\n</head>')
 p.write_text(s,encoding='utf8')
 assert digest==hashlib.sha256(binary.read_bytes()).hexdigest()
 report={'ok':True,'version':'18.403.0','existingCupRendererReused':True,'fixedEngineTopology':True,'unchangedRosterBinary':True,'presentationOnly':True}
 (root/'split-bracket-18403-install.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
