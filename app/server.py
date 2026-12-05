"""Etkileşimli tanıtım arayüzü (K-51): düşük ışıklı bir imge yükle, yöntemleri yan yana gör.

Çalıştırma (depo kökünden):
    python app/server.py            # http://127.0.0.1:8000
    python app/server.py --port 8080 --host 0.0.0.0

Arayüz deneylerin yerine geçmez: parametreler configs/ altındaki, our485'te seçilmiş
değerlerdir (yeniden ayarlanmaz), süreler tek bir ısınma + 3 tekrarın medyanıdır ve
"yaklaşık" diye gösterilir. Rapordaki sayıların kaynağı scripts/evaluate.py'dir (K-22).

Uç noktalar:
    GET  /                       arayüz (app/static/index.html)
    GET  /api/methods            yöntem listesi ve parametreleri
    GET  /api/samples            eval15 örnek imgelerinin adları
    GET  /api/sample/{ad}/{low|high}
    POST /api/enhance            form: image | sample, reference?, methods, space, filter, niqe, stream?
                                 (stream=1: NDJSON olay akışı, sonuçlar geldikçe)
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from starlette.applications import Starlette  # noqa: E402
from starlette.requests import Request  # noqa: E402
from starlette.responses import FileResponse, JSONResponse, Response, StreamingResponse  # noqa: E402
from starlette.routing import Mount, Route  # noqa: E402
from starlette.staticfiles import StaticFiles  # noqa: E402

from src.data import list_pairs, read_image  # noqa: E402
from src.methods import build_enhancer  # noqa: E402
from src.methods.luminance import luminance_channel  # noqa: E402
from src.metrics import psnr, ssim  # noqa: E402
from src.postfilter import describe as describe_filter  # noqa: E402
from src.utils import load_config, resolve  # noqa: E402

STATIC = Path(__file__).parent / "static"
MAX_SIDE = 1024        # büyük yüklemeler küçültülür: parametreler 600x400 LOL için seçildi
REPEATS = 3            # arayüzde süre: 1 ısınma + 3 tekrarın medyanı (rapordaki 10 değil)

# Arayüzde gösterilen yöntemler: (anahtar, etiket, ana config, kısa açıklama)
METHODS = [
    ("gamma", "Gama", "gamma", "Parlaklığı üstel bir eğriyle açar; karanlık tonlar en çok yükselir."),
    ("he", "HE", "he", "Histogramı bütün aralığa yayar; karşıtlık güçlü, gürültü de artar."),
    ("clahe", "CLAHE", "clahe", "Kırpmalı histogram eşitleme; aşırı yükseltmeyi sınırlar."),
    ("ssr", "SSR", "ssr", "Tek ölçekli Retinex: aydınlanmayı Gauss çevreyle kestirip çıkarır."),
    ("msr", "MSR", "msr", "Çok ölçekli Retinex: üç ölçeğin ortalaması."),
    ("zero_dce", "Zero-DCE", "zero_dce", "Derin ağ, piksel başına ışık eğrisi kestirir (hazır ağırlık)."),
    ("zero_dce_retrain", "Zero-DCE (our485)", "zero_dce_retrain", "Aynı ağ, our485 üzerinde yeniden eğitilmiş."),
]
CLASSIC = {"gamma", "he", "clahe", "ssr", "msr"}


def _init_worker() -> None:
    """Tek işçi iş parçacığını hazırlar. torch.set_flush_denormal iş parçacığına özgü bir CPU
    bayrağıdır (K-50): model hangi iş parçacığında yüklendiyse çıkarım da orada yapılmalı, yoksa
    Zero-DCE 30 kat yavaşlar. Bu yüzden bütün istekler aynı tek iş parçacığında, sırayla çalışır."""
    try:
        import torch
        torch.set_flush_denormal(True)
    except ImportError:
        pass


WORKER = ThreadPoolExecutor(max_workers=1, initializer=_init_worker)


def config_for(key: str, base: str, space: str, filtered: bool) -> dict:
    """Seçime uyan config'i okur: süzgeçli -> configs/filtered, YCbCr -> configs/ycbcr."""
    if filtered:
        path = REPO_ROOT / "configs" / "filtered" / f"{base}.yaml"
    elif space == "ycbcr" and key in CLASSIC:
        path = REPO_ROOT / "configs" / "ycbcr" / f"{base}.yaml"
    else:
        path = REPO_ROOT / "configs" / f"{base}.yaml"
    cfg = load_config(path)
    params = dict(cfg.get("params") or {})
    if filtered and space == "ycbcr" and key in CLASSIC:
        # Süzgeçli YCbCr config'i yok: YCbCr parametreleri + seçilmiş HSV süzgeci (yaklaşık).
        params = dict(load_config(REPO_ROOT / "configs" / "ycbcr" / f"{base}.yaml")["params"])
    return {"params": params, "postfilter": cfg.get("postfilter")}


