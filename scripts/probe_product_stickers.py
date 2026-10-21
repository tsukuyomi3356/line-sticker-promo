#!/usr/bin/env python3
"""Read-only diagnostic: discover product-specific LINE image URLs and order evidence.
Fails closed unless exactly 8/16/24 plausible sticker images are isolated.
Does not upload, generate media or schedule posts.
"""
import argparse, html, json, re, sys
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

class Tags(HTMLParser):
    def __init__(self):
        super().__init__();self.matches=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        for key in ("src","data-src","data-original"):
            if a.get(key): self.matches.append(a[key])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--sticker-id",default="37344294")
    a=p.parse_args()
    sid=a.sticker_id
    if not re.fullmatch(r"[0-9]{7,12}",sid): sys.exit("INVALID_ID")
    page="https://store.line.me/stickershop/product/"+sid+"/ja"
    with urlopen(Request(page,headers={"User-Agent":"Mozilla/5.0"}),timeout=25) as r:
        blob=r.read(2_000_001)
        if r.status!=200 or len(blob)>2_000_000:sys.exit("PRODUCT_FETCH_FAILED")
    source=html.unescape(blob.decode("utf-8","replace")).replace("\\/","/")
    parser=Tags();parser.feed(source)
    all_urls=parser.matches+re.findall(r'https?://[^\s"\'<>\\]{10,400}',source)
    urls=[]
    for raw in all_urls:
        url=html.unescape(raw).strip().split(" ")[0].split(",")[0]
        parsed=urlsplit(url)
        host=(parsed.hostname or "").lower()
        if not (host=="line-scdn.net" or host.endswith(".line-scdn.net")):continue
        if "/product/"+sid+"/" not in parsed.path:continue
        if url not in urls:urls.append(url)
    print("PRODUCT="+sid)
    print("PRODUCT_SCOPED_URLS="+str(len(urls)))
    print("PRODUCT_SCOPED_PATHS="+json.dumps([urlsplit(u).path for u in urls[:30]],ensure_ascii=False))
    # The product page includes hero images and recommendations. Never treat all
    # URLs as sticker images or infer order from unverified filtering.
    matching=[u for u in urls if re.search(r"/(?:sticker|sticker_)[^/]*\.(?:png|webp|jpg)(?:$|\?)",u,re.I)]
    print("HEURISTIC_STICKER_URLS="+str(len(matching)))
    print("HEURISTIC_PATHS="+json.dumps([urlsplit(u).path for u in matching[:30]],ensure_ascii=False))
    print("STATUS=DIAGNOSTIC_ONLY")
    print("NOT_VERIFIED=author, full sticker count, ordering, original art, published collage, Buffer booking")
    for label in ("stickerList", "stickerId", "sticker-image", "sticker_item", "stickerPack", "stickerImages"):
        print("HTML_KEYWORD_"+label+"="+str(source.lower().count(label.lower())))
    for label in ("animation", "sticker", "package", "preview"):
        paths=[urlsplit(u).path for u in all_urls if isinstance(u,str) and label in u.lower()]
        print("RELATED_URL_EXAMPLES_"+label+"="+json.dumps(paths[:4],ensure_ascii=False))
    if len(matching) not in (8,16,24):
        print("DIAGNOSTIC_INCOMPLETE: ordered real sticker image URLs not yet identified; do not post")
if __name__=="__main__":main()
