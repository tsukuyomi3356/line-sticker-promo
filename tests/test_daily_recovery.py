import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import json,unittest
from datetime import datetime,timedelta
from unittest.mock import patch
import buffer_reserve_daily as b

class Recovery(unittest.TestCase):
 def test_under_hour_conflicts_even_if_sent(self):
  due=datetime(2026,10,24,15,0,tzinfo=b.JST)
  self.assertTrue(b.conflicts([{'channelId':'c','text':'other','dueAt':(due-timedelta(minutes=59)).isoformat(),'status':'sent'}],'c','123',due))
 def test_65_minutes_clear(self):
  due=datetime(2026,10,24,15,0,tzinfo=b.JST)
  self.assertFalse(b.conflicts([{'channelId':'c','text':'other','dueAt':(due-timedelta(minutes=65)).isoformat(),'status':'scheduled'}],'c','123',due))
 def test_checked_new_text_formats(self):
  r=json.loads((Path(__file__).resolve().parents[1]/'requests/daily-2026-10-24.json').read_text())
  for p in r['products'][-3:]:b.validate_post_format(p,'threads')
 def test_unchecked_words_block(self):
  r=json.loads((Path(__file__).resolve().parents[1]/'requests/daily-2026-10-24.json').read_text())['products'][-1]
  r['texts']['threads']=r['texts']['threads'].replace('読了しました！','架空の文言')
  with self.assertRaises(RuntimeError):b.validate_post_format(r,'threads')
 def test_readback_is_single_post(self):
  with patch.object(b,'gql',return_value={'post':{'id':'p'}}) as api:
   self.assertEqual(b.get_post('p'),{'id':'p'})
   self.assertIn('post(input:',api.call_args.args[0]);self.assertNotIn('posts(',api.call_args.args[0])
