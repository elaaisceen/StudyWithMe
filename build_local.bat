@echo off
cd /d "%~dp0"
echo [1/4] Sanal ortam hazirlaniyor (.venv)...
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
echo [2/4] Kutuphaneler kuruluyor...
pip install -q opencv-python numpy Pillow pyinstaller
echo [3/4] EXE uretiliyor (1-3 dk surebilir)...
pyinstaller --noconfirm --onefile --windowed --name StudyWithMe --icon assets/icon.ico --add-data "assets;assets" --collect-data cv2 --exclude-module ultralytics --exclude-module torch main.py
if errorlevel 1 goto hata
echo [4/4] Kurulum sihirbazi araniyor (Inno Setup)...
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" goto isyok
"%ISCC%" installer.iss
echo.
echo TAMAM: installer_out\StudyWithMe-Setup.exe uretildi. Calistirip kurabilirsin.
goto bitti
:isyok
echo.
echo Inno Setup bulunamadi, sadece dist\StudyWithMe.exe uretildi.
echo Kurulum sihirbazi icin Inno Setup 6 kur: https://jrsoftware.org/isdl.php
echo Sonra bu dosyayi tekrar calistir.
goto bitti
:hata
echo.
echo HATA: PyInstaller basarisiz oldu, yukaridaki mesajlara bak.
:bitti
pause
