"""Replace generated demo images with real Wikimedia Commons product photos.

Run from the project root with the venv active:
    python scripts/replace_product_images.py

Originals are backed up under media/_backup_generated/. A licence/attribution
manifest is written to docs/product-image-sources.json.
"""

import html
import io
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "novamart_project.settings")
import django  # noqa: E402

django.setup()

from PIL import Image, ImageOps  # noqa: E402

from catalog.models import Category, Product  # noqa: E402

API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "NovaMartDemo/1.0 (educational prototype; contact: demo@example.com)"}
MAX_EDGE = 1000
BACKUP_ROOT = ROOT / "media" / "_backup_generated"

# Product name -> exact Wikimedia Commons file title (without the "File:" prefix).
SELECTED = {
    "Aura Wireless Headphones": "Bose QuietComfort 25 Acoustic Noise Cancelling Headphones with Carry Case.jpg",
    "Pulse Smartwatch": "Huawei Smartwatch Fit 2.jpg",
    "Orbit Bluetooth Speaker": "JBL Flip 3 bluetooth speaker (DSCF2653).jpg",
    "Lumen 14 Laptop": "Laptop computer.jpeg",
    "Snapshot Mirrorless Camera": "Panasonic Lumix DMC-G80.jpg",
    "Nova S Smartphone": "Blackview A60 Smartphone Android mobile phone and folio case.jpg",
    "Stride Running Sneakers": "Asics Gel-Cumulus 22.jpg",
    "Metro Tote Bag": "Wikipedia tote bag.JPG",
    "Sunset Round Sunglasses": "Women's sunglasses VERSACE Violet Gradient (Creative Commons).jpg",
    "Halo Desk Lamp": "A desk lamp.jpg",
    "Stoneware Coffee Mug": "Coffee Mug on table with creamer.jpg",
    "Everyday Cotton Tee": "Worn T-shirt white.png",
    "Haven Wall Clock": "Simple modern style battery driven wall clock.jpg",
    "Cloud Cushion": "Furnished living room. (Unsplash).jpg",
    "Dew Hydrating Serum": "A serum made.jpg",
    "Glow Face Cream": "Day cream 02.jpg",
    "Rosewater Body Lotion": "Aftersun lotion bottle.webp",
    "Iron Grip Dumbbell Pair": "Pair of 8kg dumbbells (Unsplash).jpg",
    "The Quiet Compass (Novel)": "A Stack of Books.png",
    "Fern Planter Set": "Maceta.jpg",
    "Velvet Matte Lipstick": "Lipstick (product).jpg",
    "Flex Yoga Mat": "Yoga mat.jpg",
    "Arena Basketball": "Isolated basketball.png",
    "Hydra Steel Bottle": "Metal Water Bottles.jpeg",
    "Dotted Spiral Notebook": "Notebook writing.jpg",
    "Glide Gel Pen (Pack of 5)": "Gel pen.jpg",
    "Atlas Hardcover Journal": "Bullet-Journal-by-Matt-Ragland.jpg",
}

# Category name -> Commons title reused as the representative photo.
CATEGORY_SELECTED = {
    "Electronics": "Bose QuietComfort 25 Acoustic Noise Cancelling Headphones with Carry Case.jpg",
    "Fashion": "Asics Gel-Cumulus 22.jpg",
    "Home & Living": "A desk lamp.jpg",
    "Beauty & Personal Care": "Lipstick (product).jpg",
    "Sports & Fitness": "Yoga mat.jpg",
    "Books & Stationery": "Bullet-Journal-by-Matt-Ragland.jpg",
}


def clean_html(value):
    text = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def fetch_json(params):
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 4:
                time.sleep(6 * (attempt + 1))
                continue
            raise


def download(url):
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 4:
                time.sleep(6 * (attempt + 1))
                continue
            raise


