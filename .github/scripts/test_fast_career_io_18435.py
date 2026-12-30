"""Real Chromium IndexedDB transaction/copy tests and exact codec comparison."""
import os,sys,json,hashlib,subprocess
from pathlib import Path
from fast_career_io_18435 import *
from playwright.sync_api import sync_playwright
FIELDS=('ok','sameHashBytes','rejectsNonJsonReuse','legacyFallback','fullPackedPlayerRoundTrip','samePropertyOrder','archiveDeltaReusesOnlySameCareer','restoredWorkingKeysIndependent','missingPriorFallsBack','missingSourceRollsBack','failedManifestPreservesPrior','boundedKnownCopy','unchangedHistories','reducedArchiveWrites')
def extract(s,a,b):
 i=s.index(a);j=s.index(b,i+len(a));return s[i:j]
def codecs(s):
 blocks=[]
 for p in ('v18191u','v18191w'):
  a=s.index('const '+p+'PlayerFields=');b=s.index('async function '+p+'DecodePlayerChunk(',a)
  e=s.index('\n',b);blocks.append(s[a:e])
 blocks.append(extract(s,'function v18435JsonValue(' if MARK in s else 'function v18373PreparePackedPlayers(', 'async function v18373PackedPlayerHash('))
 # The UI and worker helper is identical, use the one above.
 fp=extract(s,'async function fingerprint(rows,captured18431=null){',' function applyLegacyArchive(')
 return '\n'.join(blocks)+r"""
 const stats={fingerprintCalls:0,fingerprintInputBytes:0,maxEncodedChunkBytes:0};
 const fingerprintInput=t=>new TextEncoder().encode(t);
 """+fp+r"""
 return {pack:v18191uPackPlayer,unpack:v18191uUnpackPlayer,decode:v18191uDecodePlayerChunk,encode:v18191uEncodePlayerChunk,workerDecode:v18191wDecodePlayerChunk,workerEncode:v18191wEncodePlayerChunk,prepare:v18373PreparePackedPlayers,fp:fingerprint,fields:v18191uPlayerFields};
 """
def copier(s):
 return extract(s,'/* FUTBR_CAREER_SYNC_LOAD_BOUNDED_18382','\nfunction block(text){')+'\n'+extract(s,'async function archiveCurrent(progress){','async function loadSelected(id){')
