const fs=require('node:fs'),assert=require('node:assert/strict')
const path=require('node:path'),root=process.argv[2]||'test'
const rawHtml=fs.readFileSync(path.join(root,'src/index.html'),'utf8')
const sourceLineEndings=rawHtml.includes('\r\n')?'CRLF':'LF'
const html=rawHtml.replace(/\r\n/g,'\n')
function between(from,to){const i=html.indexOf(from);assert(i>=0,from);let j=html.indexOf(to,i);assert(j>=0,to);return html.slice(i,j)}
function load(from){const a=html.indexOf(from);assert(a>=0,'Missing '+from);const start=a+from.length,end=html.indexOf(';\n',start);assert(end>=0,'Missing JSON terminator for '+from);try{return JSON.parse(html.slice(start,end))}catch(e){throw Error('Could not parse '+from+': '+e.message)}}
const catalog=load('const WorldCatalog = '),rindex=html.split('const V310_ROSTER_INDEX=')[1].split(';\n')[0],rsources='[]';
const engine=between('const Engine = (() => {',"if(typeof module!=='undefined'&&module.exports)")
const data=fs.readFileSync(path.join(root,'src/assets/data/rosters.v310.bin'))
const extras=load('const V310_BOOTSTRAP_ROSTERS=')
const decode=between('function v310DecodeCompactRoster(r){','/*V310_BUNDLED_START*/')
const header=between("const text=`'use strict';\\nconst WorldCatalog=", '\\nconst National=($'+'{v148NationalWorkerToolkit.toString()}')
const workerBuilder=new Function('catalog','rindex','rsources','engine','V310_BOOTSTRAP_ROSTERS',decode+'\n'+header+'`;return text')
const js=workerBuilder(JSON.stringify(catalog),rindex,rsources,engine,extras)
const worker=new Function('data',js+'\nBundledRosters=v310WorkerLoadRosters(data);return {Engine,BundledRosters}')
const {Engine:E,BundledRosters:R}=worker(data)
const mainReader=new Function('catalog','rindex','extras','data','document','globalThis',decode+'\nconst WorldCatalog=catalog,V310_ROSTER_INDEX=rindex,V310_BOOTSTRAP_ROSTERS=extras,V310_ROSTER_SOURCES=[],v310RosterOverrides=Object.create(null),v310RosterCache=new Map(),v310RosterDeleted=new Set(),v310RosterText=data.toString("utf8"); function v310RosterSlice(i,n){return v310RosterText.slice(i,i+n)};'+between('const V310_TEAM_BY_ID=new Map','// 18.142 - Preserve')+'\nconst V142_ORIGINAL_ROSTERS=new Map();'+between('function v142OriginalRoster(id){','function v142RosterNorm')+';return {BundledRosters,v142OriginalRoster};')
const m=mainReader(catalog,JSON.parse(rindex),extras,data,{},{}),ids=Object.keys(extras).filter(id=>id.startsWith('v18397_'))
assert.equal(ids.length,60)
for(let id of ids){assert(id in R);assert(Object.keys(R).includes(id));assert.deepEqual(R[id],m.BundledRosters[id]);assert.deepEqual(R[id],m.v142OriginalRoster(id));assert(R[id].players.length>=22)}
const crests=new Function('const V300_CREST_INDEX={},V1875_CREST_ALIASES={},V1894_PORTABLE_CREST_INDEX={},v1894PortableCrestDeleted=new Set(),v4CrestCache={};const document={getElementById:()=>null};let v1894PortableCrestLookup=null;'+between('const v300CrestOverrides=Object.create(null)',"\n'use strict';")+'\n'+between('function v4CrestURL(t){','function badge(t,size=')+';return {url:v4CrestURL,records:EmbeddedCrests,setPortable:(fn)=>{v1894PortableCrestLookup=fn}}')()
for(const id of ids){const url=crests.url({id});assert(url.startsWith('assets/crests/v18397/'));assert(fs.existsSync(path.join(root,'src',url)));assert(id in crests.records);assert(Object.keys(crests.records).includes(id))}
const tid=ids[0],old=crests.url({id:tid})
crests.setPortable(id=>id===tid?{url:'custom.png'}:null);assert.equal(crests.url({id:tid}),'custom.png')
crests.records[tid]={data:'manual'};assert.equal(crests.url({id:tid}),'manual')
delete crests.records[tid];assert.equal(crests.url({id:tid}),'');assert(!(tid in crests.records))
assert.equal(ids.length,60)
console.log('READERS OK',ids.length,'teams',ids.reduce((n,k)=>n+R[k].players.length,0),'records')
console.time('career')
const s=E.createCareer({seed:18397,club:ids[0],manager:'Teste',rosterData:R})
console.timeEnd('career')
let n=0,real=0,maxDiff=0,foreign=0,empty=[],dropped=[],err=[],mismatch=[]
for(let id of ids){
 const t=s.teams.find(t=>t.id===id)
 assert(t);assert.equal(t.lineup.length,11,t.name)
 const players=t.roster.concat(t.proReserve||[],t.academy||[]).map(i=>s.players[i]);
 if(!t.academy?.length)empty.push(t.name)
 for(let p of players){n++;if(p.real)real++;else foreign++}
 const seedPlayers=R[id].players;
 for(let seed of seedPlayers){
  let p=players.find(p=>p.identityKey===seed.identityKey)
  if(!p){dropped.push([t.name,seed.name]);continue}
  if(!p.real||p.name!==seed.name)mismatch.push([p.name,seed.name,p.real])
  maxDiff=Math.max(maxDiff,Math.abs(E.overall(p)-seed.editorOvr));
 }
 if(t.roster.length<18||t.lineup.includes(null)||new Set(t.lineup).size!==11)err.push([t.name,t.roster.length])
}
const report={sourceLineEndings,crestUrlsResolved:60,crestManualOverridePreserved:true,clubs:ids.length,players:n,real,extraGenerated:foreign,maxDiff,emptyAcademies:empty.length,missing:dropped.length,errors:err,mismatch:mismatch.length,teams:s.teams.length,fixtures:s.schedule.flatMap(x=>x.fixtures||[]).length,heapMB:Math.round(process.memoryUsage().heapUsed/1048576)}
console.log(report,'missing sample',dropped.slice(0,3),'changes',mismatch.slice(0,5))
fs.writeFileSync(path.join(root,'roster-engine-18397.json'),JSON.stringify(report,null,2))
assert.equal(dropped.length,0);assert.equal(mismatch.length,0);assert(!err.length);assert.equal(foreign,0);assert.equal(n,ids.reduce((n,k)=>n+R[k].players.length,0));assert.equal(real,n);assert.equal(maxDiff,0)



