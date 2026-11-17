"""Bounded Buffer transport: retry HTTP 429 queries only; never retry writes."""
import json
import math
import random
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError

MAX_ATTEMPTS = 5
MAX_WAIT = 180
MIN_INTERVAL = 6
_last_call = None
_last_quota = {}

def quota_snapshot(headers):
    """Parse only the 15min/day/30days remaining windows, never partition IDs."""
    if headers is None:
        return {}
    values = headers.get_all('RateLimit', []) if hasattr(headers, 'get_all') else []
    if not values and hasattr(headers,'get'):
        value=headers.get('RateLimit','')
        values=[value] if value else []
    result={}
    for value in values:
        for name, remaining, reset in re.findall(
                r'"[0-9]+-in-(15min|1day|30days)";\s*r=(\d+);\s*t=(\d+)',
                value,re.I):
            result[name.lower()]={'remaining':int(remaining),'reset_seconds':int(reset)}
    return result

def observe_quota(headers):
    """Reuse existing API response: no dedicated quota query."""
    global _last_quota
    snapshot=quota_snapshot(headers)
    if snapshot:
        _last_quota=snapshot
        print(json.dumps({'event':'buffer_quota','windows':snapshot},
                         sort_keys=True),flush=True)

def require_quota_budget(request_count,context='preflight'):
    if not _last_quota:
        print(json.dumps({'event':'buffer_quota_unavailable','context':context}),flush=True)
        return
    for name, status in _last_quota.items():
        if status['remaining']<=request_count:
            print(json.dumps({'event':'buffer_quota_low_stop','window':name,
                              'remaining':status['remaining'],
                              'required':request_count,'context':context}),flush=True)
            raise RuntimeError('BUFFER_QUOTA_LOW_SAFE_STOP')


def retry_delay(value, attempt):
    try:
        delay = float(value)
    except (ValueError, TypeError):
        try:
            delay = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
        except (ValueError, TypeError, OverflowError):
            delay = 5 * 2 ** attempt
    if not math.isfinite(delay):
        raise RuntimeError('BUFFER_RATE_LIMIT_INVALID_RETRY_AFTER_STOP')
    return max(0, delay, 5 * 2 ** attempt)

def call(query, send):
    global _last_call
    # Only a single explicit query operation is eligible. No mutation fallback.
    read = bool(re.match(r'^\s*query\b', query)) and not re.search(r'\bmutation\b', query)
    for attempt in range(MAX_ATTEMPTS):
        if _last_call is not None:
            time.sleep(max(0, MIN_INTERVAL - (time.monotonic() - _last_call)))
        _last_call = time.monotonic()
        try:
            return send()
        except HTTPError as exc:
            if exc.code != 429:
                raise
            delay = retry_delay(exc.headers.get('Retry-After'), attempt)
            # Log only quota numbers, never headers containing client identifiers.
            policy = re.search(r'"(\d+-in-[^";]+)"', exc.headers.get('RateLimit', ''))
            print(json.dumps({'event':'buffer_rate_limit','operation':'query' if read else 'write',
                              'retry_after_seconds':delay,'policy':policy.group(1) if policy else 'unknown',
                              'attempt':attempt+1}), flush=True)
            if not read or attempt == MAX_ATTEMPTS-1 or delay > MAX_WAIT:
                raise RuntimeError('BUFFER_RATE_LIMIT_SAFE_STOP_NO_WRITE_RETRY') from None
            # Never clamp a server wait. Sleep only after proving it is bounded.
            time.sleep(delay + min(random.uniform(.5, 2), MAX_WAIT-delay))
