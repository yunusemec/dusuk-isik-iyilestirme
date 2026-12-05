"""Arayüz arka ucu (app/server.py) duman testi: torch gerektirmeyen yöntemlerle."""
import cv2
import numpy as np
from starlette.testclient import TestClient

from app.server import app


def _png(img):
    return cv2.imencode(".png", img)[1].tobytes()


def test_methods_list():
    with TestClient(app) as c:
        keys = [m["key"] for m in c.get("/api/methods").json()]
    assert keys[:5] == ["gamma", "he", "clahe", "ssr", "msr"]


def test_enhance_upload_with_reference():
    rng = np.random.default_rng(0)
    low = rng.integers(0, 40, (60, 90, 3), dtype=np.uint8)
    ref = np.clip(low.astype(int) * 4, 0, 255).astype(np.uint8)
    with TestClient(app) as c:
        r = c.post("/api/enhance", data={"methods": "gamma,he", "space": "hsv", "filter": "0", "niqe": "0"},
                   files={"image": ("low.png", _png(low)), "reference": ("ref.png", _png(ref))})
    assert r.status_code == 200, r.text
    d = r.json()
    assert [x["key"] for x in d["results"]] == ["gamma", "he"]
    assert all(x["psnr"] > d["input"]["psnr"] for x in d["results"])
    assert len(d["results"][0]["hist"]) == 256


def test_enhance_requires_image():
    with TestClient(app) as c:
        r = c.post("/api/enhance", data={"methods": "gamma"})
    assert r.status_code == 400


def test_enhance_stream_events():
    import json
    low = np.full((40, 60, 3), 15, np.uint8)
    with TestClient(app) as c:
        r = c.post("/api/enhance", data={"methods": "gamma,clahe", "niqe": "0", "stream": "1"},
                   files={"image": ("low.png", _png(low))})
    types = [json.loads(line)["type"] for line in r.text.splitlines()]
    assert types == ["meta", "input", "result", "result"]
