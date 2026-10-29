#!/usr/bin/env python3
"""Read-only integrity preflight for a publicly served LINE sticker collage."""
import hashlib,io,sys
from urllib.request import Request,urlopen
from PIL import Image
URL="https://raw.githubusercontent.com/tsukuyomi3356/line-sticker-promo-assets/feature/parameterized-contact-sheet-20261021/stamps/sticker-37344294-16.jpg"
def run():
    req=Request(URL,headers={"User-Agent":"Mozilla/5.0"})
    with urlopen(req,timeout=30) as response:
        data=response.read(6000001)
        content_type=response.headers.get("Content-Type","")
        if response.status!=200 or len(data)>6000000 or len(data)<10000:
            sys.exit("PUBLIC_IMAGE_BLOCKED: status or size")
    if "image/" not in content_type.lower():
        sys.exit("PUBLIC_IMAGE_BLOCKED: content type")
    im=Image.open(io.BytesIO(data));im.load()
    if im.format!="JPEG" or im.size!=(1678,1462):
        sys.exit("PUBLIC_IMAGE_BLOCKED: format or dimensions mismatch")
    print("PUBLIC_IMAGE_OK=true")
    print("CONTENT_TYPE="+content_type)
    print("IMAGE_SIZE="+str(len(data)))
    print("IMAGE_SHA256="+hashlib.sha256(data).hexdigest())
    print("IMAGE_DIMENSIONS=1678x1462")
    print("PUBLIC_URL="+URL)
    print("NOT_VERIFIED=Buffer ingestion, official posting order, historical posts")
    print("NO_BUFFER_POST_CREATED")
if __name__=="__main__":run()
