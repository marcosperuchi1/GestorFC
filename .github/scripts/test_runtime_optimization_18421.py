"""Preflight and final-source comparison against the previous writer and codec.
Use actual packed codec, byte/row caps and fingerprints, not simplified mocks."""
from pathlib import Path
import hashlib, json, subprocess, tempfile, sys
from test_disk_player_reuse_18417 import preflight_ui,player_codec,codec_from_source,slice_code
from fix_save_memory_runtime_18373 import ARCHIVE_CODEC
from optimize_runtime_18421 import (writer_patch,unpacker_patch,OLD_ENCODE,NEW_ENCODE,
 OLD_PALETTE,NEW_PALETTE,ORIGINAL_NORMALIZE,MARK,patch,verify_optimized_inventory)
from fix_career_start_preview_18394 import audit_preview_script_retirement,verify_preview_script_survivors,RETIRED_ID

HEADER=r"""
const A=require('node:assert/strict');
const crypto=require('node:crypto');if(!globalThis.crypto)globalThis.crypto=crypto.webcrypto;
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
function fixture(){
 const players={},competitionStats={league:{}},archive={2026:{p:{},n:{t0:'Flamengo'}},2027:{p:{},n:[]}};
 for(let i=0;i<12521;i++){
  const id='p'+i;
  players[id]={id,name:'Jogador João '+i,pos:'LAT',age:18+i%14,skills:{att:i%100,def:83,pace:77},contract:2031,editorOvr:81,star:i%12===0,secondaryPositions:['ME'],custom:{career:[2026,2027],goals:i%16}};
  competitionStats.league[id]={apps:23,goals:i%17,club:'t0'};
  archive[2026].p[id]='t0|12|'+(i%17)+'|0|0|0';
 }
 return {players,competitionStats,archive,legacy:{2026:{p1:{apps:20},p2:null},2027:[],2028:{}}};
}
"""

def writer_factory(name,runtime,codec):
 fp=slice_code(runtime,' const FINGERPRINT_RETAIN_BYTES=',' function applyLegacyArchive(')
 writer=slice_code(runtime,' const playerHashFormat18373=', ' async function saveSharded(')
 return 'function '+name+'(){\n'+r"""
 const KEY='career',state={year:2032},disk=new Map();
 let packedCalls=0,writes=0,fail=false;
 const stats={fingerprintBufferAllocations:0,fingerprintAllocatedBytes:0,fingerprintRetainedBytes:0,maxFingerprintBufferBytes:0,fingerprintFallbacks:0,fingerprintCalls:0,fingerprintInputBytes:0,maxEncodedChunkBytes:0,maxRowsPerChunk:0,chunksReused:0,chunksWritten:0,playerChunksWritten:0};
 async function writeMany(entries){if(fail)throw Error("injected write error");for(const e of entries){disk.set(e.key,structuredClone(e.value));writes++;}}
 const yieldUI=()=>Promise.resolve();
 """+codec+r"""
 const originalPack=v18191uPackPlayer;v18191uPackPlayer=(...args)=>{packedCalls++;return originalPack(...args)};
 """+fp+'\n'+writer+r"""
 return {write:writeCollection,disk,stats,counts:()=>({packedCalls,writes}),fail:()=>{fail=true},
 pack:v18191uPackPlayer,unpack:v18191uUnpackPlayer,decode:v18191uDecodePlayerChunk};
 }
 """

# All precedence layers in the published 18.420, not a simplified resolver.
EXPLICIT="function explicit(t){return asPalette(manual[t?.id])||asPalette(t?.manualPalette18152);}"
AUTHORITY="function authoritative(t){return explicit(t)||asPalette(V18414_CLUB_PALETTES[t?.id])||asPalette(V18399_IDENTITY_PALETTES[t?.id]?.name===t?.name?V18399_IDENTITY_PALETTES[t.id].p:null)||asPalette(V18398_CLUB_PALETTES[t?.id])||asPalette(dynamic[t?.id]?.p)||asPalette(AUTO[t?.id]?.p);}"
MAP_NAMES=('V18414_CLUB_PALETTES','V18399_IDENTITY_PALETTES','V18398_CLUB_PALETTES')
NACIONAL=['#102b70','#ffffff','#15234d']