def process_image(raw):
    """Return square-cropped JPEG bytes for the storefront cards."""
    with Image.open(io.BytesIO(raw)) as img:
        img.seek(0)
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background
        else:
            img = img.convert("RGB")
        width, height = img.size
        side = min(width, height)
        left, top = (width - side) // 2, (height - side) // 2
        img = img.crop((left, top, left + side, top + side))
        if side > MAX_EDGE:
            img = img.resize((MAX_EDGE, MAX_EDGE), Image.LANCZOS)
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=86, optimize=True)
        return out.getvalue()


def normalize(title):
    return title.removeprefix("File:").replace("_", " ").strip().casefold()


def backup(path):
    rel = path.relative_to(ROOT / "media")
    target = BACKUP_ROOT / rel
    if path.exists() and not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def main():
    titles = sorted({*SELECTED.values(), *CATEGORY_SELECTED.values()})
    data = fetch_json(
        {
            "action": "query",
            "format": "json",
            "titles": "|".join("File:" + t for t in titles),
            "prop": "imageinfo",
            "iiprop": "url|mime|size|extmetadata",
            "iiurlwidth": str(MAX_EDGE),
        }
    )
    pages = data.get("query", {}).get("pages", {})
    by_norm = {}
    for page in pages.values():
        if "missing" in page:
            continue
        infos = page.get("imageinfo") or []
        if infos:
            by_norm[normalize(page.get("title", ""))] = (page, infos[0])

    processed = {}
    manifest = []

    def get_jpeg(title):
        key = normalize(title)
        if key in processed:
            return processed[key]
        entry = by_norm.get(key)
        if not entry:
            raise LookupError("Commons title not found: " + title)
        page, info = entry
        thumb = info.get("thumburl") or info["url"]
        if "upload.wikimedia.org" in thumb:
            # Originals on upload.wikimedia.org reject direct downloads here;
            # go through Special:FilePath so Wikimedia serves a thumbnail.
            filename = page.get("title", "").removeprefix("File:").replace(" ", "_")
            thumb = (
                "https://commons.wikimedia.org/wiki/Special:FilePath/"
                + urllib.parse.quote(filename, safe="")
                + "?width=800"
            )
        jpeg = process_image(download(thumb))
        ext = info.get("extmetadata") or {}
        processed[key] = {
            "jpeg": jpeg,
            "title": page.get("title", title),
            "license": clean_html((ext.get("LicenseShortName") or {}).get("value", "")),
            "artist": clean_html((ext.get("Artist") or {}).get("value", "")),
            "source_page": info.get("descriptionurl", ""),
            "width": info.get("width", 0),
            "height": info.get("height", 0),
        }
        time.sleep(1.2)
        return processed[key]

    updated, skipped = 0, []
    for product in Product.objects.select_related("category").all():
        title = SELECTED.get(product.name)
        if not title:
            skipped.append(product.name + " (no selection yet)")
            continue
        if not product.image:
            skipped.append(product.name + " (no image field)")
            continue
        try:
            result = get_jpeg(title)
        except Exception as exc:  # noqa: BLE001
            skipped.append(f"{product.name} ({exc!r})")
            continue
        dest = Path(product.image.path)
        backup(dest)
        dest.write_bytes(result["jpeg"])
        manifest.append({"kind": "product", "name": product.name, **{k: result[k] for k in ("title", "license", "artist", "source_page", "width", "height")}})
        updated += 1
        print("updated product:", product.name)

    for category in Category.objects.all():
        title = CATEGORY_SELECTED.get(category.name)
        if not title or not category.image:
            continue
        try:
            result = get_jpeg(title)
        except Exception as exc:  # noqa: BLE001
            skipped.append(f"category {category.name} ({exc!r})")
            continue
        dest = Path(category.image.path)
        backup(dest)
        dest.write_bytes(result["jpeg"])
        print("updated category:", category.name)

    manifest_path = ROOT / "docs" / "product-image-sources.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nUpdated {updated} product images. Skipped: {len(skipped)}")
    for item in skipped:
        print("  skipped:", item)
    print("Manifest:", manifest_path)


if __name__ == "__main__":
    main()
