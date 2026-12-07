"""Build labelled contact sheets of current product images for visual QA."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "novamart_project.settings")
import django  # noqa: E402

django.setup()

from PIL import Image, ImageDraw  # noqa: E402

from catalog.models import Product  # noqa: E402

OUT_DIR = Path(os.environ.get("TEMP", r"C:\Users\sprit\AppData\Local\Temp\opencode")) / "opencode"
OUT_DIR.mkdir(parents=True, exist_ok=True)
THUMB = 320
LABEL_H = 34
COLS = 4


def sheet(products, name):
    rows = (len(products) + COLS - 1) // COLS
    canvas = Image.new("RGB", (COLS * THUMB, rows * (THUMB + LABEL_H)), "white")
    draw = ImageDraw.Draw(canvas)
    for i, product in enumerate(products):
        x, y = (i % COLS) * THUMB, (i // COLS) * (THUMB + LABEL_H)
        try:
            with Image.open(product.image.path) as img:
                img = img.convert("RGB")
                img.thumbnail((THUMB, THUMB))
                canvas.paste(img, (x + (THUMB - img.width) // 2, y + (THUMB - img.height) // 2))
        except Exception as exc:  # noqa: BLE001
            draw.text((x + 8, y + 8), f"ERR {exc!r}", fill="red")
        label = f"{product.id}. {product.name}"[:38]
        draw.rectangle([x, y + THUMB, x + THUMB, y + THUMB + LABEL_H], fill="#0a0f1f")
        draw.text((x + 8, y + THUMB + 10), label, fill="white")
    path = OUT_DIR / name
    canvas.save(path, quality=85)
    print(path)


products = list(Product.objects.order_by("id"))
sheet(products[:12], "contact_1.jpg")
sheet(products[12:24], "contact_2.jpg")
sheet(products[24:], "contact_3.jpg")
print("done")
