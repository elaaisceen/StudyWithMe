# =============================================================================
# veri_kayit.py – StudyWithMe
# Kalıcı .txt dosya okuma/yazma: notlar, oturum geçmişi, ayarlar.
# seek(), tell(), writelines(), readlines(), split() kullanımları.
# =============================================================================

import os
import time

from yollar import yazilabilir_yol
VERILER_KLASOR = yazilabilir_yol("veriler")
NOTLAR_DOSYA   = os.path.join(VERILER_KLASOR, "notlar.txt")
GECMIS_DOSYA   = os.path.join(VERILER_KLASOR, "calisma_gecmisi.txt")
AYARLAR_DOSYA  = os.path.join(VERILER_KLASOR, "ayarlar.txt")

def dosyalari_hazirla():
    os.makedirs(VERILER_KLASOR, exist_ok=True)
    for yol in (NOTLAR_DOSYA, GECMIS_DOSYA):
        if not os.path.exists(yol):
            try:
                with open(yol, 'w', encoding='utf-8') as f:
                    f.write("")
            except Exception as hata:
                print(f"[VeriKayıt] {yol}: {hata}")
    if not os.path.exists(AYARLAR_DOSYA):
        ayarlari_kaydet({"tema": "Gece Mavisi", "ses": "Sessizlik", "on_ayar": "0"})


# ---------------------------------------------------------------------------
# Ayarlar – dict ↔ anahtar=değer
# ---------------------------------------------------------------------------

def ayarlari_yukle() -> dict:
    ayarlar = {}
    try:
        with open(AYARLAR_DOSYA, 'r', encoding='utf-8') as f:
            satirlar = f.readlines()
        for satir in satirlar:
            satir = satir.strip()
            if '=' in satir:
                anahtar, deger = satir.split('=', 1)
                ayarlar[anahtar.strip()] = deger.strip()
    except FileNotFoundError:
        pass
    except Exception as hata:
        print(f"[VeriKayıt] Ayar okuma: {hata}")
    return ayarlar


def ayarlari_kaydet(ayarlar: dict):
    try:
        with open(AYARLAR_DOSYA, 'w', encoding='utf-8') as f:
            for k, v in ayarlar.items():
                f.write(f"{k}={v}\n")
    except Exception as hata:
        print(f"[VeriKayıt] Ayar yazma: {hata}")


def ayar_guncelle(anahtar: str, deger: str):
    a = ayarlari_yukle()
    a[anahtar] = deger
    ayarlari_kaydet(a)


# ---------------------------------------------------------------------------
# Notlar
# ---------------------------------------------------------------------------

def not_ekle(metin: str):
    metin = metin.strip()
    if not metin:
        return
    satir = f"[{time.strftime('%Y-%m-%d %H:%M')}] {metin}\n"
    try:
        with open(NOTLAR_DOSYA, 'a', encoding='utf-8') as f:
            f.write(satir)
    except Exception as hata:
        print(f"[VeriKayıt] Not yazma: {hata}")


def notlari_yukle() -> list:
    try:
        with open(NOTLAR_DOSYA, 'r', encoding='utf-8') as f:
            satirlar = f.readlines()
        return [s.strip() for s in satirlar if s.strip()]
    except FileNotFoundError:
        return []
    except Exception as hata:
        print(f"[VeriKayıt] Not okuma: {hata}")
        return []


def notlari_temizle():
    try:
        with open(NOTLAR_DOSYA, 'w', encoding='utf-8') as f:
            f.write("")
    except Exception as hata:
        print(f"[VeriKayıt] Not temizle: {hata}")


def not_ara(anahtar: str) -> list:
    return [s for s in notlari_yukle() if anahtar.lower() in s.lower()]


# ---------------------------------------------------------------------------
# Çalışma geçmişi – writelines + seek/tell
# ---------------------------------------------------------------------------

def gecmis_kaydet(oturum_str: str):
    satir = oturum_str.strip() + "\n"
    try:
        with open(GECMIS_DOSYA, 'a', encoding='utf-8') as f:
            f.seek(0, 2)        # dosya sonuna git (seek kullanımı)
            konum = f.tell()    # mevcut boyut
            f.write(satir)
            yeni = f.tell()
            print(f"[VeriKayıt] Geçmiş +{yeni - konum} byte.")
    except Exception as hata:
        print(f"[VeriKayıt] Geçmiş yazma: {hata}")


def gecmisi_yukle(son_n: int = 20) -> list:
    try:
        with open(GECMIS_DOSYA, 'r', encoding='utf-8') as f:
            tum = f.readlines()
        son = tum[-son_n:]
        # split kullanımı – tarih ayrıştırma
        islenler = []
        for satir in son:
            satir = satir.strip()
            if satir:
                # format: "2025-01-01 10:00 | Pomodoro:3 | ..."
                parcalar = satir.split("|")
                islenler.append(satir)
        return islenler
    except FileNotFoundError:
        return []
    except Exception as hata:
        print(f"[VeriKayıt] Geçmiş okuma: {hata}")
        return []


def gecmis_txt_disa_aktar(cikti_yolu: str, satirlar: list):
    """writelines() kullanımı."""
    try:
        hazir = [s + "\n" for s in satirlar if s.strip()]
        with open(cikti_yolu, 'w', encoding='utf-8') as f:
            f.writelines(hazir)
    except Exception as hata:
        print(f"[VeriKayıt] writelines: {hata}")


def dosya_boyutu(yol: str) -> int:
    try:
        with open(yol, 'r', encoding='utf-8') as f:
            f.seek(0, 2)
            return f.tell()
    except Exception:
        return 0
