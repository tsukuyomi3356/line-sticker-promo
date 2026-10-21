#!/usr/bin/env python3
"""Fail-closed validator for LINE sticker promotion requests. Does not post."""
import argparse
import json
import re
import sys
from datetime import datetime, date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")
AUTHOR = "242076"
CHANNELS = {"x", "threads"}
ID = re.compile(r"^[0-9]{7,12}$")
URL = re.compile(r"^https://(?:store\.line\.me/stickershop/product|line\.me/S/sticker)/([0-9]{7,12})(?:[/?#].*)?$")
IMAGE = re.compile(r"^https://raw\.githubusercontent\.com/tsukuyomi3356/line-sticker-promo-assets/[^\s]+\.(?:jpg|jpeg|png)$")

def validate(data, today=None, now=None):
    errors = []
    now = now or datetime.now(JST)
    today = today or now.date()
    if not isinstance(data, dict):
        return ["Root must be an object"]
    if data.get("date") != today.isoformat():
        errors.append("Only a request dated today in Asia/Tokyo is allowed")
    if data.get("author_id") != AUTHOR:
        errors.append("Unexpected LINE STORE author")
    entries = data.get("posts")
    if not isinstance(entries, list):
        return errors + ["posts must be a list"]
    if len(entries) > 20:
        errors.append("Maximum 20 entries")
    per_channel = {"x": [], "threads": []}
    pairs = set()
    keys = set()
    for index, entry in enumerate(entries):
        prefix = f"posts[{index}]"
        if not isinstance(entry, dict):
            errors.append(prefix + ": not an object")
            continue
        channel = entry.get("channel")
        if channel not in CHANNELS:
            errors.append(prefix + ": invalid channel")
            continue
        per_channel[channel].append(entry)
        sticker = str(entry.get("sticker_id", ""))
        if not ID.fullmatch(sticker):
            errors.append(prefix + ": invalid sticker ID")
        url = entry.get("product_url", "")
        match = URL.fullmatch(url) if isinstance(url, str) else None
        if not match or match.group(1) != sticker:
            errors.append(prefix + ": product URL does not match sticker ID")
        title = entry.get("title")
        if not isinstance(title, str) or not title.strip():
            errors.append(prefix + ": missing title")
        text = entry.get("text")
        if not isinstance(text, str) or not text.strip() or url not in text:
            errors.append(prefix + ": post text must contain product URL")
        elif len(text) > (140 if channel == "x" else 500):
            errors.append(prefix + ": post text exceeds configured limit")
        elif channel == "threads" and not text.rstrip().endswith("？"):
            errors.append(prefix + ": Threads post must end with Japanese question mark")
        image = entry.get("image_url")
        if not isinstance(image, str) or not IMAGE.fullmatch(image):
            errors.append(prefix + ": verified public collage URL is required")
        count = entry.get("sticker_count")
        if type(count) is not int or count not in (8, 16, 24):
            errors.append(prefix + ": count must be 8, 16 or 24")
        key = entry.get("idempotency_key")
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{12,120}", key):
            errors.append(prefix + ": invalid idempotency key")
        elif key in keys:
            errors.append(prefix + ": duplicate idempotency key")
        keys.add(key)
        pair = (channel, sticker)
        if pair in pairs:
            errors.append(prefix + ": duplicate sticker within channel")
        pairs.add(pair)
        raw = entry.get("scheduled_at")
        try:
            when = datetime.fromisoformat(raw)
            if when.tzinfo is None:
                raise ValueError("Timezone is required")
            local = when.astimezone(JST)
            if local.date() != today or local.hour < 5:
                errors.append(prefix + ": not scheduled today between 05:00 and 23:59 JST")
            if when <= now:
                errors.append(prefix + ": scheduled time is not in the future")
            entry["_parsed_time"] = when
        except (ValueError, TypeError):
            errors.append(prefix + ": invalid timezone-aware ISO scheduled_at")
    for channel, posts in per_channel.items():
        if len(posts) > 10:
            errors.append(channel + ": maximum 10 new posts")
        times = sorted(p["_parsed_time"] for p in posts if "_parsed_time" in p)
        for a, b in zip(times, times[1:]):
            if b-a < timedelta(minutes=60):
                errors.append(channel + ": spacing below 60 minutes")
    return errors

def main():
    p=argparse.ArgumentParser()
    p.add_argument("request",type=Path)
    p.add_argument("--date",help="JST day YYYY-MM-DD; default today")
    args=p.parse_args()
    now=datetime.now(JST)
    day=date.fromisoformat(args.date) if args.date else now.date()
    try:
        data=json.loads(args.request.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit("INVALID_REQUEST: cannot load valid JSON")
    errors=validate(data,day,now)
    if errors:
        for e in errors: print("INVALID_REQUEST:",e)
        sys.exit(1)
    print("VALIDATED_ONLY: request format and local safety rules passed; no post created.")
    print("PENDING: official LINE page, image content, Buffer queue, ledger and channel checks still required.")

if __name__=="__main__":
    main()
