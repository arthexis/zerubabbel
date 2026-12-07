"""Analyze observed transition diversity, not predictive accuracy."""
import json,math,sys
from collections import Counter,defaultdict
from pathlib import Path
from .codec import CAPACITY

def by_length(rows):
 counts=defaultdict(Counter); overflow=Counter()
 for k,o,v,n in rows:
  if k[0]!='syllable':continue
  s=k[1];counts[s][tuple(o)]+=n
  if v==0:overflow[s]+=n
 result={}
 for length in range(1,7):
  keys=[s for s in counts if len(s)==length];total=sum(sum(counts[s].values()) for s in keys)
  entropy={s:-sum(n/sum(counts[s].values())*math.log2(n/sum(counts[s].values())) for n in counts[s].values()) for s in keys}
  capacity=CAPACITY[length]-1
  result[length]=dict(types=len(keys),occurrences=total,mean_distinct=sum(len(counts[s]) for s in keys)/max(1,len(keys)),max_distinct=max((len(counts[s]) for s in keys),default=0),mean_entropy=sum(entropy.values())/max(1,len(keys)),weighted_entropy=sum(entropy[s]*sum(counts[s].values()) for s in keys)/max(1,total),saturated_types=sum(len(counts[s])>capacity for s in keys),unoriented_occurrences=sum(overflow[s] for s in keys),capacity=capacity)
 return result

def main():
 s=json.loads((Path(sys.argv[1])/'checkpoint.json').read_text());print(json.dumps(dict(records=s['records'],next=by_length(s['relations'][0]),come_from=by_length(s['relations'][1])),indent=2))
if __name__=='__main__':main()
