#!/usr/bin/env python3
"""Probe LINE STORE product HTML for real CDN image references (read only).
Never uploads images or calls Buffer. URL discovery is not proof of sticker order.
"""
import argparse, html, json, re, sys
from urllib.request import urlopen, Request
from urllib.parse import urlsplit, unquote
from html.parser import HTMLParser

class Extractor(HTMLParser):
    def __init__(self):
        super().__init__(); self.urls=[]; self.title=""
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ("img","source"):
            for key in ("src","data-src","data-original","srcset"):
                if a.get(key): self.urls.append(a[key])
    def handle_data(self,data):
        pass

def run(sticker_id):
    if not re.fullmatch(r"[0-9]{7,12}",sticker_id):
        sys.exit("Invalid sticker ID")
    url=f"https://store.line.me/stickershop/product/{sticker_id}/ja"
    req=Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; LineStickerPromotionVerification/1.0)"})
    with urlopen(req,timeout=25) as response:
        content=response.read(2_000_001)
        if len(content)>2_000_000: sys.exit("HTML too large")
        if response.status!=200: sys.exit("Not HTTP 200")
    decoded=content.decode("utf-8",errors="replace")
    parser=Extractor();parser.feed(decoded)
    # Image URLs may be embedded in JSON, HTML-escaped attributes, or scripts.
    possible=parser.urls+re.findall(r'https?(?:\\/\\/|://)[^\s\"\'<>]{15,360}',decoded)
    found=[]
    for raw in possible:
        u=html.unescape(raw).replace("\\/","/")
        u=unquote(u).split(",")[0].split(" ")[0]
        host=urlsplit(u).hostname or ""
        if host=="line-scdn.net" or host.endswith(".line-scdn.net"):
            if u not in found: found.append(u)
    print("PRODUCT_URL="+url)
    print("HTML_STATUS=200")
    print("CDN_IMAGE_CANDIDATES="+str(len(found)))
    print("SAMPLE_CDN_IMAGES="+json.dumps(found[:4],ensure_ascii=False))
    print("WARNING: candidate URLs include thumbnails/metadata, not necessarily every sticker")
    print("NOT_VERIFIED: author identity, sticker count, order, image integrity, media upload, Buffer reservation")
    if not found:
        sys.exit("NO_CDN_REFERENCES: page may load images via JavaScript or another API")
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--sticker-id",default="37344294"); args=ap.parse_args(); run(args.sticker_id)