def palette_context(source=None):
 maps={name:{} for name in MAP_NAMES}
 maps['V18398_CLUB_PALETTES']=json.loads(Path(__file__).with_name('club_palettes_18398.json').read_text(encoding='utf8'))
 assert len(maps['V18398_CLUB_PALETTES'])==60 and maps['V18398_CLUB_PALETTES']['v18397_bra_nacional_am']==NACIONAL
 authority=EXPLICIT+'\n'+AUTHORITY
 if source is not None:
  original=patch(source,reverse=True)
  def line(s,key):
   assert s.count(key)==1,key
   at=s.index(key);return s[at:s.index('\n',at)]
  # Verify the *actual* resolver remains identical to the published code.
  for key in ('function explicit(t){','function authoritative(t){'):
   assert line(source,key)==line(original,key)
  authority=line(source,'function explicit(t){')+'\n'+line(source,'function authoritative(t){')
  assert all(name in authority for name in MAP_NAMES),authority
  assert ORIGINAL_NORMALIZE in source and ORIGINAL_NORMALIZE in original
  for name in MAP_NAMES:
   key='const '+name+'='
   assert source.count(key)==1,key
   value,_=json.JSONDecoder().raw_decode(source[source.index(key)+len(key):])
   maps[name]=value
  assert maps['V18398_CLUB_PALETTES']['v18397_bra_nacional_am']==NACIONAL
 # One overlap tests the complete priority, including the old identity guard.
 maps['V18414_CLUB_PALETTES']['fixture-priority']=['#141414','#ffffff','#141415']
 maps['V18399_IDENTITY_PALETTES']['fixture-priority']={'name':'Fixture priority','p':['#393939','#ffffff','#393940']}
 maps['V18398_CLUB_PALETTES']['fixture-priority']=['#383838','#ffffff','#383839']
 return authority,maps

def palette_factory(name,palette,authority,maps):
 declarations='\n'.join('const '+key+'='+json.dumps(value,ensure_ascii=False,separators=(',',':'))+';' for key,value in maps.items())
 return 'function '+name+'(){\n'+r"""
 let validations=0;
 const P={valid:c=>{validations++;return typeof c==='string'&&/^#[0-9a-f]{6}$/i.test(c);}};
 const manual={},dynamic={},AUTO={a:{p:['#AABBCC','#112233','#112244']},'fixture-priority':{p:['#777777','#ffffff','#777778']}};
 """+declarations+'\n'+palette+'\n'+authority+'\n'+ORIGINAL_NORMALIZE+r"""
 return {normalize,manual,dynamic,AUTO,counts:()=>validations,
 maps:{p14:V18414_CLUB_PALETTES,p99:V18399_IDENTITY_PALETTES,p98:V18398_CLUB_PALETTES}};
 }
 """

