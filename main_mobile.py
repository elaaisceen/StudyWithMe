# =============================================================================
# mobile/main_mobile.py – StudyWithMe Mobil (Kivy)
# Android / iOS için Kivy tabanlı arayüz.
# İş mantığını masaüstüyle paylaşır: asistan_mantik.py doğrudan import edilir.
# Buildozer ile .apk üretilebilir.
# =============================================================================

import sys
import os

# Üst klasördeki modüllere erişim
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, Ellipse, Line
from kivy.uix.popup import Popup

import math
import time

# Ortak iş mantığı (masaüstüyle aynı)
from asistan_mantik import (
    TEMALAR, SES_PROFILLERI, AVATAR_TANIM, POMODORO_ON_AYARLAR,
    PomodoroYonetici, GorevYonetici, OturumIstatistik,
    avatar_durumu_hesapla, rastgele_motivasyon,
)
import veri_kayit as vk

# Renk yardımcısı: hex → Kivy RGBA (0-1)
def hex_rgba(h: str, a: float = 1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    return r, g, b, a


# ---------------------------------------------------------------------------
# Ana Ekran
# ---------------------------------------------------------------------------

class AnaSayfa(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.pomodoro  = PomodoroYonetici(0)
        self.gorev_mgr = GorevYonetici()
        self.tema      = TEMALAR["Gece Mavisi"]
        self._timer_ev = None

        self.pomodoro.callback_ekle(
            bitis_cb=self._pom_bitis,
            tick_cb=self._pom_tick,
        )

        self._arayuz_olustur()

    def _arayuz_olustur(self):
        t = self.tema
        ana = BoxLayout(orientation="vertical", padding=12, spacing=8)

        # Başlık
        baslik = Label(
            text="📚 StudyWithMe",
            font_size="20sp", bold=True,
            color=hex_rgba(t["baslik_fg"]),
            size_hint=(1, 0.07),
        )
        ana.add_widget(baslik)

        # Pomodoro Timer
        self.timer_lbl = Label(
            text="00:00",
            font_size="48sp", bold=True,
            color=hex_rgba(t["timer_fg"]),
            size_hint=(1, 0.18),
        )
        ana.add_widget(self.timer_lbl)

        self.durum_lbl = Label(
            text="⏸ Beklemede",
            font_size="14sp",
            color=hex_rgba(t["accent"]),
            size_hint=(1, 0.06),
        )
        ana.add_widget(self.durum_lbl)

        # Kontrol butonları
        ctrl = GridLayout(cols=3, size_hint=(1, 0.08), spacing=6)
        btn_stil = dict(
            background_color=hex_rgba(t["btn_bg"]),
            color=hex_rgba(t["btn_fg"]),
            bold=True,
        )
        self.btn_baslat = Button(text="▶ Başlat", **btn_stil)
        self.btn_baslat.bind(on_press=self._pom_baslat)
        ctrl.add_widget(self.btn_baslat)

        self.btn_duraklat = Button(text="⏸", disabled=True, **btn_stil)
        self.btn_duraklat.bind(on_press=self._pom_duraklat)
        ctrl.add_widget(self.btn_duraklat)

        btn_sifirla = Button(text="↺", **btn_stil)
        btn_sifirla.bind(on_press=lambda x: self._pom_sifirla())
        ctrl.add_widget(btn_sifirla)
        ana.add_widget(ctrl)

        # Pomodoro sayacı
        self.pom_no_lbl = Label(
            text="🍅 0",
            font_size="13sp",
            color=hex_rgba(t["baslik_fg"]),
            size_hint=(1, 0.05),
        )
        ana.add_widget(self.pom_no_lbl)

        # Motivasyon
        self.motiv_lbl = Label(
            text=rastgele_motivasyon(),
            font_size="11sp",
            color=hex_rgba(t["fg"]),
            size_hint=(1, 0.07),
            italic=True,
        )
        ana.add_widget(self.motiv_lbl)

        # Görev girişi
        gorev_satir = BoxLayout(size_hint=(1, 0.07), spacing=6)
        self.gorev_input = TextInput(
            hint_text="Yeni görev...",
            multiline=False,
            size_hint=(0.75, 1),
            background_color=hex_rgba(t["entry_bg"]),
            foreground_color=hex_rgba(t["fg"]),
        )
        self.gorev_input.bind(on_text_validate=lambda x: self._gorev_ekle())
        gorev_satir.add_widget(self.gorev_input)

        btn_ekle = Button(
            text="Ekle",
            size_hint=(0.25, 1),
            background_color=hex_rgba(t["btn_bg"]),
            color=hex_rgba(t["btn_fg"]),
        )
        btn_ekle.bind(on_press=lambda x: self._gorev_ekle())
        gorev_satir.add_widget(btn_ekle)
        ana.add_widget(gorev_satir)

        # Görev listesi
        self.gorev_kutu = BoxLayout(
            orientation="vertical",
            size_hint=(1, 0.3),
            spacing=4,
        )
        sv = ScrollView(size_hint=(1, 0.3))
        sv.add_widget(self.gorev_kutu)
        ana.add_widget(sv)

        # Alt butonlar
        alt = GridLayout(cols=2, size_hint=(1, 0.08), spacing=6)
        btn_kaydet = Button(
            text="💾 Kaydet",
            background_color=hex_rgba(t["btn_bg"]),
            color=hex_rgba(t["btn_fg"]),
        )
        btn_kaydet.bind(on_press=lambda x: self._oturum_kaydet())
        alt.add_widget(btn_kaydet)

        btn_motiv = Button(
            text="💡 Yeni Söz",
            background_color=hex_rgba(t["btn_bg"]),
            color=hex_rgba(t["btn_fg"]),
        )
        btn_motiv.bind(on_press=lambda x: self._yeni_motivasyon())
        alt.add_widget(btn_motiv)
        ana.add_widget(alt)

        with ana.canvas.before:
            Color(*hex_rgba(t["bg"]))
            self._bg_rect = Rectangle(pos=ana.pos, size=ana.size)
        ana.bind(pos=self._bg_guncelle, size=self._bg_guncelle)

        self.add_widget(ana)

    def _bg_guncelle(self, inst, val):
        self._bg_rect.pos  = inst.pos
        self._bg_rect.size = inst.size

    # -- Pomodoro --
    def _pom_baslat(self, *_):
        self.pomodoro.baslat()
        self.btn_baslat.disabled  = True
        self.btn_duraklat.disabled = False
        if self._timer_ev:
            self._timer_ev.cancel()
        self._timer_ev = Clock.schedule_interval(self._tick, 1)

    def _tick(self, dt):
        self.pomodoro.tick()

    def _pom_duraklat(self, *_):
        devam = self.pomodoro.duraklat_devam()
        self.btn_duraklat.text = "▶" if not devam else "⏸"

    def _pom_sifirla(self):
        self.pomodoro.sifirla()
        if self._timer_ev:
            self._timer_ev.cancel()
        self.btn_baslat.disabled   = False
        self.btn_duraklat.disabled = True
        self.timer_lbl.text  = "00:00"
        self.durum_lbl.text  = "⏸ Beklemede"

    def _pom_tick(self, gecen, durum):
        self.timer_lbl.text = self.pomodoro.suresi_formatla()
        self.durum_lbl.text = self.pomodoro.durum_etiketi()

    def _pom_bitis(self, yeni_durum, say):
        self.pom_no_lbl.text = f"🍅 {say}"
        self.motiv_lbl.text  = rastgele_motivasyon("mola")

    # -- Görev --
    def _gorev_ekle(self):
        metin = self.gorev_input.text.strip()
        if self.gorev_mgr.ekle(metin):
            self.gorev_input.text = ""
            self._gorev_listesi_yenile()

    def _gorev_listesi_yenile(self):
        self.gorev_kutu.clear_widgets()
        t = self.tema
        for i, g in enumerate(self.gorev_mgr.gorevler):
            satir = BoxLayout(size_hint=(1, None), height=36, spacing=4)
            lbl = Label(
                text=("✔ " if g["tamamlandi"] else "○ ") + g["metin"],
                color=hex_rgba(t["fg"]),
                halign="left", valign="middle",
                size_hint=(0.7, 1),
            )
            lbl.bind(size=lbl.setter("text_size"))
            satir.add_widget(lbl)

            idx = i
            btn_tam = Button(
                text="✔", size_hint=(0.15, 1),
                background_color=hex_rgba(t["btn_bg"]),
                color=hex_rgba(t["btn_fg"]),
            )
            btn_tam.bind(on_press=lambda x, ii=idx: self._gorev_tamamla(ii))
            satir.add_widget(btn_tam)

            btn_sil = Button(
                text="✖", size_hint=(0.15, 1),
                background_color=hex_rgba(t["btn_bg"]),
                color=hex_rgba(t["btn_fg"]),
            )
            btn_sil.bind(on_press=lambda x, ii=idx: self._gorev_sil(ii))
            satir.add_widget(btn_sil)

            self.gorev_kutu.add_widget(satir)

    def _gorev_tamamla(self, i):
        self.gorev_mgr.tamamla(i)
        self._gorev_listesi_yenile()

    def _gorev_sil(self, i):
        self.gorev_mgr.sil(i)
        self._gorev_listesi_yenile()

    # -- Oturum --
    def _oturum_kaydet(self):
        ist = self.pomodoro.istatistik_ozet()
        oturum_str = (
            f"{time.strftime('%Y-%m-%d %H:%M')} | "
            f"Pomodoro:{ist['tamamlanan_pomodoro']} | "
            f"Süre:{ist['toplam_calisma_dk']}dk"
        )
        vk.gecmis_kaydet(oturum_str)
        popup = Popup(
            title="Kaydedildi",
            content=Label(text=f"Pomodoro: {ist['tamamlanan_pomodoro']}\n"
                              f"Süre: {ist['toplam_calisma_dk']} dk"),
            size_hint=(0.7, 0.3),
        )
        popup.open()

    def _yeni_motivasyon(self):
        self.motiv_lbl.text = rastgele_motivasyon()


# ---------------------------------------------------------------------------
# Kivy App
# ---------------------------------------------------------------------------

class StudyWithMeMobileApp(App):
    def build(self):
        Window.clearcolor = (0.05, 0.1, 0.17, 1)
        sm = ScreenManager()
        sm.add_widget(AnaSayfa(name="ana"))
        return sm


if __name__ == "__main__":
    vk.dosyalari_hazirla()
    StudyWithMeMobileApp().run()
