"""
Windows Görev Çubuğu Uygulama Kimliği ve İkon Yardımcısı.
Uygulama açıldığında görev çubuğunda pythonw.exe yerine uygulamanın
kendi masaüstü ikonunun görünmesini sağlar.
"""

import os
import ctypes
from pathlib import Path
from typing import Optional


def set_app_user_model_id(app_id: str = "YouTubeAnalizPro.SaaS.V4") -> bool:
    """Windows üzerinde süreç için özel AppUserModelID atar."""
    if os.name != "nt":
        return False
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        return True
    except Exception:
        return False


def get_desktop_icon_path(base_dir: Path) -> Optional[str]:
    """Varsa uygulamanın multi-size masaüstü ikonunun tam yolunu döndürür."""
    try:
        icon_file = Path(base_dir) / "assets" / "analiz_pro_desktop.ico"
        if icon_file.exists():
            return str(icon_file)
    except Exception:
        pass
    return None