TEST=r"""
(async()=>{
 const data=fixture(),old=previousWriter(),now=candidateWriter(),rows=Object.entries(data.players);
 // Exercise all known/unknown fields, sparse bits and legacy symbol/extra precedence.
 for(const [id,p] of rows){
  const packed=old.pack(p,id);
  A.deepEqual(now.unpack(packed),old.unpack(packed));
  A.deepEqual(now.unpack(packed),p);
 }
 for(const lo of [0,1,0x80000000,0xffffffff])for(const hi of [0,1,0x80000000,0xffffffff]){
  const r=['special',lo,hi,Array.from({length:64},(_,i)=>i),JSON.parse('{"__proto__":{"data":1},"name":"Override","x":null}')];
  A.deepEqual(now.unpack(r),old.unpack(r));A.deepEqual(Object.keys(now.unpack(r)),Object.keys(old.unpack(r)));
 }
 let oldMs=0,newMs=0;const startOld=old.counts().packedCalls,startNew=now.counts().packedCalls;
 for(const [key,value] of [['players',data.players],['competitionStats',data.competitionStats],['v555CareerArchive',data.archive],['v538CareerArchive',data.legacy],['history',[null,,{year:2026}]]]){
  let t=performance.now();const a=await old.write('original',key,value,null,()=>{});oldMs+=performance.now()-t;
  t=performance.now();const b=await now.write('original',key,value,null,()=>{});newMs+=performance.now()-t;
  A.deepEqual(b,a,key+' chunk boundaries, hashes and metadata must match');
  for(const k of a.keys){
   if(key==='players')A.deepEqual(await now.decode(now.disk.get(k)),await old.decode(old.disk.get(k)));
   else A.deepEqual(now.disk.get(k),old.disk.get(k));
  }
  const before=now.counts().writes;
  const reuse=await now.write('unchanged',key,value,b,()=>{});
  A.deepEqual(reuse,b);A.equal(now.counts().writes,before);
 }
 // For changed player blocks the old writer packs twice: hash and compression.
 // The new writer packs once; unchanged reload above adds one hash-only pass.
 const oldPack=old.counts().packedCalls-startOld,newPack=now.counts().packedCalls-startNew;
 A.equal(oldPack,rows.length*2);A.equal(newPack,rows.length*2);
 const separate=candidateWriter();await separate.write('single','players',data.players,null,()=>{});A.equal(separate.counts().packedCalls,rows.length);
 const snapshot=structuredClone(now.disk),original=await now.write('verify','players',data.players,null,()=>{});
 now.fail();data.players.p10.wage=2000;
 await A.rejects(now.write('failure','players',data.players,original,()=>{}),/injected write error/);
 for(const [k,v] of snapshot)A.deepEqual(now.disk.get(k),v); // previous shards unchanged
 const a=oldPal(),b=newPal(),teamsA=[],teamsB=[];
 for(let i=0;i<2500;i++){teamsA.push({id:'a',name:'Fixture A',color:'#000000',palette:['#ffffff','#ffffff','#ffffff']});teamsB.push(structuredClone(teamsA.at(-1)));}
 for(let turn=0;turn<20;turn++)for(let i=0;i<teamsA.length;i++){
  A.deepEqual(b.normalize(teamsB[i]),a.normalize(teamsA[i]));A.deepEqual(teamsB[i],teamsA[i]);
 }
 const rawBefore=a.counts(),rawAfter=b.counts();A(rawAfter<rawBefore/10,'palette validation count did not improve');
 for(const p of [a,b])p.AUTO.a.p[0]='#FF0000';
 A.deepEqual(b.normalize(teamsB[0]),a.normalize(teamsA[0]));A.deepEqual(teamsB[0],teamsA[0]);
 for(const p of [a,b])p.manual.a=['#12AABB','#FFEEDD','#111111'];
 A.deepEqual(b.normalize(teamsB[0]),a.normalize(teamsA[0]));
 b.normalize(teamsB[0])[0]='#000000';A.equal(b.normalize(teamsB[0])[0],'#12aabb');
 for(const p of [a,b])p.manual.a[1]='bad';
 A.deepEqual(b.normalize(teamsB[0]),a.normalize(teamsA[0]));A.deepEqual(teamsB[0],teamsA[0]);
 // Reproduce the actual failing inherited test: corrected club identity and
 // legacy fallback color must both be normalized to the curated palette.
 const nacional={id:'v18397_bra_nacional_am',name:'Nacional-AM',color:'#56738b',clubPalette:['#56738b','#56738b','#56738b']};
 const n1=structuredClone(nacional),n2=structuredClone(nacional);
 A.deepEqual(a.normalize(n1),['#102b70','#ffffff','#15234d']);
 A.deepEqual(b.normalize(n2),['#102b70','#ffffff','#15234d']);A.deepEqual(n1,n2);A.equal(n2.color,'#102b70');
 const ids=new Set([...Object.keys(a.maps.p14),...Object.keys(a.maps.p99),...Object.keys(a.maps.p98)]);
 for(const id of ids){
  const x={id,name:a.maps.p99[id]?.name||'Known club '+id,color:'#56738b',clubPalette:['#56738b','#56738b','#56738b']},y=structuredClone(x);
  A.deepEqual(b.normalize(y),a.normalize(x),id+' priority mismatch');A.deepEqual(y,x);
 }
 const id='fixture-priority',ta={id,name:'Fixture priority',color:'#000000'},tb=structuredClone(ta);
 const both=expected=>{A.deepEqual(a.normalize(ta),expected);A.deepEqual(b.normalize(tb),expected);A.deepEqual(ta,tb);};
 for(const p of [a,b]){p.dynamic[id]={p:['#666666','#ffffff','#666667']};p.manual[id]=['#111111','#ffffff','#111112'];}
 both(['#111111','#ffffff','#111112']);
 for(const p of [a,b])delete p.manual[id];
 ta.manualPalette18152=tb.manualPalette18152=['#222222','#ffffff','#222223'];
 both(['#222222','#ffffff','#222223']);delete ta.manualPalette18152;delete tb.manualPalette18152;
 both(['#141414','#ffffff','#141415']);
 for(const p of [a,b])delete p.maps.p14[id];
 both(['#393939','#ffffff','#393940']);ta.name=tb.name='Other identity';
 both(['#383838','#ffffff','#383839']);
 for(const p of [a,b])delete p.maps.p98[id];
 both(['#666666','#ffffff','#666667']);
 for(const p of [a,b])delete p.dynamic[id];
 both(['#777777','#ffffff','#777778']);
 // Mutating a cached palette in place must invalidate the cache.
 for(const p of [a,b])p.AUTO[id].p[0]='#888888';
 both(['#888888','#ffffff','#777778']);
 // Every consumer receives fresh arrays, including authoritative lookups.
 b.normalize(tb)[0]='#000000';both(['#888888','#ffffff','#777778']);

 console.log(JSON.stringify({ok:true,version:'18.421.0',identicalChunkBoundariesAndHashes:true,allHistoryAndPlayerFieldsPreserved:true,unchangedShardsReused:true,previousDataSurvivesFailure:true,packedOncePerChangedPlayer:true,packedDecodeEquivalent:true,paletteChangesNeverStale:true,paletteResultIsolated:true,palettePriorityPreserved:true,verifiedCuratedClubs:ids.size,fixturePlayers:rows.length,playerPackingCallsBefore:rows.length*2,playerPackingCallsAfter:rows.length,paletteValidationCallsBefore:rawBefore,paletteValidationCallsAfter:rawAfter,previousWriterMs:Math.round(oldMs),optimizedWriterMs:Math.round(newMs)}));
})().catch(e=>{console.error(e);process.exitCode=1});
"""
def check_executable_inventory():
 # Use the actual predecessor codec and writer in separate scopes, just as
 # the materialized game does. Preserve the exact original 129 -> 128
 # inventory; deliberately modify the approved detached storage script.
 main="<script>let state=null,saved=null;const EDITION='18.420.0';window.GestorFC.version='18.420.0';window.GestorFC.visualVersion='18.420.0';\n/* FUTBR_DISK_FIRST_RETURN_18417 FUTBR_PLAYER_CHECKPOINT_REUSE_18373 FUTBR_ROSTER_PERSISTENCE_18420_UI FUTBR_LATERALS_18420 */\n"+OLD_PALETTE+"\n"+ORIGINAL_NORMALIZE+"</script>"
 ui='<script id="storage-ui">'+player_codec('v18191u')+'\n'+preflight_ui()+'</script>'
 worker='<script id="storage-worker">'+player_codec('v18191w')+'</script>'
 migration='<script id="storage-migration">'+player_codec('v18191m')+'</script>'
 filler=''.join('<script id="legacy-%s">/* unchanged %s */</script>'%(i,i) for i in range(124))
 baseline=main+ui+worker+migration+filler
 prior=baseline+'<script id="'+RETIRED_ID+'">/* retired preview */</script>'
 audit=audit_preview_script_retirement(prior,baseline)
 candidate=patch(baseline)
 assert candidate!=baseline and patch(candidate,reverse=True)==baseline
 def must_reject(fn):
  try:fn()
  except RuntimeError:return
  raise AssertionError('Unauthorized executable change passed verification')
 must_reject(lambda:verify_preview_script_survivors(candidate,audit))
 digest=hashlib.sha256(baseline.encode('utf8')).hexdigest()
 assert verify_optimized_inventory(candidate,audit,digest)==128
 updated=candidate.replace("const EDITION='18.420.0';","const EDITION='18.421.0';",1).replace("window.GestorFC.version='18.420.0';window.GestorFC.visualVersion='18.420.0';","window.GestorFC.version='18.421.0';window.GestorFC.visualVersion='18.421.0';",1)
 assert verify_optimized_inventory(updated,audit,digest)==128
 # Prevent relaxed hash/ID checks, modified optimization variants, removal,
 # injection and reordering, including changes within a permitted script.
 bad=[candidate.replace('let state=null,saved=null;','let state=null,saved=null;/* unauthorized main */'),
      candidate.replace('/* unchanged 0 */','/* changed 0 */'),
      candidate.replace('id="storage-ui"','id="renamed-storage-ui"'),
      candidate.replace('const i=31-Math.clz32(mask&-mask);','const i=0;',1),
      candidate.replace('<script id="storage-ui">','<script id="storage-ui">/* unauthorized */',1),
      candidate.replace('<script id="legacy-0">/* unchanged 0 */</script>',''),
      candidate+'<script>window.unapproved=true;</script>',
      candidate.replace('<script id="legacy-0">/* unchanged 0 */</script><script id="legacy-1">/* unchanged 1 */</script>',
                        '<script id="legacy-1">/* unchanged 1 */</script><script id="legacy-0">/* unchanged 0 */</script>')]
 for modified in bad:
  assert modified!=candidate
  must_reject(lambda:verify_optimized_inventory(modified,audit,digest))
 print('Exact authorized optimization inventory round trip and eight tamper rejections passed.',flush=True)

