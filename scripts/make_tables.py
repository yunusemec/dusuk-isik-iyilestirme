"""Nihai eval15 çalıştırmasından rapor tablolarını üretir (K-23, K-38).

Kullanım:
    python scripts/make_tables.py <tarih-saat>

results/<tarih-saat>_*/summary.json dosyalarını okur; run_name'e göre üç tablo yazar:
    ana tablo        süzgeçsiz, HSV-V (identity ilk satır, referans NIQE son satır)
    süzgeçli tablo   run_name '_filtered' ile biten çalıştırmalar
    YCbCr tablosu    run_name '_ycbcr' ile biten çalıştırmalar
Çıktı: figures/tables/<ad>.md ve .csv; ayrıca güç durumu ve git temizliği denetlenir (K-22, K-35).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.utils import load_config, resolve, setup_console  # noqa: E402

ORDER = ["identity", "gamma", "he", "clahe", "ssr", "msr", "zero_dce", "zero_dce_retrain"]
PARAM_FMT = {"gamma": "γ = {gamma}", "clahe": "clip = {clip_limit}, karo {tile_grid}×{tile_grid}",
             "ssr": "σ = {sigma}", "msr": "σ = 15, 80, 250"}


def load(ts: str) -> dict[str, dict]:
    """Zaman damgasına ait bütün summary.json'ları run_name -> özet olarak yükler."""
    out = {}
    for d in sorted(resolve("results").glob(f"{ts}_*")):
        f = d / "summary.json"
        if f.exists():
            s = json.loads(f.read_text(encoding="utf-8"))
            out[s.get("run_name", s["method"]) if "reference" not in d.name else "reference"] = s
    return out


def check(summaries: dict) -> list[str]:
    """K-22 ve K-35 denetimi: şarj, temiz git ağacı."""
    problems = []
    for name, s in summaries.items():
        hw, pw = s.get("hardware", {}), s.get("power", {})
        if name != "reference":
            if not hw.get("git_commit") or hw["git_commit"].endswith("-dirty"):
                problems.append(f"{name}: git ağacı temiz değil ({hw.get('git_commit')}) — K-35")
            if pw.get("on_ac") is not True:
                problems.append(f"{name}: şarjda değil — K-22")
    return problems


def fmt(s: dict, k: str, digits: int) -> str:
    """'ortalama ± std' biçimi."""
    if k not in s["mean"]:
        return "–"
    return f"{s['mean'][k]:.{digits}f} ± {s['std'][k]:.{digits}f}"


def row(name: str, s: dict, labels: dict) -> list[str]:
    """Bir tablo satırı."""
    base = name.replace("_filtered", "").replace("_ycbcr", "")
    params = PARAM_FMT.get(s["method"], "–").format(**s["params"]) if s["method"] in PARAM_FMT else "–"
    if s.get("postfilter", "yok") != "yok":
        params = (params + "; " if params != "–" else "") + s["postfilter"]
    return [labels.get(base, base), params, fmt(s, "psnr", 2), fmt(s, "ssim", 3), fmt(s, "niqe", 2),
            fmt(s, "time_ms", 1)]


def write(name: str, header: list[str], rows: list[list[str]]) -> None:
    """Markdown ve CSV olarak yazar."""
    d = resolve("figures") / "tables"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([header] + rows)
    md = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    (d / f"{name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n## {name}\n" + "\n".join(md))


def main() -> None:
    """Üç tabloyu üretir."""
    setup_console()
    ts = sys.argv[1]
    labels = load_config("configs/figures.yaml")["labels"]
    S = load(ts)
    for p in check(S):
        print("UYARI:", p)
    header = ["Yöntem", "Parametre", "PSNR (dB) ↑", "SSIM ↑", "NIQE ↓", "Süre (ms, CPU) ↓"]
    ref = S.get("reference")
    ref_row = ["Normal ışık (referans)", "–", "–", "–", fmt(ref, "niqe", 2), "–"] if ref else None

    groups = {"tablo_ana": lambda n: n in ORDER,
              "tablo_suzgecli": lambda n: n.endswith("_filtered") or n == "identity",
              "tablo_ycbcr": lambda n: n.endswith("_ycbcr") or n == "identity"}
    for tname, keep in groups.items():
        names = [n for n in S if n != "reference" and keep(n)]
        names.sort(key=lambda n: ORDER.index(n.replace("_filtered", "").replace("_ycbcr", "")))
        if len(names) <= 1:
            continue
        rows = [row(n, S[n], labels) for n in names] + ([ref_row] if ref_row else [])
        write(tname, header, rows)


if __name__ == "__main__":
    main()
