"""CI tests use the actual reviewed runtime code, legacy reader and real DOM."""
from pathlib import Path
import sys,json,hashlib,subprocess,tempfile
from match_center_fast_saves_18431 import *
from optimize_runtime_18421 import writer_patch,NEW_ENCODE,OLD_ENCODE,unpacker_patch
from test_disk_player_reuse_18417 import preflight_ui,player_codec,codec_from_source,slice_code
from fix_save_memory_runtime_18373 import ARCHIVE_CODEC
from optimize_career_sync_load_18382 import LOAD
from disk_first_return_18417 import WORKER
from improve_runtime_18423 import worker_patch
FIELDS=('ok','argentineCupCorrect','brazilCupCorrect','leagueCupCorrect','continentalCorrect','nationalCorrect','splitLeagueCorrect','neutralScores','incrementalDOM','fullWidthResponsive','matchControlsPreserved','canonicalWorkerUiReuse','identicalHistoryRestored','changedHistoryPersisted','legacyReaderCompatible','previousSavePreservedOnFailure','boundedSingleFlight','unknownLargeCollectionSharded','serializedPlayerOnce')
def run(code):
 with tempfile.TemporaryDirectory() as d:
  f=Path(d)/'test.cjs';f.write_text(code,encoding='utf8')
  r=subprocess.run(['node','--max-old-space-size=768',str(f)],capture_output=True,text=True,timeout=180)
  if r.returncode:raise RuntimeError(r.stderr[-6000:])
  return json.loads(r.stdout.strip().splitlines()[-1])
