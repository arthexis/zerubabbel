"""Preserve every scalar; syllabify Spanish words with exact spelling checks."""
import re
from functools import lru_cache
from collections import Counter
from silabeador import Syllabification
from .codec import ALPHABET, CAPACITY, encode, symbol, case
PATTERN=re.compile('[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]+|.',re.S)
@lru_cache(maxsize=65536)
def split_word(word):
    for exceptions in (1,0):
        try:
            parts=tuple(Syllabification(word,exceptions=exceptions).syllables)
            if parts and all(parts) and ''.join(parts)==word:
                return parts, 'exception_retry' if exceptions==0 else None
        except (ValueError,IndexError,TypeError): pass
    return tuple(word),'syllabifier_fallback'

def units(text, words, diagnostics):
    for m in PATTERN.finditer(text):
        raw=m.group(); lower=raw.lower()
        if all(c in ALPHABET for c in lower) and len(raw)==len(lower):
            words[lower]+=1
            parts,fallback=split_word(lower)
            if fallback: diagnostics[fallback]+=1
            pos=0
            for i,s in enumerate(parts):
                original=raw[pos:pos+len(s)];pos+=len(s)
                if len(s)>6 or original.lower()!=s or any(c not in ALPHABET for c in s):
                    diagnostics['literal_fallback']+=1
                    for c in original: yield ('symbol',c,0,False)
                    continue
                mask=sum(1<<j for j,c in enumerate(original) if c!=s[j])
                yield ('syllable',s,mask,i==len(parts)-1)
        else: yield ('symbol',raw,0,False)

class Relations:
    def __init__(self):
        self.mapping={};self.counts=Counter();self.overflow=0
    def resolve(self,u,other):
        k,s=u[:2]; key=(k,s); self.counts[(key,other)]+=1
        cap=CAPACITY[len(s)] if k=='syllable' else 512
        if cap==1: return 0
        table=self.mapping.setdefault(key,{})
        if other in table: return table[other]
        if len(table)>=cap-1:
            self.overflow+=1; return 0
        table[other]=len(table)+1
        return table[other]

def oriented(u,v):
    k,s,mask,_=u
    if k=='symbol': return (symbol(s,v),)
    token=encode(s,v)
    return (case(mask),token) if mask else (token,)

def encode_record(text,forward,backward,words,diagnostics,syllables,finals):
    prev=('boundary','START'); a=[];b=[]
    pending=None
    for u in units(text,words,diagnostics):
        key=u[:2]
        if pending is not None: a.extend(oriented(pending,forward.resolve(pending,key)))
        b.extend(oriented(u,backward.resolve(u,prev)))
        if u[0]=='syllable':
            syllables[u[1]]+=1
            if u[3]: finals[u[1]]+=1
        prev=key;pending=u
    if pending is not None: a.extend(oriented(pending,forward.resolve(pending,('boundary','END'))))
    return a,b