const install409=path.join(root,'missing-clubs-18409-install.json')
if(fs.existsSync(install409)){
 const v=JSON.parse(fs.readFileSync(install409,'utf8')),targets=Object.values(v.targetIds), all=[...targets,...v.donorOverrides];
 assert.equal(targets.length,4);
 for(const id of new Set(all)){
  assert(id in R&&Object.keys(R).includes(id));assert.deepEqual(R[id],m.BundledRosters[id]);assert.deepEqual(R[id],m.v142OriginalRoster(id));
 }
 for(const id of targets){
  const t=s.teams.find(t=>t.id===id);assert(t&&t.lineup.length===11&&new Set(t.lineup).size===11&&t.roster.length>=18,id);
  const pids=[...t.roster,...(t.proReserve||[]),...(t.academy||[])];
  const p=pids.map(i=>s.players[i]);assert(p.filter(x=>x.real).length>=18,id);
  for(const rp of R[id].players){
   const rec=p.find(x=>x.identityKey===rp.identityKey);assert(rec&&rec.real,rp.name+' missing from career '+id);
  }
 }
 for(const group of [['crc',1,v.crc],['bol',1,v.bol],['ita',1,v.serieA],['ita',2,v.serieB]]){
  const [ct,div,expected]=group;
  assert.deepEqual(s.teams.filter(t=>t.country===ct&&t.division===div).map(t=>t.id).sort(),[...expected].sort());
 }
 assert(s.v18408North.crc.ids.includes(v.targetIds.v18409_crc_inter_san_carlos));
 assert(s.v18408North.crc.ids.includes(v.targetIds.v18409_crc_escorpiones_de_belen));
 assert(s.v18407South.bol.groups.flat().includes(v.targetIds.v18409_bol_abb));
 const abb=v.targetIds.v18409_bol_abb;
 assert(!s.v18407South.bol.ids.includes('x_bol_5'));
 assert(s.v18407South.bol.groups.flat().includes(abb));
 for(const id of Object.keys(v.archivedAliases))assert(!s.teams.some(t=>t.id===id));
 for(const div of [1,2]){
  const g=s.schedule.flatMap(d=>d.fixtures||[]).filter(f=>f.country==='ita'&&Number(f.division)===div);
  assert.equal(g.length,380);assert.equal(new Set(g.map(f=>f.home+'>'+f.away)).size,380);
 }
 for(const move of v.moves){
  const players=R[move.to].players;assert(players.some(p=>p.identityKey===move.identity));
  if(move.from!==move.to){const old=R[move.from]?.players||[];assert(!old.some(p=>p.identityKey&&p.identityKey===move.identity));}
 }
 fs.writeFileSync(path.join(root,'missing-clubs-18409-engine.json'),JSON.stringify({ok:true,version:'18.409.0',desktopAndWorkerRosters:true,careerCreation:true,exactTierMembership:true,italy38Rounds:true,abbCupGroup:true,archivedAliasesExcluded:true,existingPlayerMoves:true},null,2));
}

