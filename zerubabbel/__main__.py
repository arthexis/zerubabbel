"""JSONL corpus stream: edition, book_id, chapter, verse, text per record."""
import argparse, hashlib, json, math, struct, sys, fcntl
from collections import Counter,defaultdict
from pathlib import Path
from .codec import decode
from .cache import persistent
from .checkpoint import load,save,sync,freeze_rel,restore_rel
from .tokenizer import Relations,encode_record

def dump(f,obj): f.write(json.dumps(obj,ensure_ascii=False,sort_keys=True)+'\n')
def report(r):
    totals=Counter(); entropy=defaultdict(float)
    for (k,_),n in r.counts.items(): totals[k]+=n
    for (k,_),n in r.counts.items(): entropy[k]-=n/totals[k]*math.log2(n/totals[k])
    return {'overflow_occurrences':r.overflow,'distinct_edges':len(r.counts),'mean_entropy_bits':sum(entropy[k]*n for k,n in totals.items())/max(1,sum(totals.values()))}

def run(lines,out,resume=False,expected_records=None,expected_offset=None):
    out.mkdir(parents=True,exist_ok=resume)
    state=load(out) if resume else None
    fwd,back=Relations(),Relations(); words=Counter(); diag=Counter(); syll=Counter(); finals=Counter()
    n=records=0; digest=hashlib.sha256(); editions=set(); refs=set()
    source=None
    if expected_offset is not None and expected_offset!=(state['records'] if state else 0):raise ValueError('unexpected offset')
    if state:
        n,records=state['n'],state['records'];source=state['source'];editions=set(state['editions'])
        fwd,back=map(restore_rel,state['relations']);words,diag,syll,finals=map(Counter,state['counters'])
        for name,size in zip(('next.bin','from.bin','index.jsonl'),state['sizes']):
            with (out/name).open('r+b') as f:
                if f.seek(0,2)<size:raise ValueError('checkpoint file truncated')
                f.truncate(size)
        with (out/'index.jsonl').open(encoding='utf8') as previous:
            for line in previous:
                r=json.loads(line);refs.add(tuple(r[k] for k in ('edition','book_id','chapter','verse')))
                digest.update(bytes.fromhex(r['sha256']))
        if len(refs)!=records:raise ValueError('checkpoint reference count mismatch')
    elif any((out/name).exists() for name in ('next.bin','from.bin','index.jsonl')):
        raise ValueError('uncommitted initial batch: use a new output directory')
    initial_records=records
    mode='a' if state else 'w'
    with (out/'next.bin').open(mode+'b') as a,(out/'from.bin').open(mode+'b') as b,(out/'index.jsonl').open(mode,encoding='utf8') as idx:
        for line in lines:
            r=json.loads(line); ref={k:r[k] for k in ('edition','book_id','chapter','verse')}; t=r['text']; key=tuple(ref.values())
            if key in refs or not isinstance(t,str): raise ValueError('duplicate reference or invalid text')
            if 'stream_index' in r and r['stream_index']!=records:raise ValueError('unexpected stream index')
            identity=[r['edition'],r.get('edition_digest'),r.get('versification')]
            if source is None:source=identity
            if identity!=source:raise ValueError('mixed source')
            refs.add(key);editions.add(r['edition'])
            x,y=encode_record(t,fwd,back,words,diag,syll,finals)
            if decode(x)!=t or decode(y)!=t or len(x)!=len(y): raise ValueError('roundtrip')
            for f,tokens in ((a,x),(b,y)): f.write(struct.pack(f'<{len(tokens)}I',*tokens))
            raw=t.encode(); digest.update(hashlib.sha256(raw).digest())
            dump(idx,{**ref,'offset':n,'count':len(x),'sha256':hashlib.sha256(raw).hexdigest()}); n+=len(x);records+=1
        if records==initial_records or (expected_records is not None and records-initial_records!=expected_records):raise ValueError('incomplete batch')
        for f in (a,b,idx):sync(f)
        save(out,dict(version=1,n=n,records=records,source=source,editions=sorted(editions),sizes=[a.tell(),b.tell(),idx.tell()],relations=[freeze_rel(fwd),freeze_rel(back)],counters=[words,diag,syll,finals]))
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
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True);p.add_argument('--resume',action='store_true');p.add_argument('--expected-records',type=int);p.add_argument('--expected-offset',type=int);p.add_argument('--cache',type=Path);args=p.parse_args()
    lock=args.output.parent/(args.output.name+'.lock');lock.parent.mkdir(parents=True,exist_ok=True)
    with lock.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.cache:
            with persistent(args.cache):run(sys.stdin,args.output,args.resume,args.expected_records,args.expected_offset)
        else:run(sys.stdin,args.output,args.resume,args.expected_records,args.expected_offset)
if __name__=='__main__':main()
