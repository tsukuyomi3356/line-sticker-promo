#!/usr/bin/env python3
"""Read-only LINE sticker ZIP diagnosis; never uploads or posts."""
import io, re, sys, zipfile
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError

SID="37344294"
MAX=25_000_000
SUFFIX=(".png",".webp",".jpg",".jpeg")

def main():
    choices=[
        f"https://stickershop.line-scdn.net/stickershop/v1/product/{SID}/iphone/stickers@2x.zip",
        f"https://stickershop.line-scdn.net/stickershop/v1/product/{SID}/android/stickers.zip",
        f"https://stickershop.line-scdn.net/stickershop/v1/product/{SID}/iphone/stickerpack@2x.zip"
    ]
    for n,url in enumerate(choices,1):
        try:
            with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=20) as resp:
                data=resp.read(MAX+1)
                if len(data)>MAX: raise ValueError("ZIP exceeds size limit")
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                infos=archive.infolist()
                if len(infos)>120:raise ValueError("Unreasonable number of entries")
                items=[i.filename for i in infos if not i.is_dir() and i.filename.lower().endswith(SUFFIX)]
                regular=[p for p in items if re.fullmatch(r"(?:[0-9]+|[0-9]+@[0-9]x)\\.(?:png|webp|jpe?g)",p,re.I)]
                print(f"CANDIDATE_{n}=ZIP_OK SIZE={len(data)} ALL_IMAGES={len(items)} NUMERIC_IMAGES={len(regular)}")
                print(f"CANDIDATE_{n}_ENTRY_SAMPLES={items[:9]}")
                if len(regular) in (8,16,24):
                    print("POTENTIAL_PACK_FOUND candidate="+str(n))
                    print("NOT_VERIFIED: author, metadata-order, art quality, public upload, Buffer booking")
                    return
        except (HTTPError,URLError,TimeoutError,ValueError,zipfile.BadZipFile) as exc:
            print(f"CANDIDATE_{n}=UNAVAILABLE_OR_UNEXPECTED {type(exc).__name__}")
    sys.exit("NO_VALID_PACK: do not post")
if __name__=="__main__":main()
