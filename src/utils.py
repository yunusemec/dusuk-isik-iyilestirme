"""Ortak yardımcılar: yol çözme, config okuma, zaman damgası, donanım bilgisi."""
from __future__ import annotations

import os
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import yaml

# Depo kökü (src/ klasörünün bir üstü). Göreli yollar buna göre çözülür; böylece
# betikler hangi klasörden çalıştırılırsa çalıştırılsın (yerel ya da Colab) aynı davranır.
REPO_ROOT = Path(__file__).resolve().parents[1]


def setup_console() -> None:
    """Konsol çıktısını UTF-8'e ayarlar (Windows'ta Türkçe karakterler hata vermesin)."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def resolve(path: str | Path) -> Path:
    """Göreli yolu depo köküne göre mutlak yola çevirir; mutlak yolu olduğu gibi bırakır."""
    p = Path(path)
    return p if p.is_absolute() else REPO_ROOT / p


def load_config(path: str | Path) -> dict:
    """YAML config dosyasını sözlük olarak okur."""
    with open(resolve(path), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def timestamp() -> str:
    """Çalıştırma klasörleri için tarih-saat damgası, ör. 20261023-223015."""
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _cpu_name() -> str:
    """İşlemci model adını işletim sistemine göre okur; okunamazsa genel bilgiyi döndürür."""
    try:
        if sys.platform == "win32":
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                 r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        if sys.platform.startswith("linux"):
            for line in Path("/proc/cpuinfo").read_text().splitlines():
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
        if sys.platform == "darwin":
            return subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    except Exception:
        pass
    return platform.processor() or "bilinmiyor"


def _ram_gb() -> float | None:
    """Toplam fiziksel bellek (GB); okunamazsa None."""
    try:
        if sys.platform == "win32":
            import ctypes

            class MemStatus(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            stat = MemStatus()
            stat.dwLength = ctypes.sizeof(MemStatus)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return round(stat.ullTotalPhys / 1024**3, 1)
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024**3, 1)
    except Exception:
        return None


def _git_commit() -> str | None:
    """Kodun hangi sürümüyle çalışıldığını kaydetmek için git commit kimliği (+ kirli işareti).

    Kirlilik K-35'teki gibi yalnızca src/, scripts/, configs/ altında bakılır (figures/ hariç).
    """
    try:
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT,
                                         text=True, stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain", "--", "src", "scripts", "configs"],
                                        cwd=REPO_ROOT,
                                        text=True, stderr=subprocess.DEVNULL).strip()
        return commit + ("-dirty" if dirty else "")
    except Exception:
        return None


def power_state() -> dict:
    """Güç durumu (K-22): şarjda mı, pil yüzdesi, etkin güç planı. Okunamayan alan None."""
    state = {"on_ac": None, "battery_pct": None, "power_plan": None}
    try:
        if sys.platform == "win32":
            import ctypes

            class PowerStatus(ctypes.Structure):
                _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                            ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                            ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]

            ps = PowerStatus()
            ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(ps))
            state["on_ac"] = ps.ACLineStatus == 1
            state["battery_pct"] = None if ps.BatteryLifePercent == 255 else int(ps.BatteryLifePercent)
            out = subprocess.check_output(["powercfg", "/getactivescheme"], text=True, errors="replace")
            state["power_plan"] = out.split("(")[-1].strip().rstrip(")") if "(" in out else out.strip()
    except Exception:
        pass
    return state


def hardware_info() -> dict:
    """Süre ölçümleriyle birlikte kaydedilecek donanım ve yazılım bilgisi."""
    import cv2
    import numpy as np
    import skimage

    return {
        "cpu": _cpu_name(),
        "logical_cores": os.cpu_count(),
        "ram_gb": _ram_gb(),
        "os": platform.platform(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "opencv": cv2.__version__,
        "opencv_threads": cv2.getNumThreads(),
        "scikit_image": skimage.__version__,
        "git_commit": _git_commit(),
        **_torch_info(),
    }


def _torch_info() -> dict:
    """PyTorch kuruluysa sürümü ve CPU iş parçacığı sayısı (K-22); değilse boş."""
    try:
        import torch
    except ImportError:
        return {}
    return {"torch": torch.__version__, "torch_threads": torch.get_num_threads()}
