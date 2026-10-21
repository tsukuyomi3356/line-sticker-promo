#!/usr/bin/env python3
"""Offline safety tests; does not contact LINE, GitHub assets, or Buffer."""
import sys
import unittest
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_daily_request import validate

JST=ZoneInfo("Asia/Tokyo")
NOW=datetime(2026,10,21,10,0,tzinfo=JST)
PRODUCT="https://line.me/S/sticker/37344294"
IMAGE="https://raw.githubusercontent.com/tsukuyomi3356/line-sticker-promo-assets/main/stamps/test-37344294-16.jpg"

def sample():
    return {"date":"2026-10-21","author_id":"242076","posts":[
      {"channel":"threads","sticker_id":"37344294","title":"宇宙の例え","product_url":PRODUCT,
       "sticker_count":16,"image_url":IMAGE,"text":"宇宙を話題に "+PRODUCT+" 使ってみたいですか？",
       "scheduled_at":"2026-10-21T12:11:00+09:00","idempotency_key":"2026-10-21:threads:37344294"}]}

def check(d):
    return validate(deepcopy(d),NOW.date(),NOW)

class TestRequestSafety(unittest.TestCase):
    def test_valid_request_is_validation_only(self): self.assertEqual(check(sample()),[])
    def test_threads_without_final_question_rejected(self):
        d=sample(); d["posts"][0]["text"]=PRODUCT+" 便利です。"
        self.assertTrue(any("question mark" in e for e in check(d)))
    def test_past_date_rejected(self):
        d=sample();d["date"]="2026-10-20"
        self.assertTrue(check(d))
    def test_future_date_rejected(self):
        d=sample();d["date"]="2026-10-22"
        self.assertTrue(check(d))
    def test_past_clock_rejected(self):
        d=sample();d["posts"][0]["scheduled_at"]="2026-10-21T09:00:00+09:00"
        self.assertTrue(check(d))
    def test_tomorrow_clock_rejected(self):
        d=sample();d["posts"][0]["scheduled_at"]="2026-10-22T12:00:00+09:00"
        self.assertTrue(check(d))
    def test_product_mismatch_rejected(self):
        d=sample();d["posts"][0]["sticker_id"]="37344295"
        self.assertTrue(check(d))
    def test_missing_image_rejected(self):
        d=sample();d["posts"][0]["image_url"]=""
        self.assertTrue(check(d))
    def test_duplicate_sticker_rejected(self):
        d=sample();d["posts"].append(deepcopy(d["posts"][0]))
        self.assertTrue(check(d))
    def test_rapid_schedule_rejected(self):
        d=sample();nextpost=deepcopy(d["posts"][0])
        nextpost["sticker_id"]="37344295"
        nextpost["product_url"]="https://line.me/S/sticker/37344295"
        nextpost["text"]="別の投稿 "+nextpost["product_url"]+" どうですか？"
        nextpost["idempotency_key"]="2026-10-21:threads:37344295"
        nextpost["scheduled_at"]="2026-10-21T12:40:00+09:00"
        d["posts"].append(nextpost)
        self.assertTrue(any("spacing" in e for e in check(d)))
    def test_more_than_10_per_channel_rejected(self):
        d=sample();d["posts"]=[]
        for n in range(11):
            p=deepcopy(sample()["posts"][0])
            p["sticker_id"]=str(37344000+n)
            p["product_url"]=f"https://line.me/S/sticker/{p['sticker_id']}"
            p["text"]=p["product_url"]+" どうですか？"
            p["idempotency_key"]=f"2026-10-21:threads:{p['sticker_id']}"
            p["scheduled_at"]=(NOW+timedelta(hours=n+1)).isoformat()
            d["posts"].append(p)
        self.assertTrue(any("maximum 10" in e for e in check(d)))

if __name__=="__main__":
    unittest.main()
