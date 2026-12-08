"""Observed diversity controlled by fixed-size, without-replacement rarefaction."""
import json,math,sys
from collections import Counter,defaultdict
from pathlib import Path
from .codec import CAPACITY,BASE,LIMIT

def rarefied(counts,k):
 n=sum(counts)
 if n<k:return None
 return sum(1-math.prod((n-c-i)/(n-i) for i in range(k)) if n-c>=k else 1 for c in counts)

def examine(rows):
 groups=defaultdict(Counter);miss=Counter()
 for k,o,v,n in rows:
  key=tuple(k);groups[key][tuple(o)]+=n
  if not v:miss[key]+=n
 result={};saturated=[]
 for length in range(1,7):
  entries=[(s,counts) for (kind,s),counts in groups.items() if kind=='syllable' and len(s)==length]
  result[length]={}
  for k in (5,10,20,50,100):
   values=[rarefied(list(c.values()),k) for s,c in entries if sum(c.values())>=k]
   result[length][k]=dict(types=len(values),mean_distinct=sum(values)/len(values) if values else None)
 for (kind,s),c in groups.items():
  cap=CAPACITY[len(s)]-1 if kind=='syllable' else 511
  if len(c)>cap:saturated.append(dict(kind=kind,text=s,distinct=len(c),occurrences=sum(c.values()),unoriented=miss[kind,s],capacity=cap))
 return dict(rarefaction=result,saturated=sorted(saturated,key=lambda r:-r['unoriented']))
def main():
 s=json.loads((Path(sys.argv[1])/'checkpoint.json').read_text());print(json.dumps(dict(records=s['records'],next=examine(s['relations'][0]),come_from=examine(s['relations'][1])),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
