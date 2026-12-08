import json,tempfile,unittest
from pathlib import Path
from zerubabbel.__main__ import run
from zerubabbel.tokenizer import split_word
from zerubabbel.verify import verify
class ResumeTests(unittest.TestCase):
 def test_retry(self):
  self.assertEqual(split_word('abraham'),(('a','bra','ham'),'exception_retry'))
  self.assertEqual(split_word('sem'),(('sem',),'exception_retry'))
 def test_batch_equivalence_and_rollback(self):
  rows=[json.dumps(dict(edition='test',book_id='GEN',chapter=1,verse=i,text=t)) for i,t in enumerate(('Abraham llegó.','Casa y cama.','¡Cam!'),1)]
  with tempfile.TemporaryDirectory() as d:
   a,b=Path(d)/'a',Path(d)/'b';run(rows,a,expected_records=3);run(rows[:1],b,expected_records=1)
   with self.assertRaisesRegex(ValueError,'incomplete batch'):run(rows[1:2],b,True,expected_records=2,expected_offset=1)
   run(rows[1:],b,True,expected_records=2,expected_offset=1)
   for f in ('next.bin','from.bin','index.jsonl','statistics.json','next.relations.jsonl','from.relations.jsonl'):
    self.assertEqual((a/f).read_bytes(),(b/f).read_bytes(),f)
   self.assertEqual(verify(rows,b)['records'],3)
   damaged=bytearray((b/'next.bin').read_bytes());damaged[0]^=4;(b/'next.bin').write_bytes(damaged)
   # A relation-only mutation is text-equivalent; corrupt the stream length instead.
   (b/'next.bin').write_bytes(damaged[:-1])
   with self.assertRaises(Exception):verify(rows,b)
