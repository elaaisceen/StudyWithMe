# =============================================================================
# main.py – StudyWithMe  v3
# Kişisel proje
#
# DÜZEN:
#   Üst bar  : "StudyWithMe – Kişiselleştirilmiş Çalışma Asistanı" | Saat
#   Sol(8/12): Tema videosu sonsuz döngü
#   Sağ(4/12): Pomodoro → Motivasyon → Kamera(kare) → Görev|Not
#   Alt bar  : Tema&Ayarlar | Müzik ▶/⏹ | Ses Dosyası | Kaydet | Dışa Aktar
# =============================================================================

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import time, os, math, random, threading

try:
    from PIL import Image, ImageTk
    PIL_MEVCUT = True
except ImportError:
    PIL_MEVCUT = False
    print("[Uyarı] Pillow yüklü değil: pip install Pillow")

try:
    import cv2
    import numpy as np
    OPENCV_MEVCUT = True
except ImportError:
    OPENCV_MEVCUT = False
    print("[Uyarı] OpenCV yüklü değil: pip install opencv-python")

from asistan_mantik import (
    SES_PROFILLERI, AVATAR_TANIM, POMODORO_ON_AYARLAR,
    PomodoroYonetici, GorevYonetici, OturumIstatistik,
    rastgele_motivasyon,
)
from goruntu_analiz import (
    varliklari_hazirla, KameraYonetici,
    telefon_bildirim_karar,
)
from ses_yonetimi import SesYoneticisi, ses_varliklari_hazirla
import veri_kayit as vk

# ---------------------------------------------------------------------------
# Yol sabitleri – __file__ ile kesin yol
# ---------------------------------------------------------------------------
from yollar import kaynak_yolu, yazilabilir_yol
ASSETS  = kaynak_yolu("assets")        # paketlenmiş videolar (salt okunur)
VERILER = yazilabilir_yol("veriler")   # kalıcı kayıtlar

VIDEO_MS  = 33    # ~30 FPS
TIMER_MS  = 1000

# ---------------------------------------------------------------------------
# Renk Paletleri
# ---------------------------------------------------------------------------
PALETLER = {
    "Karanlık": {
        "bg": "#0a0a12", "panel": "#12121e", "panel2": "#1a1a2a",
        "fg": "#e8e8ff", "fg2": "#7070aa",
        "accent": "#7c6ef5", "accent2": "#c084fc",
        "timer": "#a78bfa",
        "btn": "#1e1e32", "btn_fg": "#e8e8ff", "btn_act": "#2d2d4a",
        "entry": "#0f0f1c", "border": "#2a2a3f",
        "bar": "#08080f",
    },
    "Aydınlık": {
        "bg": "#f0f0f8", "panel": "#ffffff", "panel2": "#f5f5fc",
        "fg": "#1a1a2e", "fg2": "#555577",
        "accent": "#6c5ce7", "accent2": "#a855f7",
        "timer": "#6c5ce7",
        "btn": "#e0e0f4", "btn_fg": "#1a1a2e", "btn_act": "#c8c8e8",
        "entry": "#f8f8ff", "border": "#c8c8e8",
        "bar": "#dcdcf0",
    },
    "Gece Mavisi": {
        "bg": "#04091a", "panel": "#0a1830", "panel2": "#0d2040",
        "fg": "#c8e8ff", "fg2": "#5a8aaa",
        "accent": "#00b4d8", "accent2": "#48cae4",
        "timer": "#00cfff",
        "btn": "#0a1a30", "btn_fg": "#c8e8ff", "btn_act": "#102540",
        "entry": "#060f20", "border": "#1a3a55",
        "bar": "#03060f",
    },
    "Orman": {
        "bg": "#04100a", "panel": "#0a1f10", "panel2": "#0f2815",
        "fg": "#c8ffd8", "fg2": "#5a9a6a",
        "accent": "#4ade80", "accent2": "#86efac",
        "timer": "#4ade80",
        "btn": "#0a1f10", "btn_fg": "#c8ffd8", "btn_act": "#123018",
        "entry": "#060f08", "border": "#1a3a20",
        "bar": "#020a04",
    },
}

def _sistem_paleti() -> str:
    return "Aydınlık" if 6 <= int(time.strftime("%H")) < 18 else "Karanlık"

def _blur_palet(hex_renk: str) -> dict:
    """Video'dan örneklenen renkten dinamik palet üret."""
    try:
        r = int(hex_renk[1:3], 16)
        g = int(hex_renk[3:5], 16)
        b = int(hex_renk[5:7], 16)
    except Exception:
        r, g, b = 10, 10, 20
    def h(rr, gg, bb):
        return f"#{max(0,min(255,rr)):02x}{max(0,min(255,gg)):02x}{max(0,min(255,bb)):02x}"
    d = 0.12
    bg    = h(int(r*d),    int(g*d),    int(b*d))
    panel = h(int(r*d*1.6),int(g*d*1.6),int(b*d*1.6))
    acc   = h(min(255,int(r*0.6+120)), min(255,int(g*0.6+120)), min(255,int(b*0.8+80)))
    return {
        "bg": bg, "panel": panel, "panel2": panel,
        "fg": "#e8e8ff", "fg2": "#8080bb",
        "accent": acc, "accent2": acc, "timer": acc,
        "btn": panel, "btn_fg": "#e8e8ff", "btn_act": panel,
        "entry": bg, "border": panel, "bar": bg,
    }


