"""Atomic batch checkpoints; append files are rolled back to committed offsets."""
import hashlib,json,os
from collections import Counter
from .tokenizer import Relations
FILES=('next.bin','from.bin','index.jsonl')
def restore_rel(rows):
 r=Relations()
 for k,o,v,n in rows:
  k,o=tuple(k),tuple(o);r.counts[k,o]=n
  if v:r.mapping.setdefault(k,{})[o]=v
  elif k[0]!='syllable' or len(k[1])<6:r.overflow+=n
 return r
def freeze_rel(r):
 return [[k,o,r.mapping.get(k,{}).get(o,0),n] for (k,o),n in r.counts.items()]
def load(out):
 p=out/'checkpoint.json'
 if not p.exists():return None
 s=json.loads(p.read_text());assert s['version']==1
 return s
def save(out,state):
 p=out/'checkpoint.tmp';f=p.open('w',encoding='utf8')
 with f:
  json.dump(state,f,ensure_ascii=False,separators=(',',':'));f.flush();os.fsync(f.fileno())
 os.replace(p,out/'checkpoint.json')
 fd=os.open(out,os.O_RDONLY);os.fsync(fd);os.close(fd)
def sync(f):f.flush();os.fsync(f.fileno())
