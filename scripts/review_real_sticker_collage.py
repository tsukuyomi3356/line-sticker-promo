#!/usr/bin/env python3
"""Create a review-only collage from LINE's sticker ZIP.

Order is provisional ZIP member order, NOT verified official display order.
Never upload to public assets or publish to SNS from this script.
"""
import io, json, re, sys, zipfile
from pathlib import Path
from urllib.request import urlopen, Request
from PIL import Image
from create_collage import collage

ID="37344294"
URL=f"https://stickershop.line-scdn.net/stickershop/v1/product/{ID}/iphone/stickers@2x.zip"
MAX_ZIP=25_000_000
OUT=Path("artifacts/sticker-review")
def run():
    with urlopen(Request(URL,headers={"User-Agent":"Mozilla/5.0"}),timeout=30) as response:
        data=response.read(MAX_ZIP+1)
    if not data or len(data)>MAX_ZIP:sys.exit("ZIP_SIZE_INVALID")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members=z.infolist()
        if len(members)>120:sys.exit("ZIP_ENTRY_LIMIT")
        # observed test ZIP: 16 high-resolution key@2x sticker images
        candidates=[m for m in members if not m.is_dir() and re.fullmatch(r"[0-9]+_key@2x\.png",Path(m.filename).name)]
        if len(candidates)!=16 or len({Path(m.filename).name for m in candidates})!=16:
            sys.exit("EXACT_16_KEYS_NOT_FOUND")
        pics=[]
        for m in candidates:
            if m.file_size>4_000_000:sys.exit("IMAGE_TOO_LARGE")
            b=z.read(m)
            im=Image.open(io.BytesIO(b));im.load()
            if im.width<50 or im.height<50 or im.width>2000 or im.height>2000:sys.exit("BAD_IMAGE_DIMENSIONS")
            pics.append(im.convert("RGBA"))
        OUT.mkdir(parents=True,exist_ok=True)
        collage(pics).save(OUT/"review-37344294.jpg",quality=93,optimize=True)
        details={"sticker_id":ID,"source_zip":URL,"count":len(candidates),
          "status":"REVIEW_ONLY_UNVERIFIED_ORDER","filenames_in_zip_order":[m.filename for m in candidates]}
        (OUT/"manifest.json").write_text(json.dumps(details,indent=2,ensure_ascii=False),encoding="utf-8")
    print("COLLAGE_REVIEW_READY: 16 authentic images, 4 columns x 4 rows")
    print("ORDER_UNVERIFIED: ZIP archive order may differ from official LINE STORE display order")
    print("NO_PUBLIC_UPLOAD_NO_BUFFER_BOOKING")
if __name__=="__main__":run()
