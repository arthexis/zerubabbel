"""Bounded local syllabification cache, keyed by implementation fingerprint."""
import hashlib,json,sqlite3,sys
from contextlib import contextmanager
from importlib import metadata,resources
from pathlib import Path
from . import tokenizer

@contextmanager
def persistent(path):
    h=hashlib.sha256()
    h.update(Path(tokenizer.__file__).read_bytes())
    h.update(sys.version.encode());h.update(metadata.version('silabeador').encode())
    for f in sorted(resources.files('silabeador').iterdir(),key=lambda x:x.name):
        if f.is_file():h.update(f.name.encode()+b'\0'+f.read_bytes())
    key=h.hexdigest();c=sqlite3.connect(path,timeout=5)
    c.execute('CREATE TABLE IF NOT EXISTS cache(fingerprint TEXT, word TEXT, value TEXT, PRIMARY KEY(fingerprint,word))');c.commit()
    original=tokenizer.split_word; pending=0; hits=misses=0
    from functools import lru_cache
    @lru_cache(maxsize=65536)
    def cached(word):
        nonlocal pending,hits,misses
        row=c.execute('SELECT value FROM cache WHERE fingerprint=? AND word=?',(key,word)).fetchone()
        if row:
            parts,reason=json.loads(row[0]);parts=tuple(parts)
            if parts and all(parts) and ''.join(parts)==word and reason in (None,'exception_retry','syllabifier_fallback'):
                hits+=1;return parts,reason
        misses+=1;result=original(word)
        c.execute('INSERT OR REPLACE INTO cache VALUES(?,?,?)',(key,word,json.dumps(result,ensure_ascii=False)));pending+=1
        if pending>=128:c.commit();pending=0
        return result
    tokenizer.split_word=cached
    try:yield
    finally:
        tokenizer.split_word=original;c.commit();c.close()
        print(f'syllable_cache hits={hits} misses={misses}',file=sys.stderr)
