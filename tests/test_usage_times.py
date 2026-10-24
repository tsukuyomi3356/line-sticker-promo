import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from reschedule_usage_times import lunch_pair,spacing
from buffer_reserve_daily import stamp
class Usage(unittest.TestCase):
 def test_lunch_exception_only(self):
  self.assertTrue(lunch_pair(stamp('2026-10-24T12:08:00+09:00'),stamp('2026-10-24T12:38:00+09:00')))
 def test_other_short_gap_rejected(self):
  self.assertFalse(lunch_pair(stamp('2026-10-24T12:11:00+09:00'),stamp('2026-10-24T12:38:00+09:00')))
 def test_previous_sent_still_matters(self):
  with self.assertRaises(RuntimeError):spacing([{'id':'a','channelId':'c','status':'sent','dueAt':'2026-10-24T11:07:00+09:00'}],'c','b',stamp('2026-10-24T12:05:00+09:00'))
 def test_same_post_does_not_conflict(self):
  spacing([{'id':'a','channelId':'c','status':'scheduled','dueAt':'2026-10-24T12:05:00+09:00'}],'c','a',stamp('2026-10-24T12:08:00+09:00'))
