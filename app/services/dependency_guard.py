"""
YouTube Analiz Pro — Otomatik Bağımlılık Güncelleme & Self-Healing Modülü.
Dış servislere (YouTube, yt-dlp, transcript API) bağlı paketleri açılışı
yavaşlatmadan arka planda en fazla 24 saatte bir güvenli şekilde günceller.
"""

import os
import sys
import time
import logging
import threading
import subprocess
from pathlib import Path
from typing import Optional

logger = logging.getLogger("yt_analiz")

# Dış API/servis değişikliklerinden doğrudan etkilenen paketler
AUTO_UPGRADE_PACKAGES = [
    "yt-dlp>=2026.10.26,<2028.0.0",
    "youtube-transcript-api>=0.6.2,<2.0.0",
    "requests>=2.33.1,<3.0.0",
]

_UPGRADE_INTERVAL_SECONDS = 86400  # 24 saat


def invalidate_upgrade_stamp(base_dir: Optional[Path] = None) -> None:
    """Dış servis hatası alındığında bir sonraki açılışta güncellemeyi hemen tetikler."""
    if base_dir is None:
        base_dir = Path(__file__).resolve().parents[2]
    stamp_file = Path(base_dir) / "logs" / ".dep_upgrade_stamp"
    try:
        if stamp_file.exists():
            stamp_file.unlink()
            logger.info("Bağımlılık güncelleme damgası sıfırlandı; sonraki açılışta kontrol edilecek.")
    except Exception as e:
        logger.debug(f"Güncelleme damgası silinemedi: {e}")


def schedule_background_upgrades(base_dir: Path) -> None:
    """
    Dış servis paketlerini en fazla 24 saatte bir arka planda sessizce günceller.
    Açılış süresini kesinlikle bloklamaz.
    """
    logs_dir = Path(base_dir) / "logs"
    stamp_file = logs_dir / ".dep_upgrade_stamp"

    try:
        if stamp_file.exists():
            last_check = stamp_file.stat().st_mtime
            if (time.time() - last_check) < _UPGRADE_INTERVAL_SECONDS:
                return
    except Exception:
        pass

    def _worker() -> None:
        try:
            logs_dir.mkdir(parents=True, exist_ok=True)
            stamp_file.write_text(str(int(time.time())), encoding="utf-8")

            cmd = [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--upgrade",
                "--quiet",
                "--no-input",
                "--disable-pip-version-check",
            ] + AUTO_UPGRADE_PACKAGES

            proc = subprocess.run(
                cmd,
                cwd=str(base_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                timeout=120,
            )
            if proc.returncode == 0:
                logger.info("Arka plan paket güncelleme kontrolü başarıyla tamamlandı.")
            else:
                logger.warning(
                    f"Arka plan paket güncellemesi tamamlanamadı (kod={proc.returncode}): {proc.stderr.strip()}"
                )
        except Exception as e:
            logger.debug(f"Arka plan paket güncelleme kontrolü başarısız (önemsiz): {e}")

    threading.Thread(target=_worker, daemon=True).start()
