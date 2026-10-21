#!/usr/bin/env python3
"""Conservative Buffer reservation runner. Disabled by default.

Accepts a validated request and a verified preexisting ledger. This does NOT
scrape LINE STORE, create collages, upload images, or import legacy history.
No actual reservations unless POSTS_WRITE_ENABLED=true is explicitly set.
"""
import json, os, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError,URLError
from zoneinfo import ZoneInfo
from validate_daily_request import validate
from buffer_daily_preflight import graphql, EXPECTED

JST=ZoneInfo("Asia/Tokyo")
API_MAX_QUEUE=10

def stop(msg):
    sys.exit("NOT_SCHEDULED: "+msg)

def channels():
    orgs=(graphql("query {account {organizations {id}}}").get("account") or {}).get("organizations") or []
    found={x:[] for x in EXPECTED}
    for org in orgs:
        oid=str(org["id"])
        q="query {channels(input: {organizationId: "+json.dumps(oid)+"}) {id name service}}"
        for c in graphql(q).get("channels") or []:
            raw=str(c.get("service","")).lower()
            service="x" if raw in ("twitter","x") else raw
            name=str(c.get("name","")).strip().lstrip("@").lower()
            if service in EXPECTED and EXPECTED[service]==name:
                found[service].append((oid,str(c["id"])))
    if any(len(a)!=1 for a in found.values()):
        stop("X/Threads account mapping is ambiguous")
    return {k:v[0] for k,v in found.items()}

def queue(oid,cid):
    q=('query {posts(first: 20, input: {organizationId: '+json.dumps(oid)+
       ', filter: {status: [scheduled], channelIds: ['+json.dumps(cid)+
       ']}}) {edges {node {id text dueAt channelId}} pageInfo {hasNextPage endCursor}}}')
    results=graphql(q).get("posts") or {}
    if not isinstance(results.get("edges"),list) or (results.get("pageInfo") or {}).get("hasNextPage"):
        stop("Scheduled queue incomplete")
    posts=[edge["node"] for edge in results["edges"]]
    if any(str(p.get("channelId"))!=cid for p in posts):
        stop("Queue returned posts from another channel")
    return posts

def verify_image(url):
    if not url.startswith("https://raw.githubusercontent.com/tsukuyomi3356/line-sticker-promo-assets/"):
        stop("Image outside trusted public repo")
    try:
        with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=25) as response:
            size=response.read(4_000_001)
            if response.status!=200 or not response.headers.get("Content-Type","").lower().startswith("image/") or len(size)<5000 or len(size)>4_000_000:
                stop("Image unavailable or bad size/content-type")
    except (HTTPError,URLError,TimeoutError):
        stop("Public image unavailable")

def main():
    if len(sys.argv)!=3:
        stop("Usage: buffer_reserve_daily.py request.json ledger.json")
    now=datetime.now(JST)
    req=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    err=validate(req,now.date(),now)
    if err:
        stop("Request validator rejected: "+"; ".join(err[:5]))
    ledger=json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    if ledger.get("reconciled_with_buffer") is not True or ledger.get("legacy_history_imported") is not True:
        stop("Ledger must be confirmed fully migrated and reconciled")
    # Conservative exclusions imported from the historical Library ledger.
    # These are a partial list: absence here never proves a sticker was unposted.
    hold_path=Path("ledger/legacy-holds-2026-10-20.json")
    if not hold_path.is_file():
        stop("Missing conservative historic hold list")
    holds=json.loads(hold_path.read_text(encoding="utf-8"))
    if holds.get("reconciled_with_buffer") is not False or holds.get("legacy_history_imported") is not False:
        stop("Unexpected change in historical hold-list safety markers")
    blocked=set()
    for item in holds.get("historical_posts",[]):
        for channel in item.get("channels",[]):
            blocked.add((channel,str(item.get("sticker_id",""))))
    for item in holds.get("reserved_2026_10_20",[]):
        for channel in item.get("channels",[]):
            blocked.add((channel,str(item.get("sticker_id",""))))
    for candidate in holds.get("historical_id_candidates_needing_review",[]):
        for channel in EXPECTED:
            blocked.add((channel,str(candidate)))
    for item in req["posts"]:
        if (item.get("channel"),str(item.get("sticker_id"))) in blocked:
            stop("Request includes historically promoted or reserved sticker")
    records=ledger.get("posts")
    if not isinstance(records,list):
        stop("Ledger posts missing")
    # Ledger must already contain a pending entry for every request.
    for entry in req["posts"]:
        matching=[p for p in records if p.get("idempotency_key")==entry["idempotency_key"]]
        if len(matching)!=1 or matching[0].get("state")!="準備中":
            stop("Missing unambiguous persisted pending ledger record")
    mapped=channels()
    queued={s:queue(*mapped[s]) for s in mapped}
    today_counts={}
    for s,posts in queued.items():
        n=0
        for p in posts:
            try:
                when=datetime.fromisoformat(p["dueAt"].replace("Z","+00:00")).astimezone(JST)
            except (KeyError,ValueError,AttributeError):
                stop("Invalid queued timestamp")
            if when.date()==now.date(): n+=1
        today_counts[s]=n
        print(s.upper()+"_TODAY_EXISTING="+str(n),flush=True)
    requested={s:[p for p in req["posts"] if p["channel"]==s] for s in mapped}
    for service,items in requested.items():
        if len(items)+today_counts[service]>10:
            stop(service+" would exceed 10 daily bookings")
        if len(items)+len(queued[service])>API_MAX_QUEUE:
            stop(service+" would exceed maximum concurrent Buffer waiting slots")
        for item in items:
            for past in queued[service]:
                if item["product_url"] in str(past.get("text","")):
                    stop("Duplicate product found in existing "+service+" queue")
                when=datetime.fromisoformat(past["dueAt"].replace("Z","+00:00")).astimezone(JST)
                due=datetime.fromisoformat(item["scheduled_at"]).astimezone(JST)
                if abs((when-due).total_seconds())<3600:
                    stop("Existing "+service+" queue time conflict")
    for item in req["posts"]:
        verify_image(item["image_url"])
    print("READ_ONLY_PRECHECK_PASSED: counts, ledger, image URLs, spacing",flush=True)
    if os.getenv("POSTS_WRITE_ENABLED")!="true":
        print("DRY_RUN_ONLY: no Buffer posts created",flush=True)
        return
    # Fail closed until read/write reservation state is designed to persist
    # successes atomically between posts across network failures.
    stop("Writer remains disabled pending crash-safe ledger persistence and full historical validation")

if __name__=="__main__":
    main()
