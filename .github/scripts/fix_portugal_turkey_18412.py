"""Portugal and Türkiye: extend the verified shared European playoff engine.
The two countries reuse the same five reserved continental playoff slots.
New models are created at setupSeason only; no change to historical careers.
"""
from pathlib import Path
import hashlib,json,sys
VERSION='18.412.0'
SOURCES={
 'por':'https://www.ligaportugal.pt/pages/sobre-a-liga',
 'porReserve':'https://lojaoficial.ligaportugal.pt/pt/liga-portugal/sobre-nos_204.html',
 'porDraw':'https://www.ligaportugal.pt/news/28154/definido-o-emparelhamento-dos-playoffs-202627',
 'turSuper':'https://www.tff.org/Resources/TFF/Documents/STATULER/2026-2027/2026-2027-sezonu-super-lig-musabakalari-statusu.pdf',
 'turFirst':'https://www.tff.org/Resources/TFF/Documents/STATULER/2026-2027/2026-2027-sezonu-tff-1-lig-musabakalari-statusu.pdf',
}
def rep(s,a,b):
 if s.count(a)!=1:raise RuntimeError(f'Expected one anchor ({s.count(a)}): {a[:180]}')
 return s.replace(a,b,1)
def patch(s):
 # No additional model or calendar days. Portugal uses existing barrage,
 # Türkiye adds a five-team ladder, with the higher seed hosting leg two.
 s=rep(s,"  const V18410_RULES={","""  /* FUTBR_PORTUGAL_TURKEY_18412 */
  const V18410_RULES={
   'por:1':{ct:'por',upper:1,lower:2,counts:[18,18],auto:2,mode:'barrage',label:'Liga Portugal · Repescagem de acesso'},
   'tur:1':{ct:'tur',upper:1,lower:2,counts:[18,20],auto:2,mode:'turkey',label:'TFF 1. Lig · Playoffs de acesso'},""")
 s=rep(s,"return ct==='esp'?!/ (B|Atlètic|Fortuna)$/i.test(name):ct==='ger'?!/ II$/i.test(name):true;","return ct==='por'?!/ B$/i.test(name):ct==='esp'?!/ (B|Atlètic|Fortuna)$/i.test(name):ct==='ger'?!/ II$/i.test(name):true;")
 a="   const w=k=>M.ties[k]?.winner,U=M.upperOrder,L=M.lowerOrder,i=M.auto;"
 s=rep(s,a,a+"""
   if(M.mode==='turkey'){
    if(slot===0)return [['elim0',L[3],L[6],1,1,false,false],['elim1',L[4],L[5],1,1,false,false]];
    if(slot===1||slot===2){
     const order=[w('elim0'),w('elim1')].sort((a,b)=>L.indexOf(a)-L.indexOf(b));
     return [['sf0',...order,slot,2,false,false]];
    }
    if(slot===3)return [['final',L[2],w('sf0'),1,1,false,true]];
    return [];
   }""")
 # For the Turkish second tier, four bottom clubs go down. The still
 # adapted third tier supplies four replacements; old saves without the
 # new current-season link retain the previous rules.
 a="   const M=v18410Current(s)?.links[ct+':'+link.upper];if(!M||M.lower!==link.lower)return link;"
 s=rep(s,a,"""   if(ct==='tur'&&link.upper===2&&link.lower===3&&v18410Current(s)?.links['tur:1']){
    const U=table(s,ct,2),L=table(s,ct,3);
    if(U.length===20&&L.length>=4)return {...link,up:L.slice(0,4).map(t=>t.id),down:U.slice(-4).map(t=>t.id)};
   }
"""+a)
 # Preserve seeded third place in the Turkish final before its challenger exists.
 s=rep(s,"keys.map(k=>card(m.ties[k],legs)).join('')","keys.map(k=>card(m.ties[k]||(m.mode==='turkey'&&k==='final'&&m.lowerOrder?{a:m.lowerOrder[2]}:null),legs)).join('')")
 a="m.mode==='france'?stage(m,'1ª eliminatória',['elim0'],1)+stage(m,'2ª eliminatória',['elim1'],1)+stage(m,'Repescagem',['barrage'],2):"
 s=rep(s,a,a+"m.mode==='turkey'?stage(m,'1ª eliminatória · 4º × 7º / 5º × 6º',['elim0','elim1'],1)+stage(m,'Semifinal',['sf0'],2)+stage(m,'Final · 3º colocado × classificado',['final'],1):")
 # Keep visible qualification zones identical to the engine eligibility.
 s=rep(s,"eligible=teams.filter(x=>ct==='esp'?!/ (B|Atlètic|Fortuna)$/i.test(x.name):ct==='ger'?!/ II$/i.test(x.name):true)","eligible=teams.filter(x=>ct==='por'?!/ B$/i.test(x.name):ct==='esp'?!/ (B|Atlètic|Fortuna)$/i.test(x.name):ct==='ger'?!/ II$/i.test(x.name):true)")
 s=rep(s,"n=up.mode==='barrage'?1:up.mode==='france'?3:","n=up.mode==='barrage'?1:up.mode==='france'?3:up.mode==='turkey'?5:")
 a=" if(!models.length||ct!==selectedCountry())return normal;"
 s=rep(s,a,""" if(ct==='tur'&&ct===selectedCountry()&&d===2&&total===20&&models.some(m=>m.mode==='turkey')&&divs.includes(3)&&index>=total-4)return 'v510-zone-relegation';
"""+a)
 # Show the difference between direct access, a retention playoff,
 # and the Turkish 3rd-place bye.
 a="m.auto+' acessos diretos'+(m.direct?' · Terceiro colocado promovido diretamente':' · Última vaga decidida nos playoffs')"
 s=rep(s,a,"m.auto+' acessos diretos'+(m.ct==='por'?' · Equipes B sem direito a acesso':m.mode==='turkey'?' · 3º colocado diretamente na final':m.direct?' · Terceiro colocado promovido diretamente':' · Última vaga decidida nos playoffs')")
 a="m.auto+(['barrage','france'].includes(m.mode)?' rebaixados diretamente + repescagem.':' + 1 rebaixados.')"
 s=rep(s,a,"(['barrage','france'].includes(m.mode)?m.auto+' rebaixados diretamente + repescagem.':(m.auto+1)+' rebaixados diretamente.')")
 a="m.auto+' acessos diretos + playoff.'"
 s=rep(s,a,"m.auto+' acessos diretos + playoff.'+(m.ct==='por'?' Equipes B não podem subir.':m.ct==='tur'?' 4 rebaixamentos à divisão inferior adaptada.':'')")
 return s
def main():
 root=Path(sys.argv[1]).resolve();p=root/'src/index.html';s=p.read_text(encoding='utf8')
 assert 'FUTBR_GROUP_PROGRESS_18411' in s and 'FUTBR_PORTUGAL_TURKEY_18412' not in s
 roster=root/'src/assets/data/rosters.v310.bin';h=hashlib.sha256(roster.read_bytes()).hexdigest()
 out=patch(s);p.write_text(out,encoding='utf8');assert hashlib.sha256(roster.read_bytes()).hexdigest()==h
 report=dict(ok=True,version=VERSION,sourceSha256=hashlib.sha256(out.encode()).hexdigest(),sharedCalendar=True,unchangedRosters=True,legacySeasonsPreserved=True,scope=['por:1:2','tur:1:2'],adaptedLowerDivisions=['por:3','tur:3'],sources=SOURCES)
 (root/'portugal-turkey-18412-install.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
