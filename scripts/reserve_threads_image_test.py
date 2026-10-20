#!/usr/bin/env python3
import json
import os
import sys
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ENDPOINT = "https://api.buffer.com"
IMAGE = "https://raw.githubusercontent.com/tsukuyomi3356/line-sticker-promo-assets/main/stamps/test-37344294-16.jpg"
TEXT = "テスト"
WHEN = "2026-10-20T08:17:00.000Z"
DUE = datetime.fromisoformat(WHEN.replace("Z", "+00:00"))
KEY = os.getenv("BUFFER_API_KEY", "").strip()

def stop(message):
    sys.exit("NOT_SCHEDULED: " + message)

def gql(query):
    req = Request(
        ENDPOINT,
        data=json.dumps({"query": query}, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=35) as resp:
            output = json.load(resp)
    except HTTPError as ex:
        stop("Buffer HTTP " + str(ex.code))
    except (URLError, TimeoutError, ValueError):
        stop("Buffer API communication failed")
    if output.get("errors"):
        for err in output["errors"][:3]:
            # Redact our credential if the server unexpectedly echoes it.
            details = str(err.get("message", "unknown")).replace(KEY, "[redacted]")
            print("BUFFER_GRAPHQL_ERROR: " + details[:350], flush=True)
        stop("Buffer API GraphQL error; count=" + str(len(output["errors"])))
    if not isinstance(output.get("data"), dict):
        stop("Buffer returned no data")
    return output["data"]

def utc(value):
    try:
        return datetime.fromisoformat(value.replace("Z","+00:00")).astimezone(timezone.utc)
    except (AttributeError, ValueError):
        return None

def run():
    if not KEY:
        stop("GitHub Secret BUFFER_API_KEY is missing")
    if datetime.now(timezone.utc) >= DUE:
        stop("17:17 JST has passed. Immediate posting is forbidden.")
    try:
        with urlopen(Request(IMAGE,headers={"User-Agent":"Mozilla/5.0"}),timeout=25) as resp:
            blob=resp.read(2000001)
            if resp.status!=200 or len(blob)>2000000 or len(blob)<10000:
                stop("Image URL is not a valid accessible image")
            if "image/jpeg" not in resp.headers.get("Content-Type","").lower():
                stop("Image URL did not return JPEG")
    except (HTTPError, URLError, TimeoutError):
        stop("Public image unavailable")
    print("IMAGE_ACCESS_OK", flush=True)

    orgs = (gql("query { account { organizations { id } } }").get("account") or {}).get("organizations") or []
    matching=[]
    for org in orgs:
        org_id=str(org["id"])
        q="query {channels(input: {organizationId: " + json.dumps(org_id) + "}) {id name service}}"
        for channel in gql(q).get("channels") or []:
            if str(channel.get("service","")).lower()=="threads" and str(channel.get("name","")).lstrip("@").lower()=="tsukuyomi3356":
                matching.append((org_id, str(channel["id"])))
    if len(matching)!=1:
        stop("Expected exactly one verified Threads channel; found "+str(len(matching)))
    org_id,channel_id=matching[0]
    print("CHANNEL=Threads @tsukuyomi3356",flush=True)


    # Use Buffer's documented posts() pagination query with the minimum
    # supported arguments. Do not request a sort order.
    q=("query {posts(first: 20, input: {organizationId: "
       + json.dumps(org_id) + ", filter: {status: [scheduled], channelIds: ["
       + json.dumps(channel_id)
       + "]}}) {edges {node {id text dueAt channelId}} pageInfo {hasNextPage endCursor}}}")
    posts=gql(q).get("posts") or {}
    if not isinstance(posts.get("edges"), list):
        stop("Cannot check for duplicate posts")
    if (posts.get("pageInfo") or {}).get("hasNextPage"):
        stop("Too many posts to safely check duplicates")
    for edge in posts["edges"]:
        p=edge.get("node") or {}
        if p.get("text")==TEXT and str(p.get("channelId"))==channel_id and utc(p.get("dueAt"))==DUE:
            print("ALREADY_SCHEDULED: id="+str(p.get("id"))+"; did not create duplicate")
            return
    if datetime.now(timezone.utc) >= DUE:
        stop("17:17 JST passed during checks")

    m=("mutation {createPost(input: {text: " + json.dumps(TEXT,ensure_ascii=False)
       + ", channelId: " + json.dumps(channel_id)
       + ", schedulingType: automatic, mode: customScheduled, dueAt: " + json.dumps(WHEN)
       + ", assets: [{image: {url: " + json.dumps(IMAGE)
       + "}}]}) { ... on PostActionSuccess {post {id text dueAt channelId assets {id mimeType}}}"
       + " ... on MutationError {message}}}")
    result=gql(m).get("createPost") or {}
    post=result.get("post")
    if not post:
        stop("Buffer rejected reservation: "+str(result.get("message","Unknown"))[:200])
    print("POST_CREATED_ID="+str(post.get("id")),flush=True)
    if post.get("text")!=TEXT or utc(post.get("dueAt"))!=DUE or str(post.get("channelId"))!=channel_id:
        sys.exit("POST_CREATED_BUT_FIELDS_DIFFER: inspect Buffer post ID above.")
    assets=post.get("assets") or []
    if len(assets)!=1:
        sys.exit("POST_CREATED_BUT_IMAGE_COUNT_INVALID: inspect Buffer post ID above.")
    print("SUCCESS: Threads image+text scheduled for 2026-10-20 17:17 JST. Existing posts unchanged.")

if __name__=="__main__":
    run()
