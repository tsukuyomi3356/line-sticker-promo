#!/usr/bin/env python3
"""Render authentic sticker-image collage from a verified ordered manifest.

Input JSON: {"sticker_id":"12345678","images":["https://...1.png", ...]}
This tool does NOT discover/verify the author or upload/post anything.
A trusted caller MUST independently verify LINE STORE product/author/image ordering.
"""
import io, json, sys
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES=5_000_000
ALLOWED_SUFFIXES=(".png",".webp",".jpg",".jpeg")

def download(url):
    u=urlparse(url)
    if u.scheme!="https" or not u.hostname or not (u.hostname=="line-scdn.net" or u.hostname.endswith(".line-scdn.net")):
        raise ValueError("Sticker image must come from line-scdn.net HTTPS")
    if not u.path.lower().endswith(ALLOWED_SUFFIXES):
        raise ValueError("Unexpected source image type")
    with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=20) as r:
        if not r.headers.get("Content-Type","").startswith("image/"):
            raise ValueError("Response was not an image")
        blob=r.read(MAX_BYTES+1)
    if not blob or len(blob)>MAX_BYTES:
        raise ValueError("Empty or oversized image")
    try:
        im=Image.open(io.BytesIO(blob))
        im.load()
        if im.width<50 or im.height<50 or im.width>3000 or im.height>3000:
            raise ValueError("Unexpected dimensions")
        return im.convert("RGBA")
    except (UnidentifiedImageError,OSError) as exc:
        raise ValueError("Unreadable image") from exc

def collage(images):
    if len(images) not in (8,16,24,32,40):
        raise ValueError("Only 8, 16, 24, 32 or 40 sticker sets are supported")
    cell_w,cell_h,pad=400,350,20
    rows=len(images)//4
    sheet=Image.new("RGB",(4*cell_w,rows*cell_h),"white")
    for i,image in enumerate(images):
        resized=ImageOps.contain(image,(cell_w-2*pad,cell_h-2*pad),Image.Resampling.LANCZOS)
        x=(i%4)*cell_w+(cell_w-resized.width)//2
        y=(i//4)*cell_h+(cell_h-resized.height)//2
        sheet.paste(resized,(x,y),resized)
    return sheet

def main():
    if len(sys.argv)!=3:
        sys.exit("Usage: python3 scripts/create_collage.py manifest.json output.jpg")
    data=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    urls=data.get("images")
    if not isinstance(urls,list) or len(urls) not in (8,16,24,32,40) or len(set(urls))!=len(urls):
        sys.exit("INVALID_IMAGE_MANIFEST: count or duplicates")
    images=[download(u) for u in urls]
    out=Path(sys.argv[2])
    if out.suffix.lower() not in (".jpg",".jpeg"):
        sys.exit("Output must be JPEG")
    out.parent.mkdir(parents=True,exist_ok=True)
    collage(images).save(out,quality=93,subsampling=0,optimize=True)
    print("COLLAGE_CREATED: "+str(len(images))+" verified image responses; not uploaded or posted")
if __name__=="__main__":
    main()
