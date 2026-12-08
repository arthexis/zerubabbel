import tempfile, unittest, sqlite3
from pathlib import Path
from zerubabbel import tokenizer
from zerubabbel.cache import persistent
from zerubabbel.frequency import rarefied
class CacheTests(unittest.TestCase):
 def test_cache_reopen(self):
  expected={w:tokenizer.split_word(w) for w in ('abraham','transporte','canción','sem')}
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'cache.sqlite'
   for _ in range(2):
    with persistent(p):
     self.assertEqual({w:tokenizer.split_word(w) for w in expected},expected)
   with sqlite3.connect(p) as c:self.assertEqual(c.execute('select count(*) from cache').fetchone()[0],len(expected))
 def test_rarefaction(self):
  self.assertAlmostEqual(rarefied([2,2],2),5/3)
  self.assertEqual(rarefied([1,1,1],2),2)
  self.assertEqual(rarefied([20],10),1)
  self.assertIsNone(rarefied([1],2))
