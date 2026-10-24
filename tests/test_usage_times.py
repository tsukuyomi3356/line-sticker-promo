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

 def test_explicit_time_without_reason_does_not_stop(self):
  from buffer_reserve_daily import choose_timing
  due,reason,fallback=choose_timing({'sticker_id':'123','timing':{'threads':{'scheduled_at':'2026-10-24T21:00:00+09:00'}}},'threads',[],'c')
  self.assertEqual(due.hour,21);self.assertIn('未記録',reason);self.assertFalse(fallback)
 def test_documented_dedup_shortage_allows_fallback(self):
  from buffer_reserve_daily import choose_timing
  due,reason,fallback=choose_timing({'sticker_id':'123','timing_exception':{'cause':'dedup_candidate_shortage','detail':'過去台帳で候補9件を除外'}} ,'threads',[],'c')
  self.assertTrue(fallback);self.assertIn('重複除外',reason)
 def test_missing_time_without_shortage_is_not_unconditional_fallback(self):
  from buffer_reserve_daily import choose_timing
  with self.assertRaises(RuntimeError):choose_timing({'sticker_id':'123'},'threads',[],'c')