def param_text(params: dict) -> str:
    """Kart altında gösterilecek kısa parametre metni."""
    skip = {"color_space", "weights", "device", "low_pct", "high_pct"}
    parts = [f"{k} = {v}" for k, v in params.items() if k not in skip]
    if "weights" in params:
        parts.append(Path(params["weights"]).name)
    return ", ".join(parts) or "parametresiz"


def encode(img_bgr: np.ndarray, quality: int = 92) -> str:
    """BGR imgeyi tarayıcıya data URL olarak verir (JPEG; PNG 600x400'de ~5 kat büyük)."""
    ok, buf = cv2.imencode(".jpg", img_bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()


def decode(data: bytes) -> np.ndarray:
    """Yüklenen dosyayı uint8 BGR imgeye çevirir."""
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Dosya imge olarak okunamadı (PNG/JPEG/BMP bekleniyor).")
    return img


def fit(img: np.ndarray) -> tuple[np.ndarray, bool]:
    """Uzun kenarı MAX_SIDE'ı aşan imgeyi orantılı küçültür (INTER_AREA)."""
    h, w = img.shape[:2]
    s = MAX_SIDE / max(h, w)
    if s >= 1:
        return img, False
    return cv2.resize(img, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA), True


def histogram(img: np.ndarray, space: str) -> list[int]:
    """Parlaklık kanalının 256 kutulu histogramı (Ders 3)."""
    return np.bincount(luminance_channel(img, space).ravel(), minlength=256).tolist()


def timed(fn, img) -> tuple[np.ndarray, float]:
    """1 ısınma + REPEATS tekrar; çıktı ve medyan süre (ms)."""
    out = fn(img)
    ts = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        fn(img)
        ts.append((time.perf_counter() - t0) * 1000)
    return out, statistics.median(ts)


def niqe_score(img: np.ndarray) -> float | None:
    """NIQE (pyiqa kurulu değilse None)."""
    try:
        from src.niqe import niqe
        return niqe(img)
    except Exception:  # pyiqa yoksa arayüz yine çalışsın
        return None


def eval_pairs():
    """eval15 eşleri (veri yoksa boş liste)."""
    try:
        return {p.name: p for p in list_pairs(load_config("configs/data.yaml")["root"], "eval15")}
    except (FileNotFoundError, ValueError):
        return {}


# ---------------------------------------------------------------- uç noktalar

async def index(_: Request):
    return FileResponse(STATIC / "index.html")


async def methods(_: Request):
    out = []
    for key, label, base, desc in METHODS:
        cfg = config_for(key, base, "hsv", False)
        out.append({"key": key, "label": label, "description": desc,
                    "params": param_text(cfg["params"]), "classic": key in CLASSIC})
    return JSONResponse(out)


async def samples(_: Request):
    return JSONResponse(list(eval_pairs()))


async def sample(request: Request):
    pair = eval_pairs().get(request.path_params["name"])
    kind = request.path_params["kind"]
    if pair is None or kind not in ("low", "high"):
        return Response(status_code=404)
    return FileResponse(pair.low_path if kind == "low" else pair.high_path)


def iter_run(low, ref, keys, space, filtered, want_niqe):
    """Seçilen yöntemleri sırayla çalıştırır; her adımda bir olay sözlüğü üretir.

    Olaylar: {"type": "input"}, her yöntem için {"type": "result"}, varsa {"type": "reference"}.
    Arayüz bunları akış (NDJSON) olarak alıp kartları sonuç geldikçe çizer.
    """
    base = {"type": "input", "image": encode(low), "hist": histogram(low, space),
            "pending": [k for k, *_ in METHODS if k in keys]}
    if ref is not None:
        base["psnr"], base["ssim"] = psnr(low, ref), ssim(low, ref)
    if want_niqe:
        base["niqe"] = niqe_score(low)
    yield base
    for key, label, cfg_name, _ in METHODS:
        if key not in keys:
            continue
        cfg = config_for(key, cfg_name, space, filtered)
        fn = build_enhancer("zero_dce" if key.startswith("zero_dce") else key, cfg["params"], cfg["postfilter"])
        out, ms = timed(fn, low)
        r = {"type": "result", "key": key, "label": label, "image": encode(out), "time_ms": ms,
             "params": param_text(cfg["params"]), "filter": describe_filter(cfg["postfilter"]),
             "space": cfg["params"].get("color_space", "RGB").upper(), "hist": histogram(out, space)}
        if ref is not None:
            r["psnr"], r["ssim"] = psnr(out, ref), ssim(out, ref)
        if want_niqe:
            r["niqe"] = niqe_score(out)
        yield r
    if ref is not None:
        rr = {"type": "reference", "image": encode(ref), "hist": histogram(ref, space)}
        if want_niqe:
            rr["niqe"] = niqe_score(ref)
        yield rr


def run_all(low, ref, keys, space, filtered, want_niqe) -> dict:
    """Bütün olayları tek bir JSON yanıtında toplar (akışsız istemciler ve testler için)."""
    out = {"results": []}
    for ev in iter_run(low, ref, keys, space, filtered, want_niqe):
        kind = ev.pop("type")
        if kind == "result":
            out["results"].append(ev)
        else:
            out[kind] = ev
    return out


async def enhance(request: Request):
    form = await request.form()
    try:
        name = form.get("sample")
        if name:
            pair = eval_pairs().get(name)
            if pair is None:
                raise ValueError(f"Örnek bulunamadı: {name}")
            low, ref = read_image(pair.low_path), read_image(pair.high_path)
        else:
            up = form.get("image")
            if up is None:
                raise ValueError("Bir imge yükleyin ya da örnek seçin.")
            low = decode(await up.read())
            r = form.get("reference")
            ref = decode(await r.read()) if r is not None and getattr(r, "filename", "") else None
        low, resized = fit(low)
        if ref is not None:
            ref = cv2.resize(ref, (low.shape[1], low.shape[0]), interpolation=cv2.INTER_AREA) \
                if ref.shape[:2] != low.shape[:2] else ref
        keys = set(str(form.get("methods", "")).split(",")) - {""}
        if not keys:
            raise ValueError("En az bir yöntem seçin.")
        space = "ycbcr" if form.get("space") == "ycbcr" else "hsv"
        filtered = form.get("filter") == "1"
        want_niqe = form.get("niqe") == "1"
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)

    meta = {"size": [int(low.shape[1]), int(low.shape[0])], "resized": resized,
            "space": space.upper(), "filtered": filtered, "sample": name or None}
    loop = asyncio.get_running_loop()
    if form.get("stream") != "1":
        data = await loop.run_in_executor(WORKER, run_all, low, ref, keys, space, filtered, want_niqe)
        return JSONResponse({**data, **meta})

    # Akış: işçi iş parçacığı olayları kuyruğa koyar, yanıt her olayı bir JSON satırı olarak yollar.
    queue: asyncio.Queue = asyncio.Queue()

    def produce():
        try:
            for ev in iter_run(low, ref, keys, space, filtered, want_niqe):
                loop.call_soon_threadsafe(queue.put_nowait, ev)
        except Exception as e:  # hata da bir olay olarak arayüze gitsin
            loop.call_soon_threadsafe(queue.put_nowait, {"type": "error", "error": str(e)})
        loop.call_soon_threadsafe(queue.put_nowait, None)

    WORKER.submit(produce)

    async def lines():
        yield json.dumps({"type": "meta", **meta}) + "\n"
        while (ev := await queue.get()) is not None:
            yield json.dumps(ev) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")


app = Starlette(routes=[
    Route("/", index),
    Route("/api/methods", methods),
    Route("/api/samples", samples),
    Route("/api/sample/{name}/{kind}", sample),
    Route("/api/enhance", enhance, methods=["POST"]),
    Mount("/static", StaticFiles(directory=STATIC), name="static"),
])


def main() -> None:
    import uvicorn
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    # İlk isteği hızlandırmak için torch, Zero-DCE ağırlıkları ve NIQE modeli arka planda yüklenir.
    dummy = np.full((64, 96, 3), 20, np.uint8)
    WORKER.submit(run_all, dummy, None, {k for k, *_ in METHODS}, "hsv", False, True)
    print(f"Arayüz: http://{args.host}:{args.port}  (modeller arka planda yükleniyor)")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
