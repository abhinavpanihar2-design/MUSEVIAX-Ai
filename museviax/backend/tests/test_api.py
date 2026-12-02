import io
import os
from pathlib import Path

import numpy as np
from PIL import Image

from seed_sample_data import DEMO_EMAIL, DEMO_PASSWORD, seed_sample

PW = "Passw0rdOK"


def img_bytes(blocks=None, size=(400, 600), fmt="PNG"):
    arr = np.full((size[1], size[0], 3), 255, np.uint8)
    for (x0, y0, x1, y1, rgb) in (blocks or []):
        arr[y0:y1, x0:x1] = rgb
    arr = np.clip(arr.astype(int) + np.random.RandomState(3).randint(-5, 5, arr.shape), 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, fmt)
    return buf.getvalue()


OUTFIT = img_bytes([(120, 150, 280, 350, (30, 60, 130)), (130, 350, 270, 560, (214, 195, 163))])


def reg(client, email, store="Test Store"):
    r = client.post("/api/auth/register", json={"email": email, "password": PW, "full_name": "Owner", "store_name": store})
    return r


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def product_body(**kw):
    b = {"name": "Linen Shirt", "description": "d", "price_inr": 1299, "category": "Tops", "color_hex": "#3e5c8a",
         "is_available": True, "sizes": [{"label": "m", "quantity": 5}, {"label": "L", "quantity": 0}]}
    b.update(kw)
    return b


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["database"] == "connected"


def test_register_login_and_auth(client):
    r = reg(client, "A@Example.com", "Alpha Store")
    assert r.status_code == 201
    j = r.json()
    assert j["store"]["slug"] == "alpha-store" and j["user"]["email"] == "a@example.com"
    assert "password" not in str(j).lower().replace("password_hash", "")
    assert reg(client, "a@example.com").status_code == 409
    assert client.post("/api/auth/register", json={"email": "x@example.com", "password": "short", "full_name": "x", "store_name": "xx"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "x@example.com", "password": "onlyletters", "full_name": "x", "store_name": "xx"}).status_code == 422
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "nobody@example.com", "password": PW}).status_code == 401
    ok = client.post("/api/auth/login", json={"email": "a@example.com", "password": PW})
    assert ok.status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers=auth("garbage")).status_code == 401
    assert client.get("/api/auth/me", headers=auth(ok.json()["access_token"])).json()["store"]["name"] == "Alpha Store"
    assert reg(client, "b@example.com", "Alpha Store").json()["store"]["slug"] == "alpha-store-2"


def test_product_crud_images_and_isolation(client):
    ta = client.post("/api/auth/login", json={"email": "a@example.com", "password": PW}).json()["access_token"]
    tb = client.post("/api/auth/login", json={"email": "b@example.com", "password": PW}).json()["access_token"]
    assert client.post("/api/owner/products", json=product_body()).status_code == 401
    assert client.post("/api/owner/products", json=product_body(price_inr=-5), headers=auth(ta)).status_code == 422
    assert client.post("/api/owner/products", json=product_body(category="Hats"), headers=auth(ta)).status_code == 422
    assert client.post("/api/owner/products", json=product_body(sizes=[{"label": "M", "quantity": 1}, {"label": "m", "quantity": 2}]), headers=auth(ta)).status_code == 422

    r = client.post("/api/owner/products", json=product_body(), headers=auth(ta))
    assert r.status_code == 201
    p = r.json()
    pid = p["id"]
    assert p["total_stock"] == 5 and p["in_stock"] and {s["label"] for s in p["sizes"]} == {"M", "L"}

    # edit: change fields, remove size L, add XL, set stock
    e = client.put(f"/api/owner/products/{pid}", json=product_body(name="Linen Shirt v2", price_inr=1499, sizes=[{"label": "M", "quantity": 0}, {"label": "XL", "quantity": 3}]), headers=auth(ta)).json()
    assert e["name"] == "Linen Shirt v2" and e["price_inr"] == 1499 and {s["label"]: s["quantity"] for s in e["sizes"]} == {"M": 0, "XL": 3}

    # image upload: valid, text file, oversize
    up = client.post(f"/api/owner/products/{pid}/images", files={"image": ("a.png", img_bytes([(50, 100, 350, 500, (120, 30, 40))]), "image/png")}, headers=auth(ta))
    assert up.status_code == 201 and len(up.json()["images"]) == 1
    url = up.json()["images"][0]["url"]
    assert client.get(url).status_code == 200
    assert client.post(f"/api/owner/products/{pid}/images", files={"image": ("a.png", b"not an image at all", "image/png")}, headers=auth(ta)).json()["error"]["code"] == "not_an_image"
    assert client.post(f"/api/owner/products/{pid}/images", files={"image": ("big.jpg", b"0" * (9 * 1024 * 1024), "image/jpeg")}, headers=auth(ta)).status_code == 413

    # store B cannot see / change / delete A's product or images
    assert client.get(f"/api/owner/products/{pid}", headers=auth(tb)).status_code == 404
    assert client.put(f"/api/owner/products/{pid}", json=product_body(), headers=auth(tb)).status_code == 404
    assert client.delete(f"/api/owner/products/{pid}", headers=auth(tb)).status_code == 404
    assert client.post(f"/api/owner/products/{pid}/images", files={"image": ("a.png", OUTFIT, "image/png")}, headers=auth(tb)).status_code == 404
    assert client.get("/api/owner/products", headers=auth(tb)).json()["total"] == 0

    # search / filters
    assert client.get("/api/owner/products?q=linen", headers=auth(ta)).json()["total"] == 1
    assert client.get("/api/owner/products?q=zzz", headers=auth(ta)).json()["total"] == 0
    assert client.get("/api/owner/products?category=Bottoms", headers=auth(ta)).json()["total"] == 0
    assert client.get("/api/owner/products?status=in_stock", headers=auth(ta)).json()["total"] == 1

    img_id = up.json()["images"][0]["id"]
    assert client.delete(f"/api/owner/products/{pid}/images/{img_id}", headers=auth(ta)).json()["images"] == []
    assert client.delete(f"/api/owner/products/{pid}", headers=auth(ta)).status_code == 204
    assert client.get(f"/api/owner/products/{pid}", headers=auth(ta)).status_code == 404


