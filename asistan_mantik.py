# =============================================================================
# asistan_mantik.py – StudyWithMe
# Tema/ses/avatar sözlükleri, Pomodoro durum makinesi (ileri sayar),
# görev listesi yönetimi ve oturum istatistikleri
# =============================================================================

import math
import random
import time

# ---------------------------------------------------------------------------
# TUPLE – Değiştirilemez sabitler
# ---------------------------------------------------------------------------

# Pomodoro ön ayarlar: (çalışma_dk, kısa_mola_dk, uzun_mola_dk, label)
POMODORO_ON_AYARLAR = (
    (25, 5,  15, "Klasik (25/5/15)"),
    (50, 10, 20, "Uzun Odak (50/10/20)"),
    (15, 3,  10, "Hızlı Sprint (15/3/10)"),
    (90, 20, 30, "Derin Çalışma (90/20/30)"),
)

# Avatar durum sabitleri (durum_kodu, emoji, açıklama)
AVATAR_DURUMLARI = (
    ("odakli",  "🧠", "Odaklanıyor"),
    ("mutlu",   "😊", "Mutlu"),
    ("yorgun",  "😴", "Yorgun"),
    ("mola",    "☕", "Mola"),
    ("uyarili", "⚠️",  "Dikkat Dağıldı"),
    ("basari",  "🏆", "Hedef Tamamlandı"),
)

# ---------------------------------------------------------------------------
# DICT – Sistem içi hazır temalar
# ---------------------------------------------------------------------------
TEMALAR = {
    "Gece Mavisi": {
        "bg":         "#0d1b2a",
        "fg":         "#e0f0ff",
        "accent":     "#1e90ff",
        "btn_bg":     "#1a3a5c",
        "btn_fg":     "#e0f0ff",
        "btn_active": "#2563a8",
        "entry_bg":   "#0a1520",
        "timer_fg":   "#00cfff",
        "baslik_fg":  "#7ec8e3",
        "panel_bg":   "#0f2236",
        "border":     "#1e3f5a",
        "kart_renk1": "#00cfff",
        "kart_renk2": "#1e90ff",
        "kart_renk3": "#0a3a6a",
    },
    "Orman Yeşili": {
        "bg":         "#1a2f1a",
        "fg":         "#e8f5e9",
        "accent":     "#4caf50",
        "btn_bg":     "#2e5c2e",
        "btn_fg":     "#e8f5e9",
        "btn_active": "#388e3c",
        "entry_bg":   "#122012",
        "timer_fg":   "#69f0ae",
        "baslik_fg":  "#a5d6a7",
        "panel_bg":   "#1f3c1f",
        "border":     "#2e5c2e",
        "kart_renk1": "#69f0ae",
        "kart_renk2": "#4caf50",
        "kart_renk3": "#1b5e20",
    },
    "Gün Batımı": {
        "bg":         "#2d1b00",
        "fg":         "#fff3e0",
        "accent":     "#ff6f00",
        "btn_bg":     "#5c3100",
        "btn_fg":     "#fff3e0",
        "btn_active": "#bf360c",
        "entry_bg":   "#1e1200",
        "timer_fg":   "#ffab40",
        "baslik_fg":  "#ffcc80",
        "panel_bg":   "#3a2000",
        "border":     "#5c3100",
        "kart_renk1": "#ffab40",
        "kart_renk2": "#ff6f00",
        "kart_renk3": "#6d1a00",
    },
    "Lavanta": {
        "bg":         "#1e1a2e",
        "fg":         "#ede7f6",
        "accent":     "#9c27b0",
        "btn_bg":     "#3c1f5c",
        "btn_fg":     "#ede7f6",
        "btn_active": "#7b1fa2",
        "entry_bg":   "#130f1f",
        "timer_fg":   "#ce93d8",
        "baslik_fg":  "#b39ddb",
        "panel_bg":   "#251c3a",
        "border":     "#3c1f5c",
        "kart_renk1": "#ce93d8",
        "kart_renk2": "#9c27b0",
        "kart_renk3": "#2a0040",
    },
    "Karanlık Mod": {
        "bg":         "#121212",
        "fg":         "#e0e0e0",
        "accent":     "#bb86fc",
        "btn_bg":     "#1f1f1f",
        "btn_fg":     "#e0e0e0",
        "btn_active": "#3700b3",
        "entry_bg":   "#0a0a0a",
        "timer_fg":   "#03dac6",
        "baslik_fg":  "#cf6679",
        "panel_bg":   "#1a1a1a",
        "border":     "#2c2c2c",
        "kart_renk1": "#03dac6",
        "kart_renk2": "#bb86fc",
        "kart_renk3": "#1a1a2e",
    },
}

