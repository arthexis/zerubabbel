"""JSONL corpus stream: edition, book_id, chapter, verse, text per record."""
import argparse, hashlib, json, math, struct, sys
from collections import Counter,defaultdict
from pathlib import Path
from .codec import decode
from .tokenizer import Relations,encode_record

def dump(f,obj): f.write(json.dumps(obj,ensure_ascii=False,sort_keys=True)+'\n')
def report(r):
    totals=Counter(); entropy=defaultdict(float)
    for (k,_),n in r.counts.items(): totals[k]+=n
    for (k,_),n in r.counts.items(): entropy[k]-=n/totals[k]*math.log2(n/totals[k])
    return {'overflow_occurrences':r.overflow,'distinct_edges':len(r.counts),'mean_entropy_bits':sum(entropy[k]*n for k,n in totals.items())/max(1,sum(totals.values()))}

def run(lines,out):
    out.mkdir(parents=True,exist_ok=False)
    fwd,back=Relations(),Relations(); words=Counter(); diag=Counter(); syll=Counter(); finals=Counter()
    n=records=0; digest=hashlib.sha256(); editions=set(); refs=set()
    with (out/'next.bin').open('wb') as a,(out/'from.bin').open('wb') as b,(out/'index.jsonl').open('w',encoding='utf8') as idx:
        for line in lines:
            r=json.loads(line); ref={k:r[k] for k in ('edition','book_id','chapter','verse')}; t=r['text']; key=tuple(ref.values())
            if key in refs or not isinstance(t,str): raise ValueError('duplicate reference or invalid text')
            refs.add(key);editions.add(r['edition'])
            x,y=encode_record(t,fwd,back,words,diag,syll,finals)
            if decode(x)!=t or decode(y)!=t or len(x)!=len(y): raise ValueError('roundtrip')
            for f,tokens in ((a,x),(b,y)): f.write(struct.pack(f'<{len(tokens)}I',*tokens))
            raw=t.encode(); digest.update(len(raw).to_bytes(8,'little')+raw)
            dump(idx,{**ref,'offset':n,'count':len(x),'sha256':hashlib.sha256(raw).hexdigest()}); n+=len(x);records+=1
    if not records: raise ValueError('empty stream')
    for direction,r in [('next',fwd),('from',back)]:
        with (out/(direction+'.relations.jsonl')).open('w',encoding='utf8') as f:
            for (k,other),count in sorted(r.counts.items()): dump(f,{'source':k,'other':other,'orientation':r.mapping.get(k,{}).get(other,0),'count':count})
    with (out/'syllables.jsonl').open('w',encoding='utf8') as f:
        for s,c in syll.most_common():dump(f,{'syllable':s,'count':c,'word_final':finals[s]})
    with (out/'words.jsonl').open('w',encoding='utf8') as f:
        for s,c in words.most_common():dump(f,{'word':s,'count':c})
    lengths={str(i):{'types':sum(len(s)==i for s in syll),'occurrences':sum(c for s,c in syll.items() if len(s)==i),'word_final':sum(c for s,c in finals.items() if len(s)==i)} for i in range(1,7)}
    stats={'schema':1,'editions':sorted(editions),'records':records,'tokens_per_direction':n,'text_digest':digest.hexdigest(),'words':len(words),'syllables':len(syll),'lengths':lengths,'diagnostics':diag,'next':report(fwd),'from':report(back)}
    with (out/'statistics.json').open('w',encoding='utf8') as f:dump(f,stats)
    print(json.dumps(stats,ensure_ascii=False),file=sys.stderr)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True);args=p.parse_args();run(sys.stdin,args.output)
if __name__=='__main__':main()
