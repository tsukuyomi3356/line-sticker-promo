#!/usr/bin/env python3
"""One-day, three-item Threads-only backfill; never retry ambiguous createPost."""
import importlib.util,json,os,sys,time
from datetime import datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
JST=ZoneInfo("Asia/Tokyo"); DAY="2026-10-23"
IDS=["37472090","37472077","37015800"]
spec=importlib.util.spec_from_file_location("reserve",Path(__file__).with_name("buffer_reserve_daily.py"))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.DAY=DAY
r.JOURNAL="ledger/reservations-2026-10-23.json"
def main():
    now=datetime.now(JST)
    if now.date().isoformat()!=DAY:raise RuntimeError("Wrong JST day: backfill prohibited")
    req=json.loads(Path("requests/daily-2026-10-23.json").read_text())
    if req["date"]!=DAY:raise RuntimeError("Request day mismatch")
    products={p["sticker_id"]:p for p in req["products"]}
    oid,cid=r.channels()["threads"]
    ledger,_=r.remote_journal()
    if ledger["date"]!=DAY:raise RuntimeError("Ledger day mismatch")
    verified=[e for e in ledger["posts"] if e["service"]=="threads" and e["state"]=="verified"]
    if len(verified)!=7:raise RuntimeError("Expected exactly seven verified Threads entries")
    if any(e["service"]=="threads" and e["state"]!="verified" for e in ledger["posts"]):
        raise RuntimeError("Unresolved Threads write in journal")
    posts=r.history(oid)
    dayposts=[p for p in posts if p["channelId"]==cid and p.get("dueAt") and r.stamp(p["dueAt"]).date().isoformat()==DAY and p["status"] in ("scheduled","sent")]
    for e in verified:
        matches=[p for p in dayposts if p["id"]==e["post_id"] and p["text"]==e["text"]]
        if len(matches)!=1:raise RuntimeError("Existing seven cannot be reconciled")
    if len(dayposts)>10:raise RuntimeError("Daily count exceeds ten")
    if any(p["channelId"]==cid and p["status"]=="scheduled" and not p.get("dueAt") for p in posts):
        raise RuntimeError("Unparseable scheduled post")
    slots=[datetime.fromisoformat("2026-10-23T13:27:00+09:00"),
           datetime.fromisoformat("2026-10-23T14:32:00+09:00"),
           datetime.fromisoformat("2026-10-23T15:37:00+09:00")]
    for sid,slot in zip(IDS,slots):
        if slot<=datetime.now(JST)+timedelta(minutes=10):raise RuntimeError("Backfill slot already too close/past")
        product=products[sid]
        if any(sid in r.ids(p["text"]) for p in dayposts):
            print("ALREADY_PRESENT="+sid);continue
        if len(dayposts)>=10:raise RuntimeError("Daily cap reached")
        if any(abs((r.stamp(p["dueAt"])-slot).total_seconds())<=3600 for p in dayposts):
            raise RuntimeError("Less than 60-minute gap")
        entry={"key":DAY+":threads:"+sid,"service":"threads","sticker_id":sid,
               "title":product["title"],"text":product["texts"]["threads"],
               "image_url":product["image_url"],"image_sha256":product["image_sha256"],
               "scheduled_at":slot.isoformat(),"state":"attempting"}
        ledger["posts"].append(entry);r.persist(ledger)
        query="mutation {createPost(input:{text:"+json.dumps(entry["text"],ensure_ascii=False)+",channelId:"+json.dumps(cid)+",schedulingType:automatic,mode:customScheduled,dueAt:"+json.dumps(entry["scheduled_at"])+",assets:[{image:{url:"+json.dumps(entry["image_url"])+"}}]}) {... on PostActionSuccess {post {id text dueAt channelId assets {id mimeType}}} ... on MutationError {message}}}"
        try: result=r.gql(query)["createPost"]
        except Exception:
            entry["state"]="unknown";r.persist(ledger)
            raise RuntimeError("Ambiguous Buffer mutation: stop without retry")
        created=result.get("post")
        if not created:
            entry["state"]="rejected";r.persist(ledger)
            raise RuntimeError("Buffer rejected createPost")
        entry["post_id"]=created["id"]
        entry["asset_ids"]=[a.get("id") for a in created.get("assets",[])]
        entry["state"]="created";r.persist(ledger)
        fresh=r.history(oid)
        matches=[p for p in fresh if p["id"]==created["id"]]
        if len(matches)!=1 or not r.verify(matches[0],entry,cid):
            raise RuntimeError("Readback not verified; do not retry")
        entry["state"]="verified";r.persist(ledger)
        dayposts.append(matches[0])
        print("VERIFIED="+sid+" "+entry["scheduled_at"],flush=True)
        time.sleep(5)
    print("BACKFILL_COMPLETE",flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e: print("STOPPED_SAFE: "+str(e)[:240],flush=True);sys.exit(1)