PRELUDE=r"""
const A=require('node:assert/strict');
const names={arg:'Copa Argentina',bra:'Copa do Brasil',eng:'FA Cup'};
const E={team:(s,id)=>s.teams.find(t=>t.id===id)};
const v538CompName=key=>key.startsWith('cup:')?names[key.split(':')[1]]||'Copa':key.startsWith('league:')?'Argentina · 1ª divisão':key;
const v196PhaseName=p=>({r16:'Oitavas de final',qf:'Quartas de final',sf:'Semifinais',final:'Final',groups:'Fase de grupos'}[p]||p);
const v216CupRoundTitle=(c,r,n)=>c==='bra'?['1ª fase','2ª fase','3ª fase','4ª fase','5ª fase','Oitavas de final','Quartas de final','Semifinais','Final'][r]:['Preliminar','Fase de 64','Fase de 32','Oitavas de final','Quartas de final','Semifinais','Final'][r];
const v737NationalCompetitionLabel=(root,f,d)=>root.competitions[f.competition].name+' · Final';
const v641NationalCompetitionName=(s,k)=>'Seleções · '+k;
"""
TITLE_TEST=r"""
const s={day:0,teams:[{id:'a',country:'arg',division:1}],competitions:{efl_cup:{name:'Copa da Liga Inglesa'},lib:{name:'Libertadores'}},v640National:{competitions:{wc:{name:'Copa do Mundo'}}},schedule:[]};
const test=(stage,m,expected)=>{s.schedule=[stage];A.equal(v18431MatchTitle(s,m),expected);};
const arg={id:'arg',home:'a',away:'b',country:'arg',leg:1,legs:1},bra={id:'bra',home:'c',away:'d',country:'bra',braRound:4,leg:1,legs:2};
const day={label:'Copas nacionais - fase 4 / Copa do Brasil - 5ª fase - ida',type:'cup',otherCupRound:3,braRound:4,round:3,fixtures:[arg,bra]};
test(day,{fixtureId:'arg',comp:'cup',home:'a'},'Copa Argentina · Oitavas de final');
test(day,{fixtureId:'bra',comp:'cup',home:'c'},'Copa do Brasil · 5ª fase · Ida');
test({type:'leaguecup',fixtures:[{id:'efl',competition:'efl_cup',phase:'sf',legs:2,leg:2}]},{fixtureId:'efl',comp:'international'},'Copa da Liga Inglesa · Semifinais · Volta');
test({type:'international',fixtures:[{id:'lib',competition:'lib',phase:'groups'}]},{fixtureId:'lib',competition:'lib'},'Libertadores · Fase de grupos');
test({type:'national',label:'Data FIFA',nationalFixtures:[{id:'nat',competition:'wc'}]},{v1888National:true,v1888FixtureId:'nat'},'Copa do Mundo · Final');
test({type:'league',round:12,fixtures:[{id:'split',country:'arg',division:1,v18401AR:{period:'clausura',phase:'regular',round:9}}]},{fixtureId:'split',comp:'league',home:'a'},'Argentina · 1ª divisão · Clausura · Rodada 9');
test({type:'cup',fixtures:[]},{fixtureId:'lost',comp:'cup',home:'a'},'Copa Argentina');
const x={minute:65,sides:[{goals:4},{goals:1}]};A.equal(v513ScoreClass(x,0),v513ScoreClass(x,1));A.equal(v513ScoreClass(x,0),'v18431-score-neutral');
console.log(JSON.stringify({argentineCupCorrect:true,brazilCupCorrect:true,leagueCupCorrect:true,continentalCorrect:true,nationalCorrect:true,splitLeagueCorrect:true,neutralScores:true}));
"""
STORAGE_STUB=r"""
const A=require('node:assert/strict'),crypto=require('node:crypto'),v8=require('node:v8');if(!globalThis.crypto)globalThis.crypto=crypto.webcrypto;
const STORE='career',KEY=STORE,FORMAT='GFC_SHARDED_171',V171_FORMAT=FORMAT,shards=['players','teams','coaches','schedule','competitions','competitionStats','allTimeStats'],SHARDS=[...shards,'v555CareerArchive','v538CareerArchive','scorerArchive','history','crestOverrides'],SHARD_SET=new Set(SHARDS),V171_SHARDS=SHARDS;
const clone=x=>structuredClone(x),own=(x,k)=>Object.prototype.hasOwnProperty.call(x,k);
let disk=new Map(),state=null,diskRevision=0,checkpoint=null,fail=false,requests=0,rowsWritten=0,maxBatch=0,active=0,maxActive=0,playerRequests=0,rootBytes=0;
async function writeMany(entries){if(fail)throw Error('injected transaction failure');A(entries.length<=4);A.equal(active,0);active++;maxActive=Math.max(maxActive,active);maxBatch=Math.max(maxBatch,entries.length);requests++;rowsWritten+=entries.length;
 if(entries.some(e=>e.key.includes(':players:'))){A(entries.length===1);playerRequests++;}
 await Promise.resolve();for(const e of entries)disk.set(e.key,clone(e.value));active--;}
const v18181RawWriteMany=writeMany,read=async k=>disk.has(k)?clone(disk.get(k)):null,readRaw=read,readMany=async keys=>{A(keys.length<=4);return Promise.all(keys.map(read))};
const database=async()=>null,v171ShardKey=(t,k,i)=>KEY+':v171:'+t+':'+k+':'+i,v171DropManifest=async()=>{},yieldUI=()=>Promise.resolve(),v18422WorkerYield=yieldUI;
const v18373PlayerHashFormat='sha256-player-packed-json-v1',v18343Fingerprint=async rows=>{try{return crypto.createHash('sha256').update(JSON.stringify(rows,(k,v)=>{if(typeof v==='undefined'||typeof v==='bigint'||typeof v==='function'||typeof v==='symbol'||typeof v==='number'&&!Number.isFinite(v)||v&&typeof v==='object'&&(v instanceof ArrayBuffer||ArrayBuffer.isView(v)||v instanceof Map||v instanceof Set))throw Error('non-JSON');return v;})).digest('hex');}catch(e){return null;}};
const v18373PreparePackedPlayers=rows=>({packed:rows.map(([id,p])=>v18191wPackPlayer(p,id)),hashable:true,text:JSON.stringify(rows.map(([id,p])=>v18191wPackPlayer(p,id)))}),v18373PackedPlayerHash=async p=>crypto.createHash('sha256').update(p.text).digest('hex');
const hostRequest=async(op,{snapshot,meta})=>commitData(snapshot,await read(STORE),meta,()=>{});
async function commitData(manifest,old,meta,check){check();rootBytes=v8.serialize(manifest.root).length;disk.set(KEY+':previous',clone(old));disk.set(KEY,clone(manifest));disk.set(KEY+':meta',clone(meta));}
function keysOf(m){return Object.values(m?.collections||{}).flatMap(x=>x.keys);}
async function removeMany(keys){for(const k of keys)disk.delete(k);}
const stats={fingerprintBufferAllocations:0,fingerprintAllocatedBytes:0,fingerprintRetainedBytes:0,maxFingerprintBufferBytes:0,fingerprintFallbacks:0,fingerprintCalls:0,fingerprintInputBytes:0,maxEncodedChunkBytes:0,maxRowsPerChunk:0,chunksReused:0,chunksWritten:0,playerChunksWritten:0,fullSaves:0,cleanupFailed:0,failed:0};
const owner=null,loading=false,mutation=0,identify=s=>({year:s.year,day:s.day,careerId:s.v1903CareerId}),samePoint=(a,b)=>JSON.stringify(a)===JSON.stringify(b),idle=()=>true,settleWorker=async()=>{},purgeDerived=()=>{},heap=()=>0;
const commit=commitData;
function resetCounters(){requests=rowsWritten=maxBatch=maxActive=playerRequests=0;}
function fixture(){
 const s={v1903CareerId:'career',userCoachId:'coach',futbrSaveId:'save',user:'a',userEmployed:true,year:2037,day:40,players:{},teams:[{id:'a',roster:['p0']}],coaches:{coach:{id:'coach'}},schedule:[{type:'cup'}],competitions:{},competitionStats:{liga:{}},allTimeStats:{},v555CareerArchive:{2026:{p:{},n:['a','b']},2027:{n:[],p:{}}},v538CareerArchive:{2026:{p0:{apps:10}},2027:{}},scorerArchive:[{year:2027,competitions:{liga:{}}}],history:[null,,{year:2034}],v640National:{userTeam:'ARG',history:[{winner:'ARG'}]},customLarge:{entries:{},empty:{},sparse:[null,,2]},crestOverrides:{a:'crest'}};
 for(let i=0;i<18000;i++){
  const id='p'+i;s.players[id]={id,name:'Jogador João '+i,age:20+i%15,pos:'LAT',skills:{att:i%99,def:78},custom:{country:'Argentina',goals:i%13},real:true};
  s.competitionStats.liga[id]={goals:i%20,apps:40,club:'a',history:'a'.repeat(45)};
  s.allTimeStats[id]={goals:i%20,apps:44,name:s.players[id].name};
  s.v555CareerArchive[2026].p[id]='a|20|'+i%10+'|0|0|0';s.scorerArchive[0].competitions.liga[id]={goals:i%22};s.customLarge.entries[id]={value:i,extra:'x'.repeat(50)};
 }
 return s;
}
"""
STORAGE_TEST=r"""
(async()=>{
 const original=fixture(),point=v18417Point(original);
 disk.set(KEY,{format:FORMAT,token:'initial',revision:1,year:original.year,day:original.day-1,root:{...point,day:original.day-1},collections:{}});
 await v18417WriteCheckpoint(original,point);const checkpoint=await read(KEY),snapshot=new Map(disk);
 const restored=await nextUI.hydrate(checkpoint);A.deepEqual(restored,original);
 state=restored;resetCounters();let t=performance.now();await prevUI.save(restored);const oldMs=performance.now()-t,oldRequests=requests,oldWrites=rowsWritten;
 A(oldWrites>10,'legacy writer must rewrite previously partitioned chunks');
 disk=new Map(snapshot);state=restored;resetCounters();t=performance.now();await nextUI.save(restored);const ms=performance.now()-t,newRequests=requests,newWrites=rowsWritten,manifest=await read(KEY);
 const unhashable=Object.values(checkpoint.collections).flatMap(x=>x.hashes||[]).filter(x=>!x).length;
 A(newWrites<=Math.max(1,unhashable),'unchanged hashable data was written again: '+newWrites);A(manifest.collections.customLarge);A(!manifest.root.customLarge);A(rootBytes<128*1024);
 for(const k of Object.keys(checkpoint.collections)){
  const a=manifest.collections[k],b=checkpoint.collections[k];A.deepEqual(a.hashes,b.hashes,k+' content hashes');b.hashes.forEach((h,i)=>{if(h)A.equal(a.keys[i],b.keys[i],k+' hashable shard reuse');});
 }
 A.deepEqual(await nextUI.hydrate(manifest),original);
 // Mutate in-place without a dirty flag: the actual SHA-256 must detect it.
 restored.competitionStats.liga.p101.goals++;restored.players.p100.wage=12345;restored.customLarge.entries.p501.extra='y'.repeat(50);
 resetCounters();await nextUI.save(restored);const changed=await read(KEY);A(rowsWritten>=3&&rowsWritten<10);A.equal(playerRequests,1);A.equal(maxActive,1);A(maxBatch<=4);A.deepEqual(await nextUI.hydrate(changed),restored);
 A.deepEqual(await nextUI.hydrate(manifest),original);
 // Going back to Worker must also reuse the same changed chunks.
 resetCounters();await v18417WriteCheckpoint(restored,v18417Point(restored));A(rowsWritten<=Math.max(1,unhashable));
 // Test migration from old year-id/raw shards using actual legacy reader.
 const current=await read(KEY);const oldToken='legacy';disk.set(oldToken,[['2026','p0',{apps:10}]]);const legacy={format:FORMAT,root:{year:2027},collections:{v538CareerArchive:{isArray:false,nested:'year-id-v1',keys:[oldToken]}}};
 A.deepEqual(await nextUI.hydrate(legacy),{year:2027,v538CareerArchive:{2026:{p0:{apps:10}}}});
 // A failed mid-save must not publish an incomplete manifest.
 restored.customLarge.entries.p10.value=100000;fail=true;await A.rejects(nextUI.save(restored),/transaction failure/);fail=false;A.deepEqual(await read(KEY),current);
 const prior=await nextUI.hydrate(current);A.equal(prior.customLarge.entries.p10.value,10);
 // Freshly changed chunks serialize the packed player text once.
 A(nextUI.captureCalls()>0);
 console.log(JSON.stringify({canonicalWorkerUiReuse:true,identicalHistoryRestored:true,changedHistoryPersisted:true,legacyReaderCompatible:true,previousSavePreservedOnFailure:true,boundedSingleFlight:true,unknownLargeCollectionSharded:true,serializedPlayerOnce:true,players:Object.keys(original.players).length,oldWritten:oldWrites,newWritten:newWrites,oldRequests,newRequests,oldMs:Math.round(oldMs),newMs:Math.round(ms),rootBytes}));
})().catch(e=>{console.error(e);process.exitCode=1});
"""
def storage_factory(name,runtime,codec,loader,archive):
 fp=slice_code(runtime,' const FINGERPRINT_RETAIN_BYTES=',' function applyLegacyArchive(')
 legacy=slice_code(runtime,' function applyLegacyArchive(',' /* ARCHIVE_CODEC_INSERT */') if ' /* ARCHIVE_CODEC_INSERT */' in runtime else slice_code(runtime,' function applyLegacyArchive(','/* FUTBR_PACKED_ARCHIVE_PATHS_18373')
 writer=slice_code(runtime,' const playerHashFormat18373=',' async function hydrateManifest(')
 # Instrument actual codec call without changing result.
 return 'const '+name+'=(()=>{\n'+codec+'\n'+fp+'\n'+legacy+'\n'+archive+'\n'+writer+'\n'+loader+r"""
 let count=0;const nativeEncode=v18191uEncodePlayerChunk;
 v18191uEncodePlayerChunk=(rows,packed,text)=>{if(typeof text==='string'){A.equal(text,JSON.stringify(packed));count++;}return nativeEncode(rows,packed,text);};
 return {save:saveSharded,hydrate:hydrateManifest,captureCalls:()=>count};
 })();
"""
def storage_test(source=None):
 if source:
  previous=restore_predecessor_18431(source)
  old=slice_code(previous,'/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */')
  new=slice_code(source,'/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */')
  old_codec=codec_from_source(previous,'v18191u');new_codec=codec_from_source(source,'v18191u')
  worker=slice_code(source,'/* FUTBR_DISK_FIRST_RETURN_18417:','async function streamVacationWorld125(')
  wcodec=codec_from_source(source,'v18191w')
  loader=slice_code(source,' async function hydrateManifest(manifest,progress=null){',' async function loadDirect(progress=null,allowOwner=false){')
 else:
  old=writer_patch(preflight_ui());new=apply_edits(old,edits()[5:11])
  a,b=unpacker_patch('v18191u');old_codec=player_codec('v18191u').replace(OLD_ENCODE,NEW_ENCODE).replace(a,b)
  new_codec=apply_edits(old_codec,[edits()[-1]])
  worker=worker_patch(WORKER);wcodec=player_codec('v18191w');loader=LOAD
 # Actual code writes the same hash format, codec and chunks.
 stub=STORAGE_STUB.replace(',v18422WorkerYield=yieldUI','') if 'const v18422WorkerYield=' in worker else STORAGE_STUB
 code=stub+'\n'+wcodec+'\n'+worker+'\n'+storage_factory('prevUI',old,old_codec,loader,ARCHIVE_CODEC)+'\n'+storage_factory('nextUI',new,new_codec,loader,ARCHIVE_CODEC)+'\n'+STORAGE_TEST
 return run(code)
