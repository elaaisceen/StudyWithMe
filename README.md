# 📚 StudyWithMe – Kişiselleştirilmiş Ders Çalışma Asistanı

> Kişisel proje  
> Python 3.11+ · Tkinter · OpenCV · NumPy · Pillow · (Opsiyonel: YOLOv8)

---

## ✨ Özellikler

| Özellik | Açıklama |
|---|---|
| ⏱ Pomodoro (İleri Sayar) | 00:00'dan başlar, hedef süreye ulaşınca turu tamamlar |
| 🎥 Gerçek Webcam Analizi | OpenCV ile canlı odak skoru; telefon tespiti ile tam ekran kırmızı uyarı |
| 😴 Uyku/Dikkat Dağılması | Yüz görünmeyince (uyuma, telefona bakma) uyarı verir |
| 📵 Telefon Tespiti | YOLOv8 nano (kuruluysa) veya kontur bazlı; 3 farklı uyarı türü |
| 🎨 Animasyonlu Tema Kartları | 3 kart; sonsuz canvas animasyonu, tıklayarak tema değiştir |
| 🎵 Müzik / Ses | Hazır sesler + bilgisayardan dosya seç (filedialog) |
| ✅ Görev Listesi | Ekle / tamamla / sil / sırala |
| 📝 Hızlı Notlar | Kalıcı kayıt (notlar.txt) |
| ⚙ Ayarlar Popup | Tema · Ses · Pomodoro ön ayarı aynı pencerede |
| 📊 Oturum Geçmişi | Her oturum calisma_gecmisi.txt'e kaydedilir |

---

## ⚠ Uyarı Sistemi – Nasıl Çalışır?

| Durum | Tespit | Mesaj Türü |
|---|---|---|
| Telefon görüntüde | YOLOv8 / kontur | "📵 Telefonu bırak!" |
| Yüz kapandı + nesne var | Yüz kayboldu + kontur | "📵 Telefona mı baktın?" |
| Yüz uzun süre görünmüyor | Yüz kayboldu (20 kare) | "😴 Uyudun mu? Hadi devam et!" |

**Isınma süresi:** Kamera açılınca ilk 4 saniye (~40 kare) hiç alarm verilmez.

---

## 🗂 Klasör Yapısı

```
StudyWithMe/
├── main.py              # Ana pencere, animasyonlu kartlar, kırmızı overlay
├── asistan_mantik.py    # Pomodoro makinesi, görev/istatistik, tema/ses sözlükleri
├── goruntu_analiz.py    # OpenCV kamera yönetimi, telefon/uyku tespiti, ASCII
├── ses_yonetimi.py      # .wav üretici (wave+struct), thread'li çalma
├── veri_kayit.py        # .txt dosya I/O (seek, tell, writelines, readlines)
├── yollar.py            # .py ve .exe modunda doğru klasör yollarını verir
├── installer.iss        # Inno Setup kurulum sihirbazı (Setup.exe)
├── baslat.bat           # Kaynak koddan terminalsiz başlatma
├── build_local.bat      # Tek tıkla yerel exe + Setup.exe üretimi
├── requirements.txt
├── README.md
├── .github/
│   └── workflows/
│       └── release.yml  # GitHub Actions – otomatik .exe + .apk build
├── mobile/
│   ├── main_mobile.py   # Kivy (Android/iOS)
│   └── buildozer.spec   # Android APK yapılandırması
├── assets/              # Otomatik oluşturulan .wav ve test görselleri
└── veriler/             # notlar.txt · calisma_gecmisi.txt · ayarlar.txt
```

---

## 🚀 Kurulum & Çalıştırma

### 1. Repoyu klonla
```bash
git clone https://github.com/KULLANICI_ADI/StudyWithMe.git
cd StudyWithMe
```

### 2. Gereksinimleri kur
```bash
pip install -r requirements.txt
```

### 3. (Opsiyonel) Daha iyi telefon tespiti için YOLOv8 kur
```bash
pip install ultralytics
# İlk çalıştırmada ~6 MB yolov8n.pt modeli otomatik indirilir
```

### 4. Uygulamayı başlat
```bash
python main.py
```

> İlk çalıştırmada `assets/` ve `veriler/` klasörleri otomatik oluşturulur.

---

## 📦 İndir ve Kur (Python / terminal gerekmez)

1. Sağdaki **Releases** bölümünden en son sürümü aç
2. **`StudyWithMe-Setup.exe`** dosyasını indir ve çalıştır
3. Sihirbazda **"Masaüstüne kısayol oluştur"** kutusu işaretli gelir → **Kur**
4. Bitince masaüstündeki **StudyWithMe** simgesine çift tıkla

Kurulum istemiyorsan `StudyWithMe-Portable.zip` içindeki exe'yi doğrudan çalıştırabilirsin.

> ⚠ Windows "Bilinmeyen yayıncı" uyarısı verebilir (uygulama imzasız).
> **Ek bilgi → Yine de çalıştır** ile devam edebilirsin.
> Ayarlar, notlar ve geçmiş `%APPDATA%\StudyWithMe` klasörüne kaydedilir; kaldırınca silinmez.

### Kaynak koddan çalıştıranlar
`baslat.bat` dosyasına çift tıkla (terminal açmaz). Masaüstü kısayolu için dosyaya sağ tık → **Gönder → Masaüstü (kısayol oluştur)**.

---

## 🛠 Geliştirici: Kurulum dosyasını kendi bilgisayarında üret

