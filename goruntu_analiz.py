# =============================================================================
# goruntu_analiz.py – StudyWithMe
# Gerçek webcam (cv2.VideoCapture(0)), telefon tespiti ile uyarı,
# ASCII önizleme matrisi, otomatik test medya üretici
#
# UYARI MANTIĞI:
#   - Yüz görünüyor + telefon YOK  → normal, odaklı
#   - Yüz görünüyor + telefon VAR  → UYARI (telefonu bırak!)
#   - Yüz uzun süre görünmüyor     → uyarı (telefona bakıyor olabilir)
#
# Telefon tespiti:
#   1. YOLOv8 nano (ultralytics kuruluysa) – yüksek doğruluk
#   2. OpenCV kontur bazlı – fallback, daha az doğru
# =============================================================================

import os
import math
import struct
import random
import threading
import time as _time

try:
    import cv2
    import numpy as np
    OPENCV_MEVCUT = True
except ImportError:
    OPENCV_MEVCUT = False

# YOLOv8 – kurulu değilse sessizce atla
try:
    from ultralytics import YOLO as _YOLO
    _yolo_model = _YOLO("yolov8n.pt")   # ilk çalıştırmada ~6 MB indirir
    YOLO_MEVCUT = True
    print("[GörüntüAnaliz] YOLOv8 nano yüklendi – hassas telefon tespiti aktif.")
except Exception:
    _yolo_model  = None
    YOLO_MEVCUT  = False
    print("[GörüntüAnaliz] YOLOv8 bulunamadı – kontur bazlı tespit kullanılacak.")
    print("                Daha iyi tespit için: pip install ultralytics")

# COCO sınıf ID'si: 67 = cell phone
YOLO_TELEFON_ID = 67

from yollar import yazilabilir_yol
ASSETS_KLASOR    = yazilabilir_yol("assets")
ASCII_KARAKTERLER = " .:-=+*#%@"

# Kontur bazlı minimum alan (YOLO yoksa kullanılır)
TELEFON_MIN_ALAN = 800
# Yüz cascade dosyası
_YUZ_CASCADE = None


def _yuz_cascade_yukle():
    global _YUZ_CASCADE
    if _YUZ_CASCADE is not None:
        return _YUZ_CASCADE
    try:
        cascade_yolu = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _YUZ_CASCADE = cv2.CascadeClassifier(cascade_yolu)
        if _YUZ_CASCADE.empty():
            _YUZ_CASCADE = None
    except Exception:
        _YUZ_CASCADE = None
    return _YUZ_CASCADE


# ---------------------------------------------------------------------------
# Varlık Üretici
# ---------------------------------------------------------------------------

def ornek_gorsel_olustur(dosya_yolu: str, genislik: int = 320, yukseklik: int = 240):
    if not OPENCV_MEVCUT:
        return False
    try:
        os.makedirs(os.path.dirname(dosya_yolu), exist_ok=True)
        gorsel = np.zeros((yukseklik, genislik, 3), dtype=np.uint8)
        gorsel[:] = (30, 30, 50)
        mx, my = genislik // 2, yukseklik // 2
        cv2.ellipse(gorsel, (mx, my), (70, 90), 0, 0, 360, (200, 160, 120), -1)
        cv2.circle(gorsel, (mx - 25, my - 20), 12, (255, 255, 255), -1)
        cv2.circle(gorsel, (mx + 25, my - 20), 12, (255, 255, 255), -1)
        cv2.circle(gorsel, (mx - 25, my - 20), 6, (50, 50, 200), -1)
        cv2.circle(gorsel, (mx + 25, my - 20), 6, (50, 50, 200), -1)
        cv2.putText(gorsel, "StudyWithMe - Test", (10, 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 220, 255), 1)
        cv2.imwrite(dosya_yolu, gorsel)
        return True
    except Exception as hata:
        print(f"[GörüntüAnaliz] Görsel oluşturma: {hata}")
        return False


def varliklari_hazirla():
    os.makedirs(ASSETS_KLASOR, exist_ok=True)
    gorsel_yolu = os.path.join(ASSETS_KLASOR, "test_gorsel.jpg")
    if not os.path.exists(gorsel_yolu):
        ornek_gorsel_olustur(gorsel_yolu)


# ---------------------------------------------------------------------------
# Telefon Tespiti
# ---------------------------------------------------------------------------

