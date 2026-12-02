"""SAMPLE development data. Everything created here is flagged is_sample=True and the UI shows a
"Sample" badge. Product photos are generated colour cards, not real photographs.

Demo owner login:  demo@example.com  /  DemoPass123
"""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from app.config import settings  # noqa: E402
from app.models import Inventory, Product, ProductImage, ProductSize, Store, User  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.services import save_jpeg  # noqa: E402
from museviax_ai import name_for_hex  # noqa: E402

DEMO_EMAIL, DEMO_PASSWORD, SAMPLE_SLUG = "demo@example.com", "DemoPass123", "sample-store"

# (name, category, price INR, colour hex, sizes)  sizes: dict label->qty
CLOTHES = ["XS", "S", "M", "L", "XL"]
SAMPLES = [
    ("White Oxford Shirt", "Tops", 1499, "#f2f2ee", dict(S=6, M=8, L=4)),
    ("Black Cotton Tee", "Tops", 699, "#151515", dict(S=10, M=12, L=9, XL=3)),
    ("Beige Ribbed Knit", "Tops", 1299, "#d6c3a3", dict(S=3, M=5, L=2)),
    ("Navy Polo", "Tops", 999, "#1f2a44", dict(M=7, L=5)),
    ("Burgundy Sweater", "Tops", 1799, "#6d1f2f", dict(S=2, M=4, L=1)),
    ("Sage Green Blouse", "Tops", 1199, "#a3b59a", dict(S=5, M=6)),
    ("Black Tapered Trousers", "Bottoms", 1899, "#121212", dict(S=4, M=9, L=6, XL=2)),
    ("Mid-Blue Straight Jeans", "Bottoms", 2199, "#3e5c8a", dict(S=5, M=8, L=7)),
    ("Khaki Chinos", "Bottoms", 1599, "#b49b72", dict(M=6, L=5)),
    ("Cream Pleated Skirt", "Bottoms", 1399, "#efe6d0", dict(S=3, M=4)),
    ("Charcoal Slip Dress", "Dresses", 2499, "#3a3a3e", dict(S=3, M=4, L=2)),
    ("Mustard Wrap Dress", "Dresses", 2799, "#c9a227", dict(S=2, M=3)),
    ("Olive Overshirt", "Outerwear", 2599, "#5b6b3a", dict(M=4, L=3)),
    ("Black Bomber Jacket", "Outerwear", 3499, "#161616", dict(S=2, M=5, L=4)),
    ("Camel Wool Coat", "Outerwear", 4999, "#b58b5b", dict(M=2, L=2)),
    ("White Low-Top Sneakers", "Footwear", 2299, "#f2f2f2", {"6": 3, "7": 5, "8": 6, "9": 4}),
    ("Black Leather Loafers", "Footwear", 2999, "#111111", {"7": 2, "8": 4, "9": 3}),
    ("Tan Leather Boots", "Footwear", 3999, "#8b5e3c", {"7": 2, "8": 3}),
    ("Camel Tote Bag", "Accessories", 1599, "#b88a5a", dict(FREE=8)),
    ("Black Leather Belt", "Accessories", 799, "#101010", dict(M=6, L=6)),
    ("Burgundy Scarf", "Accessories", 899, "#7a2536", dict(FREE=5)),
    # Deliberate edge cases so the dashboard and filters have realistic states to show:
    ("Mint Linen Shirt (sold out)", "Tops", 1399, "#a8d8c0", dict(M=0, L=0)),
    ("Red Satin Top (hidden)", "Tops", 1599, "#c62828", dict(S=3, M=3)),
]
HIDDEN = {"Red Satin Top (hidden)"}


def _card(hex_code: str, category: str) -> bytes:
    img = Image.new("RGB", (600, 800), hex_code)
    d = ImageDraw.Draw(img)
    r, g, b = (int(hex_code[i:i + 2], 16) for i in (1, 3, 5))
    fg = (255, 255, 255) if (r * 299 + g * 587 + b * 114) / 1000 < 140 else (20, 20, 20)
    d.rectangle((24, 24, 576, 776), outline=fg, width=2)
    try:
        font = ImageFont.load_default(size=34)
    except TypeError:
        font = ImageFont.load_default()
    d.text((48, 48), "SAMPLE IMAGE", fill=fg, font=font)
    d.text((48, 730), category, fill=fg, font=font)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return buf.getvalue()


def seed_sample(db) -> str:
    if db.query(Store).filter(Store.slug == SAMPLE_SLUG).first():
        return "Sample data already present (skipped)."
    user = User(email=DEMO_EMAIL, password_hash=hash_password(DEMO_PASSWORD), full_name="Demo Owner (sample)", is_sample=True)
    db.add(user)
    db.flush()
    store = Store(owner_id=user.id, name="Museviax Sample Store (SAMPLE DATA)", slug=SAMPLE_SLUG, is_sample=True)
    db.add(store)
    db.flush()
    for name, cat, price, hex_code, sizes in SAMPLES:
        p = Product(store_id=store.id, name=name, category=cat, price_inr=price, color_hex=hex_code, color_name=name_for_hex(hex_code),
                    description="Sample product for development. Not a real item.", is_available=name not in HIDDEN, is_sample=True)
        for label, qty in sizes.items():
            p.sizes.append(ProductSize(label=label, inventory=Inventory(quantity=qty)))
        p.images.append(ProductImage(file_name=save_jpeg(settings.products_dir, _card(hex_code, cat)), position=0))
        db.add(p)
    db.commit()
    return f"Created sample store '{store.slug}' with {len(SAMPLES)} sample products. Demo login: {DEMO_EMAIL} / {DEMO_PASSWORD}"
