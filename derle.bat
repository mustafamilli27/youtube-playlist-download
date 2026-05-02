@echo off
:: ============================================================
::  MP3 İndirici — EXE Derleme Scripti
::  FFmpeg uygulama tarafından otomatik indirilir.
::  Kullanım: derle.bat
:: ============================================================

echo [1/3] Bagimliliklar yukleniyor...
python -m pip install pyinstaller customtkinter yt-dlp --quiet

echo [2/3] EXE derleniyor...
python -m PyInstaller --noconfirm --onefile --windowed ^
  --name "MP3 Indirici" ^
  mp3_indirici.py

echo [3/3] Tamamlandi!
echo.
echo EXE dosyasi: dist\MP3 Indirici.exe
echo NOT: FFmpeg ilk calistirmada otomatik indirilecektir.
pause
