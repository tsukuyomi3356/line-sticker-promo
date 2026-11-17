"""Offline quota checks; no Buffer API calls or credentials."""
import sys
import unittest
from email.message import Message
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import buffer_transport as quota


class QuotaTests(unittest.TestCase):
    def setUp(self):
        quota._last_quota = {}

    def headers(self, counts, reset=90):
        h=Message()
        for name,remaining in zip(('150-in-15min','600-in-1day','3000-in-30days'),counts):
            h.add_header('RateLimit', f'"{name}";r={remaining};t={reset}')
        return h

    def test_three_windows(self):
        r=quota.quota_snapshot(self.headers((35,400,2800)))
        self.assertEqual([r[k]['remaining'] for k in ('15min','1day','30days')],
                         [35,400,2800])

    def test_low_budget_stops_safely(self):
        quota.observe_quota(self.headers((11,500,2700)))
        with self.assertRaisesRegex(RuntimeError,'BUFFER_QUOTA_LOW_SAFE_STOP'):
            quota.require_quota_budget(12,'line_six')

    def test_sufficient_budget_continues(self):
        quota.observe_quota(self.headers((24,500,2700)))
        quota.require_quota_budget(12,'line_six')

    def test_no_fabricated_remaining_when_missing(self):
        quota.require_quota_budget(12)
        self.assertEqual(quota._last_quota,{})

    def test_no_leak_partition_id(self):
        h=self.headers((34,345,2000))
        h.add_header('RateLimit-Policy','"3000-in-30days";q=3000;pk=:not-public:')
        quota.observe_quota(h)
        self.assertNotIn('not-public',str(quota._last_quota))


if __name__=='__main__':
    unittest.main()
