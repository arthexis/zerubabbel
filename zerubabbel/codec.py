"""Version 1: reversible uint32 codes; low two bits classify payload."""
from functools import lru_cache
ALPHABET = 'abcdefghijklmnñopqrstuvwxyzáéíóúü'
BASE = len(ALPHABET)
LIMIT = 1 << 30
CASE = 0x110000  # reserved scalar payload range, not Unicode
CAPACITY = (0,256,256,256,256,16,1)

@lru_cache(maxsize=16)
def offset(n, oriented=False):
    return sum(BASE**i*(CAPACITY[i] if oriented else 1) for i in range(1,n))

@lru_cache(maxsize=65536)
def rank(s):
    if not 1 <= len(s) <= 6: raise ValueError('length')
    r=0
    for c in s: r=r*BASE+ALPHABET.index(c)
    return r

@lru_cache(maxsize=65536)
def unrank(r,n):
    chars=[]
    for _ in range(n):
        r,i=divmod(r,BASE); chars.append(ALPHABET[i])
    if r: raise ValueError('rank')
    return ''.join(reversed(chars))

@lru_cache(maxsize=65536)
def encode(s,v=0):
    n=len(s); r=rank(s)
    if not 0 <= v < CAPACITY[n]: raise ValueError('orientation')
    if n==6:
        p=offset(n)+r
        return ((p%LIMIT)<<2)|(p//LIMIT)
    return ((offset(n,True)+r*CAPACITY[n]+v)<<2)|2

def symbol(c,v=0):
    if not 0<=v<512: raise ValueError('orientation')
    return ((ord(c)<<9|v)<<2)|3

def case(mask):
    if not 1<=mask<64: raise ValueError('case')
    return ((CASE+mask)<<11)|3

@lru_cache(maxsize=65536)
def unpack(t):
    if not 0<=t<2**32: raise ValueError('uint32')
    p,k=t>>2,t&3
    if k==3:
        u,v=p>>9,p&511
        if CASE<u<CASE+64 and not v: return ('case',u-CASE,0)
        if u>0x10ffff or 0xd800<=u<=0xdfff: raise ValueError('scalar')
        return ('symbol',chr(u),v)
    oriented=k==2
    if not oriented: p+=k*LIMIT
    for n in range(1,6 if oriented else 7):
        c=CAPACITY[n] if oriented else 1
        span=BASE**n*c
        if p<span:
            r,v=divmod(p,c)
            return ('syllable',unrank(r,n),v)
        p-=span
    raise ValueError('reserved token')

def decode(tokens):
    out=[]; pending=0
    for t in tokens:
        k,s,_=unpack(t)
        if k=='case':
            if pending: raise ValueError('duplicate case')
            pending=s; continue
        if pending:
            if k!='syllable' or pending>=1<<len(s): raise ValueError('invalid case')
            s=''.join(c.upper() if pending>>i&1 else c for i,c in enumerate(s));pending=0
        out.append(s)
    if pending: raise ValueError('dangling case')
    return ''.join(out)