# ---------------------------------------------------------------------------
# DICT – Ses profilleri
# ---------------------------------------------------------------------------
SES_PROFILLERI = {
    "Orman Sesleri":  {"dosya": "orman.wav",   "aciklama": "Kuş & rüzgar"},
    "Yağmur":         {"dosya": "yagmur.wav",  "aciklama": "Hafif yağmur"},
    "Beyaz Gürültü":  {"dosya": "beyaz.wav",   "aciklama": "Odak gürültüsü"},
    "Frekans 432Hz":  {"dosya": "frekans.wav", "aciklama": "Derin konsantrasyon"},
    "Özel Ses...":    {"dosya": None,           "aciklama": "Dosyadan seç"},
    "Sessizlik":      {"dosya": None,           "aciklama": "Ses yok"},
}

# ---------------------------------------------------------------------------
# DICT – Avatar durum tanımları
# ---------------------------------------------------------------------------
AVATAR_TANIM = {
    "odakli":  {"emoji": "🧠", "renk": "#00cfff", "mesaj": "Harika gidiyorsun!"},
    "mutlu":   {"emoji": "😊", "renk": "#69f0ae", "mesaj": "Süper! Devam et!"},
    "yorgun":  {"emoji": "😴", "renk": "#ffab40", "mesaj": "Biraz mola ver."},
    "mola":    {"emoji": "☕", "renk": "#b39ddb", "mesaj": "Mola zamanı!"},
    "uyarili": {"emoji": "⚠️",  "renk": "#ff5252", "mesaj": "Dikkatini topla!"},
    "basari":  {"emoji": "🏆", "renk": "#ffd700", "mesaj": "Tebrikler!"},
}

# ---------------------------------------------------------------------------
# Motivasyon havuzları
# ---------------------------------------------------------------------------
MOTIVASYON_GENEL = [
    "Bugün yarından iyidir.",
    "Her büyük başarı küçük adımlarla başlar.",
    "Odaklanmak bir seçimdir.",
    "Zorlanmak büyüdüğünün işareti.",
    "Bir pomodoro daha? Hadi!",
    "Beynin de bir kas: çalıştıkça güçlenir.",
    "Bugün ektiklerini yarın biçeceksin.",
    "Küçük adımlar, büyük yolculuklar yaratır.",
]
MOTIVASYON_MOLA = [
    "Mola beynini sıfırlar. Hak ettin!",
    "Su iç, esne, geri dön!",
    "Molalar verimi artırır.",
]
MOTIVASYON_BASARI = [
    "Muhteşem! Hedefini tamamladın! 🏆",
    "Bir pomodoro daha bitti, aferin!",
    "Hedef tamamlandı! Küçük bir ödül hak ettin.",
]

# ---------------------------------------------------------------------------
# Pomodoro Durum Makinesi – İLERİ SAYAR
# ---------------------------------------------------------------------------