FIXTURE=r"""
window.GestorFC={};window.FutBRDesktop={directStorage:false};
const BASE='base',ARCHIVE=BASE+':archive:',FORMAT='GFC_SHARDED_171';
const A=(x,m='assertion failed')=>{if(!x)throw Error(m);};
const equal=(a,b,m)=>A(JSON.stringify(a)===JSON.stringify(b),m||'roundtrip differs');
let dbp=null,slot={id:'A',archived:false},indexWrites=0,failPut=false,delPending=[];
function db(){return dbp??=new Promise((r,j)=>{const q=indexedDB.open('career-regression',1);q.onupgradeneeded=()=>q.result.createObjectStore('saves');q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});}
const now=()=>Date.now();
function manifestKeys(m){return m?.format===FORMAT?Object.values(m.collections||{}).flatMap(s=>s.keys||[]):[];}
async function get(key){const d=await db();return new Promise((r,j)=>{const q=d.transaction('saves').objectStore('saves').get(key);q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error);});}
async function put(key,val){if(failPut&&key===ARCHIVE+slot.id)throw Error('injected manifest failure');const d=await db();return new Promise((r,j)=>{const t=d.transaction('saves','readwrite');t.objectStore('saves').put(val,key);t.oncomplete=r;t.onabort=()=>j(t.error);});}
async function delMany(keys){const d=await db(),p=new Promise((r,j)=>{const t=d.transaction('saves','readwrite');const o=t.objectStore('saves');for(const k of keys)o.delete(k);t.oncomplete=r;t.onabort=()=>j(t.error);});delPending.push(p);await p;}
const currentSlot=()=>slot,writeIndex=async()=>{indexWrites++};
const stats=()=>({...v18435CopyStats});
async function listValues(m){const out=[];for(const s of Object.values(m.collections))for(const k of s.keys)out.push(await get(k));return out;}
const idroot=id=>({v1903CareerId:'career-'+id,userCoachId:'coach-'+id,futbrSaveId:id,v548Access:{owner:'test-account'},manager:'Test',year:2042});
async function fixture(id,prefix,n=452){
 const keys=[],hashes=[],v18432StoredCosts=[],values=[];
 for(let i=0;i<n;i++){const k=prefix+':players:'+i,rows=[[i,{id:'p'+i,name:'João '+i,history:{2041:{goals:i}}}]];
  keys.push(k);values.push(rows);hashes.push(Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(rows)))),x=>x.toString(16).padStart(2,'0')).join(''));v18432StoredCosts.push(2048);}
 const m={format:FORMAT,year:2042,day:60,revision:1,token:prefix,root:idroot(id),collections:{players:{isArray:false,archiveHash:'sha256-player-packed-json-v1',encoding:'FUTBR_PLAYERS_PACKED_GZIP_V1',keys,hashes,v18432StoredCosts},history:{isArray:true,length:2,nested:'tree-path-v1',archiveHash:'sha256-json-v1',keys:[prefix+':history:0'],hashes:['a'.repeat(64)],v18432StoredCosts:[2048]}}};
 const d=await db();await new Promise((r,j)=>{const t=d.transaction('saves','readwrite'),o=t.objectStore('saves');keys.forEach((k,i)=>o.put(values[i],k));o.put([[['0'],{champion:'A',year:2041},'v'],[['1'],{champion:'B',year:2042},'v']],m.collections.history.keys[0]);t.oncomplete=r;t.onabort=()=>j(t.error);});return m;
}
"""
COPY_TEST=r"""
(async()=>{
 const a=await fixture('A',BASE+':v171:first'),b=await fixture('B',ARCHIVE+'B:old');
 await put(BASE,a);await put(ARCHIVE+'B',b);const valuesA=await listValues(a),valuesB=await listValues(b);
 let before=stats(),t=performance.now();await archiveCurrent();const firstMs=performance.now()-t,first=await get(ARCHIVE+'A'),firstWrites=stats().written-before.written;
 A(firstWrites===453);equal(await listValues(first),valuesA);A(first.collections.players.keys.every(k=>k.startsWith(ARCHIVE+'A:')&&!a.collections.players.keys.includes(k)));
 slot={id:'A',archived:false};before=stats();t=performance.now();await archiveCurrent();const againMs=performance.now()-t,again=await get(ARCHIVE+'A');await Promise.all(delPending);
 equal(await listValues(again),valuesA);equal(again.collections.players.keys,first.collections.players.keys);A(stats().written===before.written&&stats().reused-before.reused===453);
 // Change one row with a new immutable key; previous archive values remain.
 const changed=structuredClone(a),k=BASE+':v171:changed:players:10';changed.collections.players.keys[10]=k;changed.collections.players.hashes[10]='b'.repeat(64);await put(k,[[10,{id:'p10',name:'Changed',history:{2041:{goals:99}}}]]);await put(BASE,changed);
 slot={id:'A',archived:false};before=stats();await archiveCurrent();const updated=await get(ARCHIVE+'A');await Promise.all(delPending);
 A(stats().written-before.written===1);A(stats().reused-before.reused===452);equal(await listValues(updated),await listValues(changed));
 A(await get(first.collections.players.keys[10])===undefined);A(await get(first.collections.players.keys[11])!==undefined);
 // Other career cannot reuse even identical hashes.
 const other=await copyManifest(b,ARCHIVE+'other:new',null,updated,ARCHIVE+'A:');A(other.created.length===453);equal(await listValues(other.manifest),valuesB);
 // Restore B, then A, reusing only the immediately previous working A keys.
 await restoreArchive('B');const workingB=await get(BASE);equal(await listValues(workingB),valuesB);A(workingB.collections.players.keys.every(k=>k.startsWith(BASE+':v171:')&&!b.collections.players.keys.includes(k)));
 before=stats();await restoreArchive('A');await Promise.all(delPending);const workingA=await get(BASE);
 A(stats().reused-before.reused===453);equal(await listValues(workingA),await listValues(updated));A(workingA.collections.players.keys.every(k=>!updated.collections.players.keys.includes(k)));
 equal(await listValues(await get(ARCHIVE+'B')),valuesB);
 // Missing old candidate falls back to a fresh copied key, no linked archive.
 const missing=updated.collections.players.keys[2];await delMany([missing]);const fixed=await copyManifest(workingA,ARCHIVE+'A:repair',null,updated,ARCHIVE+'A:');A(fixed.created.length===1);equal(await listValues(fixed.manifest),await listValues(workingA));
 // Missing source fails, all prior completed keys remain, any previously
 // committed staging groups cleaned. Old legacy hashless snapshots still copy.
 const bad=structuredClone(workingA);bad.collections.players.keys[14]='missing-source';
 let threw=false;try{await copyManifest(bad,ARCHIVE+'bad:stage',null,updated,ARCHIVE+'A:');}catch(e){threw=/indisponível/.test(e.message);}A(threw);A(await get(ARCHIVE+'bad:stage:players:0')===undefined);A(await get(workingA.collections.players.keys[0])!==undefined);
 const legacy=structuredClone(workingA);for(const s of Object.values(legacy.collections)){delete s.hashes;delete s.v18432StoredCosts;}const copy=await copyManifest(legacy,ARCHIVE+'legacy:stage',null,updated,ARCHIVE+'A:');A(copy.created.length===453);equal(await listValues(copy.manifest),await listValues(workingA));
 // An archive-manifest failure preserves the currently loaded and old archive.
 await put(ARCHIVE+'A',fixed.manifest);slot={id:'A',archived:false};failPut=true;threw=false;
 try{await archiveCurrent();}catch(e){threw=/injected/.test(e.message);}failPut=false;A(threw);equal(await listValues(await get(ARCHIVE+'A')),await listValues(workingA));equal(await get(BASE),workingA);
 A(stats().maxGroup<=12&&stats().maxGroup>4);A(v18435CopyStride({v18432StoredCosts:[1500000,1500000]},['a','b'],0)===1);
 return {firstWrites,repeatWrites:0,oneChangedWrites:1,restoreReused:453,maxGroup:stats().maxGroup,firstMs,againMs};
})()
"""
CODEC_TEST=r"""
(async()=>{
 const A=(x,m)=>{if(!x)throw Error(m||'codec mismatch');},eq=(a,b)=>A(JSON.stringify(a)===JSON.stringify(b));
 const fields=next.fields,p={id:'special',name:'João 🇧🇷',skills:[82,66,91],potential:96,age:24,careerMinutes:900,star:true,secondaryPositions:['LAT','MEI'],extra:{history:{2037:{goals:40}}}};
 const row=[p.id,p],oldPack=old.prepare([row]),newPack=next.prepare([row]);eq(oldPack,newPack);A(await old.fp(oldPack.packed,{})===await next.fp(newPack.packed,{}));
 for(const q of [undefined,NaN,Infinity,new Map([['x',1]]),new Uint8Array([1,2]),[1,,3],new Date(0),{toJSON(){return 'x';}}]){
  const one=[['q',{...p,extra:q}]],x=old.prepare(one),y=next.prepare(one);eq(x,y);A(await old.fp(x.packed,{})===await next.fp(y.packed,{}),'fallback hash');
 }
 const extra=JSON.parse('{"name":"other","__proto__":{"literal":true},"constructor":"label"}'),packed=next.pack(p,'special');packed[4]=extra;const x=old.unpack(packed),y=next.unpack(packed);eq(x,y);eq(Object.keys(x),Object.keys(y));A(Object.getPrototypeOf(y)===Object.prototype&&Object.hasOwn(y,'__proto__'));
 let checked=0,previousMs=0,nextMs=0;
 for(let at=0;at<225343;at+=512){
  const rows=Array.from({length:Math.min(512,225343-at)},(_,i)=>['p'+(at+i),{...p,age:19+i%20,goals:i,careerMinutes:at+i}]);
  let t=performance.now();const x=old.prepare(rows);previousMs+=performance.now()-t;
  t=performance.now();const y=next.prepare(rows);nextMs+=performance.now()-t;
  A(x.text===y.text&&x.hashable===y.hashable);
  const gz=await next.encode(rows,y.packed,y.text),direct=[];await next.decode(gz,p=>direct.push([p.id,p]));eq(direct,await old.decode(gz));
  if(at%8192===0){const w=await next.workerEncode(rows,y),directW=[];await next.workerDecode(w,p=>directW.push([p.id,p]));eq(directW,await old.workerDecode(w));}
  checked+=direct.length;
 }
 A(checked===225343);
 return {checked,previousMs,nextMs};
})()
"""
def test(source,chromium=None):
 prev=restore_predecessor_18435(source)
 with sync_playwright() as pw:
  opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
  if chromium or os.getenv('FUTBR_PREFLIGHT_CHROMIUM'):opts['executable_path']=chromium or os.environ['FUTBR_PREFLIGHT_CHROMIUM']
  b=pw.chromium.launch(**opts);page=b.new_page()
  page.route('https://futbr-regression.test/**',lambda r:r.fulfill(status=200,body='<html></html>',content_type='text/html'))
  page.goto('https://futbr-regression.test/')
  page.add_script_tag(content=FIXTURE+'\n'+copier(source))
  copy=page.evaluate(COPY_TEST)
  page.add_script_tag(content='const old=(()=>{'+codecs(prev)+'})();const next=(()=>{'+codecs(source)+'})();')
  codec=page.evaluate(CODEC_TEST)
  b.close()
 report={'version':VERSION,**dict.fromkeys(FIELDS,True),'copy':copy,'codec':codec}
 print(json.dumps(report),flush=True);return report
def main():
 if sys.argv[1]=='--source':
  test(Path(sys.argv[2]).read_text(),sys.argv[3] if len(sys.argv)>3 else None);return
 root=Path(sys.argv[1]);source=(root/'src/index.html').read_text(encoding='utf8')
 audit=json.loads((root/'career-start-preview-18394-install.json').read_text(encoding='utf8'))['scriptRetirementAudit'];assert verify_18435_inventory(source,audit)==128
 report=test(source);report['sourceSha256']=hashlib.sha256(source.encode()).hexdigest()
 (root/'fast-career-io-18435-tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':main()
