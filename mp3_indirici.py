# =============================================================================
#  MP3 İndirici
#  Geliştirici : Mustafa Milli (github.com/mustafamilli27)
#  Lisans      : MIT
#  İletişim    : https://2468.tr
# =============================================================================

import customtkinter as ctk
import yt_dlp
import threading
import os
import sys
import json
import shutil
import zipfile
import urllib.request
import webbrowser
from tkinter import filedialog, messagebox

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

APP_NAME     = "MP3 İndirici"
APP_VERSION  = "1.0.0"
GITHUB_URL   = "https://github.com/mustafamilli27"
CONTACT_URL  = "https://2468.tr"
ARCHIVE_FILE = "indirilenler.txt"

# FFmpeg'in indirileceği yer: C:\Users\<kullanıcı>\AppData\Local\MP3Indirici\ffmpeg
APPDATA_DIR  = os.path.join(os.getenv("LOCALAPPDATA", os.path.expanduser("~")), "MP3Indirici")
FFMPEG_DIR   = os.path.join(APPDATA_DIR, "ffmpeg")
SETTINGS_FILE = os.path.join(APPDATA_DIR, "ayarlar.json")

# Windows için en küçük FFmpeg paketi (~70 MB)
FFMPEG_URL = (
    "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/"
    "ffmpeg-master-latest-win64-gpl.zip"
)


# =============================================================================
#  YARDIMCI FONKSİYONLAR
# =============================================================================