def test_product_colour_auto_detected_from_photo(client):
    t = client.post("/api/auth/login", json={"email": "a@example.com", "password": PW}).json()["access_token"]
    p = client.post("/api/owner/products", json=product_body(color_hex=None, name="Auto colour"), headers=auth(t)).json()
    assert p["color_hex"] is None
    up = client.post(f"/api/owner/products/{p['id']}/images", files={"image": ("a.png", img_bytes([(0, 0, 400, 600, (120, 30, 40))]), "image/png")}, headers=auth(t)).json()
    assert up["color_name"] in ("Burgundy", "Red", "Brown")


def test_customer_analysis_and_recommendations(client, db):
    seed_sample(db)
    assert seed_sample(db).startswith("Sample data already present")
    stores = client.get("/api/public/stores").json()["stores"]
    sample = next(s for s in stores if s["slug"] == "sample-store")
    assert sample["is_sample"] and sample["available_products"] == 21

    r = client.post("/api/stylist/analyze", data={"store_slug": "sample-store"}, files={"image": ("o.png", OUTFIT, "image/png")})
    assert r.status_code == 200, r.text
    j = r.json()
    assert 0 <= j["score"] <= 100 and j["categories_supported"] is False and j["categories"] == []
    assert any("not detected" in w for w in j["warnings"])
    assert abs(sum(b["points"] for b in j["score_breakdown"] if b["points"] is not None) - j["score"]) <= 1
    assert j["colors"] and j["style"]["label"]
    recs = j["recommendations"]
    assert recs and all(rc["reason"] and rc["product"]["is_sample"] for rc in recs)
    names = {rc["product"]["name"] for rc in recs}
    assert not names & {"Mint Linen Shirt (sold out)", "Red Satin Top (hidden)"}  # unavailable never recommended
    assert all(rc["product"]["sizes_available"] for rc in recs)

    # deterministic: same photo, same score
    j2 = client.post("/api/stylist/analyze", data={"store_slug": "sample-store"}, files={"image": ("o.png", OUTFIT, "image/png")}).json()
    assert j2["score"] == j["score"]

    # recommendations belong to the chosen store only: a store with no products returns none
    r3 = client.post("/api/stylist/analyze", data={"store_slug": "alpha-store"}, files={"image": ("o.png", OUTFIT, "image/png")}).json()
    assert {rc["product"]["name"] for rc in r3["recommendations"]} <= {"Auto colour"}  # only alpha-store's own stock, never the sample store's
    assert not any(rc["product"]["is_sample"] for rc in r3["recommendations"])

    # session can be re-fetched
    assert client.get(f"/api/stylist/sessions/{j['session_id']}").json()["score"] == j["score"]
    assert client.get("/api/stylist/sessions/does-not-exist").status_code == 404

    # interactions
    sid, rid = j["session_id"], recs[0]["recommendation_id"]
    assert client.post("/api/stylist/interactions", json={"session_id": sid, "recommendation_id": rid}).status_code == 201
    client.post("/api/stylist/interactions", json={"session_id": sid, "recommendation_id": rid})
    assert client.post("/api/stylist/interactions", json={"session_id": j2["session_id"], "recommendation_id": rid}).status_code == 404

    tok = client.post("/api/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD}).json()["access_token"]
    s = client.get("/api/owner/stats", headers=auth(tok)).json()
    assert s["sessions_total"] == 2 and s["recommendation_clicks"] == 1 and s["recommendations_shown"] == len(recs) + len(j2["recommendations"])
    assert s["products_total"] == 23 and s["products_hidden"] == 1 and s["products_out_of_stock"] == 1 and s["products_in_stock"] == 21
    assert s["top_clicked_products"][0]["clicks"] == 1
    act = client.get("/api/owner/activity", headers=auth(tok)).json()["sessions"]
    assert len(act) == 2 and any(a["clicked"] for a in act)
    # other owner sees none of this
    ta = client.post("/api/auth/login", json={"email": "a@example.com", "password": PW}).json()["access_token"]
    assert client.get("/api/owner/stats", headers=auth(ta)).json()["sessions_total"] == 1  # only the alpha-store analysis


def test_analysis_errors_are_honest(client):
    f = lambda b, n="o.png": {"image": (n, b, "image/png")}
    r = client.post("/api/stylist/analyze", data={"store_slug": "sample-store"}, files=f(b"hello world"))
    assert r.status_code == 400 and r.json()["error"]["code"] == "not_an_image"
    r = client.post("/api/stylist/analyze", data={"store_slug": "sample-store"}, files=f(img_bytes()))
    assert r.status_code == 400 and r.json()["error"]["code"] == "image_blank"
    r = client.post("/api/stylist/analyze", data={"store_slug": "sample-store"}, files=f(img_bytes(size=(100, 100), blocks=[(0, 0, 50, 100, (0, 0, 0))])))
    assert r.json()["error"]["code"] == "image_too_small"
    r = client.post("/api/stylist/analyze", data={"store_slug": "nope"}, files=f(OUTFIT))
    assert r.status_code == 404 and r.json()["error"]["code"] == "store_not_found"
    r = client.post("/api/stylist/analyze", data={"store_slug": "sample-store"}, files=f(b"0" * (9 * 1024 * 1024)))
    assert r.status_code == 413
    r = client.post("/api/stylist/analyze", data={"store_slug": "sample-store"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"
    assert client.get("/api/nothing-here").status_code == 404


def test_customer_photo_only_saved_with_consent(client):
    cdir = Path(os.environ["UPLOADS_DIR"]) / "customer"
    before = len(list(cdir.glob("*.jpg"))) if cdir.exists() else 0
    r = client.post("/api/stylist/analyze", data={"store_slug": "sample-store"}, files={"image": ("o.png", OUTFIT, "image/png")}).json()
    assert r["image_saved"] is False and len(list(cdir.glob("*.jpg"))) == before
    r = client.post("/api/stylist/analyze", data={"store_slug": "sample-store", "consent_store_image": "true"}, files={"image": ("o.png", OUTFIT, "image/png")}).json()
    assert r["image_saved"] is True and len(list(cdir.glob("*.jpg"))) == before + 1
    tok = client.post("/api/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD}).json()["access_token"]
    assert client.get(f"/api/owner/sessions/{r['session_id']}/image", headers=auth(tok)).status_code == 200
    ta = client.post("/api/auth/login", json={"email": "a@example.com", "password": PW}).json()["access_token"]
    assert client.get(f"/api/owner/sessions/{r['session_id']}/image", headers=auth(ta)).status_code == 404  # other store
    assert client.get("/uploads/customer/x.jpg").status_code == 404  # never served publicly


def test_rate_limit_blocks_login_flooding(client):
    codes = [client.post("/api/auth/login", json={"email": "a@example.com", "password": "bad"}).status_code for _ in range(32)]
    assert 429 in codes and codes[0] == 401
