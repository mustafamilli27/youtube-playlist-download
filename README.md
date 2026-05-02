# 🎵 MP3 İndirici

YouTube video ve çalma listelerini yüksek kalitede MP3 olarak indiren, açık kaynaklı masaüstü uygulaması.

**Geliştirici:** [Mustafa Milli](https://github.com/mustafamilli27)  
**İletişim:** [2468.tr](https://2468.tr)  
**Lisans:** MIT

---

## ✨ Özellikler

- YouTube video ve çalma listesi desteği
- Yüksek kalite MP3 (V0 VBR ~245 kbps)
- Sanatçı, albüm, yıl ve kapak resmi otomatik eklenir
- İndirilenleri hatırlar — aynı şarkıyı iki kez indirmez
- İndirmeyi durdur / devam ettir
- Klasör seçimi
- Karanlık mod arayüz

---

## 🚀 Kurulum (Kaynak Koddan)

### Gereksinimler

- Python 3.10+
- FFmpeg

### Adımlar

```bash
# Repoyu klonla
git clone https://github.com/mustafamilli27/mp3-indirici.git
cd mp3-indirici

# Bağımlılıkları yükle
pip install -r requirements.txt

# Çalıştır
python mp3_indirici.py
```

---

## 📦 EXE Olarak Derleme

```bash
pip install pyinstaller

pyinstaller --noconfirm --onefile --windowed ^
  --add-binary "ffmpeg/ffmpeg.exe;ffmpeg" ^
  --add-binary "ffmpeg/ffprobe.exe;ffmpeg" ^
  --name "MP3 Indirici" ^
  mp3_indirici.py
```

> EXE çalıştırılabilir dosya `dist/` klasöründe oluşur.

---

## 📋 requirements.txt İçeriği

```
customtkinter
yt-dlp
```

---

## ⚠️ Yasal Uyarı

Bu uygulama yalnızca telif hakkı bulunmayan veya kişisel kullanım amacıyla izin verilen içerikler için kullanılmalıdır.  
Kullanıcı, indirdiği içeriklerin yasal sorumluluğunu kabul eder.

---

## 📩 İletişim

[2468.tr](https://2468.tr) üzerinden ulaşabilirsiniz.