def telefon_tespit_et(bgr_kare) -> tuple:
    """
    Görüntüde telefon tespiti.

    Önce YOLOv8 nano dener (ultralytics kuruluysa).
    YOLO yoksa OpenCV kontur bazlı fallback kullanır.

    Dönüş: (telefon_var: bool, kutu: (x,y,w,h) veya None, guven: float 0-1)
    """
    if not OPENCV_MEVCUT:
        return False, None, 0.0

    # ── YOLO yolu (tercihli) ────────────────────────────────────────────
    if YOLO_MEVCUT and _yolo_model is not None:
        return _telefon_tespit_yolo(bgr_kare)

    # ── Kontur fallback ─────────────────────────────────────────────────
    return _telefon_tespit_kontur(bgr_kare)


def _telefon_tespit_yolo(bgr_kare) -> tuple:
    """YOLOv8 ile telefon tespiti – COCO sınıf 67: cell phone"""
    try:
        kucuk = cv2.resize(bgr_kare, (320, 240))
        sonuclar = _yolo_model(kucuk, verbose=False, conf=0.35)

        en_iyi_kutu  = None
        en_iyi_guven = 0.0

        for r in sonuclar:
            for kutu in r.boxes:
                sinif_id = int(kutu.cls[0])
                guven    = float(kutu.conf[0])
                if sinif_id == YOLO_TELEFON_ID and guven > en_iyi_guven:
                    x1, y1, x2, y2 = map(int, kutu.xyxy[0])
                    en_iyi_kutu  = (x1, y1, x2 - x1, y2 - y1)
                    en_iyi_guven = guven

        telefon_var = en_iyi_guven >= 0.35
        return telefon_var, en_iyi_kutu, en_iyi_guven

    except Exception as hata:
        print(f"[YOLO] Hata: {hata}")
        return False, None, 0.0


def _telefon_tespit_kontur(bgr_kare) -> tuple:
    """
    OpenCV kontur bazlı telefon tespiti (YOLO yoksa fallback).
    Dikdörtgen oran + alan + parlaklık filtresi.
    """
    try:
        kucuk   = cv2.resize(bgr_kare, (320, 240))
        gri     = cv2.cvtColor(kucuk, cv2.COLOR_BGR2GRAY)
        bulanik = cv2.GaussianBlur(gri, (5, 5), 0)
        kenar   = cv2.Canny(bulanik, 30, 100)
        kernel  = np.ones((3, 3), np.uint8)
        kenar   = cv2.dilate(kenar, kernel, iterations=2)

        konturlar, _ = cv2.findContours(kenar, cv2.RETR_EXTERNAL,
                                        cv2.CHAIN_APPROX_SIMPLE)
        en_iyi_kutu = None
        en_iyi_skor = 0.0

        for k in konturlar:
            alan = cv2.contourArea(k)
            if alan < TELEFON_MIN_ALAN:
                continue

            x, y, w, h = cv2.boundingRect(k)
            oran = max(w, h) / max(min(w, h), 1)

            if 1.3 <= oran <= 4.0:
                cevre    = cv2.arcLength(k, True)
                yaklasik = cv2.approxPolyDP(k, 0.04 * cevre, True)
                koseler  = len(yaklasik)

                if 3 <= koseler <= 8:
                    dikdortgen_p = 1.0 if koseler == 4 else (0.8 if koseler in (3, 5) else 0.6)
                    skor = min(1.0, alan / 8000) * dikdortgen_p
                    if skor > en_iyi_skor:
                        en_iyi_skor = skor
                        en_iyi_kutu = (x, y, w, h)

        if en_iyi_kutu is not None:
            x, y, w, h = en_iyi_kutu
            roi = kucuk[y:y+h, x:x+w]
            if roi.size > 0 and float(np.mean(roi)) < 10:
                en_iyi_skor *= 0.2

        return en_iyi_skor > 0.12, en_iyi_kutu, en_iyi_skor

    except Exception as hata:
        print(f"[KonturTespit] Hata: {hata}")
        return False, None, 0.0


# ---------------------------------------------------------------------------
# Yüz Tespiti
# ---------------------------------------------------------------------------