> Bu bölüm uygulamayı **kullanacaklar için değil**, kodu geliştirenler içindir.
> Kullanıcılar yukarıdaki **"İndir ve Kur"** adımlarını izler.

1. Proje klasörüne gir: `cd StudyWithMe`
2. **`build_local.bat`** dosyasına çift tıkla. Sırayla şunları yapar:
   - `.venv` sanal ortamı kurar (Anaconda'nın şişkin paketlerini kullanmaz)
   - PyInstaller ile `dist\StudyWithMe.exe` üretir
   - [Inno Setup 6](https://jrsoftware.org/isdl.php) kuruluysa `installer_out\StudyWithMe-Setup.exe` kurulum sihirbazını da üretir
3. Denemek için PowerShell'de: `.\dist\StudyWithMe.exe` (başındaki `.\` şart)

Elle yapmak istersen:
```powershell
cd StudyWithMe
pip install opencv-python numpy Pillow pyinstaller
pyinstaller --onefile --windowed --name StudyWithMe --icon assets/icon.ico --add-data "assets;assets" --collect-data cv2 --exclude-module ultralytics --exclude-module torch main.py
```

## 🚀 Geliştirici: Yeni sürüm yayınlama (GitHub Actions)

```powershell
git add .
git commit -m "Yeni sürüm"
git push
git tag v1.0.1
git push origin v1.0.1
```
- Her yayında tag numarasını artır; **aynı tag ikinci kez gönderilince Actions çalışmaz**.
- Repodaki **Actions** sekmesinden build'i izle (5-8 dk). Bitince **Releases**'te `StudyWithMe-Setup.exe` ve `StudyWithMe-Portable.zip` görünür.

---

## 📐 Kullanılan Python Konuları

| Konu | Nerede | ✓ |
|---|---|---|
| `list` append/remove/pop/sort/dilim | `GorevYonetici`, `OturumIstatistik` | ✅ |
| `dict` keys/values/get | `TEMALAR`, `SES_PROFILLERI`, `AVATAR_TANIM` | ✅ |
| `tuple` değiştirilemez sabitler | `POMODORO_ON_AYARLAR`, `AVATAR_DURUMLARI` | ✅ |
| `if-elif-else`, `for`, `while` | Tüm modüller | ✅ |
| `break`, `continue`, `range` | `ses_yonetimi`, `goruntu_analiz` | ✅ |
| `int/float/str` tip dönüşümleri | `PomodoroYonetici.suresi_formatla()` | ✅ |
| `random.choice` | `rastgele_motivasyon()`, uyarı mesajları | ✅ |
| `math.floor`, `math.sin`, `math.cos` | Timer, canvas animasyonu | ✅ |
| `time.strftime` | `veri_kayit`, başlık saati | ✅ |
| `wave` + `struct.pack` | `ses_yonetimi.py` – .wav üretici | ✅ |
| `os.makedirs`, `os.path` | Tüm modüller | ✅ |
| `with open` r/w/a | `veri_kayit.py` | ✅ |
| `readlines()`, `writelines()` | `veri_kayit.py` | ✅ |
| `seek()`, `tell()` | `veri_kayit.gecmis_kaydet()` | ✅ |
| `split()` | `veri_kayit.gecmisi_yukle()` | ✅ |
| `try-except-else` | Tüm dosya/ses/kamera işlemleri | ✅ |
| `Frame + grid() sticky/weight` | `main.py` – tüm paneller | ✅ |
| `columnconfigure/rowconfigure weight` | `main.py` | ✅ |
| `StringVar + trace_add` | Görev butonu pasif/aktif | ✅ |
| `root.after()` | Timer döngüsü (UI donmaz) | ✅ |
| `winsound` (Windows) | `ses_yonetimi.py` | ✅ |
| `tkinter.filedialog` | `ses_yonetimi.ozel_dosya_sec()` | ✅ |
| Canvas animasyon | `TemaKarti._animasyon_adimi()` | ✅ |
| `cv2.VideoCapture(0)` | `goruntu_analiz.KameraYonetici` | ✅ |
| `cv2.cvtColor` BGR2GRAY | `KareAnalizci.isle()` | ✅ |
| `cv2.GaussianBlur` | `KareAnalizci.isle()` | ✅ |
| `cv2.Canny` | `KareAnalizci.isle()`, kontur tespit | ✅ |
| `cv2.resize` | `KareAnalizci.isle()` | ✅ |
| ROI dilimleme (`img[y:y+h, x:x+w]`) | `KareAnalizci.isle()` | ✅ |
| `cv2.rectangle`, `cv2.putText` | `KareAnalizci.isle()` | ✅ |
| ASCII önizleme matrisi | `KareAnalizci._ascii_donustur()` | ✅ |

**Toplam: 33/33 konu kapsanıyor ✅**

---

## 🎥 Kamera Kullanımı

- **"📷 Kamerayı Aç"** → webcam başlar, 4 sn ısınma
- **Telefon görünürse** → 3 kare üst üste → kırmızı ekran + ses
- **Yüz kapanırsa** → 2 sn sonra → kırmızı ekran ("Uyudun mu?")
- Kırmızı ekranda **Kapat butonu** veya 5 sn bekle

---

## 🔄 Canlı Kamera ↔ Test Dosyası

`goruntu_analiz.py` → `KameraYonetici.baslat()`:
```python
self.cap = cv2.VideoCapture(0)      # Gerçek webcam
# self.cap = cv2.VideoCapture("assets/test_video.avi")  # Test
```
