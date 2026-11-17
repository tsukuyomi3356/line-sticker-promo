#!/usr/bin/env python3
"""Offline-only checks for LINE parent-image + reply-link reservations."""
import sys
import unittest
from copy import deepcopy
from unittest.mock import patch
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import buffer_reserve_daily as b

SID="37582450"
URL="https://line.me/S/sticker/"+SID
IMAGE="https://raw.githubusercontent.com/tsukuyomi3356/line-sticker-promo-assets/0123456789abcdef0123456789abcdef01234567/stamps/daily-20261029-"+SID+".jpg"
SINGLE="https://stickershop.line-scdn.net/stickershop/v1/sticker/921853329/android/sticker.png?v=1"
PARENT="『おつかれさま』なのに渡し方が雑すぎる😂\n\nこういう不器用な優しさ、好き？🤣"
REPLY="このハシビロコウ、ちゃんとねぎらっているのに動作が毎回おかしい😂\n\n☕「ひと休みして〜」\n🐦「おつかれさま！」\n\n友達や家族に、少し笑えるねぎらいを届ける16個のLINEスタンプ。\n\n"+URL

def product():
    return dict(sticker_id=SID,share_url=URL,product_url="https://store.line.me/stickershop/product/"+SID+"/ja",count=16,image_sha256="abcd",texts={"threads":PARENT,"x":"紹介 "+URL},thread_reply=REPLY,verified_examples={"source":"https://store.line.me/stickershop/product/"+SID+"/ja","image_sha256":"abcd","words":["ひと休みして〜","おつかれさま！"]})

def entry():
    return dict(service="threads",text=PARENT,thread_reply=REPLY,image_url=IMAGE,threads_main_image_url=SINGLE,threads_main_image_sha256="abcd",scheduled_at="2026-10-29T18:00:00+09:00")

def scheduled():
    return dict(text=PARENT,channelId="threads-channel",dueAt=entry()["scheduled_at"],status="scheduled",assets=[],metadata={"threadCount":2,"thread":[{"text":PARENT,"assets":[{"id":"asset-1","mimeType":"image/jpeg","source":IMAGE},{"id":"asset-2","mimeType":"image/png","source":SINGLE}]},{"text":REPLY,"assets":[]}]})

class ThreadSafety(unittest.TestCase):
    def setUp(self):
        # Fixtures are from Oct 29. Pin date to historical ten-post policy;
        # today's six-post policy is tested by test_threads_six_contract.
        self.legacy_day=patch.object(b,'DAY','2026-10-29')
        self.legacy_day.start()
        self.addCleanup(self.legacy_day.stop)

    def test_parent_and_reply_format(self):
        b.validate_post_format(product(),"threads")

    def test_parent_url_is_refused(self):
        p=product()
        p["texts"]["threads"]+="\n\n"+URL
        with self.assertRaises(RuntimeError): b.validate_post_format(p,"threads")

    def test_unknown_examples_are_refused(self):
        p=product()
        p["verified_examples"]["words"]=["未確認","おつかれさま！"]
        with self.assertRaises(RuntimeError): b.validate_post_format(p,"threads")

    def test_invalid_reply_url_is_refused(self):
        p=product()
        p["thread_reply"]=REPLY.replace(URL,"https://example.com")
        with self.assertRaises(RuntimeError): b.validate_post_format(p,"threads")

    def test_legacy_x_mutation_keeps_image_and_no_thread(self):
        e=entry()
        e.update(service="x",text="商品はこちら "+URL)
        e.pop("thread_reply")
        with self.assertRaisesRegex(RuntimeError,"X publishing is disabled"):
            b.build_create_mutation(e,"x-channel")

    def test_thread_mutation_has_parent_image_and_reply(self):
        query=b.build_create_mutation(entry(),"threads-channel")
        self.assertIn("metadata:{threads:{thread:[",query)
        self.assertIn("assets:[{image:",query)
        self.assertIn("thread_reply",entry())
        self.assertIn(SINGLE,query)
        self.assertLess(query.index(IMAGE),query.index(SINGLE))
        self.assertIn(URL,query)
        self.assertEqual(query.count("https://line.me/S/sticker/"),1)
        self.assertNotIn("text:"+b.json.dumps(URL),query)

    def test_readback_requires_exact_two_items(self):
        self.assertTrue(b.verify(scheduled(),entry(),"threads-channel"))
        wrong=deepcopy(scheduled())
        wrong["metadata"]["thread"][1]["text"]="別の返信"
        self.assertFalse(b.verify(wrong,entry(),"threads-channel"))
        wrong=deepcopy(scheduled())
        wrong["metadata"]["threadCount"]=1
        self.assertFalse(b.verify(wrong,entry(),"threads-channel"))
        wrong=deepcopy(scheduled())
        wrong["metadata"]["thread"][0]["assets"]=[]
        self.assertFalse(b.verify(wrong,entry(),"threads-channel"))
        wrong=deepcopy(scheduled())
        wrong["metadata"]["thread"][0]["assets"].reverse()
        self.assertFalse(b.verify(wrong,entry(),"threads-channel"))
        wrong=deepcopy(scheduled())
        wrong["metadata"]["thread"][0]["assets"]=wrong["metadata"]["thread"][0]["assets"][:1]
        self.assertFalse(b.verify(wrong,entry(),"threads-channel"))

    def test_duplicate_check_includes_thread_reply(self):
        self.assertIn(SID,b.ids(b.post_texts(scheduled())))
        self.assertTrue(b.conflicts([scheduled()],"threads-channel",SID,
                    datetime(2026,10,29,20,0,tzinfo=ZoneInfo("Asia/Tokyo"))))

if __name__=="__main__":
    unittest.main()