# =============================================================================
# Video Oynatıcı
# =============================================================================
class VideoOynatici:
    def __init__(self, canvas: tk.Canvas, dosya: str):
        self.canvas = canvas
        self.dosya  = dosya
        self.cap    = None
        self._aktif = False
        self._img   = None
        self._blur  = "#0a0a12"
        self.w = 100
        self.h = 100

    def baslat(self, w: int, h: int):
        self.w = max(w, 10)
        self.h = max(h, 10)
        self._aktif = False
        if self.cap:
            try: self.cap.release()
            except: pass
            self.cap = None

        if not (OPENCV_MEVCUT and PIL_MEVCUT):
            self._fallback("OpenCV veya Pillow eksik\npip install opencv-python Pillow")
            return

        dosya = os.path.abspath(self.dosya)
        if not os.path.exists(dosya):
            self._fallback(f"Video bulunamadı:\n{os.path.basename(dosya)}\n\nassets/ klasörüne ekleyin")
            return

        try:
            self.cap = cv2.VideoCapture(dosya)
            if not self.cap.isOpened():
                self._fallback("Video açılamadı")
                return
            self._aktif = True
            print(f"[Video] ✅ {os.path.basename(dosya)} ({w}x{h})")
            self._kare()
        except Exception as e:
            self._fallback(str(e))

    def _kare(self):
        if not self._aktif:
            return
        try:
            ret, kare = self.cap.read()
            if not ret:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, kare = self.cap.read()
            if ret and kare is not None:
                # Blur rengi – sol üst köşe ortalaması
                kk = cv2.resize(kare, (40, 30))
                ort = kk[:15, :20].mean(axis=(0,1)).astype(int)
                self._blur = f"#{int(ort[2]):02x}{int(ort[1]):02x}{int(ort[0]):02x}"

                # Canvas'a çiz
                rgb = cv2.cvtColor(
                    cv2.resize(kare, (self.w, self.h)),
                    cv2.COLOR_BGR2RGB
                )
                img = Image.fromarray(rgb)
                self._img = ImageTk.PhotoImage(img)
                self.canvas.delete("all")
                self.canvas.create_image(0, 0, anchor="nw", image=self._img)
        except Exception as e:
            print(f"[VideoKare] {e}")
        self.canvas.after(VIDEO_MS, self._kare)

    def _fallback(self, mesaj: str):
        self.canvas.delete("all")
        self.canvas.configure(bg="#080810")
        cx = self.w // 2
        cy = self.h // 2
        self.canvas.create_text(cx, cy - 20, text="🎬",
                                 font=("Segoe UI Emoji", 32), fill="#222244")
        self.canvas.create_text(cx, cy + 24, text=mesaj,
                                 font=("Segoe UI", 10), fill="#334466",
                                 justify="center")

    def degistir(self, dosya: str):
        self.dosya = dosya
        self.baslat(self.w, self.h)

    def durdur(self):
        self._aktif = False
        if self.cap:
            try: self.cap.release()
            except: pass

    @property
    def blur_renk(self): return self._blur


