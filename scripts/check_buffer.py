#!/usr/bin/env python3
"""Read-only Buffer API test. Never creates or changes any post."""
import json
import os
import sys
import urllib.error
import urllib.request

API_URL = "https://api.buffer.com"
KEY = os.environ.get("BUFFER_API_KEY", "").strip()
if not KEY:
    sys.exit("ERROR: BUFFER_API_KEY secret is not available to this workflow.")

def query(graphql):
    payload = json.dumps({"query": graphql}).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=payload,
        method="POST",
        headers={
            "Authorization": "Bearer " + KEY,
            "Content-Type": "application/json",
            "User-Agent": "line-sticker-promo-connectivity-test/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            body = response.read(1024 * 1024).decode("utf-8")
    except urllib.error.HTTPError as e:
        sys.exit(f"ERROR: Buffer API returned HTTP {e.code}. Check API key and permissions.")
    except (urllib.error.URLError, TimeoutError) as e:
        sys.exit("ERROR: Could not reach Buffer API (network or timeout).")
    try:
        result = json.loads(body)
    except ValueError:
        sys.exit("ERROR: Buffer API did not return JSON.")
    if result.get("errors"):
        messages = [e.get("message", "Unknown GraphQL error") for e in result["errors"]]
        # Do not print arbitrary remote messages, which might include private data.
        sys.exit(f"ERROR: Buffer GraphQL request failed ({len(messages)} error(s)).")
    if not isinstance(result.get("data"), dict):
        sys.exit("ERROR: Buffer API returned no data.")
    return result["data"]

account = query("query GetOrganizations { account { organizations { id } } }")
organizations = (account.get("account") or {}).get("organizations") or []
print(f"Buffer API authentication OK; organizations: {len(organizations)}")
if not organizations:
    sys.exit("ERROR: No accessible Buffer organization found.")

total = 0
for org in organizations:
    org_id = str(org["id"])
    gql = 'query GetChannels { channels(input: {organizationId: ' + json.dumps(org_id) + '}) { id name service } }'
    data = query(gql)
    channels = data.get("channels") or []
    total += len(channels)
    for channel in channels:
        print("Channel: service={service}, name={name}, id={id}".format(
            service=channel.get("service", ""),
            name=channel.get("name", ""),
            id=channel.get("id", ""),
        ))
print(f"Buffer API read-only test OK; channels found: {total}")
print("No post was created, modified, deleted, or scheduled.")