def yuz_tespit_et(bgr_kare) -> list:
    """
    Haar cascade ile yüz listesi döndürür.
    OpenCV cascade yoksa boş liste.
    Dönüş: [(x, y, w, h), ...]
    """
    if not OPENCV_MEVCUT:
        return []
    try:
        cascade = _yuz_cascade_yukle()
        if cascade is None:
            return []
        kucuk = cv2.resize(bgr_kare, (320, 240))
        gri = cv2.cvtColor(kucuk, cv2.COLOR_BGR2GRAY)
        yuzler = cascade.detectMultiScale(
            gri,
            scaleFactor=1.1,
            minNeighbors=4,
            minSize=(40, 40),
        )
        if len(yuzler) == 0:
            return []
        return [(int(x), int(y), int(w), int(h)) for x, y, w, h in yuzler]
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Kare Analizci – Birleşik Analiz
# ---------------------------------------------------------------------------

class KareAnalizci:
    def __init__(self, hedef_w: int = 320, hedef_h: int = 240):
        self.hedef_w = hedef_w
        self.hedef_h = hedef_h
        # Yanlış alarm azaltmak için ardışık kare sayacı
        self._telefon_ardisik  = 0   # kaç kare üst üste telefon görüldü
        self._TELEFON_ESIGI    = 4   # 4 üst üste kare (~0.4 sn)
        # Yüz kaybolma sayacı: elde telefon tutunca yüz kapanır
        self._yuz_yok_ardisik  = 0
        self._YUZ_YOK_ESIGI    = 20  # ~2 sn yüz yoksa uyar (kamera açılışını atlatır)
        # Isınma: kamera açılınca ilk N kare hiç alarm verme
        self._kare_no          = 0
        self._ISINMA_KARE      = 40  # ~4 saniye ısınma süresi
        self._uyari_turu       = None
        self.son_ascii: list   = []

    def isle(self, bgr_kare) -> dict:
        """
        Dönüş dict:
          telefon_var  : bool   – uyarı tetiklensin mi
          yuzler       : list   – [(x,y,w,h)]
          telefon_kutu : tuple  – (x,y,w,h) veya None
          gorsel_rgb   : ndarray BGR→RGB, üzerine kutular çizilmiş
          ascii        : list[str]
        """
        try:
            kucuk = cv2.resize(bgr_kare, (self.hedef_w, self.hedef_h))
            self._kare_no += 1

            # Yüz tespiti
            yuzler = yuz_tespit_et(kucuk)

            # Telefon tespiti
            tel_var, tel_kutu, tel_skor = telefon_tespit_et(kucuk)

            # --- Isınma süresi: ilk N karede sayaçları sıfırda tut ---
            # Kamera açılınca görüntü stabilize olana kadar alarm verme
            if self._kare_no <= self._ISINMA_KARE:
                self._telefon_ardisik = 0
                self._yuz_yok_ardisik = 0
                # Görsel üret ama uyarısız dön
                gorsel_rgb = cv2.cvtColor(kucuk, cv2.COLOR_BGR2RGB)
                kalan = self._ISINMA_KARE - self._kare_no
                cv2.putText(gorsel_rgb, f"Basliyor... ({kalan})",
                            (4, 14), cv2.FONT_HERSHEY_SIMPLEX,
                            0.45, (180, 180, 60), 1)
                gri = cv2.cvtColor(kucuk, cv2.COLOR_BGR2GRAY)
                self.son_ascii = self._ascii_donustur(gri)
                return {
                    "telefon_var": False, "tel_uyari": False, "yuz_uyari": False,
                    "yuzler": yuzler, "telefon_kutu": None,
                    "tel_skor": 0.0, "ardisik": 0, "yuz_yok_ardisik": 0,
                    "gorsel_rgb": gorsel_rgb, "ascii": self.son_ascii,
                }

            # --- Ardışık kare filtresi ---
            # Telefon tespiti sayacı
            if tel_var:
                self._telefon_ardisik += 1
            else:
                self._telefon_ardisik = max(0, self._telefon_ardisik - 1)

            # Yüz kaybolma sayacı
            # Elde telefon tutulunca yüz çoğu zaman kapanır veya küçülür
            if len(yuzler) == 0:
                self._yuz_yok_ardisik += 1
            else:
                # Yüz görününce hemen sıfırla (gecikme olmasın)
                self._yuz_yok_ardisik = 0

            # ── Uyarı koşulları (OR mantığı) ───────────────────────────
            #
            # 1. Telefon doğrudan tespit edildi
            tel_uyari = self._telefon_ardisik >= self._TELEFON_ESIGI

            # 2. Yüz uzun süredir görünmüyor
            #    Sebepler: telefon tutma, uyuma, başı eğme, uzaklaşma
            #    Sahnenin tamamen boş olmaması şartı KALDIRILDI —
            #    uyuyan kişinin yüzü de görünmez, sahne de "boş" sayılabilir.
            yuz_uyari = self._yuz_yok_ardisik >= self._YUZ_YOK_ESIGI

            uyari_ver = tel_uyari or yuz_uyari

            # Uyarı türünü belirle (mesaj seçimi için)
            if tel_uyari:
                self._uyari_turu = "telefon"
            elif yuz_uyari:
                # Yüzün neden görünmediğini tahmin et
                # Sahnede nesne varsa → telefon tutuyordur
                # Sahne hareketliyse (ortalama değişim) → uzaklaştı
                # Aksi halde → uyumuş/başını eğmiş olabilir
                if tel_skor > 0.08:
                    self._uyari_turu = "telefon_yuz_kapali"
                else:
                    self._uyari_turu = "yuz_yok_genel"
            else:
                self._uyari_turu = None

            # Görsel üretimi (RGB)
            gorsel_rgb = cv2.cvtColor(kucuk, cv2.COLOR_BGR2RGB)

            # Yüz kutularını yeşil çiz
            for (x, y, w, h) in yuzler:
                cv2.rectangle(gorsel_rgb, (x, y), (x+w, y+h), (100, 230, 100), 2)
                cv2.putText(gorsel_rgb, "Yuz", (x, y - 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 230, 100), 1)

            # Telefon kutusunu çiz (tespit edildiğinde, uyarı beklenmez)
            if tel_kutu and tel_skor > 0.05:
                tx, ty, tw, th = tel_kutu
                renk = (255, 60, 60) if uyari_ver else (255, 180, 60)
                cv2.rectangle(gorsel_rgb, (tx, ty), (tx+tw, ty+th), renk, 2)
                etiket = f"TELEFON! ({tel_skor:.2f})" if uyari_ver else f"Nesne ({tel_skor:.2f})"
                cv2.putText(gorsel_rgb, etiket, (tx, max(ty - 4, 10)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, renk, 1)

            # Yüz yoksa uyarı bilgisi
            if self._yuz_yok_ardisik >= self._YUZ_YOK_ESIGI // 2:
                cv2.putText(gorsel_rgb, f"Yuz yok: {self._yuz_yok_ardisik}",
                            (4, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.35,
                            (255, 200, 60), 1)

            # Durum etiketi
            if uyari_ver:
                durum_txt  = "TELEFON BIRAK!"
                durum_renk = (255, 60, 60)
            elif self._yuz_yok_ardisik > 2:
                durum_txt  = "Yuz gorunmuyor..."
                durum_renk = (255, 200, 60)
            else:
                durum_txt  = "ODAKLI"
                durum_renk = (100, 230, 100)
            cv2.putText(gorsel_rgb, durum_txt, (4, 14),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, durum_renk, 1)

            # ASCII
            gri = cv2.cvtColor(kucuk, cv2.COLOR_BGR2GRAY)
            self.son_ascii = self._ascii_donustur(gri)

            return {
                "telefon_var":     uyari_ver,
                "tel_uyari":       tel_uyari,
                "yuz_uyari":       yuz_uyari,
                "uyari_turu":      self._uyari_turu,   # "telefon" / "telefon_yuz_kapali" / "yuz_yok_genel" / None
                "yuzler":          yuzler,
                "telefon_kutu":    tel_kutu,
                "tel_skor":        tel_skor,
                "ardisik":         self._telefon_ardisik,
                "yuz_yok_ardisik": self._yuz_yok_ardisik,
                "gorsel_rgb":      gorsel_rgb,
                "ascii":           self.son_ascii,
            }

        except Exception as hata:
            print(f"[KareAnalizci] Hata: {hata}")
            return {
                "telefon_var": False,
                "yuzler": [], "telefon_kutu": None,
                "tel_skor": 0.0, "ardisik": 0,
                "gorsel_rgb": None, "ascii": [],
            }

    def _ascii_donustur(self, gri_kare, sutun: int = 40, satir: int = 18) -> list:
        try:
            kucuk = cv2.resize(gri_kare, (sutun, satir))
            satirlar = []
            for y in range(satir):
                satir_str = ""
                for x in range(sutun):
                    piksel = int(kucuk[y, x])
                    indeks = math.floor(piksel / 255 * (len(ASCII_KARAKTERLER) - 1))
                    satir_str += ASCII_KARAKTERLER[indeks]
                satirlar.append(satir_str)
            return satirlar
        except Exception:
            return []


# ---------------------------------------------------------------------------
# Kamera Yöneticisi
# ---------------------------------------------------------------------------

class KameraYonetici:
    """
    cv2.VideoCapture(0) – gerçek webcam.
    Thread tabanlı: UI donmaz.
    Callback: her analizde çağrılır.
    """

    def __init__(self):
        self.cap           = None
        self.calisıyor     = False
        self._thread       = None
        self._kare_cb      = None
        self.analizci      = KareAnalizci()
        self._son_sonuc    = None

    def callback_ekle(self, kare_cb):
        self._kare_cb = kare_cb

    def baslat(self) -> bool:
        if not OPENCV_MEVCUT:
            print("[Kamera] OpenCV yüklü değil.")
            return False
        try:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                self.cap = None
                return False
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  320)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
            self.cap.set(cv2.CAP_PROP_FPS, 15)
            # Her yeni açılışta analizciyi sıfırla (ısınma yeniden başlar)
            self.analizci = KareAnalizci()
            self.calisıyor = True
            self._thread = threading.Thread(target=self._dongu, daemon=True)
            self._thread.start()
            return True
        except Exception as hata:
            print(f"[Kamera] Başlatma: {hata}")
            return False

    def durdur(self):
        self.calisıyor = False
        if self.cap:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None

    def _dongu(self):
        while self.calisıyor:
            try:
                ret, kare = self.cap.read()
                if not ret:
                    _time.sleep(0.1)
                    continue
                sonuc = self.analizci.isle(kare)
                self._son_sonuc = sonuc
                if self._kare_cb:
                    self._kare_cb(sonuc)
                _time.sleep(0.1)   # ~10 FPS yeterli
            except Exception as hata:
                print(f"[Kamera] Döngü: {hata}")
                _time.sleep(0.2)


# ---------------------------------------------------------------------------
# Bildirim Karar Fonksiyonu
# ---------------------------------------------------------------------------

def telefon_bildirim_karar(sonuc: dict) -> tuple:
    """
    sonuc: KareAnalizci.isle() çıktısı
    Dönüş: (uyar: bool, mesaj: str)

    Üç durumda uyarı verir:
      1. "telefon"           – telefon doğrudan tespit edildi
      2. "telefon_yuz_kapali"– yüz kapandı + sahnede nesne var (telefon tutuyor)
      3. "yuz_yok_genel"     – yüz görünmüyor (uyuyor / uzaklaştı / başını eğdi)
    """
    if not sonuc.get("telefon_var", False):
        return False, ""

    tur = sonuc.get("uyari_turu", "yuz_yok_genel")

    mesaj_havuzu = {
        "telefon": [
            "📵 Telefonu bırak, derse odaklan!",
            "🚨 Telefon tespit edildi! Konsantrasyona dön.",
            "⛔ Dikkat dağıtıcı! Telefonu kaldır.",
            "📵 Telefon görüldü! Çalışmaya devam et.",
        ],
        "telefon_yuz_kapali": [
            "📵 Telefona mı baktın? Yüzünü göster!",
            "🔔 Yüzün kapandı – telefonu bırak!",
            "👀 Ekrana dön, telefonu kaldır!",
        ],
        "yuz_yok_genel": [
            "😴 Uyudun mu? Hadi, devam et!",
            "👀 Neredesin? Kameraya bak!",
            "🔔 Dikkat dağıldı! Geri dön.",
            "😴 Başını kaldır, çalışmaya devam!",
            "⚡ Odağını topla! Hâlâ buradasın.",
        ],
    }

    secilen = mesaj_havuzu.get(tur, mesaj_havuzu["yuz_yok_genel"])
    return True, random.choice(secilen)


# Geriye dönük uyumluluk
dikkat_bildirim_karar = telefon_bildirim_karar


# Geriye dönük uyumluluk – eski isim
dikkat_bildirim_karar = telefon_bildirim_karar
