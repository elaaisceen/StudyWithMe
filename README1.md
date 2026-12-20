# 📚 StudyWithMe – Kişiselleştirilmiş Ders Çalışma Asistanı

> BTS301 Görsel Programlama I – Dönem Projesi  
> Python 3.11+ · Tkinter · OpenCV · NumPy · Pillow

---

## ✨ Özellikler

| Özellik | Açıklama |
|---|---|
| ⏱ Pomodoro (İleri Sayar) | 00:00'dan başlar, hedef süreye ulaşınca turu tamamlar |
| 🎥 Gerçek Webcam Analizi | OpenCV ile canlı odak skoru; ≤ 0.50 → tam ekran kırmızı uyarı |
| 🎨 Animasyonlu Tema Kartları | 3 kart; sonsuz canvas animasyonu, tıklayarak tema değiştir |
| 🎵 Müzik / Ses | Hazır sesler + bilgisayardan dosya seç (filedialog) |
| ✅ Görev Listesi | Ekle / tamamla / sil / sırala |
| 📝 Hızlı Notlar | Kalıcı kayıt (notlar.txt) |
| ⚙ Ayarlar Popup | Tema · Ses · Pomodoro ön ayarı aynı pencerede |
| 📊 Oturum Geçmişi | Her oturum calisma_gecmisi.txt'e kaydedilir |

---

## 🗂 Klasör Yapısı

```
StudyWithMe/
├── main.py              # Ana pencere, animasyonlu kartlar, kırmızı overlay
├── asistan_mantik.py    # Pomodoro makinesi, görev/istatistik, tema/ses sözlükleri
├── goruntu_analiz.py    # OpenCV kamera yönetimi, odak skoru, ASCII
├── ses_yonetimi.py      # .wav üretici (wave+struct), thread'li çalma
├── veri_kayit.py        # .txt dosya I/O (seek, tell, writelines, readlines)
├── requirements.txt
├── README.md
├── assets/              # Otomatik oluşturulan .wav ve test görselleri
└── veriler/             # notlar.txt · calisma_gecmisi.txt · ayarlar.txt
```

---

## 🚀 Kurulum & Çalıştırma

### 1. Gereksinimleri kur
```bash
pip install -r requirements.txt
```

### 2. Uygulamayı başlat
```bash
python main.py
```

> İlk çalıştırmada `assets/` ve `veriler/` klasörleri otomatik oluşturulur.

---

## 🎥 Kamera Kullanımı

- **"📷 Kamerayı Aç"** butonuna tıkla → webcam başlar
- Odak skoru **≤ 0.50** olduğunda ekran tamamen kırmızıya döner  
- Uyarıya tıklayarak veya 4 saniye bekleyerek kapat
- Kamera yoksa uygulama test görseli ile çalışmaya devam eder

---

## 🎵 Ses / Müzik

- **Hazır sesler:** Ayarlar penceresinden seç  
- **Kendi müziğini ekle:** Sol paneldeki **"📂 Seç"** butonu → `.wav / .mp3 / .ogg` dosyası seç

---

## 🎨 Tema Değiştirme

**İki yol:**
1. Ana ekrandaki 3 animasyonlu tema kartından birine tıkla  
2. **⚙ Ayarlar** veya **🎨 Özelleştir** butonuna bas → popup'tan seç

---

## 📐 Müfredat Kapsama Tablosu

| Konu | Nerede |
|---|---|
| `list` append/remove/pop/sort/dilim | `GorevYonetici`, `OturumIstatistik` |
| `dict` keys/values/get | `TEMALAR`, `SES_PROFILLERI`, `AVATAR_TANIM` |
| `tuple` değiştirilemez sabitler | `POMODORO_ON_AYARLAR`, `AVATAR_DURUMLARI` |
| `if-elif-else`, `for`, `while` | Tüm modüller |
| `int/float/str` tip dönüşümleri | `PomodoroYonetici.suresi_formatla()` |
| `random.choice` | `rastgele_motivasyon()` |
| `math.floor`, trigonometri | `PomodoroYonetici`, `TemaKarti._ciz()` |
| `time.strftime` | `veri_kayit`, `main.py` |
| `wave` + `struct.pack` | `ses_yonetimi.py` |
| `os.makedirs`, `os.path` | Tüm modüller |
| `with open` r/w/a | `veri_kayit.py` |
| `readlines()`, `writelines()` | `veri_kayit.py` |
| `seek()`, `tell()` | `veri_kayit.gecmis_kaydet()` |
| `split()` | `veri_kayit.gecmisi_yukle()` |
| `try-except-else` | Tüm dosya/ses/kamera işlemleri |
| `Frame + grid() sticky/weight` | `main.py` – tüm paneller |
| `StringVar + trace_add` | Görev butonu pasif/aktif kontrolü |
| `root.after()` | Timer döngüsü (UI donmaz) |
| `winsound` (Windows) | `ses_yonetimi.py` |
| `cv2.VideoCapture(0)` | `goruntu_analiz.KameraYonetici` |
| `cv2.cvtColor`, `GaussianBlur`, `Canny` | `KareAnalizci.isle()` |
| `cv2.resize`, ROI (`img[y1:y2, x1:x2]`) | `KareAnalizci.isle()` |
| `cv2.rectangle`, `cv2.putText` | `KareAnalizci.isle()` |
| ASCII önizleme matrisi | `KareAnalizci._ascii_donustur()` |
| `tkinter.filedialog` | `ses_yonetimi.ozel_dosya_sec()` |
| Canvas animasyon | `TemaKarti._animasyon_adimi()` |

---

## 🏗 Mimari (Çift Platform)

```
StudyWithMe/           ← Masaüstü (Tkinter)
│
└─ mobile/             ← Mobil (Kivy) [ayrı klasör]
   ├── main_mobile.py
   └── buildozer.spec

Dağıtım:
  Windows → PyInstaller  → StudyWithMe.exe
  Android → Buildozer    → StudyWithMe.apk
  Web     → PyWebView    → Tarayıcıdan indirilebilir paket
```

---

## 📦 Dağıtım (PyInstaller)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name StudyWithMe main.py
# dist/StudyWithMe.exe oluşur
```

---

## 🔄 Canlı Kameraya Geçiş

`goruntu_analiz.py` → `KameraYonetici.baslat()` içinde:
```python
self.cap = cv2.VideoCapture(0)   # 0 = varsayılan webcam
# Test dosyasına geçmek için:
# self.cap = cv2.VideoCapture("assets/test_video.avi")
```
Tek satır değişikliğiyle kaynak değişir; geri kalan mimari aynıdır.
