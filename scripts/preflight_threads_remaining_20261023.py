#!/usr/bin/env python3
"""Read-only preflight for the three unreserved Threads posts on 2026-10-23.
No mutations, no reservation, no modification to existing posts.
"""
import importlib.util, json, sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

JST=ZoneInfo("Asia/Tokyo")
DAY="2026-10-23"
TARGETS=["37472090","37472077","37015800"]
spec=importlib.util.spec_from_file_location("reserve",Path(__file__).with_name("buffer_reserve_daily.py"))
reserve=importlib.util.module_from_spec(spec)
spec.loader.exec_module(reserve)

def main():
    today=datetime.now(JST).date().isoformat()
    if today!=DAY:
        raise RuntimeError("Same-day-only: current JST date is "+today)
    request=json.loads(Path("requests/daily-2026-10-23.json").read_text())
    ledger=json.loads(Path("ledger/reservations-2026-10-23.json").read_text())
    assert request["date"]==ledger["date"]==DAY
    assert len([p for p in ledger["posts"] if p["service"]=="threads" and p["state"]=="verified"])==7
    mapping=reserve.channels()
    oid,cid=mapping["threads"]
    live=reserve.history(oid)
    other=[p for p in live if p["channelId"]==cid and p.get("dueAt") and reserve.stamp(p["dueAt"]).date().isoformat()==DAY and p["status"] in ("scheduled","sent")]
    if len(other)>10:
        raise RuntimeError("More than ten posts already present")
    print("THREADS_EXISTING_TODAY="+str(len(other)))
    for product_id in TARGETS:
        item=next(p for p in request["products"] if p["sticker_id"]==product_id)
        if any(product_id in reserve.ids(p["text"]) for p in other):
            print("ALREADY_PRESENT="+product_id)
            continue
        print("MISSING="+product_id+" image="+item["image_url"])
    print("READ_ONLY_PREFLIGHT_ONLY: no posts were created")

if __name__=="__main__":
    try: main()
    except Exception as e:
        print("STOPPED_SAFE: "+str(e)[:240])
        sys.exit(1)
