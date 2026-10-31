#!/usr/bin/env python3
"""One-product LINE STORE artwork preparation. Does NOT create Buffer posts.

Explicit opt-in upload: --publish and ASSETS_REPO_TOKEN. Read-only otherwise.
"""
import argparse
import base64
import hashlib
import html
import io
import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from PIL import Image, ImageOps

AUTHOR = "242076"
ASSET_REPO = "tsukuyomi3356/line-sticker-promo-assets"
MAX_IMAGE = 4_000_000


def fetch(url, token=None):
    headers = {"User-Agent": "LINE-promo-artwork-verifier/1.0"}
    if token:
        headers["Authorization"] = "Bearer " + token
        headers["Accept"] = "application/vnd.github+json"
    with urlopen(Request(url, headers=headers), timeout=35) as response:
        body = response.read(MAX_IMAGE + 1)
        if response.status != 200 or len(body) > MAX_IMAGE:
            raise RuntimeError("Invalid response size/status")
        return body


def page_manifest(sid):
    url = f"https://store.line.me/stickershop/product/{sid}/ja"
    page = fetch(url).decode("utf-8")
    if f"/stickershop/author/{AUTHOR}/ja" not in page or "購入する" not in page:
        raise RuntimeError("AUTHOR_OR_SALE_NOT_VERIFIED")
    match = re.search(r'data-test="sticker-name-title">(.*?)</', page)
    if not match:
        raise RuntimeError("PRODUCT_TITLE_MISSING")
    title = html.unescape(match.group(1))
    data = [json.loads(html.unescape(v)) for v in re.findall(r"data-preview='(.*?)'", page, re.S)]
    urls = [v["staticUrl"] for v in data if "/v1/sticker/" in str(v.get("staticUrl", ""))]
    if len(urls) not in (8, 16, 24, 32, 40) or len(set(urls)) != len(urls):
        raise RuntimeError("COUNT_OR_ORDER_UNVERIFIED")
    for u in urls:
        parsed = urlsplit(u)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or not (host == "line-scdn.net" or host.endswith(".line-scdn.net")):
            raise RuntimeError("UNTRUSTED_IMAGE_DOMAIN")
    return {"id": sid, "title": title, "count": len(urls), "product_url": url, "images": urls}


def render(urls):
    sheet = Image.new("RGB", (1600, ((len(urls) + 3) // 4) * 350), "white")
    image_hashes = []
    for i, url in enumerate(urls):
        data = fetch(url)
        image_hashes.append(hashlib.sha256(data).hexdigest())
        with Image.open(io.BytesIO(data)) as source:
            source.load()
            if not 50 <= source.width <= 3000 or not 50 <= source.height <= 3000:
                raise RuntimeError("INVALID_STICKER_DIMENSIONS")
            image = source.convert("RGBA")
        fitted = ImageOps.contain(image, (360, 310), Image.Resampling.LANCZOS)
        x = (i % 4) * 400 + (400 - fitted.width) // 2
        y = (i // 4) * 350 + (350 - fitted.height) // 2
        sheet.paste(fitted, (x, y), fitted)
    output = io.BytesIO()
    sheet.save(output, format="JPEG", quality=93, subsampling=0, optimize=True)
    return output.getvalue(), image_hashes


def publish(sid, raw, token):
    date = datetime.now(ZoneInfo("Asia/Tokyo")).strftime("%Y%m%d")
    digest = hashlib.sha256(raw).hexdigest()
    path = f"stamps/daily-{date}-{sid}.jpg"
    api = f"https://api.github.com/repos/{ASSET_REPO}/contents/{path}"
    payload = json.dumps({"message": f"Add verified LINE sticker collage {sid}",
                          "content": base64.b64encode(raw).decode(), "branch": "main"}).encode()
    req = Request(api, data=payload, method="PUT", headers={
        "User-Agent": "LINE-promo-artwork-verifier/1.0",
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=40) as response:
            result = json.load(response)
    except HTTPError as e:
        if e.code == 422:
            raise RuntimeError("ASSET_NAME_CONFLICT_CHECK_MANUALLY_NO_RETRY") from e
        raise
    commit = result["commit"]["sha"]
    url = f"https://raw.githubusercontent.com/{ASSET_REPO}/{commit}/{path}"
    if hashlib.sha256(fetch(url)).hexdigest() != digest:
        raise RuntimeError("PUBLIC_ASSET_READBACK_MISMATCH")
    return url, digest


def main():
    import os
    parser = argparse.ArgumentParser()
    parser.add_argument("--sticker-id", required=True)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{7,12}", args.sticker_id):
        raise SystemExit("INVALID_STICKER_ID")
    m = page_manifest(args.sticker_id)
    image, hashes = render(m["images"])
    result = {"product_id": m["id"], "title": m["title"], "count": m["count"],
              "product_url": m["product_url"], "official_sources": m["images"],
              "official_image_hashes": hashes, "main_image_url": m["images"][0],
              "main_image_sha256": hashes[0], "collage_sha256": hashlib.sha256(image).hexdigest(),
              "status": "PREPARED_NOT_BUFFER_RESERVED"}
    if args.publish:
        token = os.environ.get("ASSETS_REPO_TOKEN", "").strip()
        if not token:
            raise RuntimeError("ASSETS_REPO_TOKEN_MISSING")
        result["collage_url"], result["collage_sha256"] = publish(m["id"], image, token)
        result["status"] = "ASSETS_PUBLISHED_NOT_BUFFER_RESERVED"
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
