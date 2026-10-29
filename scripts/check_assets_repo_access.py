#!/usr/bin/env python3
"""Read-only permissions check for public collage assets repository."""
import json,os,sys
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
TOKEN=(os.getenv("ASSETS_REPO_TOKEN") or "").strip()
TARGET="https://api.github.com/repos/tsukuyomi3356/line-sticker-promo-assets"
def main():
    if not TOKEN:
        print("ASSETS_REPO_TOKEN_PRESENT=false")
        print("PUBLISH_BLOCKED: cross-repository write credential not configured")
        return
    print("ASSETS_REPO_TOKEN_PRESENT=true")
    req=Request(TARGET,headers={"Authorization":"Bearer "+TOKEN,"Accept":"application/vnd.github+json","User-Agent":"line-promo-assets-readiness"})
    try:
        with urlopen(req,timeout=20) as response: obj=json.load(response)
    except HTTPError as e:
        sys.exit("PUBLISH_BLOCKED: GitHub assets repository read failed HTTP "+str(e.code))
    except (URLError,TimeoutError,ValueError):
        sys.exit("PUBLISH_BLOCKED: cannot verify repository")
    rights=obj.get("permissions") or {}
    print("ASSETS_REPO_ACCESS=true")
    print("ASSETS_REPO_PUSH_PERMISSION="+str(rights.get("push",False)).lower())
    if rights.get("push") is not True:
        print("PUBLISH_BLOCKED: token has no demonstrated push permission")
    else:
        print("ASSETS_REPO_CREDENTIAL_READY=true")
    print("READ_ONLY: no image published, no Buffer reservation")
if __name__=="__main__":main()
