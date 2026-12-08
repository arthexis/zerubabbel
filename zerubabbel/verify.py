"""Independent streamed binary verification against a reference JSONL source."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
from .codec import decode
from .checkpoint import load

def verify(lines,out,offset=0,count=None):
 state=load(out);n=0;records=0;digest=hashlib.sha256()
 if not 0<=offset<state['records']:raise ValueError('invalid offset')
 if count is None:count=state['records']-offset
 if not 1<=count<=state['records']-offset:raise ValueError('invalid count')
 with (out/'next.bin').open('rb') as a,(out/'from.bin').open('rb') as b,(out/'index.jsonl').open(encoding='utf8') as idx:
  for _ in range(offset):
   prev=json.loads(next(idx));n=prev['offset']+prev['count']
  for f in (a,b):f.seek(n*4)
  for line in lines:
   if records>=count:raise ValueError('too many source records')
   src=json.loads(line);entry=json.loads(next(idx));t=src['text'];size=entry['count'];h=hashlib.sha256(t.encode()).digest()
   if any(src[k]!=entry[k] for k in ('edition','book_id','chapter','verse')) or entry['offset']!=n or entry['sha256']!=h.hex():raise ValueError('index mismatch')
   if [src['edition'],src.get('edition_digest'),src.get('versification')]!=state['source']:raise ValueError('source mismatch')
   for f in (a,b):
    if decode(struct.unpack(f'<{size}I',f.read(size*4)))!=t:raise ValueError('text mismatch')
   n+=size;records+=1;digest.update(h)
  if records!=count:raise ValueError('source record count mismatch')
  if offset+records==state['records'] and (idx.readline() or a.read(1) or b.read(1) or n!=state['n']):raise ValueError('length mismatch')
  if offset+records<state['records'] and json.loads(next(idx))['offset']!=n:raise ValueError('offset mismatch')
 return dict(offset=offset,records=records,end_token=n,text_digest=digest.hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--offset',type=int,default=0);p.add_argument('--count',type=int);a=p.parse_args();print(json.dumps(verify(sys.stdin,a.output,a.offset,a.count)))
