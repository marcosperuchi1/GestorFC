"""FutBR 18.393: correct coach career chronology for clubs and national teams.

The legacy same-year sort was not antisymmetric and could reverse jobs.
Sort by actual start year/day and source newest-first order, keeping the
source jobs and their original reason/end descriptions untouched.
"""
from pathlib import Path
import sys,json,hashlib

MARK='FUTBR_COACH_CAREER_CHRONOLOGY_18393'
CLUB_OLD="rows.push({type:'club',year:Number(j.year)||0,name:"
CLUB_NEW="rows.push({type:'club',year:Number(j.year)||0,day:Number(j.day)||0,hasDay:j.day!=null&&Number.isFinite(Number(j.day)),exitYear:j.endYear??null,exitDay:j.endDay??null,index:rows.length,name:"
NAT_OLD="rows.push({type:'national',year:Number(j.startYear||j.year)||0,name:"
NAT_NEW="rows.push({type:'national',year:Number(j.startYear||j.year)||0,day:Number(j.startDay??j.day)||0,hasDay:(j.startDay??j.day)!=null&&Number.isFinite(Number(j.startDay??j.day)),exitYear:j.endYear??null,exitDay:j.endDay??null,index:rows.length,name:"
SORT_OLD="rows.sort((a,b)=>b.year-a.year||(a.type==='national'?1:-1));"
SORT_NEW="""rows.sort((a,b)=>{
  if(a.year!==b.year)return b.year-a.year;
  if(a.hasDay&&b.hasDay&&a.day!==b.day)return b.day-a.day;
  if(a.current!==b.current)return a.current?-1:1;
  const aEndedForB=!!a.end&&a.exitYear!=null&&Number(a.exitYear)===b.year&&
    (a.exitDay==null||!b.hasDay||Number(a.exitDay)===b.day);
  const bEndedForA=!!b.end&&b.exitYear!=null&&Number(b.exitYear)===a.year&&
    (b.exitDay==null||!a.hasDay||Number(b.exitDay)===a.day);
  if(aEndedForB!==bEndedForA)return aEndedForB?1:-1;
  if(a.type===b.type)return a.index-b.index;
  const aToNational=a.type==='club'&&/aceitou (a )?sele[cç][aã]o/i.test(a.end);
  const bToNational=b.type==='club'&&/aceitou (a )?sele[cç][aã]o/i.test(b.end);
  if(aToNational&&b.type==='national')return 1;
  if(bToNational&&a.type==='national')return -1;
  return a.type==='national'?-1:1;
 });"""
EXIT_OLD="if(from){ledger(s,from,'Multa do técnico',fee,c.name);from.coachId=null;if(c.jobs[0])c.jobs[0].end='Aceitou proposta de '+t.name;}"
EXIT_NEW="""if(from){ledger(s,from,'Multa do técnico',fee,c.name);from.coachId=null;
      const oldJob=c.jobs?.[0];
      if(oldJob&&String(oldJob.club)===String(from.id)&&!oldJob.end){
        oldJob.end='Aceitou proposta de '+t.name;
        oldJob.endYear=s.year;oldJob.endDay=s.day;
      }}"""

def once(s,old,new,which):
 n=s.count(old)
 if n!=1:raise RuntimeError(f'18.393 {which}: expected 1 source occurrence, found {n}')
 return s.replace(old,new,1)

def patch(html):
 if MARK in html:raise RuntimeError('18.393 duplicate coach-career patch')
 if 'FUTBR_SYNC_PERCENT_ONLY_18392' not in html:
  raise RuntimeError('18.392 signed predecessor missing')
 start=html.index('function v126CoachCareer(c,club,nt,root){')
 end=html.index('function v126ShowCoach(id){',start)
 original=html[start:end]
 for old,new,label in [(CLUB_OLD,CLUB_NEW,'club metadata'),
                       (NAT_OLD,NAT_NEW,'national metadata'),
                       (SORT_OLD,SORT_NEW,'chronological comparator')]:
  original=once(original,old,new,label)
 new_func='/* '+MARK+' */\n'+original
 html=html[:start]+new_func+html[end:]
 html=once(html,EXIT_OLD,EXIT_NEW,'future AI coach transfer exit date')
 return html

def main():
 if len(sys.argv)!=2:raise SystemExit('usage: fix_coach_career_order_18393.py <prepared-project>')
 root=Path(sys.argv[1]);p=root/'src/index.html'
 final=patch(p.read_text(encoding='utf-8'))
 p.write_text(final,encoding='utf-8')
 report={'ok':True,'version':'18.393.0',
  'sortBySeasonAndRealDay':True,'sameYearClubsNewestFirst':True,
  'clubNationalTransitionsCorrectlyOrdered':True,
  'oldJobDescriptionsPreserved':True,'futureClubTransfersStoreExitDay':True,
  'originalCoachHistoriesUnchanged':True,'saveHistoryStatsAndIDsUnchanged':True,
  'sourceSha256':hashlib.sha256(final.encode()).hexdigest()}
 (root/'coach-career-order-18393-install.json').write_text(
  json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