# =============================================================================
# Ayarlar Popup
# =============================================================================
class AyarlarPopup(tk.Toplevel):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        p = app.palet
        self.title("⚙  Tema & Ayarlar")
        self.geometry("520x620")
        self.resizable(False, False)
        self.configure(bg=p["bg"])
        self.grab_set()

        # Geçici seçim değişkenleri (anlık önizleme için)
        self.sv_palet = tk.StringVar(value=app.aktif_palet_adi)
        self.sv_video = tk.StringVar(value=os.path.basename(app.aktif_video))
        self.sv_ses   = tk.StringVar(value=app.aktif_ses_adi)
        self.sv_pom   = tk.StringVar(value=app.sv_on_ayar.get())

        # Anlık önizleme
        self.sv_palet.trace_add("write", lambda *_: self._onizle_palet())
        self.sv_video.trace_add("write", lambda *_: self._onizle_video())
        self.sv_ses.trace_add("write",   lambda *_: self._onizle_ses())

        self._olustur(p)

    def _olustur(self, p):
        # Kaydırılabilir içerik
        ana = tk.Frame(self, bg=p["bg"])
        ana.pack(fill="both", expand=True, padx=0, pady=0)

        def baslik(txt):
            tk.Label(ana, text=txt,
                     font=("Segoe UI", 10, "bold"),
                     bg=p["bg"], fg=p["accent"]
                     ).pack(anchor="w", padx=20, pady=(14, 3))
            tk.Frame(ana, bg=p["border"], height=1).pack(fill="x", padx=20)

        def radio_grup(parent, secenekler, sv):
            f = tk.Frame(parent, bg=p["bg"])
            f.pack(fill="x", padx=28, pady=4)
            for i, (val, txt) in enumerate(secenekler):
                tk.Radiobutton(
                    f, text=txt, variable=sv, value=val,
                    bg=p["bg"], fg=p["fg"],
                    selectcolor=p["entry"], activebackground=p["bg"],
                    font=("Segoe UI", 9),
                ).grid(row=i//2, column=i%2, sticky="w", padx=6, pady=2)
            return f

        # ── Renk Paleti ──────────────────────────────────────────────
        baslik("🎨  Renk Paleti")
        palet_sec = [
            ("Sistem",                   "Sistem (saat dilimine göre)"),
            ("Karanlık",                 "🌙 Karanlık"),
            ("Aydınlık",                 "☀ Aydınlık"),
            ("Gece Mavisi",              "🌊 Gece Mavisi"),
            ("Orman",                    "🌿 Orman"),
            ("Temaya göre (video blur)", "🎬 Temaya göre (video rengi)"),
        ]
        radio_grup(ana, palet_sec, self.sv_palet)

        # ── Tema Videosu ─────────────────────────────────────────────
        baslik("🎬  Tema Videosu")
        video_sec = [
            ("thema1.mp4", "Tema 1"),
            ("thema2.mp4", "Tema 2"),
        ]
        video_mevcut = [(ad, etiket) for ad, etiket in video_sec
                        if os.path.exists(os.path.join(ASSETS, ad))]
        if not video_mevcut:
            tk.Label(ana, text="⚠  assets/ klasöründe thema1.mp4 veya thema2.mp4 bulunamadı",
                     font=("Segoe UI", 8), bg=p["bg"], fg="#ff6666"
                     ).pack(anchor="w", padx=28, pady=4)
        else:
            radio_grup(ana, video_mevcut, self.sv_video)

        # Özel video seç
        f_vid = tk.Frame(ana, bg=p["bg"])
        f_vid.pack(fill="x", padx=28, pady=(0, 4))
        tk.Button(f_vid, text="📂  Başka video seç...",
                  command=self._ozel_video_sec,
                  bg=p["btn"], fg=p["btn_fg"], activebackground=p["btn_act"],
                  relief="flat", font=("Segoe UI", 8), pady=3, cursor="hand2",
                  ).pack(side="left")

        # ── Ses Profili ───────────────────────────────────────────────
        baslik("🎵  Ses Profili")
        ses_sec = [(ad, f"{ad}  —  {b['aciklama']}") for ad, b in SES_PROFILLERI.items()]
        radio_grup(ana, ses_sec, self.sv_ses)
        tk.Button(ana, text="📂  Bilgisayardan ses dosyası seç...",
                  command=self._ozel_ses_sec,
                  bg=p["btn"], fg=p["btn_fg"], activebackground=p["btn_act"],
                  relief="flat", font=("Segoe UI", 8), pady=3, cursor="hand2",
                  ).pack(anchor="w", padx=28, pady=(0, 4))

        # ── Pomodoro ─────────────────────────────────────────────────
        baslik("⏱  Pomodoro Ön Ayarı")
        pom_sec = [(a[3], a[3]) for a in POMODORO_ON_AYARLAR]
        radio_grup(ana, pom_sec, self.sv_pom)

        # ── Alt: Kaydet / İptal ───────────────────────────────────────
        alt = tk.Frame(self, bg=p["bar"], pady=10)
        alt.pack(fill="x", side="bottom")
        alt.columnconfigure((0, 1), weight=1)
        tk.Button(alt, text="✔  Kaydet & Uygula",
                  command=self._kaydet,
                  bg=p["accent"], fg="#ffffff",
                  activebackground=p["accent2"],
                  relief="flat", font=("Segoe UI", 10, "bold"),
                  pady=8, cursor="hand2",
                  ).grid(row=0, column=0, sticky="ew", padx=(16, 6))
        tk.Button(alt, text="✖  İptal",
                  command=self.destroy,
                  bg=p["btn"], fg=p["btn_fg"],
                  activebackground=p["btn_act"],
                  relief="flat", font=("Segoe UI", 10, "bold"),
                  pady=8, cursor="hand2",
                  ).grid(row=0, column=1, sticky="ew", padx=(6, 16))

    # ── Anlık önizleme ───────────────────────────────────────────────
    def _onizle_palet(self):
        secim = self.sv_palet.get()
        self.app._palet_uygula(secim, kaydet=False)

    def _onizle_video(self):
        ad = self.sv_video.get()
        yol = os.path.join(ASSETS, ad)
        if os.path.exists(yol):
            self.app.video_oynatici.degistir(yol)

    def _onizle_ses(self):
        self.app.ses_mgr.profil_sec(self.sv_ses.get())

    # ── Özel dosya seçimi ────────────────────────────────────────────
    def _ozel_video_sec(self):
        yol = filedialog.askopenfilename(
            title="Video seç",
            filetypes=[("Video", "*.mp4 *.avi *.mov *.mkv"), ("Tüm", "*.*")],
        )
        if yol:
            self.app.video_oynatici.degistir(yol)
            self.app.aktif_video = yol
            self.sv_video.set(os.path.basename(yol))

    def _ozel_ses_sec(self):
        yol = self.app.ses_mgr.ozel_dosya_sec()
        if yol:
            self.sv_ses.set("Özel Ses...")

    # ── Kaydet ───────────────────────────────────────────────────────
    def _kaydet(self):
        # Palet
        self.app._palet_uygula(self.sv_palet.get(), kaydet=True)
        # Video
        ad = self.sv_video.get()
        yol = os.path.join(ASSETS, ad)
        if os.path.exists(yol):
            self.app.aktif_video = yol
            self.app.video_oynatici.degistir(yol)
        # Ses
        self.app.ses_mgr.profil_sec(self.sv_ses.get())
        self.app.aktif_ses_adi = self.sv_ses.get()
        # Pomodoro
        for i, a in enumerate(POMODORO_ON_AYARLAR):
            if a[3] == self.sv_pom.get():
                self.app.pomodoro.on_ayar_sec(i)
                self.app.sv_on_ayar.set(a[3])
                break
        # Diske kaydet
        vk.ayarlari_kaydet({
            "palet":    self.app.aktif_palet_adi,
            "ses":      self.app.aktif_ses_adi,
            "on_ayar":  self.app.sv_on_ayar.get(),
            "video":    self.app.aktif_video,
        })
        self.destroy()


# =============================================================================
# Ana Uygulama
# =============================================================================
class StudyWithMeApp:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("StudyWithMe")
        self.root.geometry("1280x760")
        self.root.minsize(1000, 640)

        # İş mantığı
        self.pomodoro   = PomodoroYonetici(0)
        self.gorev_mgr  = GorevYonetici()
        self.oturum_ist = OturumIstatistik()
        self.ses_mgr    = SesYoneticisi()
        self.kamera     = KameraYonetici()

        # Durum
        self.aktif_palet_adi = "Karanlık"
        self.aktif_ses_adi   = "Sessizlik"
        self.aktif_video     = os.path.join(ASSETS, "thema1.mp4")
        self._kamera_aktif   = False
        self._uyari_goster   = False
        self._uyari_pencere  = None
        self._son_kamera     = None

        # StringVar'lar
        self.sv_on_ayar    = tk.StringVar(value=POMODORO_ON_AYARLAR[0][3])
        self.sv_timer      = tk.StringVar(value="00:00")
        self.sv_durum      = tk.StringVar(value="⏸  Beklemede")
        self.sv_pom_no     = tk.StringVar(value="🍅  0")
        self.sv_motivasyon = tk.StringVar(value=rastgele_motivasyon())
        self.sv_gorev_txt  = tk.StringVar()
        self.sv_muzik_btn  = tk.StringVar(value="▶  Müzik")
        self.sv_kam_btn    = tk.StringVar(value="📷  Kamerayı Aç")

        self.sv_gorev_txt.trace_add("write", self._gorev_btn_guncelle)
        self.pomodoro.callback_ekle(bitis_cb=self._pom_bitis, tick_cb=self._pom_tick)
        self.kamera.callback_ekle(self._kamera_geldi)

        # Varlıklar
        vk.dosyalari_hazirla()
        ses_varliklari_hazirla()
        varliklari_hazirla()

        # Ayarları yükle
        self._ayar_yukle()

        # Palet
        self.palet = self._palet_hesapla(self.aktif_palet_adi)
        self.root.configure(bg=self.palet["bg"])

        # UI kur
        self._ui_kur()

        # Video – 200ms sonra başlat (pencere render olsun)
        self.root.after(200, self._video_baslat)

        # Timer döngüleri
        self._timer_dongusu()
        self.root.after(60000, self._sistem_palet_kontrol)

        self.root.protocol("WM_DELETE_WINDOW", self._cikis)

    # =========================================================================
    # Palet
    # =========================================================================
    def _palet_hesapla(self, adi: str) -> dict:
        if adi == "Sistem":
            return PALETLER[_sistem_paleti()]
        if adi == "Temaya göre (video blur)":
            renk = getattr(getattr(self, "video_oynatici", None), "blur_renk", "#0a0a12")
            return _blur_palet(renk)
        return PALETLER.get(adi, PALETLER["Karanlık"])

    def _palet_uygula(self, adi: str, kaydet: bool = True):
        self.aktif_palet_adi = adi
        self.palet = self._palet_hesapla(adi)
        self.root.configure(bg=self.palet["bg"])
        self._renk_guncelle(self.root)
        if kaydet:
            vk.ayar_guncelle("palet", adi)

    def _renk_guncelle(self, w):
        p = self.palet
        try:
            sinif = w.winfo_class()
            if sinif == "Tk":
                w.configure(bg=p["bg"])
            elif sinif == "Frame":
                w.configure(bg=p["panel"])
            elif sinif == "Label":
                w.configure(fg=p["fg"])
            elif sinif == "Button":
                w.configure(bg=p["btn"], fg=p["btn_fg"],
                            activebackground=p["btn_act"],
                            activeforeground=p["btn_fg"])
            elif sinif in ("Text", "Entry"):
                w.configure(bg=p["entry"], fg=p["fg"],
                            insertbackground=p["fg"])
            elif sinif == "Listbox":
                w.configure(bg=p["entry"], fg=p["fg"],
                            selectbackground=p["accent"])
        except Exception:
            pass
        for c in w.winfo_children():
            self._renk_guncelle(c)

    def _sistem_palet_kontrol(self):
        if self.aktif_palet_adi == "Sistem":
            self._palet_uygula("Sistem", kaydet=False)
        self.root.after(60000, self._sistem_palet_kontrol)

    # =========================================================================
    # UI Ana Yapı
    # =========================================================================
    def _ui_kur(self):
        p = self.palet
        # Sağ panel sabit 320px, sol video kalan tüm alanı alır
        self.root.columnconfigure(0, weight=1)      # Sol: video – esnek
        self.root.columnconfigure(1, weight=0)      # Sağ: sabit genişlik
        self.root.rowconfigure(0, weight=0)      # Üst bar
        self.root.rowconfigure(1, weight=1)      # İçerik
        self.root.rowconfigure(2, weight=0)      # Alt bar

        self._ust_bar()
        self._sol_panel()
        self._sag_panel()
        self._alt_bar()

    # ── Üst Bar ──────────────────────────────────────────────────────────────
    def _ust_bar(self):
        p = self.palet
        bar = tk.Frame(self.root, bg=p["bar"], height=46)
        bar.grid(row=0, column=0, columnspan=2, sticky="nsew")
        bar.grid_propagate(False)
        bar.columnconfigure(0, weight=0)
        bar.columnconfigure(1, weight=1)
        bar.columnconfigure(2, weight=0)

        # Logo / başlık
        tk.Label(bar,
                 text="  📚  StudyWithMe",
                 font=("Segoe UI", 12, "bold"),
                 bg=p["bar"], fg=p["accent"]
                 ).grid(row=0, column=0, sticky="w", padx=(10, 0))

        # Alt başlık
        tk.Label(bar,
                 text="Kişiselleştirilmiş Çalışma Asistanı",
                 font=("Segoe UI", 9),
                 bg=p["bar"], fg=p["fg2"]
                 ).grid(row=0, column=1, sticky="w", padx=8)

        # Saat
        self.saat_lbl = tk.Label(bar, text="00:00:00",
                                  font=("Consolas", 13, "bold"),
                                  bg=p["bar"], fg=p["accent"], padx=14)
        self.saat_lbl.grid(row=0, column=2, sticky="e")

    # ── Sol Panel: Video ──────────────────────────────────────────────────────
    def _sol_panel(self):
        self.video_canvas = tk.Canvas(self.root, bg="#06060e",
                                       highlightthickness=0)
        self.video_canvas.grid(row=1, column=0, sticky="nsew")

    # ── Sağ Panel ─────────────────────────────────────────────────────────────
    def _sag_panel(self):
        p = self.palet
        sag = tk.Frame(self.root, bg=p["bg"], width=320)
        sag.grid(row=1, column=1, sticky="nsew")
        sag.grid_propagate(False)   # İçerik genişletmesin
        sag.columnconfigure(0, weight=1)
        # Satır ağırlıkları
        sag.rowconfigure(0, weight=0)   # Pomodoro
        sag.rowconfigure(1, weight=0)   # Motivasyon
        sag.rowconfigure(2, weight=3)   # Kamera (kare)
        sag.rowconfigure(3, weight=2)   # Görev + Not

        self._pomodoro_blogu(sag)
        self._motivasyon_blogu(sag)
        self._kamera_blogu(sag)
        self._alt_sag(sag)

    # -- Pomodoro -------------------------------------------------------------
    def _pomodoro_blogu(self, parent):
        p = self.palet
        f = tk.Frame(parent, bg=p["panel"])
        f.grid(row=0, column=0, sticky="nsew", padx=8, pady=(8, 2))
        f.columnconfigure(0, weight=1)

        # Timer
        self.timer_lbl = tk.Label(f, textvariable=self.sv_timer,
                                   font=("Consolas", 46, "bold"),
                                   bg=p["panel"], fg=p["timer"])
        self.timer_lbl.grid(row=0, column=0, pady=(10, 0))

        self.durum_lbl = tk.Label(f, textvariable=self.sv_durum,
                                   font=("Segoe UI", 9),
                                   bg=p["panel"], fg=p["fg2"])
        self.durum_lbl.grid(row=1, column=0)

        self.pom_no_lbl = tk.Label(f, textvariable=self.sv_pom_no,
                                    font=("Segoe UI Emoji", 10),
                                    bg=p["panel"], fg=p["fg2"])
        self.pom_no_lbl.grid(row=2, column=0, pady=(0, 4))

        # İlerleme çubuğu
        style = ttk.Style()
        style.configure("P.Horizontal.TProgressbar",
                        troughcolor=p["entry"], background=p["accent"],
                        borderwidth=0, relief="flat")
        self.ilerleme = ttk.Progressbar(f, style="P.Horizontal.TProgressbar",
                                         orient="horizontal",
                                         mode="determinate", maximum=100)
        self.ilerleme.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 6))

        # Kontrol butonları
        ctrl = tk.Frame(f, bg=p["panel"])
        ctrl.grid(row=4, column=0, pady=(0, 10))
        bst = dict(bg=p["btn"], fg=p["btn_fg"],
                   activebackground=p["btn_act"],
                   activeforeground=p["btn_fg"],
                   relief="flat", font=("Segoe UI", 13),
                   cursor="hand2", padx=16, pady=5)
        self.btn_baslat   = tk.Button(ctrl, text="▶", command=self._pom_baslat, **bst)
        self.btn_duraklat = tk.Button(ctrl, text="⏸", command=self._pom_duraklat,
                                       state="disabled", **bst)
        self.btn_sifirla  = tk.Button(ctrl, text="↺", command=self._pom_sifirla, **bst)
        self.btn_baslat.grid(row=0, column=0, padx=3)
        self.btn_duraklat.grid(row=0, column=1, padx=3)
        self.btn_sifirla.grid(row=0, column=2, padx=3)

    # -- Motivasyon -----------------------------------------------------------
    def _motivasyon_blogu(self, parent):
        p = self.palet
        f = tk.Frame(parent, bg=p["panel2"])
        f.grid(row=1, column=0, sticky="nsew", padx=8, pady=2)
        f.columnconfigure(0, weight=1)
        f.columnconfigure(1, weight=0)

        self.motiv_lbl = tk.Label(
            f, textvariable=self.sv_motivasyon,
            font=("Segoe UI", 10, "italic"),
            bg=p["panel2"], fg=p["fg"],
            wraplength=320, justify="center", pady=10,
        )
        self.motiv_lbl.grid(row=0, column=0, sticky="ew", padx=12)

        tk.Button(f, text="↻",
                  command=lambda: self.sv_motivasyon.set(rastgele_motivasyon()),
                  bg=p["panel2"], fg=p["fg2"],
                  activebackground=p["panel2"],
                  relief="flat", font=("Segoe UI", 11),
                  cursor="hand2", bd=0,
                  ).grid(row=0, column=1, padx=(0, 8))

    # -- Kamera (kare oran) ---------------------------------------------------
    def _kamera_blogu(self, parent):
        p = self.palet
        f = tk.Frame(parent, bg=p["panel"])
        f.grid(row=2, column=0, sticky="nsew", padx=8, pady=2)
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)

        # Başlık satırı
        ust = tk.Frame(f, bg=p["panel"])
        ust.grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 2))
        ust.columnconfigure(0, weight=1)

        tk.Label(ust, text="📷  Odak Analizi",
                 font=("Segoe UI", 9, "bold"),
                 bg=p["panel"], fg=p["fg2"]
                 ).grid(row=0, column=0, sticky="w")

        self.btn_kamera = tk.Button(
            ust, textvariable=self.sv_kam_btn,
            command=self._kamera_toggle,
            bg=p["btn"], fg=p["btn_fg"], activebackground=p["btn_act"],
            relief="flat", font=("Segoe UI", 8), cursor="hand2", pady=2,
        )
        self.btn_kamera.grid(row=0, column=1)

        # Kamera canvas – KARE oran (configure event ile)
        self.kamera_canvas = tk.Canvas(
            f, bg="#000000",
            highlightthickness=1,
            highlightbackground=p["border"],
        )
        self.kamera_canvas.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 2))
        self.kamera_canvas.create_text(
            150, 80, text="Kamera kapalı",
            fill="#2a2a44", font=("Segoe UI", 9),
        )
        # Kare oran: genişlik = yükseklik
        self.kamera_canvas.bind("<Configure>", self._kamera_canvas_boyut)

        # Odak bar + etiket
        style = ttk.Style()
        style.configure("O.Horizontal.TProgressbar",
                        troughcolor=p["entry"], background=p["accent"],
                        borderwidth=0)
        self.odak_bar = ttk.Progressbar(f, style="O.Horizontal.TProgressbar",
                                         orient="horizontal",
                                         mode="determinate", maximum=100)
        self.odak_bar["value"] = 100
        self.odak_bar.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 2))

        self.odak_lbl = tk.Label(f, text="✔  Odaklı",
                                  font=("Consolas", 8),
                                  bg=p["panel"], fg=p["accent"])
        self.odak_lbl.grid(row=3, column=0, sticky="w", padx=10, pady=(0, 6))

    def _kamera_canvas_boyut(self, event):
        """Kamera canvas'ı configure event'i - genişlik değiştirme, sadece not et."""
        # width/height set etmek sütun oranını bozar; kare kırpma UI'da yapılıyor
        pass

    # -- Alt Sağ: Görev | Not -------------------------------------------------
    def _alt_sag(self, parent):
        p = self.palet
        f = tk.Frame(parent, bg=p["bg"])
        f.grid(row=3, column=0, sticky="nsew", padx=0, pady=0)
        f.columnconfigure(0, weight=1)
        f.columnconfigure(1, weight=1)
        f.rowconfigure(0, weight=1)
        self._gorev_bolumu(f)
        self._not_bolumu(f)

    def _gorev_bolumu(self, parent):
        p = self.palet
        f = tk.Frame(parent, bg=p["panel"])
        f.grid(row=0, column=0, sticky="nsew", padx=(8, 2), pady=4)
        f.columnconfigure(0, weight=1)
        f.rowconfigure(2, weight=1)

        tk.Label(f, text="✅  Görevler",
                 font=("Segoe UI", 9, "bold"),
                 bg=p["panel"], fg=p["fg2"]
                 ).grid(row=0, column=0, sticky="w", padx=8, pady=(8, 4))

        giris = tk.Frame(f, bg=p["panel"])
        giris.grid(row=1, column=0, sticky="ew", padx=6, pady=2)
        giris.columnconfigure(0, weight=1)

        self.gorev_entry = tk.Entry(giris, textvariable=self.sv_gorev_txt,
                                     bg=p["entry"], fg=p["fg"],
                                     insertbackground=p["fg"],
                                     relief="flat", font=("Segoe UI", 9))
        self.gorev_entry.grid(row=0, column=0, sticky="ew", ipady=4)
        self.gorev_entry.bind("<Return>", lambda e: self._gorev_ekle())

        self.btn_gorev_ekle = tk.Button(giris, text="+",
                                         command=self._gorev_ekle,
                                         state="disabled",
                                         bg=p["accent"], fg="#fff",
                                         activebackground=p["accent2"],
                                         relief="flat",
                                         font=("Segoe UI", 11, "bold"),
                                         cursor="hand2", padx=8)
        self.btn_gorev_ekle.grid(row=0, column=1, padx=(2, 0))

        lb_f = tk.Frame(f, bg=p["panel"])
        lb_f.grid(row=2, column=0, sticky="nsew", padx=6, pady=2)
        lb_f.columnconfigure(0, weight=1)
        lb_f.rowconfigure(0, weight=1)

        self.gorev_lb = tk.Listbox(lb_f, bg=p["entry"], fg=p["fg"],
                                    selectbackground=p["accent"],
                                    relief="flat", font=("Segoe UI", 8),
                                    activestyle="none")
        self.gorev_lb.grid(row=0, column=0, sticky="nsew")
        sb = tk.Scrollbar(lb_f, orient="vertical", command=self.gorev_lb.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.gorev_lb.configure(yscrollcommand=sb.set)

        mb = tk.Frame(f, bg=p["panel"])
        mb.grid(row=3, column=0, sticky="ew", padx=6, pady=(2, 2))
        mb.columnconfigure((0, 1, 2), weight=1)
        bst = dict(bg=p["btn"], fg=p["btn_fg"],
                   activebackground=p["btn_act"],
                   relief="flat", font=("Segoe UI", 7),
                   cursor="hand2", pady=3)
        tk.Button(mb, text="✔ Tamamla", command=self._gorev_tamamla, **bst
                  ).grid(row=0, column=0, sticky="ew", padx=1)
        tk.Button(mb, text="✖ Sil", command=self._gorev_sil, **bst
                  ).grid(row=0, column=1, sticky="ew", padx=1)
        tk.Button(mb, text="↕ Sırala", command=self._gorev_sirala, **bst
                  ).grid(row=0, column=2, sticky="ew", padx=1)

        self.gorev_oran_lbl = tk.Label(f, text="%0 tamamlandı",
                                        bg=p["panel"], fg=p["fg2"],
                                        font=("Segoe UI", 7))
        self.gorev_oran_lbl.grid(row=4, column=0, sticky="w",
                                  padx=8, pady=(0, 6))

    def _not_bolumu(self, parent):
        p = self.palet
        f = tk.Frame(parent, bg=p["panel"])
        f.grid(row=0, column=1, sticky="nsew", padx=(2, 8), pady=4)
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)

        tk.Label(f, text="📝  Kısa Notlar",
                 font=("Segoe UI", 9, "bold"),
                 bg=p["panel"], fg=p["fg2"]
                 ).grid(row=0, column=0, sticky="w", padx=8, pady=(8, 4))

        self.not_text = tk.Text(f, bg=p["entry"], fg=p["fg"],
                                 insertbackground=p["fg"],
                                 relief="flat", font=("Segoe UI", 8),
                                 wrap="word", padx=6, pady=4)
        self.not_text.grid(row=1, column=0, sticky="nsew", padx=6, pady=2)

        mb = tk.Frame(f, bg=p["panel"])
        mb.grid(row=2, column=0, sticky="ew", padx=6, pady=(2, 6))
        mb.columnconfigure((0, 1), weight=1)
        bst = dict(bg=p["btn"], fg=p["btn_fg"],
                   activebackground=p["btn_act"],
                   relief="flat", font=("Segoe UI", 7),
                   cursor="hand2", pady=3)
        tk.Button(mb, text="💾 Kaydet", command=self._not_kaydet, **bst
                  ).grid(row=0, column=0, sticky="ew", padx=1)
        tk.Button(mb, text="🗑 Temizle", command=self._not_temizle, **bst
                  ).grid(row=0, column=1, sticky="ew", padx=1)

    # ── Alt Bar ───────────────────────────────────────────────────────────────
    def _alt_bar(self):
        p = self.palet
        bar = tk.Frame(self.root, bg=p["bar"], height=52)
        bar.grid(row=2, column=0, columnspan=2, sticky="nsew")
        bar.grid_propagate(False)
        for i in range(5):
            bar.columnconfigure(i, weight=1)
        bst = dict(bg=p["btn"], fg=p["btn_fg"],
                   activebackground=p["btn_act"],
                   relief="flat", font=("Segoe UI", 9, "bold"),
                   cursor="hand2", pady=6, padx=8)
        tk.Button(bar, text="🎨  Tema & Ayarlar",
                  command=self._ayarlar_ac, **bst
                  ).grid(row=0, column=0, sticky="ew", padx=6, pady=8)
        self.btn_muzik = tk.Button(bar, textvariable=self.sv_muzik_btn,
                                    command=self._muzik_toggle, **bst)
        self.btn_muzik.grid(row=0, column=1, sticky="ew", padx=4, pady=8)
        tk.Button(bar, text="📂  Ses Dosyası",
                  command=self._muzik_dosya_sec, **bst
                  ).grid(row=0, column=2, sticky="ew", padx=4, pady=8)
        tk.Button(bar, text="💾  Oturumu Kaydet",
                  command=self._oturum_kaydet, **bst
                  ).grid(row=0, column=3, sticky="ew", padx=4, pady=8)
        tk.Button(bar, text="📤  Dışa Aktar",
                  command=self._disaya_aktar, **bst
                  ).grid(row=0, column=4, sticky="ew", padx=6, pady=8)

    # =========================================================================
    # Video Başlatma
    # =========================================================================
    def _video_baslat(self):
        self.root.update_idletasks()
        w = self.video_canvas.winfo_width()
        h = self.video_canvas.winfo_height()
        if w < 2 or h < 2:
            self.root.after(100, self._video_baslat)
            return
        self.video_oynatici = VideoOynatici(self.video_canvas, self.aktif_video)
        self.video_oynatici.baslat(w, h)
        # Pencere boyutu değişince videoyu yeniden boyutlandır
        self.video_canvas.bind("<Configure>", self._video_boyut)

    def _video_boyut(self, event):
        if hasattr(self, "video_oynatici"):
            self.video_oynatici.w = event.width
            self.video_oynatici.h = event.height

    # =========================================================================
    # Timer
    # =========================================================================
    def _timer_dongusu(self):
        self.pomodoro.tick()
        try:
            self.saat_lbl.configure(text=time.strftime("%H:%M:%S"))
        except Exception:
            pass
        self.root.after(TIMER_MS, self._timer_dongusu)

    def _pom_tick(self, gecen, durum):
        self.sv_timer.set(self.pomodoro.suresi_formatla())
        self.sv_durum.set(self.pomodoro.durum_etiketi())
        self.ilerleme["value"] = int(self.pomodoro.ilerleme_orani() * 100)

    def _pom_bitis(self, yeni_durum, say):
        self.sv_pom_no.set(f"🍅  {say}")
        self.sv_motivasyon.set(rastgele_motivasyon("mola"))
        self.ses_mgr.efekt_cal("bitis.wav")

    # =========================================================================
    # Pomodoro
    # =========================================================================
    def _pom_baslat(self):
        self.pomodoro.baslat()
        self.btn_baslat.configure(state="disabled")
        self.btn_duraklat.configure(state="normal")
        self.ses_mgr.cal(dongu=True)

    def _pom_duraklat(self):
        devam = self.pomodoro.duraklat_devam()
        self.btn_duraklat.configure(text="▶" if not devam else "⏸")

    def _pom_sifirla(self):
        self.pomodoro.sifirla()
        self.btn_baslat.configure(state="normal")
        self.btn_duraklat.configure(state="disabled", text="⏸")
        self.ilerleme["value"] = 0
        self.sv_timer.set("00:00")
        self.sv_durum.set("⏸  Beklemede")
        self.ses_mgr.durdur()

    # =========================================================================
    # Kamera
    # =========================================================================
    def _kamera_toggle(self):
        if self._kamera_aktif:
            self.kamera.durdur()
            self._kamera_aktif = False
            self.sv_kam_btn.set("📷  Kamerayı Aç")
            self.kamera_canvas.delete("all")
            self.kamera_canvas.create_text(
                self.kamera_canvas.winfo_width() // 2 or 150,
                self.kamera_canvas.winfo_height() // 2 or 80,
                text="Kamera kapalı", fill="#2a2a44",
                font=("Segoe UI", 9))
        else:
            if self.kamera.baslat():
                self._kamera_aktif = True
                self.sv_kam_btn.set("🔴  Kapat")
            else:
                messagebox.showwarning("Kamera",
                                       "Kamera açılamadı.\nOpenCV + webcam gerekli.",
                                       parent=self.root)

    def _kamera_geldi(self, sonuc):
        self._son_kamera = sonuc
        try:
            self.root.after(0, self._kamera_ui)
        except Exception:
            pass

    def _kamera_ui(self):
        if self._son_kamera is None:
            return
        s = self._son_kamera
        gorsel = s.get("gorsel_rgb")

        if gorsel is not None and PIL_MEVCUT:
            try:
                self.kamera_canvas.update_idletasks()
                cw = self.kamera_canvas.winfo_width()
                ch = self.kamera_canvas.winfo_height()
                boyut = min(cw, ch) if (cw > 1 and ch > 1) else 200
                img = Image.fromarray(gorsel)
                # Kare kırp (merkez)
                sw, sh = img.size
                kare = min(sw, sh)
                sol = (sw - kare) // 2
                ust = (sh - kare) // 2
                img = img.crop((sol, ust, sol + kare, ust + kare))
                img = img.resize((boyut, boyut), Image.LANCZOS)
                self._kam_img = ImageTk.PhotoImage(img)
                self.kamera_canvas.delete("all")
                self.kamera_canvas.create_image(0, 0, anchor="nw",
                                                image=self._kam_img)
            except Exception as e:
                print(f"[KameraUI] {e}")

        # Odak göstergesi
        tel_var  = s.get("telefon_var", False)
        yuz_say  = len(s.get("yuzler", []))
        yuz_yok  = s.get("yuz_yok_ardisik", 0)

        if tel_var:
            self.odak_bar["value"] = 0
            self.odak_lbl.configure(text="📵  Telefon!", fg="#ff5252")
        elif yuz_say > 0:
            self.odak_bar["value"] = 100
            self.odak_lbl.configure(text=f"✔  Odaklı  ({yuz_say} yüz)",
                                    fg=self.palet["accent"])
        else:
            self.odak_bar["value"] = max(0, 100 - yuz_yok * 5)
            self.odak_lbl.configure(text=f"⚠  Yüz yok ({yuz_yok}/20)",
                                    fg="#ffab40")

        bildirim, mesaj = telefon_bildirim_karar(s)
        if bildirim and not self._uyari_goster:
            self._uyari_ac(mesaj)
            self.ses_mgr.efekt_cal("bildirim.wav")

    # =========================================================================
    # Uyarı Overlay
    # =========================================================================
    def _uyari_ac(self, mesaj: str):
        if self._uyari_goster:
            return
        self._uyari_goster = True
        pnc = tk.Toplevel(self.root)
        self._uyari_pencere = pnc
        pnc.configure(bg="#c62828")
        pnc.attributes("-topmost", True)
        pnc.overrideredirect(True)
        self.root.update_idletasks()
        x, y = self.root.winfo_x(), self.root.winfo_y()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        pnc.geometry(f"{w}x{h}+{x}+{y}")
        ic = tk.Frame(pnc, bg="#c62828")
        ic.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(ic, text="📵", font=("Segoe UI Emoji", 64),
                 bg="#c62828", fg="#fff").pack(pady=(0, 10))
        tk.Label(ic, text=mesaj,
                 font=("Segoe UI", 22, "bold"),
                 bg="#c62828", fg="#fff",
                 wraplength=w - 120, justify="center").pack(pady=(0, 20))
        tk.Button(ic, text="  ✖  Kapat  ",
                  font=("Segoe UI", 13, "bold"),
                  bg="#fff", fg="#c62828",
                  activebackground="#ffcccc",
                  relief="flat", cursor="hand2", padx=20, pady=10,
                  command=self._uyari_kapat).pack(pady=10)
        self._uyari_say_lbl = tk.Label(ic, text="5 saniye sonra kapanır...",
                                        font=("Segoe UI", 10),
                                        bg="#c62828", fg="#ffcccc")
        self._uyari_say_lbl.pack()
        pnc.bind("<Button-1>", self._uyari_kapat)
        self._uyari_sayac = 5
        self._geri_say()

    def _geri_say(self):
        if not self._uyari_goster:
            return
        self._uyari_sayac -= 1
        if self._uyari_sayac <= 0:
            self._uyari_kapat()
            return
        try:
            self._uyari_say_lbl.configure(
                text=f"{self._uyari_sayac} saniye sonra kapanır...")
        except Exception:
            pass
        self.root.after(1000, self._geri_say)

    def _uyari_kapat(self, _=None):
        self._uyari_goster = False
        try:
            if self._uyari_pencere:
                self._uyari_pencere.destroy()
                self._uyari_pencere = None
        except Exception:
            pass

    # =========================================================================
    # Müzik
    # =========================================================================
    def _muzik_toggle(self):
        if self.ses_mgr.calıyor:
            self.ses_mgr.durdur()
            self.sv_muzik_btn.set("▶  Müzik")
        else:
            self.ses_mgr.cal(dongu=True)
            self.sv_muzik_btn.set("⏹  Durdur")

    def _muzik_dosya_sec(self):
        yol = self.ses_mgr.ozel_dosya_sec()
        if yol:
            self.aktif_ses_adi = "Özel Ses..."
            self.ses_mgr.cal(dongu=True)
            self.sv_muzik_btn.set("⏹  Durdur")

    # =========================================================================
    # Ayarlar
    # =========================================================================
    def _ayarlar_ac(self):
        AyarlarPopup(self.root, self)

    # =========================================================================
    # Görev
    # =========================================================================
    def _gorev_btn_guncelle(self, *_):
        st = "normal" if self.sv_gorev_txt.get().strip() else "disabled"
        self.btn_gorev_ekle.configure(state=st)

    def _gorev_ekle(self):
        if self.gorev_mgr.ekle(self.sv_gorev_txt.get()):
            self.sv_gorev_txt.set("")
            self._gorev_lb_yenile()

    def _gorev_tamamla(self):
        s = self.gorev_lb.curselection()
        if s:
            self.gorev_mgr.tamamla(s[0])
            self._gorev_lb_yenile()

    def _gorev_sil(self):
        s = self.gorev_lb.curselection()
        if s:
            self.gorev_mgr.sil(s[0])
            self._gorev_lb_yenile()

    def _gorev_sirala(self):
        self.gorev_mgr.sirala()
        self._gorev_lb_yenile()

    def _gorev_lb_yenile(self):
        self.gorev_lb.delete(0, tk.END)
        for g in self.gorev_mgr.gorevler:
            self.gorev_lb.insert(tk.END,
                ("✔ " if g["tamamlandi"] else "○ ") + g["metin"])
        oran = int(self.gorev_mgr.tamamlanma_orani() * 100)
        self.gorev_oran_lbl.configure(text=f"%{oran} tamamlandı")

    # =========================================================================
    # Notlar
    # =========================================================================
    def _not_kaydet(self):
        txt = self.not_text.get("1.0", tk.END).strip()
        if txt:
            for s in txt.split("\n"):
                if s.strip():
                    vk.not_ekle(s)
            messagebox.showinfo("Kaydedildi", "Notlar kaydedildi.",
                                parent=self.root)

    def _not_temizle(self):
        if messagebox.askyesno("Emin misin?", "Tüm notları sil?",
                                parent=self.root):
            vk.notlari_temizle()
            self.not_text.delete("1.0", tk.END)

    # =========================================================================
    # Kaydet / Dışa Aktar
    # =========================================================================
    def _oturum_kaydet(self):
        ist = self.pomodoro.istatistik_ozet()
        tam = sum(1 for g in self.gorev_mgr.gorevler if g["tamamlandi"])
        oturum = (f"{time.strftime('%Y-%m-%d %H:%M')} | "
                  f"Pomodoro:{ist['tamamlanan_pomodoro']} | "
                  f"Süre:{ist['toplam_calisma_dk']}dk | Görev:{tam}")
        vk.gecmis_kaydet(oturum)
        vk.ayarlari_kaydet({
            "palet":    self.aktif_palet_adi,
            "ses":      self.aktif_ses_adi,
            "on_ayar":  self.sv_on_ayar.get(),
            "video":    self.aktif_video,
        })
        messagebox.showinfo(
            "Kaydedildi",
            f"Pomodoro: {ist['tamamlanan_pomodoro']}\n"
            f"Süre: {ist['toplam_calisma_dk']} dk\nGörev: {tam}",
            parent=self.root)

    def _disaya_aktar(self):
        yol = filedialog.asksaveasfilename(
            title="Kaydet", defaultextension=".txt",
            filetypes=[("Metin", "*.txt"), ("Tüm", "*.*")],
            parent=self.root)
        if yol:
            satirlar = vk.gecmisi_yukle(200)
            vk.gecmis_txt_disa_aktar(yol, satirlar)
            messagebox.showinfo("Dışa Aktarıldı",
                                f"{len(satirlar)} kayıt aktarıldı.",
                                parent=self.root)

    # =========================================================================
    # Ayar Yükle
    # =========================================================================
    def _ayar_yukle(self):
        a = vk.ayarlari_yukle()
        self.aktif_palet_adi = a.get("palet", "Karanlık")
        ses = a.get("ses", "Sessizlik")
        if ses in SES_PROFILLERI:
            self.aktif_ses_adi = ses
            self.ses_mgr.profil_sec(ses)
        vid = a.get("video", "")
        if vid:
            # Önce mutlak yol dene, sonra assets içinde ara
            for deneme in [vid, os.path.join(ASSETS, os.path.basename(vid))]:
                if os.path.exists(os.path.abspath(deneme)):
                    self.aktif_video = os.path.abspath(deneme)
                    break
        try:
            i = int(a.get("on_ayar", "0"))
            self.pomodoro.on_ayar_sec(i)
            self.sv_on_ayar.set(POMODORO_ON_AYARLAR[i][3])
        except Exception:
            pass

    # =========================================================================
    # Çıkış
    # =========================================================================
    def _cikis(self):
        self.ses_mgr.durdur()
        self.kamera.durdur()
        if hasattr(self, "video_oynatici"):
            self.video_oynatici.durdur()
        self.root.destroy()


# =============================================================================
def main():
    root = tk.Tk()
    try:
        root.iconbitmap(kaynak_yolu("assets", "icon.ico"))
    except Exception:
        pass   # ikon yoksa varsayılanla devam
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    stil = ttk.Style()
    try: stil.theme_use("clam")
    except Exception: pass
    StudyWithMeApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