def main():
 pre=sys.argv[1]=='--preflight';root=None if pre else Path(sys.argv[1])
 check_executable_inventory()
 runtime=preflight_ui();codec=player_codec('v18191u')
 old,new=unpacker_patch('v18191u')
 if pre:
  revised=writer_patch(runtime);new_codec=codec.replace(OLD_ENCODE,NEW_ENCODE).replace(old,new);palette=NEW_PALETTE
  authority,maps=palette_context()
 else:
  source=(root/'src/index.html').read_text(encoding='utf8');assert source.count(MARK)==1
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
  from match_center_fast_saves_18431 import verify_18431_inventory,restore_predecessor_18431
  assert verify_18431_inventory(source,audit)==128
  source=restore_predecessor_18431(source)
  revised=slice_code(source,'/* FUTBR_SAVE_MEMORY_RUNTIME_18373_BEGIN','/* FUTBR_SAVE_MEMORY_RUNTIME_18373_END */')
  new_codec=codec_from_source(source,'v18191u')
  assert NEW_PALETTE in source and OLD_PALETTE not in source;palette=NEW_PALETTE
  authority,maps=palette_context(source)
  assert NEW_ENCODE in new_codec and new in new_codec
  for prefix in ('v18191w','v18191m'):
   assert unpacker_patch(prefix)[1] in source
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'validate.cjs';p.write_text(HEADER+'\n'+ARCHIVE_CODEC+'\n'+writer_factory('previousWriter',runtime,codec)+'\n'+writer_factory('candidateWriter',revised,new_codec)+'\n'+palette_factory('oldPal',OLD_PALETTE,authority,maps)+'\n'+palette_factory('newPal',palette,authority,maps)+'\n'+TEST,encoding='utf8')
  result=subprocess.run(['node','--max-old-space-size=768',str(p)],capture_output=True,text=True,encoding='utf8',timeout=180)
  if result.returncode:raise RuntimeError(result.stderr[-7000:])
  report=json.loads(result.stdout.strip().splitlines()[-1])
 if root:
  report['exactOptimizationInventoryVerified']=True
  report['sourceSha256']=hashlib.sha256(final_source.encode()).hexdigest()
  (root/'runtime-optimization-18421-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps(report),flush=True)
if __name__=='__main__':main()
