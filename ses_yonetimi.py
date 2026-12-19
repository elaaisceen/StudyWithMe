# =============================================================================
# ses_yonetimi.py – StudyWithMe
# Kullanıcı kendi ses dosyasını seçebilir (filedialog) VEYA
# sistem tarafından üretilen hazır seslerden birini kullanabilir.
# Windows: winsound | Diğer: simprint (UI donmaz, thread'li)
# =============================================================================

import os
import math
import struct
import wave
import random
import threading

try:
    import winsound
    WINSOUND_MEVCUT = True
except ImportError:
    WINSOUND_MEVCUT = False

from yollar import yazilabilir_yol
ASSETS_KLASOR = os.path.join(os.path.dirname(__file__), "assets")


# ---------------------------------------------------------------------------
# .wav Üretici – struct + wave
# ---------------------------------------------------------------------------

def _sinusoidal_yaz(dosya_yolu: str, frekans: float = 440.0,
                     sure_sn: float = 2.0, hz: int = 22050, vol: float = 0.3):
    ornekler = int(hz * sure_sn)
    with wave.open(dosya_yolu, 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(hz)
        veri = []
        for i in range(ornekler):
            t = i / hz
            deger = (
                math.sin(2 * math.pi * frekans * t) * 0.6 +
                math.sin(2 * math.pi * frekans * 2 * t) * 0.3 +
                math.sin(2 * math.pi * frekans * 3 * t) * 0.1
            )
            o = int(deger * vol * 32767)
            o = max(-32768, min(32767, o))
            veri.append(struct.pack('<h', o))
        wav.writeframes(b''.join(veri))


def _beyaz_gurultu_yaz(dosya_yolu: str, sure_sn: float = 4.0,
                        hz: int = 22050, vol: float = 0.1):
    ornekler = int(hz * sure_sn)
    with wave.open(dosya_yolu, 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(hz)
        veri = []
        for _ in range(ornekler):
            o = int(random.uniform(-1.0, 1.0) * vol * 32767)
            o = max(-32768, min(32767, o))
            veri.append(struct.pack('<h', o))
        wav.writeframes(b''.join(veri))


def _cok_tonlu_yaz(dosya_yolu: str, frekanslar: list,
                    sure_sn: float = 4.0, hz: int = 22050, vol: float = 0.2):
    ornekler = int(hz * sure_sn)
    n = len(frekanslar)
    with wave.open(dosya_yolu, 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(hz)
        veri = []
        for i in range(ornekler):
            t = i / hz
            zarf = 1.0
            if i < hz * 0.1:
                zarf = i / (hz * 0.1)
            elif i > ornekler - hz * 0.1:
                zarf = (ornekler - i) / (hz * 0.1)
            toplam = sum(math.sin(2 * math.pi * f * t) for f in frekanslar) / n
            o = int(toplam * zarf * vol * 32767)
            o = max(-32768, min(32767, o))
            veri.append(struct.pack('<h', o))
        wav.writeframes(b''.join(veri))


def ses_varliklari_hazirla():
    """İlk çalıştırmada hazır .wav dosyalarını üretir."""
    os.makedirs(ASSETS_KLASOR, exist_ok=True)
    tanimlar = {
        "orman.wav":    lambda p: _cok_tonlu_yaz(p, [523, 659, 784, 1046], sure_sn=4.0),
        "yagmur.wav":   lambda p: _beyaz_gurultu_yaz(p, sure_sn=4.0, vol=0.08),
        "beyaz.wav":    lambda p: _beyaz_gurultu_yaz(p, sure_sn=4.0, vol=0.12),
        "frekans.wav":  lambda p: _sinusoidal_yaz(p, frekans=432.0, sure_sn=4.0),
        "bitis.wav":    lambda p: _sinusoidal_yaz(p, frekans=880.0, sure_sn=0.5, vol=0.4),
        "bildirim.wav": lambda p: _sinusoidal_yaz(p, frekans=1200.0, sure_sn=0.4, vol=0.5),
    }
    for ad, uretici in tanimlar.items():
        yol = os.path.join(ASSETS_KLASOR, ad)
        if not os.path.exists(yol):
            try:
                uretici(yol)
                print(f"[SesYönetimi] {ad} oluşturuldu.")
            except Exception as hata:
                print(f"[SesYönetimi] {ad} hata: {hata}")


# ---------------------------------------------------------------------------
# SesYoneticisi
# ---------------------------------------------------------------------------

class SesYoneticisi:
    """
    Profil seçimi: hazır sesler veya kullanıcının seçtiği özel dosya.
    Kullanıcı tkinter.filedialog ile istediği .wav/.mp3 dosyasını ekleyebilir.
    """

    def __init__(self):
        self.aktif_profil   = "Sessizlik"
        self.ozel_dosya_yolu: str = None   # kullanıcının seçtiği dosya
        self._durdur_flag   = threading.Event()
        self._thread        = None
        self._dongu_calma   = False

    # -- Profil & özel dosya ----------------------------------------------

    def profil_sec(self, profil_adi: str):
        self.durdur()
        self.aktif_profil = profil_adi

    def ozel_dosya_sec(self) -> str | None:
        """
        tkinter.filedialog ile kullanıcıdan ses dosyası seçtirir.
        Seçilen yolu hem saklar hem döndürür.
        """
        try:
            from tkinter import filedialog
            yol = filedialog.askopenfilename(
                title="Ses dosyası seç",
                filetypes=[("Ses Dosyaları", "*.wav *.mp3 *.ogg *.flac"),
                           ("Tüm Dosyalar", "*.*")],
            )
            if yol:
                self.ozel_dosya_yolu = yol
                self.aktif_profil    = "Özel Ses..."
                return yol
        except Exception as hata:
            print(f"[SesYönetimi] Dosya seç hatası: {hata}")
        return None

    def _aktif_dosya_yolu(self) -> str | None:
        """Çalınacak .wav yolunu belirle."""
        from asistan_mantik import SES_PROFILLERI
        if self.aktif_profil == "Özel Ses...":
            return self.ozel_dosya_yolu
        if self.aktif_profil == "Sessizlik":
            return None
        profil = SES_PROFILLERI.get(self.aktif_profil, {})
        dosya_adi = profil.get("dosya")
        if dosya_adi:
            return os.path.join(ASSETS_KLASOR, dosya_adi)
        return None

    # -- Çalma ------------------------------------------------------------

    def cal(self, dongu: bool = True):
        yol = self._aktif_dosya_yolu()
        if not yol or not os.path.exists(yol):
            return
        self._durdur_flag.clear()
        self._dongu_calma = dongu
        self._thread = threading.Thread(
            target=self._calma_dongusu, args=(yol,), daemon=True
        )
        self._thread.start()

    def _calma_dongusu(self, dosya_yolu: str):
        import time as _t
        while not self._durdur_flag.is_set():
            try:
                if WINSOUND_MEVCUT and dosya_yolu.endswith(".wav"):
                    winsound.PlaySound(dosya_yolu, winsound.SND_FILENAME)
                else:
                    # Windows dışı: 2 sn bekle (simüle)
                    self._durdur_flag.wait(2.0)
            except Exception as hata:
                print(f"[SesYönetimi] Çalma: {hata}")
                break
            if not self._dongu_calma:
                break

    def durdur(self):
        self._durdur_flag.set()
        if WINSOUND_MEVCUT:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

    def efekt_cal(self, efekt_adi: str):
        """Tek seferlik bildirim/bitiş sesi."""
        yol = os.path.join(ASSETS_KLASOR, efekt_adi)
        if not os.path.exists(yol):
            return
        def _cal():
            try:
                if WINSOUND_MEVCUT:
                    winsound.PlaySound(yol, winsound.SND_FILENAME)
            except Exception:
                pass
        threading.Thread(target=_cal, daemon=True).start()

    @property
    def calıyor(self) -> bool:
        return self._thread is not None and self._thread.is_alive()
