import random, unittest
from collections import Counter
from zerubabbel.codec import *
from zerubabbel.tokenizer import Relations, encode_record

class CodecTests(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(BASE,33)
        self.assertEqual(offset(6,True),939249168)
        self.assertEqual(offset(7),1331826342)
        for n in range(1,7):
            for s in (ALPHABET[0]*n,ALPHABET[-1]*n):
                for v in (0,CAPACITY[n]-1):
                    self.assertEqual(unpack(encode(s,v)),('syllable',s,v))
    def test_random(self):
        r=random.Random(42)
        for _ in range(10000):
            n=r.randint(1,6);s=''.join(r.choices(ALPHABET,k=n));v=r.randrange(CAPACITY[n]);self.assertEqual(unpack(encode(s,v)),('syllable',s,v))
    def test_symbols(self):
        for c in (' ','\r','\n','\t','¡','?', '😀','\x00','\u0301','\U0010ffff'):
            self.assertEqual(unpack(symbol(c,511)),('symbol',c,511))
    def test_roundtrip(self):
        for s in ('Dios creó la luz. ¡Hola!', 'ÁRBOL  pingüino\r\n', 'a\u0301, 🚀 123', 'TRUHAN transporte', ''):
            a,b=encode_record(s,Relations(),Relations(),Counter(),Counter(),Counter(),Counter());self.assertEqual(decode(a),s);self.assertEqual(decode(b),s)
    def test_overflow(self):
        r=Relations();u=('syllable','trans',0,False)
        for i in range(15):self.assertEqual(r.resolve(u,('symbol',str(i))),i+1)
        self.assertEqual(r.resolve(u,('symbol','overflow')),0);self.assertEqual(r.overflow,1);self.assertEqual(r.resolve(u,('symbol','0')),1)
    def test_bad(self):
        for v in (-1,1<<32):
            with self.assertRaises(ValueError):unpack(v)
        with self.assertRaises(ValueError):decode([case(1)])
        with self.assertRaises(ValueError):encode('truhan',1)
if __name__=='__main__':unittest.main()
