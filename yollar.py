# =============================================================================
# yollar.py – StudyWithMe
# Klasör yollarını tek yerden yönetir. Hem "python main.py" ile çalışırken
# hem de PyInstaller ile üretilen .exe içinden çalışırken doğru yolu verir.
# =============================================================================

import os
import sys


def kaynak_yolu(*parca) -> str:
    """Uygulamayla birlikte paketlenen, SADECE OKUNAN dosyalar (tema videoları)."""
    # .exe çalışırken PyInstaller dosyaları geçici bir klasöre açar: sys._MEIPASS
    taban = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(taban, *parca)


def yazilabilir_yol(*parca) -> str:
    """Çalışırken YAZILAN dosyalar (ayarlar, notlar, geçmiş, üretilen .wav)."""
    if getattr(sys, "frozen", False):
        # .exe: geçici klasör her kapanışta silinir, bu yüzden kalıcı AppData kullan
        taban = os.path.join(
            os.environ.get("APPDATA", os.path.expanduser("~")), "StudyWithMe"
        )
    else:
        # Normal çalıştırma: proje klasörü (eski davranış aynen korunur)
        taban = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(taban, exist_ok=True)
    return os.path.join(taban, *parca)