# Real element tree matching the active match central, with the native classes
# and controls that must remain intact. In CI inspect the computed colors,
# responsive sizes, neutral score updates, scroll and click handlers.
BROWSER_JS=r"""
let calls=0,paint=0,state={live:{fixtureId:'mine',sides:[{goals:1},{goals:2}]}},other={fixtureId:'other',minute:45,sides:[{goals:2},{goals:0}],status:'INT',event:'Gol'};
let v517PatchRoundBoard;
function v517MatchList(){return [state.live,other];}
function v523OwnSummaryHTML(){return '<section class="v523-own-summary"><div class="v523-own-head"><h3>Sua partida · estatísticas ao vivo</h3><span>Abrir prancheta</span></div><div class="v523-own-body"><div class="v523-stat-strip">'+['Posse','Finalizações','No alvo','xG','Amarelos','Faltas'].map((s,i)=>'<div class="v523-stat"><b>4-2</b><small>'+s+'</small></div>').join('')+'</div><div class="v523-event"><span class="detail">Gol · Banfield</span></div></div></section>';}
function v513Status(m){return m.status;}
function v523EventHTML(m){return '<div class="v523-event"><span class="minute">45′</span> <span class="detail">'+m.event+'</span></div>';}
document.addEventListener('click',e=>{if(e.target.closest('[data-action]'))calls++;});
"""
def browser_test():
 from playwright.sync_api import sync_playwright
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  page=b.new_page(viewport={'width':1600,'height':900})
  base="""*{box-sizing:border-box}body{margin:0}.v54-match-modal{display:flex;flex-direction:column;height:100vh;max-height:100vh;overflow:hidden}.match-header,.match-footer{display:flex;justify-content:space-between;align-items:center;flex:0 0 auto}.match-header h2{margin:0}.match-scoreboard{display:grid;text-align:center;align-items:center}.club-match{display:flex;align-items:center;justify-content:flex-end}.club-match:last-child{justify-content:flex-start}.match-progress{height:4px}.match-progress span{display:block;height:4px}.v523-match-hub{display:grid;flex:1;min-height:0}.v523-stat-strip{display:grid}.v523-own-head,.v523-round-head{display:flex;justify-content:space-between;align-items:center}.v523-own-head h3,.v523-round-head h3{margin:0}.v523-stat{text-align:center}.v523-stat small{display:block}.v513-game-team{display:flex;align-items:center;gap:5px;min-width:0}.v513-game-team.away{justify-content:flex-end}.v513-game-team span{flex:1}.v513-game-score{text-align:center}.v513-game-score small{display:block}.v513-leading{color:#0a0}.v513-trailing{color:red}"""
  row='<div class="v523-game-row" data-v517-fixture="other"><div class="v523-fixture"><button class="v513-game-team" style="--v514-club-a:#0a0" data-action="v513-match-team"><span>Chacarita Juniors</span></button><div class="v513-game-score"><span class="v513-leading" data-v517-score="0">2</span> × <span class="v513-trailing" data-v517-score="1">0</span><small data-v517-status>INT</small></div><button class="v513-game-team away" style="--v514-club-a:#c00" data-action="v513-match-team"><span>Godoy Cruz</span></button></div><div data-v523-event></div></div>'
  html='<style>'+base+CSS+'</style><div id="modal-root"><section class="v54-match-modal v513-center-mode"><div class="match-header"><h2>Copa Argentina · Oitavas de final</h2><button data-action="close">Salvar e voltar</button></div><div class="match-scoreboard"><div class="club-match"><button class="v514-score-club" data-action="v513-match-team">Banfield</button></div><div><div id="match-score">1 : 2</div><div id="match-clock">INTERVALO</div></div><div class="club-match"><button class="v514-score-club" data-action="v513-match-team">Estudiantes</button></div></div><div class="match-progress"><span id="match-progress"></span></div><div class="v523-match-hub"><div id="v523-own-wrap"></div><section class="v523-round-board" id="v513-round-board"><div class="v523-round-head"><h3>Demais jogos da rodada</h3></div><div class="v523-round-list">'+row*12+'</div></section></div><div class="match-footer"><button data-action="fast-match">Resultado direto</button><select><option>3x</option></select><button data-action="match-control">Começar 2º tempo</button></div></section></div>'
  page.set_content(html);page.evaluate("document.body.className='v54-match-open'")
  page.add_script_tag(content=BROWSER_JS+SCORE_NEW+PATCH_NEW)
  a=page.locator('[data-v517-score="0"]').first;bscore=page.locator('[data-v517-score="1"]').first
  color=lambda x:x.evaluate('(el)=>getComputedStyle(el).color')
  assert color(a)==color(bscore)=='rgb(243, 246, 249)'
  page.evaluate("v517PatchRoundBoard();window.eventNode=document.querySelector('[data-v523-event]').firstChild;v517PatchRoundBoard()")
  assert page.evaluate("eventNode===document.querySelector('[data-v523-event]').firstChild")
  page.evaluate("other.sides[1].goals=3;other.event='Novo gol';v517PatchRoundBoard()")
  assert bscore.inner_text()=='3' and color(a)==color(bscore) and page.evaluate("eventNode!==document.querySelector('[data-v523-event]').firstChild")
  for width,height in [(1600,900),(1024,768),(580,780)]:
   page.set_viewport_size({'width':width,'height':height})
   assert page.locator('.v54-match-modal').bounding_box()['width']<=width
   assert page.locator('.v523-round-list').evaluate('(el)=>el.scrollWidth<=el.clientWidth+2')
   assert page.locator('.match-footer [data-action="match-control"]').is_visible()
  page.locator('.match-footer [data-action="match-control"]').click()
  page.locator('.match-scoreboard [data-action="v513-match-team"]').first.click()
  assert page.evaluate('calls')==2
  b.close()
 return {'incrementalDOM':True,'fullWidthResponsive':True,'matchControlsPreserved':True}
