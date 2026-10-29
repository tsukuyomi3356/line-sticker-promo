import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import buffer_transport as b

class RateLimitTests(unittest.TestCase):
    def setUp(self):
        b._last_call=None
    def err(self, delay):
        return HTTPError('https://api.buffer.com',429,'limited',{'Retry-After':delay},None)
    def test_query_waits_then_succeeds(self):
        with patch.object(b.time,'sleep') as sleep, patch.object(b.random,'uniform',return_value=1):
            from unittest.mock import Mock
            send=Mock(side_effect=[self.err('40'),{'ok':1}])
            self.assertEqual(b.call('query {account{id}}',send),{'ok':1})
            self.assertGreaterEqual(sleep.call_args_list[0].args[0],40)
            self.assertEqual(send.call_count,2)
    def test_long_wait_stops_without_retry(self):
        from unittest.mock import Mock
        send=Mock(side_effect=self.err('900'))
        with patch.object(b.time,'sleep') as sleep, self.assertRaises(RuntimeError):
            b.call('query {account{id}}',send)
        send.assert_called_once(); sleep.assert_not_called()
    def test_mutation_never_retries(self):
        from unittest.mock import Mock
        send=Mock(side_effect=self.err('1'))
        with patch.object(b.time,'sleep') as sleep, self.assertRaises(RuntimeError):
            b.call('mutation {createPost{id}}',send)
        send.assert_called_once(); sleep.assert_not_called()
    def test_retry_attempts_bounded(self):
        from unittest.mock import Mock
        send=Mock(side_effect=self.err('1'))
        with patch.object(b.time,'sleep'), self.assertRaises(RuntimeError):
            b.call('query {account{id}}',send)
        self.assertEqual(send.call_count,5)
    def test_http_date_respected(self):
        from datetime import datetime,timezone,timedelta
        from email.utils import format_datetime
        v=format_datetime(datetime.now(timezone.utc)+timedelta(seconds=100))
        self.assertGreater(b.retry_delay(v,0),98)
    def test_nonfinite_stops(self):
        with self.assertRaises(RuntimeError): b.retry_delay('inf',0)

    def test_maximum_wait_includes_jitter(self):
        from unittest.mock import Mock
        send=Mock(side_effect=[self.err('180'),{}])
        with patch.object(b.time,'sleep') as sleep,patch.object(b.random,'uniform',return_value=2):
            b.call('query {account{id}}',send)
        self.assertEqual(sleep.call_args_list[0].args[0],180)
