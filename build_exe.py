# =============================================================================
# web_dist/build_exe.py – StudyWithMe
# PyInstaller ile Windows .exe ve zip paketi oluşturur.
# GitHub Actions'ta otomatik çalışır; oluşan zip GitHub Releases'e yüklenir.
# Kullanıcılar ZIP'i indirip içindeki StudyWithMe.exe'yi çalıştırır.
# =============================================================================

import os
import sys
import shutil
import subprocess
import zipfile
import time

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_KLASOR = os.path.join(PROJE_KOKU, "web_dist", "output")
ZIP_ADI = f"StudyWithMe_v1.0_{time.strftime('%Y%m%d')}.zip"


def pyinstaller_calistir():
    """PyInstaller ile tek dosya exe üretir."""
    print("[Build] PyInstaller başlatılıyor...")
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--windowed",
        "--name", "StudyWithMe",
        "--distpath", DIST_KLASOR,
        "--workpath", os.path.join(PROJE_KOKU, "web_dist", "_build"),
        "--specpath", os.path.join(PROJE_KOKU, "web_dist"),
        "--add-data", f"{os.path.join(PROJE_KOKU, 'assets')};assets",
        "--add-data", f"{os.path.join(PROJE_KOKU, 'veriler')};veriler",
        "--hidden-import", "cv2",
        "--hidden-import", "numpy",
        "--hidden-import", "PIL",
        os.path.join(PROJE_KOKU, "main.py"),
    ]
    try:
        subprocess.run(cmd, check=True)
        print("[Build] .exe başarıyla oluşturuldu.")
        return True
    except subprocess.CalledProcessError as hata:
        print(f"[Build] PyInstaller hatası: {hata}")
        return False


def zip_olustur():
    """
    dist/ içindeki .exe + README.md'yi zip'e paketler.
    Bu zip GitHub Releases sayfasına yüklenir; kullanıcılar doğrudan indirir.
    """
    zip_yolu = os.path.join(PROJE_KOKU, "web_dist", ZIP_ADI)
    exe_yolu = os.path.join(DIST_KLASOR, "StudyWithMe.exe")
    readme   = os.path.join(PROJE_KOKU, "README.md")

    if not os.path.exists(exe_yolu):
        # Linux/Mac'te .exe olmaz, .bin veya isim sade
        for f in os.listdir(DIST_KLASOR):
            if "StudyWithMe" in f:
                exe_yolu = os.path.join(DIST_KLASOR, f)
                break

    try:
        with zipfile.ZipFile(zip_yolu, 'w', zipfile.ZIP_DEFLATED) as zf:
            if os.path.exists(exe_yolu):
                zf.write(exe_yolu, os.path.basename(exe_yolu))
            if os.path.exists(readme):
                zf.write(readme, "README.md")
        print(f"[Build] ZIP oluşturuldu: {zip_yolu}")
        return zip_yolu
    except Exception as hata:
        print(f"[Build] ZIP hatası: {hata}")
        return None


if __name__ == "__main__":
    os.makedirs(DIST_KLASOR, exist_ok=True)
    if pyinstaller_calistir():
        zip_yolu = zip_olustur()
        if zip_yolu:
            print(f"\n✅ Dağıtım hazır: {zip_yolu}")
            print("GitHub Releases sayfasına yükleyerek herkese indirilebilir hale getirin.")
    else:
        print("\n❌ Build başarısız. pip install pyinstaller ile kurulumu kontrol edin.")
