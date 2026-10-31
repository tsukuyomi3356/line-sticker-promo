#!/usr/bin/env python3
"""Buffer read-only production preflight. Never creates or edits posts."""
from buffer_transport import call as buffer_call
import json, os, sys
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from zoneinfo import ZoneInfo

API="https://api.buffer.com"
EXPECTED={"threads":"tsukuyomi3356"}  # X disconnected; do not require or schedule X
JST=ZoneInfo("Asia/Tokyo")
TOKEN=os.environ.get("BUFFER_API_KEY","").strip()

def fail(message):
    sys.exit("PREFLIGHT_BLOCKED: "+message)

def graphql(query):
    if not TOKEN:
        fail("BUFFER_API_KEY secret not configured")
    request=Request(API,data=json.dumps({"query":query}).encode(),headers={"Authorization":"Bearer "+TOKEN,"Content-Type":"application/json"},method="POST")
    def send():
        with urlopen(request,timeout=30) as response: return json.load(response)
    try:
        result=buffer_call(query,send)
    except RuntimeError as err:
        fail(str(err))
    except HTTPError as err:
        fail("Buffer HTTP "+str(err.code))
    except (URLError,ValueError,TimeoutError):
        fail("Buffer API read-only query unavailable")
    if result.get("errors"):
        fail("Buffer GraphQL read-only query failed (details withheld)")
    if not isinstance(result.get("data"),dict):
        fail("Buffer missing data")
    return result["data"]

def main():
    organizations=(graphql("query {account {organizations {id}}}").get("account") or {}).get("organizations") or []
    matched={key:[] for key in EXPECTED}
    for organization in organizations:
        org_id=str(organization["id"])
        query="query {channels(input: {organizationId: "+json.dumps(org_id)+"}) {id name service}}"
        for item in graphql(query).get("channels") or []:
            raw_service=str(item.get("service","")).strip().lower()
            service="x" if raw_service in ("x","twitter") else raw_service
            name=str(item.get("name","")).strip().lstrip("@").lower()
            if service in EXPECTED:
                print("CHANNEL_CANDIDATE service="+raw_service+" handle="+name[:64]+" expected_match="+str(name==EXPECTED[service]).lower(),flush=True)
                if name==EXPECTED[service]:
                    matched[service].append((org_id,str(item["id"])))
    for channel, matches in matched.items():
        print("CHANNEL_MATCH_COUNT "+channel+"="+str(len(matches)),flush=True)
    if any(len(matches)!=1 for matches in matched.values()):
        fail("Cannot uniquely match the expected Threads channel; read diagnostics above")
    today=datetime.now(JST).date()
    print("PRECHECK_DAY="+today.isoformat())
    for service, entries in matched.items():
        org_id,channel_id=entries[0]
        # Stop rather than miscount if pagination is required; no write in any case.
        query=('query {posts(first: 20, input: {organizationId: '+json.dumps(org_id)+
               ', filter: {status: [scheduled], channelIds: ['+json.dumps(channel_id)+
               ']}}) {edges {node {id text dueAt channelId}} pageInfo {hasNextPage endCursor}}}')
        result=graphql(query).get("posts") or {}
        edges=result.get("edges")
        if not isinstance(edges,list):
            fail("Buffer scheduled post list unavailable for "+service)
        if (result.get("pageInfo") or {}).get("hasNextPage"):
            fail("Buffer pagination required; incomplete queue count for "+service)
        today_count=0
        for edge in edges:
            post=edge.get("node") or {}
            try:
                when=datetime.fromisoformat(post["dueAt"].replace("Z","+00:00")).astimezone(JST)
            except (KeyError,ValueError,AttributeError):
                fail("Invalid reservation date in "+service+" queue")
            if when.date()==today:
                today_count+=1
        print(service.upper()+"_CHANNEL_VERIFIED=true")
        print(service.upper()+"_SCHEDULED_QUEUE_COUNT="+str(len(edges)))
        print(service.upper()+"_TODAY_SCHEDULED_COUNT="+str(today_count))
        print(service.upper()+"_ESTIMATED_WAITING_ROOM="+str(max(0,10-len(edges))))
    print("READ_ONLY_SUCCESS: no posts created, edited or deleted")
    print("NOT_VERIFIED: ledger, image integrity, Threads-only 10-set writer")
    if os.environ.get("INCLUDE_FULL_HISTORY")!="true":
        return
    for organization in organizations:
        oid=str(organization["id"])
        cursor=None
        seen=set()
        total=0
        while True:
            args="first: 100, "+("after: "+json.dumps(cursor)+", " if cursor else "")
            q="query {posts("+args+"input: {organizationId: "+json.dumps(oid)+"}) {edges {node {id text dueAt channelId status}} pageInfo {hasNextPage endCursor}}}"
            result=graphql(q).get("posts") or {}
            for e in result.get("edges",[]):
                print("HISTORY_POST="+json.dumps(e["node"],ensure_ascii=False),flush=True)
                total+=1
            page=result.get("pageInfo") or {}
            if not page.get("hasNextPage"): break
            cursor=page.get("endCursor")
            if not cursor or cursor in seen or total>5000: fail("History pagination unsafe")
            seen.add(cursor)
        print("HISTORY_COMPLETE_COUNT="+str(total),flush=True)

if __name__=="__main__":
    main()

# Read-only snapshot requested at 2026-10-24 05:00 JST.