def resource_path(relative: str) -> str:
    """PyInstaller ile paketlendiğinde de doğru yolu döndürür."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.dirname(__file__), relative)


def save_settings(data: dict):
    os.makedirs(APPDATA_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_settings() -> dict:
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def find_ffmpeg() -> str | None:
    """
    FFmpeg'i şu sırayla arar:
    1. Ayarlar dosyasındaki kayıtlı yol
    2. PyInstaller paketinin içi
    3. Sistem PATH'i
    4. AppData'ya daha önce indirilmiş mi?
    """
    settings = load_settings()

    # 1 — Kayıtlı yol
    saved = settings.get("ffmpeg_path")
    if saved and os.path.isfile(os.path.join(saved, "ffmpeg.exe")):
        return saved

    # 2 — Paket içi (EXE modu)
    bundled = resource_path(os.path.join("ffmpeg", "ffmpeg.exe"))
    if os.path.isfile(bundled):
        return os.path.dirname(bundled)

    # 3 — Sistem PATH
    if shutil.which("ffmpeg"):
        return None  # yt-dlp zaten bulur

    # 4 — AppData
    appdata_bin = os.path.join(FFMPEG_DIR, "bin")
    if os.path.isfile(os.path.join(appdata_bin, "ffmpeg.exe")):
        return appdata_bin

    return "NOT_FOUND"


# =============================================================================
#  FFMPEG KURULUM PENCERESİ
# =============================================================================

class FFmpegSetupWindow(ctk.CTkToplevel):
    """
    FFmpeg bulunamadığında açılan kurulum penceresi.
    Kullanıcı otomatik indir veya manuel seç yapabilir.
    Kurulum tamamlanınca on_done(ffmpeg_bin_path) çağrılır.
    """

    def __init__(self, parent, on_done):
        super().__init__(parent)
        self.title("FFmpeg Kurulumu")
        self.geometry("500x360")
        self.resizable(False, False)
        self.grab_set()          # Modal — arkayı kilitle
        self.on_done = on_done
        self._build()

    def _build(self):
        ctk.CTkLabel(
            self, text="⚙️  FFmpeg Gerekli",
            font=("Arial", 20, "bold"),
        ).pack(pady=(28, 6))

        ctk.CTkLabel(
            self,
            text=(
                "MP3 dönüşümü için FFmpeg gereklidir.\n"
                "Otomatik indirebilir veya bilgisayarınızdakini seçebilirsiniz."
            ),
            font=("Arial", 12), text_color="gray",
            justify="center",
        ).pack(pady=(0, 20))

        # ── Otomatik indir ───────────────────────────────────────────
        ctk.CTkButton(
            self,
            text="⬇  Otomatik İndir  (~70 MB)",
            command=self._auto_download,
            font=("Arial", 13, "bold"),
            height=46, width=320,
        ).pack(pady=6)

        # ── Manuel seç ───────────────────────────────────────────────
        ctk.CTkButton(
            self,
            text="📁  Bilgisayarımdan Seç (ffmpeg.exe)",
            command=self._manual_pick,
            font=("Arial", 12),
            height=40, width=320,
            fg_color="transparent", border_width=1,
        ).pack(pady=6)

        # ── Durum ────────────────────────────────────────────────────
        self.status = ctk.CTkLabel(
            self, text="", font=("Arial", 11), text_color="gray"
        )
        self.status.pack(pady=8)

        self.bar = ctk.CTkProgressBar(self, width=400)
        self.bar.pack(pady=4)
        self.bar.set(0)

    # ── OTOMATİK İNDİR ───────────────────────────────────────────────
    def _auto_download(self):
        self.status.configure(text="İndiriliyor, lütfen bekleyin…", text_color="orange")
        threading.Thread(target=self._do_download, daemon=True).start()

    def _do_download(self):
        try:
            os.makedirs(FFMPEG_DIR, exist_ok=True)
            zip_path = os.path.join(FFMPEG_DIR, "ffmpeg.zip")

            # İndir
            def _progress(count, block, total):
                if total > 0:
                    val = min(count * block / total, 1.0)
                    self.after(0, lambda v=val: self.bar.set(v))

            urllib.request.urlretrieve(FFMPEG_URL, zip_path, _progress)

            # Zip'i aç
            self.after(0, lambda: self.status.configure(text="Açılıyor…"))
            with zipfile.ZipFile(zip_path, "r") as z:
                z.extractall(FFMPEG_DIR)
            os.remove(zip_path)

            # bin klasörünü bul (zip içindeki alt klasör farklı olabilir)
            bin_path = None
            for root, dirs, files in os.walk(FFMPEG_DIR):
                if "ffmpeg.exe" in files:
                    bin_path = root
                    break

            if bin_path is None:
                raise FileNotFoundError("ffmpeg.exe zip içinde bulunamadı.")

            # Kaydet
            settings = load_settings()
            settings["ffmpeg_path"] = bin_path
            save_settings(settings)

            self.after(0, lambda: self._finish(bin_path))

        except Exception as e:
            self.after(0, lambda: self.status.configure(
                text=f"Hata: {str(e)[:60]}", text_color="red"
            ))

    def _finish(self, bin_path: str):
        self.status.configure(text="✅ FFmpeg hazır!", text_color="green")
        self.bar.set(1.0)
        self.after(1200, lambda: (self.destroy(), self.on_done(bin_path)))

    # ── MANUEL SEÇ ───────────────────────────────────────────────────
    def _manual_pick(self):
        path = filedialog.askopenfilename(
            title="ffmpeg.exe dosyasını seçin",
            filetypes=[("FFmpeg", "ffmpeg.exe"), ("Tüm dosyalar", "*.*")],
        )
        if not path:
            return
        if not path.lower().endswith("ffmpeg.exe"):
            messagebox.showerror("Hata", "Lütfen ffmpeg.exe dosyasını seçin.")
            return

        bin_path = os.path.dirname(path)
        settings = load_settings()
        settings["ffmpeg_path"] = bin_path
        save_settings(settings)
        self._finish(bin_path)


# =============================================================================
#  ANA PENCERE
# =============================================================================

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry("680x560")
        self.resizable(False, False)

        self.download_folder = os.path.join(os.path.expanduser("~"), "Downloads")
        self.ffmpeg_path     = None
        self.archive_path    = os.path.join(self.download_folder, ARCHIVE_FILE)
        self._stop_event     = threading.Event()
        self._dl_thread      = None
        self._ydl            = None   # Aktif ydl nesnesi (durdurma için)

        self._build_ui()

        # FFmpeg kontrolünü arayüz açıldıktan sonra yap
        self.after(200, self._check_ffmpeg)

    # ------------------------------------------------------------------
    #  FFmpeg KONTROL
    # ------------------------------------------------------------------
    def _check_ffmpeg(self):
        result = find_ffmpeg()

        if result == "NOT_FOUND":
            # Kurulum penceresini aç
            FFmpegSetupWindow(self, on_done=self._on_ffmpeg_ready)
        else:
            self._on_ffmpeg_ready(result)

    def _on_ffmpeg_ready(self, path: str | None):
        self.ffmpeg_path = path
        self.status_lbl.configure(text="Hazır ✅", text_color="gray")

    # ------------------------------------------------------------------
    #  ARAYÜZ
    # ------------------------------------------------------------------
    def _build_ui(self):
        ctk.CTkLabel(
            self, text=f"🎵 {APP_NAME}",
            font=("Arial", 24, "bold"),
        ).pack(pady=(22, 2))

        ctk.CTkLabel(
            self,
            text="YouTube video veya çalma listesi linkini yapıştırın",
            font=("Arial", 12), text_color="gray",
        ).pack(pady=(0, 14))

        # Link girişi
        self.entry = ctk.CTkEntry(
            self, width=560, height=40,
            placeholder_text="https://youtube.com/...",
        )
        self.entry.pack(pady=4)
        self._build_context_menu()
        self.entry.bind("<Button-3>", self._show_ctx)

        # Klasör seçimi
        folder_row = ctk.CTkFrame(self, fg_color="transparent")
        folder_row.pack(pady=10)

        self.folder_label = ctk.CTkLabel(
            folder_row,
            text=self._short(self.download_folder),
            font=("Arial", 11), text_color="gray",
            width=420, anchor="w",
        )
        self.folder_label.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            folder_row, text="📁 Klasör Seç",
            command=self._pick_folder,
            width=115, height=32,
        ).pack(side="left")

        # Butonlar
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(pady=10)

        self.start_btn = ctk.CTkButton(
            btn_row, text="▶  İndirmeyi Başlat",
            command=self._start,
            font=("Arial", 14, "bold"),
            height=46, width=240,
        )
        self.start_btn.pack(side="left", padx=6)

        self.stop_btn = ctk.CTkButton(
            btn_row, text="⏹  Durdur",
            command=self._stop,
            font=("Arial", 14, "bold"),
            height=46, width=130,
            fg_color="#8B0000", hover_color="#600000",
            state="disabled",
        )
        self.stop_btn.pack(side="left", padx=6)

        # Durum
        self.status_lbl = ctk.CTkLabel(
            self, text="FFmpeg kontrol ediliyor…",
            font=("Arial", 13, "bold"), text_color="cyan",
        )
        self.status_lbl.pack(pady=(12, 2))

        self.info_lbl = ctk.CTkLabel(
            self, text="",
            font=("Arial", 11), text_color="lightgray",
        )
        self.info_lbl.pack(pady=2)

        # İlerleme çubuğu
        self.progress = ctk.CTkProgressBar(self, width=560)
        self.progress.pack(pady=8)
        self.progress.set(0)

        # Alt bilgi çubuğu
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=20, pady=12)

        ctk.CTkLabel(
            footer,
            text=f"© 2024 Mustafa Milli  •  MIT Lisansı",
            font=("Arial", 10), text_color="gray",
        ).pack(side="left")

        ctk.CTkButton(
            footer, text="GitHub",
            command=lambda: webbrowser.open(GITHUB_URL),
            width=70, height=26, font=("Arial", 11),
            fg_color="transparent", border_width=1,
        ).pack(side="right", padx=4)

        ctk.CTkButton(
            footer, text="📩 İletişim",
            command=lambda: webbrowser.open(CONTACT_URL),
            width=90, height=26, font=("Arial", 11),
            fg_color="transparent", border_width=1,
        ).pack(side="right", padx=4)

    # ------------------------------------------------------------------
    #  SAĞ TIK MENÜSÜ
    # ------------------------------------------------------------------
    def _build_context_menu(self):
        import tkinter as tk
        self._menu = tk.Menu(
            self, tearoff=0,
            bg="#2b2b2b", fg="white", activebackground="#1f538d",
        )
        self._menu.add_command(label="Yapıştır",   command=self._paste)
        self._menu.add_command(label="Tümünü Seç", command=lambda: self.entry.select_range(0, "end"))
        self._menu.add_command(label="Temizle",    command=lambda: self.entry.delete(0, "end"))

    def _show_ctx(self, e):
        self._menu.tk_popup(e.x_root, e.y_root)

    def _paste(self):
        try:
            self.entry.insert("insert", self.clipboard_get())
        except Exception:
            pass

    # ------------------------------------------------------------------
    #  KLASÖR SEÇİMİ
    # ------------------------------------------------------------------
    def _pick_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.download_folder = folder
            self.archive_path    = os.path.join(folder, ARCHIVE_FILE)
            self.folder_label.configure(text=self._short(folder))

    @staticmethod
    def _short(path: str, n: int = 60) -> str:
        return path if len(path) <= n else "…" + path[-(n - 1):]

    # ------------------------------------------------------------------
    #  THREAD-GÜVENLİ UI
    # ------------------------------------------------------------------
    def _ui(self, fn):
        self.after(0, fn)

    # ------------------------------------------------------------------
    #  PROGRESS HOOK
    # ------------------------------------------------------------------
    def _hook(self, d: dict):
        if self._stop_event.is_set():
            raise Exception("Kullanıcı tarafından durduruldu.")

        status = d.get("status")

        if status == "downloading":
            p   = d.get("_percent_str", "").strip()
            spd = d.get("_speed_str",   "---").strip()
            eta = d.get("_eta_str",     "---").strip()
            try:
                val = float(d.get("downloaded_bytes", 0)) / float(
                    d.get("total_bytes") or d.get("total_bytes_estimate") or 1
                )
            except (TypeError, ZeroDivisionError):
                val = 0

            self._ui(lambda p=p, spd=spd, eta=eta, v=val: (
                self.status_lbl.configure(text=f"İndiriliyor: {p}", text_color="orange"),
                self.info_lbl.configure(text=f"Hız: {spd}  |  Kalan: {eta}"),
                self.progress.set(min(v, 1.0)),
            ))

        elif status == "finished":
            self._ui(lambda: (
                self.status_lbl.configure(text="Dönüştürülüyor…", text_color="yellow"),
                self.info_lbl.configure(text="MP3'e çevriliyor, lütfen bekleyin."),
                self.progress.set(0.99),
            ))

    # ------------------------------------------------------------------
    #  ANA İNDİRME MANTIĞI
    # ------------------------------------------------------------------
    def _download(self, url: str):
        out_tmpl = os.path.join(
            self.download_folder,
            "%(playlist_title&{}|)s",
            "%(playlist_index&{:02d} - |)s%(artist&{} - |)s%(title)s.%(ext)s",
        )

        ydl_opts = {
            "format":           "bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio/best",
            "outtmpl":          out_tmpl,
            "keepvideo":        False,
            "download_archive": self.archive_path,
            "postprocessors": [
                {
                    "key":              "FFmpegExtractAudio",
                    "preferredcodec":   "mp3",
                    "preferredquality": "0",        # V0 VBR — en yüksek kalite
                    "nopostoverwrites": False,
                },
                {"key": "FFmpegMetadata", "add_metadata": True},
                {"key": "EmbedThumbnail"},
            ],
            "writethumbnail":  True,
            "ignoreerrors":    True,
            "progress_hooks":  [self._hook],
            "quiet":           True,
            "no_warnings":     True,
        }

        if self.ffmpeg_path:
            ydl_opts["ffmpeg_location"] = self.ffmpeg_path

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                self._ydl = ydl          # Durdurma için referansı sakla
                ydl.download([url])
                self._ydl = None

            if self._stop_event.is_set():
                self._ui(lambda: (
                    self.status_lbl.configure(text="⏹ Durduruldu", text_color="gray"),
                    self.info_lbl.configure(text=""),
                    self.progress.set(0),
                ))
            else:
                self._ui(lambda: (
                    self.status_lbl.configure(text="✅ Tamamlandı!", text_color="green"),
                    self.info_lbl.configure(text=f"Klasör: {self.download_folder}"),
                    self.progress.set(1.0),
                ))

        except Exception as e:
            if self._stop_event.is_set():
                self._ui(lambda: (
                    self.status_lbl.configure(text="⏹ Durduruldu", text_color="gray"),
                    self.info_lbl.configure(text=""),
                    self.progress.set(0),
                ))
            else:
                msg = str(e)
                short = msg[:90] + ("…" if len(msg) > 90 else "")
                self._ui(lambda m=short: (
                    self.status_lbl.configure(text="❌ Hata Oluştu", text_color="red"),
                    self.info_lbl.configure(text=m),
                    self.progress.set(0),
                ))

        finally:
            self._ui(lambda: (
                self.start_btn.configure(state="normal"),
                self.stop_btn.configure(state="disabled"),
            ))

    # ------------------------------------------------------------------
    #  BAŞLAT / DURDUR
    # ------------------------------------------------------------------
    def _start(self):
        url = self.entry.get().strip()
        if not url:
            messagebox.showwarning("Uyarı", "Lütfen bir link girin!")
            return

        self._stop_event.clear()
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.progress.set(0)
        self.status_lbl.configure(text="Bağlantı kuruluyor…", text_color="cyan")
        self.info_lbl.configure(text="")

        self._dl_thread = threading.Thread(
            target=self._download, args=(url,), daemon=True
        )
        self._dl_thread.start()

    def _stop(self):
        self._stop_event.set()
        self.stop_btn.configure(state="disabled")
        self.status_lbl.configure(text="Durduruluyor…", text_color="gray")

        # yt-dlp'ye doğrudan iptal sinyali gönder
        if self._ydl is not None:
            try:
                self._ydl.params["abort"] = True
            except Exception:
                pass

        # Yarım kalan .part ve .webp dosyalarını temizle
        threading.Thread(target=self._cleanup_temp, daemon=True).start()

    def _cleanup_temp(self):
        """İndirme durdurulunca yarım kalan geçici dosyaları siler."""
        import time
        time.sleep(1)   # yt-dlp'nin durması için kısa bekle
        try:
            for fname in os.listdir(self.download_folder):
                if fname.endswith(".part") or (
                    fname.endswith(".webp") and
                    os.path.exists(os.path.join(self.download_folder, fname.replace(".webp", ".mp3")))
                ):
                    try:
                        os.remove(os.path.join(self.download_folder, fname))
                    except Exception:
                        pass
        except Exception:
            pass


# =============================================================================
if __name__ == "__main__":
    app = App()
    app.mainloop()