class PomodoroYonetici:
    """
    İleri sayar: 00:00'dan başlayıp hedef süreye ulaşınca turu tamamlar.
    """
    BEKLEMEDE = "beklemede"
    CALISMA   = "calisma"
    KISA_MOLA = "kisa_mola"
    UZUN_MOLA = "uzun_mola"

    def __init__(self, on_ayar_indeks: int = 0):
        self.on_ayar_sec(on_ayar_indeks)
        self.durum          = self.BEKLEMEDE
        self.gecen_saniye   = 0   # 0'dan ileriye
        self.pomodoro_sayac = 0
        self.calisma_toplam = 0
        self._bitis_cb      = None
        self._tick_cb       = None

    def on_ayar_sec(self, indeks: int):
        if not (0 <= indeks < len(POMODORO_ON_AYARLAR)):
            indeks = 0
        ayar = POMODORO_ON_AYARLAR[indeks]
        self.calisma_dk   = ayar[0]
        self.kisa_mola_dk = ayar[1]
        self.uzun_mola_dk = ayar[2]
        self.ayar_label   = ayar[3]
        self.hedef_saniye = self.calisma_dk * 60
        self.gecen_saniye = 0

    def callback_ekle(self, bitis_cb=None, tick_cb=None):
        self._bitis_cb = bitis_cb
        self._tick_cb  = tick_cb

    def baslat(self):
        if self.durum == self.BEKLEMEDE:
            self.durum = self.CALISMA
            self.gecen_saniye = 0
            self.hedef_saniye = self.calisma_dk * 60

    def duraklat_devam(self) -> bool:
        if self.durum in (self.CALISMA, self.KISA_MOLA, self.UZUN_MOLA):
            self.durum = self.BEKLEMEDE
            return False
        elif self.durum == self.BEKLEMEDE and self.gecen_saniye > 0:
            self.durum = self.CALISMA
            return True
        return False

    def sifirla(self):
        self.durum = self.BEKLEMEDE
        self.gecen_saniye = 0
        self.hedef_saniye = self.calisma_dk * 60

    def tick(self):
        if self.durum == self.BEKLEMEDE:
            return
        self.gecen_saniye += 1
        if self.durum == self.CALISMA:
            self.calisma_toplam += 1
        if self._tick_cb:
            self._tick_cb(self.gecen_saniye, self.durum)
        # Hedef doldu mu?
        if self.gecen_saniye >= self.hedef_saniye:
            self._durum_gecis()

    def _durum_gecis(self):
        if self.durum == self.CALISMA:
            self.pomodoro_sayac += 1
            if self.pomodoro_sayac % 4 == 0:
                self.durum = self.UZUN_MOLA
                self.hedef_saniye = self.uzun_mola_dk * 60
            else:
                self.durum = self.KISA_MOLA
                self.hedef_saniye = self.kisa_mola_dk * 60
            self.gecen_saniye = 0
        else:
            self.durum = self.BEKLEMEDE
            self.gecen_saniye = 0
            self.hedef_saniye = self.calisma_dk * 60
        if self._bitis_cb:
            self._bitis_cb(self.durum, self.pomodoro_sayac)

    def suresi_formatla(self) -> str:
        """İleri sayaç: MM:SS"""
        dk = math.floor(self.gecen_saniye / 60)
        sn = self.gecen_saniye % 60
        return f"{dk:02d}:{sn:02d}"

    def ilerleme_orani(self) -> float:
        """0.0–1.0 tamamlanma (progress bar için)."""
        if self.hedef_saniye == 0:
            return 0.0
        return min(1.0, self.gecen_saniye / self.hedef_saniye)

    def durum_etiketi(self) -> str:
        return {
            self.BEKLEMEDE: "⏸ Beklemede",
            self.CALISMA:   "📖 Çalışıyor",
            self.KISA_MOLA: "☕ Kısa Mola",
            self.UZUN_MOLA: "🌙 Uzun Mola",
        }.get(self.durum, "")

    def istatistik_ozet(self) -> dict:
        return {
            "tamamlanan_pomodoro": self.pomodoro_sayac,
            "toplam_calisma_dk":   math.floor(self.calisma_toplam / 60),
            "toplam_calisma_sn":   self.calisma_toplam,
        }


# ---------------------------------------------------------------------------
# Görev Yönetici
# ---------------------------------------------------------------------------

class GorevYonetici:
    def __init__(self):
        self.gorevler: list = []

    def ekle(self, metin: str) -> bool:
        metin = metin.strip()
        if not metin:
            return False
        self.gorevler.append({"metin": metin, "tamamlandi": False})
        return True

    def tamamla(self, indeks: int):
        if 0 <= indeks < len(self.gorevler):
            self.gorevler[indeks]["tamamlandi"] = True

    def sil(self, indeks: int):
        if 0 <= indeks < len(self.gorevler):
            self.gorevler.pop(indeks)

    def sirala(self):
        self.gorevler.sort(key=lambda g: g["tamamlandi"])

    def tamamlanma_orani(self) -> float:
        if not self.gorevler:
            return 0.0
        return sum(1 for g in self.gorevler if g["tamamlandi"]) / len(self.gorevler)

    def son_n(self, n: int = 5) -> list:
        return self.gorevler[-n:]

    def __len__(self):
        return len(self.gorevler)


# ---------------------------------------------------------------------------
# Oturum İstatistik
# ---------------------------------------------------------------------------

class OturumIstatistik:
    def __init__(self):
        self.gecmis: list = []

    def oturum_kaydet(self, pomodoro_say, calisma_dk, tema, ses, gorev_tamamlanan):
        self.gecmis.append({
            "tarih":            time.strftime("%Y-%m-%d %H:%M"),
            "pomodoro":         pomodoro_say,
            "sure_dk":          calisma_dk,
            "tema":             tema,
            "ses":              ses,
            "gorev_tamamlanan": gorev_tamamlanan,
        })

    def toplam_sure(self) -> int:
        return sum(k.get("sure_dk", 0) for k in self.gecmis)

    def __len__(self):
        return len(self.gecmis)


# ---------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# ---------------------------------------------------------------------------

def avatar_durumu_hesapla(pomodoro_durum: str, odak_skoru: float = 1.0) -> str:
    if pomodoro_durum in ("kisa_mola", "uzun_mola"):
        return "mola"
    if odak_skoru >= 0.8:
        return "odakli"
    elif odak_skoru >= 0.5:
        return "mutlu"
    elif odak_skoru >= 0.3:
        return "yorgun"
    else:
        return "uyarili"


def rastgele_motivasyon(kategori: str = "genel") -> str:
    havuz = {"genel": MOTIVASYON_GENEL, "mola": MOTIVASYON_MOLA, "basari": MOTIVASYON_BASARI}
    return random.choice(havuz.get(kategori, MOTIVASYON_GENEL))