def main():
 pre=sys.argv[1] in ('--preflight','--logic-only');root=None if pre else Path(sys.argv[1]);source=None
 if root:
  source=(root/'src/index.html').read_text(encoding='utf8')
  audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit']
  from fast_career_io_18435 import verify_18435_inventory,restore_predecessor_18435
  assert verify_18435_inventory(source,audit)==128
  final_source=source;source=restore_predecessor_18435(source)
  from premium_welcome_18434 import verify_18434_inventory,restore_predecessor_18434
  assert verify_18434_inventory(source,audit)==128
  source=restore_predecessor_18434(source)
  from history_scroll_fast_codec_18433 import verify_18433_inventory,restore_predecessor_18433
  assert verify_18433_inventory(source,audit)==128
  source=restore_predecessor_18433(source)
  from tactics_bounded_io_18432 import verify_18432_inventory,restore_predecessor_18432
  assert verify_18432_inventory(source,audit)==128
  source=restore_predecessor_18432(source)
  assert verify_18431_inventory(source,audit)==128
  for _,new,_ in edits():assert new in source
 report={'ok':True,'version':VERSION,**run(PRELUDE+TITLE+SCORE_NEW+TITLE_TEST),**storage_test(source)}
 if sys.argv[1]=='--logic-only':print(json.dumps(report));return
 report.update(browser_test());assert all(report.get(k) is True for k in FIELDS)
 if root:
  report['sourceSha256']=hashlib.sha256(final_source.encode()).hexdigest()
  (root/'match-center-fast-saves-18431-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
