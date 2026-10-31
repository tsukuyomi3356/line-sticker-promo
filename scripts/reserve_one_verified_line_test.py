#!/usr/bin/env python3
"""One authorized LINE Threads reservation, immutable target and write-ahead journal.

Never resends an ambiguous mutation; does not touch X or other Threads channels.
"""
import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, "scripts")
import buffer_reserve_daily as b

TARGET_DATE = "2026-11-01"
TARGET_DUE = "2026-11-01T15:34:00+09:00"
STICKER_ID = "37658242"
COLLAGE_URL = ("https://raw.githubusercontent.com/tsukuyomi3356/"
               "line-sticker-promo-assets/7ddd1e1a84594e29b4a9801678aec1b1d1334bfc/"
               "stamps/daily-20261101-37658242.jpg")
COLLAGE_SHA = "a8b409aa31862cbaa19cf6f039edc0b6316caf3cb7be152b013365c5c51bc7d2"
MAIN_URL = "https://stickershop.line-scdn.net/stickershop/v1/sticker/923723881/android/sticker.png?v=1"
MAIN_SHA = "c8cab358af7ac0d938a882e93870f2f62ac1bc786ff6a939cb241684913204d6"
PARENT = ("草野球の出欠確認、毎回メンバーに聞き直していませんか？\n\n"
          "集合や雨天中止の連絡も、短いひと言で伝えたいですよね。\n\n"
          "みなさんのチームで、一番よく使う連絡は何ですか？")
REPLY = ("草野球チームの出欠・集合・遅刻連絡や雨天中止の連絡に使う、"
         "たぬきのポン塁のLINEスタンプです。\n\n"
         "⚾「ナイバッチ」\n⚾「ドンマイ」\n⚾「肩ができてない」\n\n"
         "チーム仲間への連絡や野球あるあるの返事に使える全32種類。\n\n"
         "https://line.me/S/sticker/37658242")


def main():
    if os.environ.get("CONFIRM_ONE_RESERVATION") != "true":
        raise RuntimeError("NOT_AUTHORIZED_FOR_BUFFER_WRITE")
    now = datetime.now(ZoneInfo("Asia/Tokyo"))
    due = datetime.fromisoformat(TARGET_DUE)
    if now.date().isoformat() != TARGET_DATE or due <= now + timedelta(minutes=30):
        raise RuntimeError("TARGET_DAY_OR_TIME_PASSED_NO_WRITE")
    if b.DAY != TARGET_DATE:
        raise RuntimeError("WRONG_JOURNAL_DAY")
    mapped = b.channels()
    if set(mapped) != {"threads"}:
        raise RuntimeError("UNEXPECTED_CHANNEL_MAPPING")
    org, cid = mapped["threads"]
    posts = b.history(org, live_channel=cid)
    if b.conflicts(posts, cid, STICKER_ID, due):
        raise RuntimeError("DUPLICATE_OR_TIME_CONFLICT")
    waiting = [p for p in posts if p["channelId"] == cid and p["status"] in ("scheduled", "sending", "buffer")]
    if len(waiting) >= 10:
        raise RuntimeError("BUFFER_WAITING_ROOM_FULL")
    for post in posts:
        if STICKER_ID in b.ids(b.post_texts(post)) and post.get("dueAt"):
            prior = b.stamp(post["dueAt"])
            if prior.date() == due.date():
                raise RuntimeError("SAME_DAY_STICKER_ALREADY_PRESENT")
    product = {
      "sticker_id": STICKER_ID, "count": 32,
      "share_url": f"https://line.me/S/sticker/{STICKER_ID}",
      "product_url": f"https://store.line.me/stickershop/product/{STICKER_ID}/ja",
      "texts": {"threads": PARENT}, "thread_reply": REPLY,
      "image_sha256": COLLAGE_SHA,
      "verified_examples": {
        "words": ["ナイバッチ", "ドンマイ", "肩ができてない"],
        "source": f"https://store.line.me/stickershop/product/{STICKER_ID}/ja",
        "image_sha256": COLLAGE_SHA
      }
    }
    b.validate_post_format(product, "threads")
    import hashlib
    from urllib.request import urlopen
    for url, expected in ((COLLAGE_URL, COLLAGE_SHA), (MAIN_URL, MAIN_SHA)):
        with urlopen(url, timeout=30) as response:
            content = response.read(4_000_001)
            if response.status != 200 or not response.headers.get("Content-Type", "").startswith("image/"):
                raise RuntimeError("IMAGE_UNAVAILABLE")
        if len(content) > 4_000_000 or hashlib.sha256(content).hexdigest() != expected:
            raise RuntimeError("IMAGE_HASH_MISMATCH")
    j, _ = b.remote_journal()
    key = TARGET_DATE + ":threads:" + STICKER_ID
    if any(e["key"] == key for e in j.get("posts", [])):
        raise RuntimeError("JOURNAL_ALREADY_CONTAINS_TARGET_NO_RETRY")
    e = {
      "key": key, "service": "threads", "sticker_id": STICKER_ID,
      "title": "草野球の出欠・集合連絡｜たぬきのポン塁",
      "text": PARENT, "thread_reply": REPLY,
      "image_url": COLLAGE_URL, "image_sha256": COLLAGE_SHA,
      "threads_main_image_url": MAIN_URL, "threads_main_image_sha256": MAIN_SHA,
      "pattern": "共感・質問親＋用途返信", "opener": PARENT.splitlines()[0],
      "scheduled_at": TARGET_DUE, "state": "attempting",
      "time_reason": "週末の草野球チームで次回の出欠や集合を相談する午後",
      "timing_fallback": False
    }
    j.setdefault("posts", []).append(e)
    b.persist(j)  # Durable intent before external mutation.
    try:
        payload = b.gql(b.build_create_mutation(e, cid))["createPost"]
        created = payload.get("post")
    except Exception:
        e["state"] = "unknown"; b.persist(j)
        raise RuntimeError("AMBIGUOUS_CREATE_RESULT_NO_RETRY")
    if not created:
        e["state"] = "rejected"; b.persist(j)
        raise RuntimeError("BUFFER_REJECTED_NO_RETRY")
    e["state"] = "created"; e["post_id"] = created["id"]
    e["asset_ids"] = [a["id"] for a in created.get("assets", [])]
    b.persist(j)
    readback = b.get_post(created["id"])
    if not b.verify(readback, e, cid):
        raise RuntimeError("CREATED_BUT_READBACK_MISMATCH_DO_NOT_RETRY")
    e["state"] = "verified"; b.persist(j)
    print("ONE_LINE_THREADS_RESERVATION_VERIFIED")
    print(json.dumps({"id": e["post_id"], "channel": cid, "due_at": e["scheduled_at"],
                     "sticker_id": STICKER_ID, "images": [COLLAGE_URL, MAIN_URL]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
