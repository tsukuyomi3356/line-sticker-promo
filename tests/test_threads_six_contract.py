"""No-network six-item LINE admission tests, preserving historical ten-item requests."""
import copy
import os
import unittest
from datetime import datetime
from unittest.mock import patch

from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import buffer_reserve_daily as line

DAY = "2026-11-17"
AT = datetime(2026, 11, 16, 23, 0, tzinfo=line.JST)


def product(i, purpose):
    sid=str(38500000+i)
    url="https://line.me/S/sticker/"+sid
    parent="今日はひとこと伝えたい、そんな日に使えるスタンプです。\n\n言葉だけより少しやわらかく伝わりますね。"
    reply=("家族や友だちに、短いメッセージだけで返したい日があります。"
           "相手の気持ちに合わせた言葉を探すときに、スタンプの選び方も大切です。"
           "実在する収録内容を公式ページで確かめてから、送りたい場面に合わせて使ってください。"
           "\n\n全16種類の作品です。\n\n"+url)
    return {
        "sticker_id": sid, "post_purpose": purpose, "author_id": "242076",
        "count":16, "share_url":url, "product_url":url,
        "texts":{"threads":parent},"thread_reply":reply,
        "image_url":"https://raw.githubusercontent.com/tsukuyomi3356/line-sticker-promo-assets/"+
                    "a"*40+"/stamps/daily-20261117-"+sid+".jpg",
        "image_sha256":"b"*64,
        "verified_examples":{
            "method":"official_description_no_unverified_quotes","source":url,
            "image_sha256":"b"*64,
            "words":[],
            "description_excerpt":"公式掲載の説明文を確認したことを示すためのテスト文章です。"
        }
    }


def request():
    purposes=["empathy_humor"]*2+["conversation_example"]*2+["work_introduction"]*2
    return {"date":DAY,"version":"threads_6_v1",
            "products":[product(i,p) for i,p in enumerate(purposes)]}


class SixLineAdmission(unittest.TestCase):
    def check(self,req):
        with patch.object(line,"DAY",DAY),patch.object(line,"now",return_value=AT),\
             patch.dict(os.environ,{"NEXT_DAY_OPERATION":"true"}),\
             patch.object(line,"validate_threads_images",return_value=None):
            line.validate(req)

    def test_six_items_and_purpose_mix(self):
        self.check(request())

    def test_fails_legacy_ten_items_on_new_day(self):
        req=request()
        req["products"]+=copy.deepcopy(req["products"][:4])
        with self.assertRaisesRegex(RuntimeError,"required count"):
            self.check(req)

    def test_fails_wrong_purpose(self):
        req=request()
        req["products"][0]["post_purpose"]="work_introduction"
        with self.assertRaisesRegex(RuntimeError,"LINE_SIX_MUST"):
            self.check(req)

    def test_fails_missing_version(self):
        req=request()
        req.pop("version")
        with self.assertRaisesRegex(RuntimeError,"LINE_SIX_MUST"):
            self.check(req)

    def test_allows_natural_parent_without_forced_question(self):
        p=product(0,"empathy_humor")
        with patch.object(line,"DAY",DAY):
            line.validate_post_format(p,"threads")

    def test_rejects_short_parent(self):
        p=product(0,"empathy_humor")
        p["texts"]["threads"]="短すぎる。\n\n短い。"
        with patch.object(line,"DAY",DAY),\
             self.assertRaisesRegex(RuntimeError,"LINE_SIX_PARENT_OR_REPLY_LENGTH"):
            line.validate_post_format(p,"threads")


if __name__=="__main__":
    unittest.main()