const install414=path.join(root,'club-rosters-crests-18414-install.json')
if(fs.existsSync(install414)){
 const r=JSON.parse(fs.readFileSync(install414,'utf8')),targets=Object.keys(r.rosterCounts);
 assert.equal(targets.length,20);
 const all=new Set([...targets,...r.donorOverrides]),seen=new Set(),support=new Set();
 for(const id of all){
  assert(id in R&&Object.keys(R).includes(id),id);
  assert.deepEqual(R[id],m.BundledRosters[id]);assert.deepEqual(R[id],m.v142OriginalRoster(id));
 }
 for(const id of targets){
  const t=s.teams.find(t=>t.id===id);assert(t&&t.lineup.length===11&&new Set(t.lineup).size===11&&t.roster.length>=18,id);
  const actual=[...t.roster,...(t.proReserve||[]),...(t.academy||[])].map(key=>s.players[key]);
  const seed=R[id].players;
  const senior=t.roster.map(key=>s.players[key]);
  const minimum={GOL:2,ZAG:3,LAT:3,VOL:2,MEI:3,ATA:3};
  for(const [pos,count] of Object.entries(minimum))assert(senior.filter(p=>p.pos===pos).length>=count,id+' senior position depth '+pos);
  for(const rp of seed){
   assert(rp.identityKey&&!seen.has(rp.identityKey)&&!support.has(rp.identityKey),rp.name);
   const p=actual.find(x=>x.identityKey===rp.identityKey);
   assert(p&&p.name===rp.name,rp.name+' lost during career creation: '+id);
   if(rp.v18414Support){
    assert(rp.real===false&&rp.supportFictional&&rp.initialFiller&&p.real===false,rp.name+' mislabeled simulated player');
    assert(r.supportPlayers[id].some(x=>x.identity===rp.identityKey),rp.name);
    support.add(rp.identityKey);
   }else{
    assert(rp.real&&p.real,rp.name+' lost real identity');seen.add(rp.identityKey);
    assert(p.natCode===rp.natCode,rp.name+' nationality altered');
   }
  }
 }
 assert.equal(seen.size,r.realPlayers);assert.equal(support.size,Object.values(r.supportPlayers).flat().length);
 for(const move of r.moves){
  assert(R[move.destination].players.some(p=>p.identityKey===move.identity));
  assert(!R[move.origin].players.some(p=>p.identityKey===move.identity));
 }
 fs.writeFileSync(path.join(root,'club-rosters-crests-18414-engine.json'),JSON.stringify({ok:true,version:'18.414.0',desktopAndWorkerRosters:true,realPlayersInCareer:true,all20Playable:true,noDuplicateNewIdentities:true,donorTransfersPreserved:true,prebuiltRoleDepth:true,simulatedSupportIdentified:true},null,2));
}
