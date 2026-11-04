import copy,json,os,sys,unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import buffer_reserve_daily as b

class NightDate(unittest.TestCase):
 def setUp(self):
  self.request=json.loads((Path(__file__).resolve().parents[1]/'requests/daily-2026-10-24.json').read_text())
  self.request['date']='2026-10-28'
  for p in self.request['products']:p['image_url']=p['image_url'].replace('daily-20261024-','daily-20261028-')
  self.at=datetime(2026,10,27,23,0,tzinfo=b.JST)
 def check(self):
  with patch.object(b,'DAY','2026-10-28'),patch.object(b,'now',return_value=self.at),patch.dict(os.environ,{'NEXT_DAY_OPERATION':'true'}):b.validate(self.request)
 def test_tomorrow_at_23(self):self.check()
 def test_before_2230_rejected(self):
  self.at=self.at.replace(hour=22,minute=29)
  with self.assertRaisesRegex(RuntimeError,'night window'):self.check()
 def test_wrong_day_rejected(self):
  self.request['date']='2026-10-27'
  with self.assertRaisesRegex(RuntimeError,'target date'):self.check()
 def test_no_implicit_timing_fallback(self):
  with patch.dict(os.environ,{'NEXT_DAY_OPERATION':'true'}):
   with self.assertRaisesRegex(RuntimeError,'explicit target-day'):b.choose_timing({'sticker_id':'123','timing_exception':{'cause':'dedup_candidate_shortage','detail':'shortage'}},'threads',[],'c')
 def test_tomorrow_at_2230(self):
  self.at=self.at.replace(hour=22,minute=30)
  self.check()
 def test_late_0459_recovers_same_target_only(self):
  self.at=datetime(2026,10,28,4,59,tzinfo=b.JST)
  self.check()
 def test_0500_is_not_recovery(self):
  self.at=datetime(2026,10,28,5,0,tzinfo=b.JST)
  with self.assertRaisesRegex(RuntimeError,'target date'):self.check()
