# ASCII-Cat - resimleri ASCII'ye çeviren pencereli program
# Resmi pencereye sürükle ya da alana tıklayıp seç, sonra kaydet.
import ctypes
import datetime
import glob
import hashlib
import io
import json
import math
import os
import queue
import random
import shutil
import ssl
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import tkinter as tk
import urllib.error
import urllib.parse
import urllib.request
from ctypes import wintypes
from tkinter import filedialog, messagebox
from tkinter import font as tkfont

from PIL import (Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageGrab,
                 ImageOps, ImageSequence, ImageTk, ImageWin)
from tkinterdnd2 import COPY, DND_FILES, TkinterDnD

SURUM = "1.6"        # yeni sürüm çıkarken GitHub'daki etiketle (v1.6 gibi) aynı olmalı
SURUM_ADRESI = "https://api.github.com/repos/rokolix/ascii-cat/releases/latest"
INDIRME_ADRESI = "https://github.com/rokolix/ascii-cat/releases/download/"
EXE_ADI = "ASCII-Cat.exe"

HUCRE = 12           # her harfin kapladığı alan (piksel)

# Temalar. Bir temanın içinde iki renk birbirinin aynısı olmamalı: tema değişirken
# parçaların yeni rengi eskisine bakılarak bulunuyor.
RENK_ADLARI = ("ZEMIN", "PANEL", "YAZI", "SOLUK", "VURGU", "VURGU_UZERI", "VURGU_YAZI", "KENAR",
               "OLUK", "SERIT", "PASIF", "PASIF_YAZI", "DUGME_PASIF", "DUGME_PASIF_YAZI",
               "UYARI")
TEMALAR = {ad: dict(zip(RENK_ADLARI, renkler.split())) for ad, renkler in {
    "Orijinal": "#181a28 #0b0c12 #fff1ea #b0a4aa #ff8a70 #ffa58a #1b1d29 #4a4054 "
                "#2d2a3c #242336 #544e60 #756d7e #4a3640 #a8949a #ff5555",
    "Blue": "#15161c #000000 #e8e8ee #9a9cab #5b7cfa #6f8bff #ffffff #3a3d4d "
            "#2a2c38 #1f212b #4a4c59 #5d5f6e #2b3150 #8d90a3 #ff6464",
    "White": "#fbfbfd #eceef3 #1d1f28 #636675 #d94f3a #e8644f #ffffff #cdd0da "
             "#e3e5ec #f0f1f5 #b9bcc8 #a3a6b3 #f1cdc6 #a0675c #c41e1e",
    "Dark": "#121212 #000000 #f2f2f2 #a0a0a0 #e4e4e4 #ffffff #141414 #3c3c3c "
            "#2a2a2a #1d1d1d #4d4d4d #666666 #333333 #8a8a8a #ff6464",
}.items()}
globals().update(TEMALAR["Orijinal"])
AYAR_DOSYASI = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                            "ASCII Cevirici", "ayarlar.json")
GECICI_KLASOR = os.path.join(tempfile.gettempdir(), "ASCII-Cat")   # pano dosyaları
GORUNUMLER = ("resim", "discord", "duz_yazi")
YAZI_RENKLERI = {"discord": ("#2b2d31", "#dbdee1", 28),   # zemin, yazı, satır yüksekliği
                 "duz_yazi": ("#ffffff", "#1b1b1b", 26)}
ZOOM_EN_AZ, ZOOM_EN_COK = 0.25, 8   # sütunun altı ve üstü; %100 tam ortasında
MESAJ_SINIRI = 2000   # Discord'da bir mesaja sığan karakter
UZANTILAR = "*.png *.jpg *.jpeg *.gif *.bmp *.webp *.tif *.tiff"

# Harf dizileri: soldaki resmin koyu, sağdaki açık yerlerinde kullanılır
GRADYANLAR = {
    "Normal": "@#S%x+=",
    "Ters": "=+x%S#@",
    "Detaylı": ".:-=+*xoS%#@",
    "Sade": ".+#",
    "Bloklar": "░▒▓█",
    "Sayılar": "17325608",
    "İkili": "01",
}
KALITELER = ("Yok", "Yumuşak küçültme", "Otomatik kontrast", "İkisi birden")

# Program bu ayarlarla açılır
VARSAYILAN = {
    "detay": 80, "parlaklik": 100, "kontrast": 100, "doygunluk": 100, "ton": 0, "gri": 0,
    "sepya": 0, "ters": 0, "esik_acik": False, "esik": 128, "keskin_acik": False, "keskin": 9,
    "kenar_acik": False, "kenar": 1, "gradyan": "Normal", "bosluk": 0, "kalite": "Yok",
    "cerceve": 0,
}

# Ekranda görünen bütün yazılar: (İngilizce, Türkçe)
DILLER = {"en": "English", "tr": "Türkçe"}
METINLER = {
    "detay": ("Detail", "Detay"),
    "kaydet": ("Save", "Kaydet"),
    "kopyala": ("Copy text", "Yazıyı kopyala"),
    "serit": ("MORE SETTINGS", "EK AYARLAR"),
    "panel": ("More settings", "Ek ayarlar"),
    "sifirla": ("Reset", "Varsayılana dön"),
    "tema": ("Theme", "Tema"),
    "dil": ("Language", "Dil"),
    "birak": ("Drag and drop an image here", "Resmi buraya sürükleyip bırak"),
    "tikla": ("or click to choose one, or paste with Ctrl+V",
              "ya da tıklayıp seç, ya da Ctrl+V ile yapıştır"),
    "parlaklik": ("Brightness", "Parlaklık"),
    "kontrast": ("Contrast", "Kontrast"),
    "doygunluk": ("Saturation", "Doygunluk"),
    "ton": ("Hue", "Renk tonu"),
    "gri": ("Grayscale", "Gri ton"),
    "sepya": ("Sepia", "Sepya"),
    "ters": ("Invert colors", "Renkleri ters çevir"),
    "esik": ("Thresholding", "Eşikleme"),
    "keskin": ("Sharpness", "Keskinlik"),
    "kenar": ("Edge detection", "Kenar algılama"),
    "gradyan": ("ASCII gradient", "ASCII gradyanı"),
    "bosluk": ("Space density", "Boşluk yoğunluğu"),
    "kalite": ("Enhancement", "Kalite iyileştirme"),
    "cerceve": ("Transparent frame", "Şeffaf çerçeve"),
    # liste seçenekleri
    "Normal": ("Normal", "Normal"),
    "Ters": ("Reversed", "Ters"),
    "Detaylı": ("Detailed", "Detaylı"),
    "Sade": ("Simple", "Sade"),
    "Bloklar": ("Blocks", "Bloklar"),
    "Sayılar": ("Numbers", "Sayılar"),
    "İkili": ("Binary", "İkili"),
    "Yok": ("None", "Yok"),
    "Yumuşak küçültme": ("Smooth downscale", "Yumuşak küçültme"),
    "Otomatik kontrast": ("Auto contrast", "Otomatik kontrast"),
    "İkisi birden": ("Both", "İkisi birden"),
    "Orijinal": ("Original", "Orijinal"),
    "Blue": ("Blue", "Blue"),
    "White": ("White", "White"),
    "Dark": ("Dark", "Dark"),
    # durum satırı
    "hosgeldin": ("Opens PNG, JPG, GIF, BMP and WEBP. Animated GIFs stay animated.",
                  "PNG, JPG, GIF, BMP, WEBP açılır. Hareketli GIF'ler hareketli kalır."),
    "cevriliyor": ("Converting...", "Çevriliyor..."),
    "resim": ("{ad}  ({en}x{boy} pixels)\nNew image: drag, click or Ctrl+V. Copy the result: Ctrl+C.",
              "{ad}  ({en}x{boy} piksel)\nYeni resim: sürükle, tıkla ya da Ctrl+V. Sonucu kopyala: Ctrl+C."),
    "gif": ("{ad}  ({en}x{boy} pixels, {kare} frames)\nNew image: drag, click or Ctrl+V. Copy the result: Ctrl+C.",
            "{ad}  ({en}x{boy} piksel, {kare} kare)\nYeni resim: sürükle, tıkla ya da Ctrl+V. Sonucu kopyala: Ctrl+C."),
    "cevrilemedi": ("Could not convert: {hata}", "Çevrilemedi: {hata}"),
    "kaydediliyor": ("Saving...", "Kaydediliyor..."),
    "kaydedildi": ("Saved: {yol}", "Kaydedildi: {yol}"),
    "kaydedilemedi": ("Could not save", "Kaydedilemedi"),
    "duz_yazi": ("Plain text", "Düz yazı"),
    "discord": ("Discord / WhatsApp", "Discord / WhatsApp"),
    "kopyalandi": ("Copied as text: {en}x{boy}, {sayi} characters.\n"
                   "Paste it where letters have equal width, like Notepad.",
                   "Yazı olarak kopyalandı: {en}x{boy}, {sayi} karakter.\n"
                   "Harfleri eşit genişlikte olan yere yapıştır, örneğin Not Defteri."),
    "discord_kopyalandi": ("Copied for Discord: {en}x{boy}, {sayi} characters.\n"
                           "Just paste it into your message.",
                           "Discord için kopyalandı: {en}x{boy}, {sayi} karakter.\n"
                           "Mesaj kutusuna yapıştırman yeterli."),
    "discord_kuculdu": ("Copied for Discord: {en}x{boy}, {sayi} characters.\n"
                        "It was over the 2000 character limit, so it was made smaller.",
                        "Discord için kopyalandı: {en}x{boy}, {sayi} karakter.\n"
                        "2000 karakter sınırını aştığı için küçültüldü."),
    "pano_mesgul": ("The clipboard is in use by another program.",
                    "Panoyu başka bir program kullanıyor."),
    "yapistirilan": ("Pasted image", "Yapıştırılan resim"),
    "yapistiriliyor": ("Pasting...", "Yapıştırılıyor..."),
    "pano_bos": ("There is no image on the clipboard. Copy an image first, then press Ctrl+V.",
                 "Panoda resim yok. Önce bir resim kopyala, sonra Ctrl+V'ye bas."),
    "yapistirilamadi": ("Could not paste: {hata}", "Yapıştırılamadı: {hata}"),
    "kopyalaniyor": ("Copying...", "Kopyalanıyor..."),
    "resim_kopyalandi": ("Copied as an image ({en}x{boy} pixels). Paste it with Ctrl+V.",
                         "Resim olarak kopyalandı ({en}x{boy} piksel). Ctrl+V ile yapıştır."),
    "gif_kopyalandi": ("Copied as an animated GIF file. Paste it with Ctrl+V.",
                       "Hareketli GIF dosyası olarak kopyalandı. Ctrl+V ile yapıştır."),
    "gorunum_resim": ("Image", "Resim"),
    "gorunum_discord": ("Discord", "Discord"),
    "gorunum_duz_yazi": ("Plain text", "Düz yazı"),
    "onizleme_discord": ("Discord preview: {en}x{boy}, {sayi} / 2000 characters.\n"
                         "Copy this text: Ctrl+C.",
                         "Discord önizlemesi: {en}x{boy}, {sayi} / 2000 karakter.\n"
                         "Bu yazıyı kopyala: Ctrl+C."),
    "onizleme_kuculdu": ("Discord preview: {en}x{boy}, {sayi} / 2000 characters.\n"
                         "It was over the limit, so it was made smaller. Copy: Ctrl+C.",
                         "Discord önizlemesi: {en}x{boy}, {sayi} / 2000 karakter.\n"
                         "Sınırı aştığı için küçültüldü. Kopyala: Ctrl+C."),
    "onizleme_duz_yazi": ("Plain text preview: {en}x{boy}, {sayi} characters.\n"
                          "Copy this text: Ctrl+C.",
                          "Düz yazı önizlemesi: {en}x{boy}, {sayi} karakter.\n"
                          "Bu yazıyı kopyala: Ctrl+C."),
    "yazi_bos": ("There are no characters to copy with these settings.",
                 "Bu ayarlarla kopyalanacak harf çıkmıyor."),
    "kopyalanamadi": ("Could not copy: {hata}", "Kopyalanamadı: {hata}"),
    # açılan pencereler
    "resim_sec": ("Choose an image", "Resim seç"),
    "resimler": ("Images", "Resimler"),
    "yazi_dosyasi": ("Text file", "Yazı dosyası"),
    "tum_dosyalar": ("All files", "Tüm dosyalar"),
    "acilamadi": ("Could not open", "Açılamadı"),
    "acilamadi_uzun": ("This file could not be opened as an image:\n{yol}",
                       "Bu dosya resim olarak açılamadı:\n{yol}"),
    "uzerine": ("Overwrite", "Üzerine yaz"),
    "uzerine_uzun": ("{ad} already exists. Overwrite it?",
                     "{ad} zaten var. Üzerine yazılsın mı?"),
    # güncelleme
    "yeni_surum": ("New update available", "Yeni güncelleme var"),
    "guncelleme_ara": ("Check for update", "Güncelleme ara"),
    "araniyor": ("Checking...", "Bakılıyor..."),
    "guncel": ("No update available", "Güncelleme yok"),
    "baglanti_yok": ("Connection Error", "Bağlantı Hatası"),
    "sertifika_hatasi": ("Certificate Error", "Sertifika Hatası"),
    "sinir_doldu": ("GitHub limit, try later", "GitHub sınırı doldu"),
    "surumunuz": ("Your version", "Sizin sürümünüz"),
    "yeni_surumunuz": ("New version", "Yeni sürüm"),
    "guncelle_soru": ("Do you want to update?", "Güncellemek istiyor musunuz?"),
    "evet": ("Yes", "Evet"),
    "hayir": ("No", "Hayır"),
    "iptal": ("Cancel", "İptal"),
    "kapat": ("Close", "Kapat"),
    "indiriliyor": ("Downloading... {yuzde}%", "İndiriliyor... %{yuzde}"),
    "guncellenemedi": ("Could not update. Please try again later.",
                       "Güncellenemedi. Daha sonra tekrar deneyin."),
}
DIL = "en"


def metin(anahtar, dil=None, **bilgi):
    return METINLER[anahtar][list(DILLER).index(dil or DIL)].format(**bilgi)


# ---------- güncelleme ----------

def surum_sayisi(surum):
    """'v1.10' -> (1, 10); sayıya çevrilemezse boş döner."""
    try:
        return tuple(int(parca) for parca in surum.lower().lstrip("v").split("."))
    except ValueError:
        return ()


def adresi_ac(adres):
    istek = urllib.request.Request(adres, headers={"User-Agent": "ASCII-Cat"})
    try:
        return urllib.request.urlopen(istek, timeout=8)
    except urllib.error.HTTPError:   # bağlandı ama GitHub reddetti
        raise
    except Exception:
        # Python, Windows'un henüz indirmediği kök sertifikaları ve bazı antivirüslerin
        # sertifikalarını kabul etmez; Windows'un kendi bağlantısı bunlarla da çalışır.
        return WindowsBaglantisi(adres)


class WindowsBaglantisi:
    """Adresi Windows'un kendi bağlantısıyla (WinHTTP) açar; sertifikayı Windows denetler."""

    def __init__(self, adres):
        self.tutamaclar = []
        self.dll = dll = ctypes.WinDLL("winhttp", use_last_error=True)
        tutamac, sayi, yazi = ctypes.c_void_p, wintypes.DWORD, wintypes.LPCWSTR
        dll.WinHttpOpen.argtypes = yazi, sayi, yazi, yazi, sayi
        dll.WinHttpConnect.argtypes = tutamac, yazi, wintypes.WORD, sayi
        dll.WinHttpOpenRequest.argtypes = (tutamac, yazi, yazi, yazi, yazi, tutamac, sayi)
        dll.WinHttpSetTimeouts.argtypes = (tutamac, *[ctypes.c_int] * 4)
        dll.WinHttpSendRequest.argtypes = (tutamac, yazi, sayi, tutamac, sayi, sayi,
                                           ctypes.c_size_t)
        dll.WinHttpReceiveResponse.argtypes = tutamac, tutamac
        dll.WinHttpQueryHeaders.argtypes = (tutamac, sayi, yazi, tutamac, tutamac, tutamac)
        dll.WinHttpReadData.argtypes = tutamac, tutamac, sayi, tutamac
        dll.WinHttpCloseHandle.argtypes = tutamac,
        for islev in (dll.WinHttpOpen, dll.WinHttpConnect, dll.WinHttpOpenRequest):
            islev.restype = tutamac
        parca = urllib.parse.urlsplit(adres)
        try:
            oturum = self.ekle(dll.WinHttpOpen("ASCII-Cat", 4, None, None, 0))   # 4: sistem vekili
            self.olmali(dll.WinHttpSetTimeouts(oturum, 8000, 8000, 8000, 15000))
            baglanti = self.ekle(dll.WinHttpConnect(oturum, parca.hostname, 443, 0))
            yol = parca.path + ("?" + parca.query if parca.query else "")
            self.istek = self.ekle(dll.WinHttpOpenRequest(baglanti, "GET", yol, None, None, None,
                                                          0x800000))   # yalnızca HTTPS
            self.olmali(dll.WinHttpSendRequest(self.istek, None, 0, None, 0, 0, 0))
            self.olmali(dll.WinHttpReceiveResponse(self.istek, None))
            kod, boy = sayi(), sayi(4)
            self.olmali(dll.WinHttpQueryHeaders(self.istek, 19 | 0x20000000, None,
                                                ctypes.byref(kod), ctypes.byref(boy), None))
            if kod.value != 200:
                raise urllib.error.HTTPError(adres, kod.value, "", None, None)
        except BaseException:
            self.__exit__()
            raise

    def olmali(self, sonuc):
        if not sonuc:
            hata = ctypes.get_last_error()
            # 12175: güvenli bağlantı kurulamadı, 12037-12045 ve 12057: sertifika sorunları
            if hata in (12037, 12038, 12044, 12045, 12057, 12157, 12169, 12170, 12175, 12179):
                raise ssl.SSLError(hata, "WinHTTP")
            raise OSError(f"WinHTTP {hata}")
        return sonuc

    def ekle(self, tutamac):
        self.tutamaclar.append(self.olmali(tutamac))
        return tutamac

    def read(self, boy=None):
        if boy is None:
            return b"".join(iter(lambda: self.read(1 << 16), b""))
        tampon, okunan = ctypes.create_string_buffer(boy), wintypes.DWORD()
        self.olmali(self.dll.WinHttpReadData(self.istek, tampon, boy, ctypes.byref(okunan)))
        return tampon.raw[:okunan.value]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        while self.tutamaclar:
            self.dll.WinHttpCloseHandle(self.tutamaclar.pop())


def guncelleme_sorgula():
    """GitHub'da daha yeni sürüm varsa bilgilerini, yoksa None döndürür. Bağlanamazsa hata verir."""
    with adresi_ac(SURUM_ADRESI) as yanit:
        yayin = json.load(yanit)
    surum = yayin["tag_name"].lower().lstrip("v")
    if surum_sayisi(surum) <= surum_sayisi(SURUM):
        return None
    for dosya in yayin["assets"]:
        tur, _, ozet = (dosya.get("digest") or "").partition(":")
        adres = dosya["browser_download_url"]
        if dosya["name"] == EXE_ADI and tur == "sha256" and adres.startswith(INDIRME_ADRESI):
            return {"surum": surum, "adres": adres, "boyut": dosya["size"], "ozet": ozet}
    return None


def guncelleme_ara():
    """Açılıştaki sessiz kontrol: bağlanamazsa da None döner, program normal çalışır."""
    try:
        return guncelleme_sorgula()
    except Exception:
        return None


class Indirme(threading.Thread):
    """Yeni exe'yi programın yanına indirir ve doğrular."""

    def __init__(self, bilgi):
        super().__init__(daemon=True)
        self.bilgi, self.oran, self.iptal = bilgi, 0, False
        self.yol, self.oldu = f"{sys.executable}.{os.getpid()}.yeni", False

    def run(self):
        ozet, inen = hashlib.sha256(), 0
        try:
            with adresi_ac(self.bilgi["adres"]) as kaynak, open(self.yol, "wb") as dosya:
                while not self.iptal and (parca := kaynak.read(1 << 16)):
                    dosya.write(parca)
                    ozet.update(parca)
                    inen += len(parca)
                    self.oran = min(inen / self.bilgi["boyut"], 1)
            self.oldu = (not self.iptal and inen == self.bilgi["boyut"]
                         and ozet.hexdigest() == self.bilgi["ozet"])
        except Exception:
            pass
        if not self.oldu:
            sil(self.yol)


def sil(yol):
    try:
        os.remove(yol)
    except OSError:
        return not os.path.exists(yol)
    return True


def yeni_surumu_baslat(yeni, resim=None):
    """İndirilen exe'yi çalışanın yerine koyup başlatır. Olmazsa eskisini geri getirir."""
    exe = sys.executable
    eski = f"{exe}.{os.getpid()}.eski"
    os.rename(exe, eski)   # çalışan exe silinemez ama adı değiştirilebilir
    try:
        os.rename(yeni, exe)
        try:
            # Bu olmadan yeni exe, eskisinin geçici klasöründeki dosyaları kullanmaya çalışır
            ortam = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
            subprocess.Popen([exe] + ([resim] if resim else []), env=ortam)
        except OSError:
            os.rename(exe, yeni)
            raise
    except OSError:
        os.rename(eski, exe)
        sil(yeni)
        raise


def eski_surumu_temizle():
    """Önceki güncellemeden kalan exe'yi siler; kapanması birkaç saniye sürebilir."""
    for _ in range(20):
        kalan = [yol for uzanti in ("eski", "yeni")
                 for yol in glob.glob(f"{glob.escape(sys.executable)}.*.{uzanti}")]
        if all([sil(yol) for yol in kalan]):
            return
        time.sleep(1)


# ---------- dönüştürme ----------

def font_bul(boy=14):
    for ad in ("consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"):
        try:
            return ImageFont.truetype(ad, boy)
        except OSError:
            pass
    return ImageFont.load_default()


FONT = font_bul()


def harf_deseni(harf, en, boy):
    """Tek harfle dolu en x boy hücrelik maske."""
    hucre = Image.new("L", (HUCRE, HUCRE))
    ImageDraw.Draw(hucre).text((2, -2), harf, font=FONT, fill=255)
    satir = Image.new("L", (en * HUCRE, HUCRE))
    for x in range(en):
        satir.paste(hucre, (x * HUCRE, 0))
    desen = Image.new("L", (en * HUCRE, boy * HUCRE))
    for y in range(boy):
        desen.paste(satir, (0, y * HUCRE))
    return desen


def gri_yap(rgb):
    return rgb.convert("L", (0.3, 0.59, 0.11, 0))


def renkleri_ayarla(rgb, dolu, ayar, hafiza):
    """Renk ayarlarını uygular. Varsayılan değerler resme dokunmaz."""
    if ayar["kalite"] in ("Otomatik kontrast", "İkisi birden"):
        # Sınırlar ilk kareden alınır ki GIF'lerde parlaklık titremesin
        if "sinirlar" not in hafiza:
            dolular = [i for i, n in enumerate(gri_yap(rgb).histogram(dolu)) if n] or [0]
            hafiza["sinirlar"] = dolular[0], dolular[-1]
        alt, ust = hafiza["sinirlar"]
        if ust > alt:
            rgb = rgb.point(lambda k: (k - alt) * 255 / (ust - alt))
    if ayar["keskin_acik"]:
        rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1, percent=ayar["keskin"] * 20,
                                                 threshold=0))
    if ayar["parlaklik"] != 100 or ayar["kontrast"] != 100:
        p, k = ayar["parlaklik"] / 100, ayar["kontrast"] / 100
        rgb = rgb.point(lambda v: (v * p - 128) * k + 128)
    if ayar["doygunluk"] != 100:
        rgb = ImageEnhance.Color(rgb).enhance(ayar["doygunluk"] / 100)
    if ayar["ton"] % 360:
        h, s, v = rgb.convert("HSV").split()
        kayma = round(ayar["ton"] * 256 / 360)
        rgb = Image.merge("HSV", (h.point(lambda x: (x + kayma) % 256), s, v)).convert("RGB")
    if ayar["gri"]:
        rgb = Image.blend(rgb, gri_yap(rgb).convert("RGB"), ayar["gri"] / 100)
    if ayar["sepya"]:
        sepya = rgb.convert("RGB", (0.393, 0.769, 0.189, 0, 0.349, 0.686, 0.168, 0,
                                    0.272, 0.534, 0.131, 0))
        rgb = Image.blend(rgb, sepya, ayar["sepya"] / 100)
    if ayar["ters"]:
        rgb = Image.blend(rgb, ImageChops.invert(rgb), ayar["ters"] / 100)
    if ayar["esik_acik"]:
        rgb = gri_yap(rgb).point(lambda v: 255 if v >= ayar["esik"] else 0).convert("RGB")
    return rgb


def kenarlari_bul(rgb, dolu, guc):
    """Yalnızca çizgilerin olduğu yerleri 255 yapan maske."""
    gri = Image.composite(gri_yap(rgb), Image.new("L", rgb.size), dolu)
    cizgi = gri.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v * guc >= 60 else 0)
    # Filtre en dıştaki sırayı hesaplayamıyor, orası boş kalsın
    maske = Image.new("L", rgb.size)
    if rgb.width > 2 and rgb.height > 2:
        ic = (1, 1, rgb.width - 1, rgb.height - 1)
        maske.paste(cizgi.crop(ic), ic)
    return ImageChops.multiply(maske, dolu)


def kucult(resim, ayar, yarim=False):
    """Resmi, her pikseli bir harf olacak boyuta getirir."""
    if resim.mode != "RGBA":
        resim = resim.convert("RGBA")
    yumusak = ayar["kalite"] in ("Yumuşak küçültme", "İkisi birden")
    suzgec = Image.LANCZOS if yumusak else Image.NEAREST
    if yarim:   # satır sayısı yarıya iner
        olcu = Image.new("1", resim.size)
        olcu.thumbnail((ayar["detay"], ayar["detay"]), Image.NEAREST)
        return resim.resize((olcu.width, max(round(olcu.height / 2), 1)), suzgec)
    kucuk = resim.copy()
    kucuk.thumbnail((ayar["detay"], ayar["detay"]), suzgec)
    return kucuk


def harf_dizisi(ayar):
    # Boşluklar koyu uca eklenir: arttıkça koyu yerler siyah kalır
    return " " * ayar["bosluk"] + GRADYANLAR[ayar["gradyan"]]


def hucreleri_bul(resim, ayar, hafiza):
    """Her harfin rengini ve harf konacak yerlerin maskesini döndürür."""
    dolu = resim.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    rgb = renkleri_ayarla(resim.convert("RGB"), dolu, ayar, hafiza)
    if ayar["kenar_acik"]:
        dolu = kenarlari_bul(rgb, dolu, ayar["kenar"])
    return rgb, dolu


def cevir(resim, ayar, hafiza):
    return hucreleri_ciz(*hucreleri_bul(kucult(resim, ayar), ayar, hafiza), ayar, hafiza)


def hucreleri_ciz(resim, dolu, ayar, hafiza):
    """Küçük resmin dolu her pikselini, kendi renginde bir harf olarak çizer."""
    harfler = harf_dizisi(ayar)
    boyut = (resim.width * HUCRE, resim.height * HUCRE)
    if hafiza.get("boyut") != boyut:
        hafiza["boyut"] = boyut
        hafiza["desenler"] = {h: harf_deseni(h, *resim.size) for h in set(harfler) - {" "}}

    parlaklik = gri_yap(resim)

    maske = Image.new("L", boyut)
    for i, harf in enumerate(harfler):
        if harf == " ":
            continue
        secim = parlaklik.point([255 if p * len(harfler) // 256 == i else 0 for p in range(256)])
        secim = ImageChops.multiply(secim, dolu)
        if secim.getbbox():
            maske.paste(hafiza["desenler"][harf], mask=secim.resize(boyut, Image.NEAREST))

    renk = resim.point(lambda k: max(k, 45)).resize(boyut, Image.NEAREST)
    cikti = Image.composite(renk, Image.new("RGB", boyut), maske)
    if ayar["cerceve"]:
        c = ayar["cerceve"]
        cerceveli = Image.new("RGBA", (boyut[0] + 2 * c, boyut[1] + 2 * c), (0, 0, 0, 0))
        cerceveli.paste(cikti, (c, c))
        return cerceveli
    return cikti


def kareleri_cevir(yol, ayar):
    """Dosyadaki her kare için (ascii resim, süre) üretir."""
    hafiza = {}
    with Image.open(yol) as kaynak:
        for kare in ImageSequence.Iterator(kaynak):
            sure = kare.info.get("duration", 100)
            yield cevir(ImageOps.exif_transpose(kare.copy()), ayar, hafiza), sure


def yaziya_cevir(yol, ayar, sira=0):
    """Dosyanın sira numaralı karesini, ekrandaki bütün harfleriyle düz yazı olarak döndürür."""
    return kareyi_yaz(kareleri_oku(yol, sira), ayar)


SON_OKUNAN = {}   # son okunan kareler: büyük dosyalar her görünümde yeniden açılmasın


def kareleri_oku(yol, sira):
    """İlk kareyi ve sira numaralı kareyi okur; otomatik kontrastın sınırları ilkinden alınır."""
    bilgi = os.stat(yol)
    anahtar = yol, sira, bilgi.st_mtime_ns, bilgi.st_size
    kareler = SON_OKUNAN.get(anahtar)
    if kareler:
        return kareler
    kareler = []
    with Image.open(yol) as kaynak:
        for no in sorted({0, sira}):
            if no:
                kaynak.seek(no)
            kareler.append(ImageOps.exif_transpose(kaynak.copy()).convert("RGBA"))
    SON_OKUNAN.clear()
    SON_OKUNAN[anahtar] = kareler
    return kareler


def kareyi_yaz(kareler, ayar, kisa=False):
    """kareler'in sonuncusunu yazıya çevirir.

    Yazıda satırlar harflerin yaklaşık iki katı yüksektir. Resim uzamasın diye her harf yan yana
    iki kez yazılır; kisa ise bunun yerine satır sayısı yarıya iner (daha az karakter, daha az detay).
    """
    harfler, hafiza = harf_dizisi(ayar), {}
    for kare in kareler:
        resim = kucult(kare, ayar, yarim=kisa)
        rgb, dolu = hucreleri_bul(resim, ayar, hafiza)
    kat = 1 if kisa else 2
    yazi = "".join((harfler[p * len(harfler) // 256] if d else " ") * kat
                   for p, d in zip(gri_yap(rgb).tobytes(), dolu.tobytes()))
    en = resim.width * kat
    satirlar = [yazi[i:i + en].rstrip() for i in range(0, len(yazi), en)]
    return "\n".join(satirlar).strip("\n")   # üstteki ve alttaki boş satırlar gitsin


def discord_yazisi(yol, ayar, sira=0):
    """(kod bloğu içinde yazı, küçültüldü mü): gerekirse detay düşürülüp tek mesaja sığdırılır."""
    kareler = kareleri_oku(yol, sira)

    def yaz(detay):
        yazi = textwrap.dedent(kareyi_yaz(kareler, {**ayar, "detay": detay}, kisa=True))
        return f"```\n{yazi}\n```" if yazi else ""

    sonuc = yaz(ayar["detay"])
    if len(sonuc) <= MESAJ_SINIRI:
        return sonuc, False
    az, cok = 1, ayar["detay"]   # az sığar, cok sığmaz: aradaki en büyük sığanı bul
    while cok - az > 1:
        orta = (az + cok) // 2
        deneme = yaz(orta)
        if len(deneme) <= MESAJ_SINIRI:
            az, sonuc = orta, deneme
        else:
            cok = orta
    return sonuc, True


def kaydet(yol, hedef, ayar, sira=0):
    # Önce geçici dosyaya yaz: hata olursa eski dosya bozulmasın.
    gecici = hedef + ".tmp"
    try:
        if hedef.lower().endswith(".gif"):
            kareler, sureler = zip(*kareleri_cevir(yol, ayar))
            kareler[0].save(gecici, format="GIF", save_all=True, append_images=kareler[1:],
                            duration=list(sureler), loop=0)
        elif hedef.lower().endswith(".txt"):
            with open(gecici, "w", encoding="utf-8") as dosya:
                dosya.write(yaziya_cevir(yol, ayar, sira) + "\n")
        else:
            kare, _ = next(kareleri_cevir(yol, ayar))
            kare.save(gecici, format="PNG")
        os.replace(gecici, hedef)
    finally:
        if os.path.exists(gecici):
            os.remove(gecici)


# ---------- önizlemeler ----------

def cerceveyi_doldur(kare):
    """Şeffaf çerçeve önizlemede gri görünsün."""
    if kare.mode == "RGBA":
        return Image.alpha_composite(Image.new("RGBA", kare.size, KENAR), kare).convert("RGB")
    return kare


class ResimGorunumu:
    """Çevrilmiş resim. Yakınlaştırılınca gereken tam boy kareler istendikçe çizilir."""

    HAFIZA_SINIRI = 150_000_000   # saklanan tam boy karelerin toplamı (bayt)

    def __init__(self, yol, ayar, sinir, vazgec=lambda: False):
        self.ayar, self.hafiza, self.tam = ayar, {}, {}
        self.kareler, self.hucreler, self.boyut = [], [], None
        with Image.open(yol) as kaynak:
            for kare in ImageSequence.Iterator(kaynak):
                if vazgec():
                    return
                sure = kare.info.get("duration", 100)
                hucre = hucreleri_bul(kucult(ImageOps.exif_transpose(kare.copy()), ayar), ayar,
                                      self.hafiza)
                buyuk = cerceveyi_doldur(hucreleri_ciz(*hucre, ayar, self.hafiza))
                self.boyut = buyuk.size
                kucuk = buyuk.copy()
                kucuk.thumbnail(sinir, Image.LANCZOS)
                # Çok hızlı/0 süreli kareler tarayıcılardaki gibi 100 ms sayılır
                self.kareler.append((kucuk, int(sure) if sure > 10 else 100))
                self.hucreler.append(hucre)
                self.sakla(len(self.kareler) - 1, buyuk)
        if len(self.tam) == len(self.kareler):
            self.hafiza = {}   # bir daha çizilmeyecek

    def sakla(self, sira, buyuk):
        if (len(self.tam) + 1) * buyuk.width * buyuk.height * 3 > self.HAFIZA_SINIRI and self.tam:
            self.tam.pop(next(iter(self.tam)))
        self.tam[sira] = buyuk

    def kes(self, sira, kutu, tam_boyut, boyut, hizli=False):
        """Resim tam_boyut'ta gösterilirken kutu'nun (0-1 arası oranlar) boyut pikseldeki hali."""
        kaynak = self.kareler[sira][0]
        if tam_boyut[0] > kaynak.width + 2 and kaynak.width < self.boyut[0]:
            if sira not in self.tam:
                self.sakla(sira, cerceveyi_doldur(
                    hucreleri_ciz(*self.hucreler[sira], self.ayar, self.hafiza)))
            kaynak = self.tam[sira]
        elif kutu == (0, 0, 1, 1) and max(abs(a - b) for a, b in zip(tam_boyut, kaynak.size)) <= 2:
            return kaynak
        return olcekle(kaynak, kutu, boyut, hizli)


class YaziGorunumu:
    """Kopyalanacak yazının, yapıştırılınca nasıl görüneceği."""

    EN, PAY = 12, 12   # bir harfin genişliği, kenar boşluğu

    def __init__(self, yazi, tur, kuculdu=False):
        self.zemin, self.renk, self.satir = YAZI_RENKLERI[tur]
        self.tur, self.bos = tur, not yazi
        satirlar = (yazi or metin("yazi_bos")).split("\n")
        if tur == "discord" and yazi:
            satirlar = satirlar[1:-1]   # ters tırnaklar Discord'da görünmez
        self.bilgi = {"en": max(map(len, satirlar)), "boy": len(satirlar), "sayi": len(yazi)}
        self.durum = ("yazi_bos" if self.bos else
                      "onizleme_kuculdu" if kuculdu else "onizleme_" + tur)
        self.maske = self.ciz(satirlar)
        self.boyut = self.maske.size

    def ciz(self, satirlar):
        """Yazının beyaz harfli maskesi. Uzun yazılarda ImageDraw yavaş: her harf bir kez çizilir."""
        font, parcalar = font_bul(22), {}
        ust = (self.satir - sum(font.getmetrics())) // 2
        for harf in set("".join(satirlar)) | {" "}:
            hucre = Image.new("L", (self.EN, self.satir))
            ImageDraw.Draw(hucre).text((0, ust), harf, font=font, fill=255)
            veri = hucre.tobytes()
            parcalar[harf] = [veri[i:i + self.EN] for i in range(0, len(veri), self.EN)]
        en = max(map(len, satirlar))
        veri = []
        for y in range(self.satir):
            parcalar[y] = {harf: p[y] for harf, p in parcalar.items() if isinstance(harf, str)}
        for satir in satirlar:
            satir = satir.ljust(en)
            veri += [b"".join(map(parcalar[y].__getitem__, satir)) for y in range(self.satir)]
        yazi = Image.frombytes("L", (en * self.EN, len(satirlar) * self.satir), b"".join(veri))
        maske = Image.new("L", (yazi.width + 2 * self.PAY, yazi.height + 2 * self.PAY))
        maske.paste(yazi, (self.PAY, self.PAY))
        return maske

    def kes(self, sira, kutu, tam_boyut, boyut, hizli=False):
        maske = olcekle(self.maske, kutu, boyut, hizli)
        resim = ImageOps.colorize(maske, self.zemin, self.renk)
        if kutu == (0, 0, 1, 1) and min(boyut) > 20:
            kose = yuvarlak(*boyut, 6, "white", None, "black").convert("L")
            resim = Image.composite(resim, Image.new("RGB", boyut, PANEL), kose)
        return resim


def olcekle(resim, kutu, boyut, hizli):
    en, boy = resim.size
    kutu = (kutu[0] * en, kutu[1] * boy, kutu[2] * en, kutu[3] * boy)
    return resim.resize(boyut, Image.BILINEAR if hizli else Image.LANCZOS, kutu,
                        reducing_gap=1.5 if hizli else 2)


def yazi_gorunumu(yol, ayar, tur, sira):
    if tur == "discord":
        yazi, kuculdu = discord_yazisi(yol, ayar, sira)
        return YaziGorunumu(yazi, tur, kuculdu)
    return YaziGorunumu(yaziya_cevir(yol, ayar, sira), tur)


# ---------- pano ve kısayollar ----------

class Pano:
    """Windows panosunu açar; başka program kullanıyorsa kısa süre bekler."""

    DIB, DOSYALAR, YAZI = 8, 15, 13

    def __init__(self, pencere=None):
        self.pencere = pencere

    def __enter__(self):
        for _ in range(20):
            if USER32.OpenClipboard(self.pencere):
                return self
            time.sleep(0.02)
        raise OSError(metin("pano_mesgul"))

    def __exit__(self, *_):
        USER32.CloseClipboard()

    @staticmethod
    def png():
        return USER32.RegisterClipboardFormatW("PNG")

    @classmethod
    def resim_var(cls):
        return any(USER32.IsClipboardFormatAvailable(tur)
                   for tur in (cls.png(), cls.DOSYALAR, cls.DIB))

    def oku(self, tur):
        tutamac = USER32.GetClipboardData(tur)
        adres = tutamac and KERNEL32.GlobalLock(tutamac)
        if not adres:
            return b""
        try:
            return ctypes.string_at(adres, KERNEL32.GlobalSize(tutamac))
        finally:
            KERNEL32.GlobalUnlock(tutamac)

    def yaz(self, veriler):
        """{tür: bayt} verilerini, eskilerini silip panoya koyar."""
        if not USER32.EmptyClipboard():
            raise ctypes.WinError(ctypes.get_last_error())
        for tur, veri in veriler.items():
            tutamac = KERNEL32.GlobalAlloc(2, len(veri))   # 2: taşınabilir bellek
            if not tutamac:
                raise MemoryError
            ctypes.memmove(KERNEL32.GlobalLock(tutamac), veri, len(veri))
            KERNEL32.GlobalUnlock(tutamac)
            if not USER32.SetClipboardData(tur, tutamac):   # olursa bellek artık Windows'un
                hata = ctypes.WinError(ctypes.get_last_error())
                KERNEL32.GlobalFree(tutamac)
                raise hata


def gecici_yer():
    os.makedirs(GECICI_KLASOR, exist_ok=True)
    return tempfile.mkdtemp(dir=GECICI_KLASOR)


def eski_gecicileri_sil():
    """Bir günden eski pano dosyalarını siler; yenileri hâlâ yapıştırılacak olabilir."""
    for yol in glob.glob(os.path.join(glob.escape(GECICI_KLASOR), "*")):
        try:
            if time.time() - os.path.getmtime(yol) > 86400:
                shutil.rmtree(yol, ignore_errors=True)
        except OSError:
            pass


def panodan_al():
    """Panodaki resmin dosya yolunu döndürür, resim yoksa None."""
    with Pano() as pano:
        veri = pano.oku(Pano.png())   # şeffaflığı koruduğu için önce PNG
    if not veri:
        resim = ImageGrab.grabclipboard()
        if isinstance(resim, list):   # Explorer'da kopyalanmış dosya
            return resim[0] if resim else None
        if resim is None:
            return None
        cikti = io.BytesIO()
        resim.save(cikti, format="PNG", compress_level=1)
        veri = cikti.getvalue()
    yol = os.path.join(gecici_yer(), "pano.png")
    with open(yol, "wb") as dosya:
        dosya.write(veri)
    return yol


def pano_resmi(yol, ayar):
    """Sonucu panoya konacak biçimlerde hazırlar: (veriler, boyut)."""
    kare, _ = next(kareleri_cevir(yol, ayar))
    png, bmp = io.BytesIO(), io.BytesIO()
    kare.save(png, format="PNG")
    if kare.mode == "RGBA":   # bu biçimde şeffaflık yok
        kare = Image.alpha_composite(Image.new("RGBA", kare.size, "white"), kare).convert("RGB")
    kare.save(bmp, format="BMP")
    return {Pano.png(): png.getvalue(), Pano.DIB: bmp.getvalue()[14:]}, kare.size


def pano_gifi(yol, ayar, ad):
    """Panoda hareketli resim biçimi olmadığı için GIF, kopyalanmış dosya olarak verilir."""
    hedef = os.path.join(gecici_yer(), ad + "_ascii.gif")
    kaydet(yol, hedef, ayar)
    # DROPFILES: listenin başlangıcı (20), nokta, alan, geniş karakter
    baslik = b"".join(sayi.to_bytes(4, "little") for sayi in (20, 0, 0, 0, 1))
    return {Pano.DOSYALAR: baslik + (hedef + "\0\0").encode("utf-16-le")}


class Kisayollar(threading.Thread):
    """Başka program öndeyken, fare bizim penceredeyse Ctrl+C ve Ctrl+V'yi yakalar.

    Tuşlar yalnızca istenen anda Windows'a kaydedilir, kalan zamanda diğer programlara gider.
    """

    TUSLAR = {1: 0x43, 2: 0x56}   # C, V

    def __init__(self, basilinca):
        super().__init__(daemon=True)
        self.basilinca, self.istenen = basilinca, 0
        self.hazir = threading.Event()
        self.start()
        self.hazir.wait()

    def run(self):
        mesaj, kayitli = wintypes.MSG(), set()
        USER32.PeekMessageW(ctypes.byref(mesaj), None, 0, 0, 0)   # mesaj kuyruğu oluşsun
        self.no = KERNEL32.GetCurrentThreadId()
        self.hazir.set()
        while USER32.GetMessageW(ctypes.byref(mesaj), None, 0, 0) > 0:
            if mesaj.message == 0x312:   # WM_HOTKEY
                self.basilinca(self.TUSLAR[mesaj.wParam])
            elif mesaj.message == 0x8000:
                istenen = {no for no in self.TUSLAR if mesaj.wParam & no}
                for no in kayitli - istenen:
                    USER32.UnregisterHotKey(None, no)
                # 0x4002: Ctrl, basılı tutunca tekrarlama
                kayitli = (kayitli & istenen) | {
                    no for no in istenen - kayitli
                    if USER32.RegisterHotKey(None, no, 0x4002, self.TUSLAR[no])}

    def iste(self, c, v):
        istenen = (1 if c else 0) | (2 if v else 0)
        if istenen != self.istenen:
            self.istenen = istenen
            USER32.PostThreadMessageW(self.no, 0x8000, istenen, 0)


# ---------- pencere ----------

def yilbasi_mi(gun=None):
    """Şapka ve kar 15 Aralık - 15 Ocak arasında görünür."""
    gun = gun or datetime.date.today()
    return (gun.month, gun.day) >= (12, 15) or (gun.month, gun.day) <= (1, 15)


def egri(*noktalar):
    """Verilen kontrol noktalarından geçen Bezier eğrisinin noktaları."""
    sonuc = []
    for i in range(25):
        t, kalan = i / 24, noktalar
        while len(kalan) > 1:
            kalan = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1])
                     for a, b in zip(kalan, kalan[1:])]
        sonuc.append(kalan[0])
    return sonuc


def sapka_ciz(boyut, ust):
    """Kedinin başına göre çizilmiş, ucu yana sarkan yılbaşı şapkası. ust: yukarıdaki pay."""
    resim = Image.new("RGBA", boyut)
    c = ImageDraw.Draw(resim)

    def boya(noktalar, renk):
        c.polygon([(x, y + ust) for x, y in noktalar], fill=renk)

    dis = egri((318, 300), (330, 60), (470, -60), (600, -40)) + egri(
        (600, -40), (760, -30), (850, 60), (872, 190))
    kivrim = egri((872, 190), (790, 95), (720, 70), (668, 96))
    boya(dis + kivrim + egri((668, 96), (712, 180), (716, 240), (712, 300)), "#e5283f")
    boya(egri((668, 96), (640, 30), (600, 0), (560, -10))
         + egri((560, -10), (720, -20), (830, 80), (872, 190)) + kivrim, "#a8162e")
    parlak = egri(*[(x + (532 - x) * .13, y + (200 - y) * .13) for x, y in dis[5:15]])
    for i, (x, y) in enumerate(parlak):
        r = 9 * math.sin(math.pi * (i + 1) / 26)
        c.ellipse((x - r, y - r + ust, x + r, y + r + ust), fill="#ff5b68")
    c.rounded_rectangle((300, 255 + ust, 730, 355 + ust), 50, fill="#dfe6f3")
    for i in range(8):   # kabarık beyaz kenar
        x, r = 335 + 360 * i / 7, 54 + 4 * (i % 3)
        c.ellipse((x - r, 299 - r + ust, x + r, 299 + r + ust), fill="white")
    c.ellipse((814, 161 + ust, 938, 285 + ust), fill="#cfd8ea")
    c.ellipse((814, 149 + ust, 938, 271 + ust), fill="white")
    return resim.rotate(-7, Image.BICUBIC, center=(512, 300 + ust))


def kedi_ciz(n, zeminli=False, sade=False, sapkali=False):
    """Logo: yarısı düz, yarısı # harflerinden oluşan kedi. sade: küçük boyutlar için."""
    b = 1024
    kafa = Image.new("L", (b, b))
    c = ImageDraw.Draw(kafa)
    c.ellipse((182, 290, 842, 880), fill=255)
    c.polygon([(200, 560), (215, 160), (480, 330)], fill=255)
    c.polygon([(824, 560), (809, 160), (544, 330)], fill=255)

    a, kalin = (165, 0.13) if sade else (100, 0.087)   # harf boyu ve çizgi kalınlığı
    desen = Image.new("L", (b, b))
    c = ImageDraw.Draw(desen)
    c.rectangle((0, 0, b // 2 - 1, b), fill=255)
    for y in range(130, 900, a):
        for x in range(b // 2 + 14, 850, a):
            for kayma in (0.33, 0.67):
                o, k = kayma * a, kalin * a
                c.rounded_rectangle((x + a * .05, y + o - k, x + a * .95, y + o + k), k, fill=255)
                c.rounded_rectangle((x + o - k, y + a * .05, x + o + k, y + a * .95), k, fill=255)

    renk = Image.new("RGB", (1, 2))
    renk.putdata([(255, 183, 101), (255, 111, 127)])
    renk = renk.resize((b, b), Image.BILINEAR)
    resim = Image.new("RGBA", (b, b))
    if zeminli:
        ImageDraw.Draw(resim).rounded_rectangle((32, 32, b - 33, b - 33), 230, fill="#1b1d2b")
    resim.paste(renk, mask=ImageChops.multiply(kafa, desen))
    c = ImageDraw.Draw(resim)
    buyume = 14 if sade else 0
    for x in (345, 679):
        c.ellipse((x - 52 - buyume, 500 - buyume, x + 52 + buyume, 640 + buyume), fill="#14151d")
        c.ellipse((x - 24 - buyume, 522 - buyume, x + 24 + buyume, 618 + buyume), fill="white")
    c.polygon([(462, 690), (562, 690), (512, 750)], fill="#14151d")
    if sapkali:
        genis = Image.new("RGBA", (b, b + 100))
        genis.paste(resim, (0, 100))
        genis = Image.alpha_composite(genis, sapka_ciz(genis.size, 100))
        genis = genis.crop((170, 0, 960, 990))
        genis.thumbnail((n, n), Image.LANCZOS)
        return genis
    if not zeminli:
        resim = resim.crop((170, 150, 854, 890))
        resim.thumbnail((n, n), Image.LANCZOS)
        return resim
    return resim.resize((n, n), Image.LANCZOS)


def ikonlar():
    """Exe ve pencere ikonu için bütün boyutlar, büyükten küçüğe."""
    return [kedi_ciz(n, zeminli=True, sade=n <= 40) for n in (256, 128, 64, 48, 40, 32, 24, 20, 16)]


def yuvarlak(en, boy, r, renk, kenar=None, dis=None):
    """Köşeleri yumuşatılmış, isteğe bağlı kenarlıklı dikdörtgen resmi."""
    # Yalnızca köşeler büyük çizilip küçültülür, ortası uzatılır: büyük alanlarda da hızlı
    k, kat = r + 2, 4
    n_en, n_boy = min(en, 2 * k + 1), min(boy, 2 * k + 1)
    resim = Image.new("RGB", (n_en * kat, n_boy * kat), dis or ZEMIN)
    ImageDraw.Draw(resim).rounded_rectangle((0, 0, n_en * kat - 1, n_boy * kat - 1), r * kat,
                                            fill=renk, outline=kenar, width=kat if kenar else 0)
    resim = resim.resize((n_en, n_boy), Image.BOX)
    if en > n_en:
        genis = Image.new("RGB", (en, n_boy))
        genis.paste(resim.crop((k, 0, k + 1, n_boy)).resize((en, n_boy)))
        genis.paste(resim.crop((0, 0, k, n_boy)), (0, 0))
        genis.paste(resim.crop((k + 1, 0, n_en, n_boy)), (en - k, 0))
        resim = genis
    if boy > n_boy:
        uzun = Image.new("RGB", (en, boy))
        uzun.paste(resim.crop((0, k, en, k + 1)).resize((en, boy)))
        uzun.paste(resim.crop((0, 0, en, k)), (0, 0))
        uzun.paste(resim.crop((0, k + 1, en, n_boy)), (0, boy - k))
        resim = uzun
    return resim


def zemin_koy(tuval, en, boy, r, renk, kenar=None):
    """Tuvalin arkasına yuvarlak köşeli zemin çizer."""
    if en < 2 or boy < 2:
        return
    tuval.zemin_foto = ImageTk.PhotoImage(yuvarlak(en, boy, int(r), renk, kenar))
    tuval.delete("zemin")
    tuval.create_image(0, 0, image=tuval.zemin_foto, anchor="nw", tags="zemin")
    tuval.tag_lower("zemin")


class YuvarlakDugme(tk.Canvas):
    def __init__(self, ust, yazi, komut, olcek, renkler, yazi_tipi, dolgu, r):
        """renkler: düğmenin, üzerine gelinince ve yazının renk adları"""
        self.anahtar, self.tip = yazi, tkfont.Font(font=yazi_tipi)
        self.dolgu = int(2 * dolgu[0] * olcek)
        self.boy = self.tip.metrics("linespace") + int(2 * dolgu[1] * olcek)
        self.en = 0
        super().__init__(ust, height=self.boy, bg=ZEMIN, highlightthickness=0, cursor="hand2")
        self.renkler, self.r, self.komut = renkler, r * olcek, komut
        self.create_text(0, self.boy // 2, font=yazi_tipi, tags="yazi")
        self.yaz()
        self.bind("<Enter>", lambda _: self.boya(True))
        self.bind("<Leave>", lambda _: self.boya())
        self.bind("<ButtonRelease-1>", self.birak)

    def yaz(self):
        yazi = metin(self.anahtar)
        self.en = self.tip.measure(yazi) + self.dolgu
        super().configure(width=self.en)
        self.itemconfigure("yazi", text=yazi)
        self.coords("yazi", self.en // 2, self.boy // 2)
        self.boya()

    def boya(self, uzerinde=False):
        renk, uzeri, yazi = (globals()[ad] for ad in self.renkler)
        asil = self.renkler[0] == "VURGU"
        if self["state"] == "disabled":
            renk = DUGME_PASIF if asil else OLUK
        elif uzerinde:
            renk = uzeri
        self.itemconfigure("yazi", fill=yazi, disabledfill=DUGME_PASIF_YAZI if asil else PASIF_YAZI)
        zemin_koy(self, self.en, self.boy, self.r, renk)

    def configure(self, **ayar):
        sonuc = super().configure(**ayar)
        if "state" in ayar:
            self.boya()
        return sonuc

    def birak(self, olay):
        if self["state"] != "disabled" and 0 <= olay.x < self.en and 0 <= olay.y < self.boy:
            self.komut()


class Surgu(tk.Frame):
    """Yanındaki kutuya elle de sayı yazılabilen sürgü."""

    def __init__(self, ust, alt_sinir, ust_sinir, deger, degisince, olcek=1, birim=""):
        super().__init__(ust, bg=ZEMIN)
        self.alt_sinir, self.ust_sinir = alt_sinir, ust_sinir
        self.deger, self.degisince, self.olcek = deger, degisince, olcek
        self.acik = True
        tk.Label(self, text=birim, bg=ZEMIN, fg=SOLUK, width=2, anchor="w",
                 font=("Segoe UI", 9)).pack(side="right")
        self.kutu_en, self.kutu_boy = int(46 * olcek), int(28 * olcek)
        self.kutu_zemin = tk.Canvas(self, width=self.kutu_en, height=self.kutu_boy, bg=ZEMIN,
                                    highlightthickness=0)
        self.kutu_zemin.pack(side="right", padx=(8, 3))
        self.kutu = tk.Entry(self.kutu_zemin, width=4, justify="center", bg=OLUK, fg=YAZI,
                             relief="flat", bd=0, highlightthickness=0, insertbackground=YAZI,
                             disabledbackground=ZEMIN, disabledforeground=PASIF_YAZI,
                             font=("Segoe UI", 10))
        self.kutu_zemin.create_window(self.kutu_en // 2, self.kutu_boy // 2, window=self.kutu)
        self.kutuyu_ciz()
        self.kutu.bind("<FocusIn>", lambda _: self.kutuyu_ciz(True))
        self.kutu.insert(0, str(deger))
        self.kutu.bind("<Return>", self.kutuyu_oku)
        self.kutu.bind("<FocusOut>", lambda _: (self.kutuyu_oku(), self.kutuyu_ciz()))
        self.kutu.bind("<Up>", lambda _: self.ayarla(self.deger + 1))
        self.kutu.bind("<Down>", lambda _: self.ayarla(self.deger - 1))
        self.cubuk = tk.Canvas(self, height=int(22 * olcek), width=int(60 * olcek), bg=ZEMIN,
                               highlightthickness=0, cursor="hand2")
        self.cubuk.pack(side="left", fill="x", expand=True)
        self.cubuk.bind("<Button-1>", self.fare)
        self.cubuk.bind("<B1-Motion>", self.fare)
        self.cubuk.bind("<Configure>", lambda _: self.ciz())
        for parca in (self.cubuk, self.kutu):
            parca.bind("<MouseWheel>",
                       lambda o: self.ayarla(self.deger + (1 if o.delta > 0 else -1)))

    def kutuyu_ciz(self, odakta=False):
        zemin_koy(self.kutu_zemin, self.kutu_en, self.kutu_boy, 7 * self.olcek,
                  OLUK if self.acik else ZEMIN, VURGU if odakta else KENAR)

    def boya(self):
        self.ciz()
        self.kutuyu_ciz()

    def ciz(self):
        en, boy, r = self.cubuk.winfo_width(), self.cubuk.winfo_height(), 7 * self.olcek
        oran = (self.deger - self.alt_sinir) / (self.ust_sinir - self.alt_sinir)
        x, y = r + oran * (en - 2 * r), boy / 2
        renk = VURGU if self.acik else PASIF
        self.cubuk.delete("all")
        self.cubuk.create_line(r, y, en - r, y, fill=OLUK, width=5 * self.olcek, capstyle="round")
        self.cubuk.create_line(r, y, x, y, fill=renk, width=5 * self.olcek, capstyle="round")
        self.cubuk.create_oval(x - r, y - r, x + r, y + r, fill=renk, outline="")

    def fare(self, olay):
        if self.acik:
            r = 7 * self.olcek
            oran = (olay.x - r) / max(self.cubuk.winfo_width() - 2 * r, 1)
            self.ayarla(self.alt_sinir + oran * (self.ust_sinir - self.alt_sinir))

    def kutuyu_oku(self, olay=None):
        try:
            self.ayarla(float(self.kutu.get().strip().replace(",", ".")))
        except (ValueError, OverflowError):
            self.ayarla(self.deger)  # sayı değilse eski değere dön

    def ayarla(self, deger, haber_ver=True):
        if not self.acik and haber_ver:
            return
        yeni = round(min(max(deger, self.alt_sinir), self.ust_sinir))
        degisti, self.deger = yeni != self.deger, yeni
        if self.kutu.get() != str(yeni):
            durum = self.kutu["state"]
            self.kutu.configure(state="normal")
            self.kutu.delete(0, "end")
            self.kutu.insert(0, str(yeni))
            self.kutu.configure(state=durum)
        self.ciz()
        if degisti and haber_ver:
            self.degisince()

    def ac_kapa(self, acik):
        self.acik = acik
        self.kutu.configure(state="normal" if acik else "disabled")
        self.cubuk.configure(cursor="hand2" if acik else "arrow")
        self.kutuyu_ciz()
        self.ciz()


class AcilirMenu:
    """Temanın renkleriyle çizilen, yuvarlak köşeli açılır menü.

    sutunlar: (başlık ya da None, [(anahtar, yazı, renkler ya da None)], seçili anahtar, komut)
    """

    acik = None   # aynı anda tek menü açık olur

    def __init__(self, sahip, pencere, sutunlar, en, dipnot=None, yukari=False,
                 dugme=None):
        self.sahip, self.sutunlar, self.px = sahip, sutunlar, pencere.px
        self.satir, self.bosluk, self.sutun_en = self.px(32), self.px(6), en
        self.baslik_boy = self.px(26) if sutunlar[0][0] else 0
        en = en * len(sutunlar)
        boy = (max(len(s[1]) for s in sutunlar) * self.satir + self.baslik_boy
               + 2 * self.bosluk)
        self.top = tk.Toplevel(sahip, bg=ZEMIN)
        self.top.withdraw()
        self.top.overrideredirect(True)
        self.top.attributes("-topmost", True)
        x, y = sahip.winfo_rootx(), sahip.winfo_rooty() + sahip.winfo_height() + self.px(4)
        if y + boy > pencere.calisma_alani()[3]:   # altta yer yoksa yukarı aç
            yukari = True
        elif yukari:   # pencerenin sağ altındaki düğme: menü içeride kalsın
            x += sahip.winfo_width() - en
        if yukari:
            y = sahip.winfo_rooty() - boy - self.px(4)
        self.top.geometry(f"{en}x{boy}+{x}+{y}")
        self.boy = boy
        self.tuval = tk.Canvas(self.top, bg=ZEMIN, highlightthickness=0, cursor="hand2")
        self.tuval.pack(fill="both", expand=True)
        self.tuval.bind("<Motion>", lambda o: self.ciz(self.hangisi(o.x, o.y)))
        self.tuval.bind("<Leave>", lambda _: self.ciz(None))
        self.tuval.bind("<ButtonRelease-1>", self.tikla)
        self.top.bind("<Escape>", lambda _: self.kapat())
        self.top.protocol("WM_DELETE_WINDOW", self.kapat)
        self.top.bind("<FocusOut>", lambda _: self.kapat())
        zemin_koy(self.tuval, en, boy, self.px(10), OLUK, KENAR)
        for i in range(1, len(sutunlar)):
            self.tuval.create_line(i * self.sutun_en, self.px(12), i * self.sutun_en,
                                   boy - self.px(12), fill=KENAR)
        if dipnot:
            self.tuval.create_text(en - self.px(14), boy - self.px(10), text=dipnot, anchor="se",
                                   fill=SOLUK, font=("Segoe UI", 9))
        self.dugme, self.silinme = None, None
        if dugme:   # dipnotun solunda küçük düğme: (yazı, komut)
            yazi, self.dugme_komutu = dugme
            tip = tkfont.Font(font=("Segoe UI", 9))
            d_en, d_boy = tip.measure(yazi) + self.px(16), self.px(24)
            sag = en - self.px(22) - tip.measure(dipnot or "")
            self.dugme = (sag - d_en, boy - self.px(7) - d_boy, sag, boy - self.px(7))
            self.dugme_zeminleri = [ImageTk.PhotoImage(yuvarlak(
                d_en, d_boy, self.px(7), renk, KENAR, dis=OLUK)) for renk in (ZEMIN, KENAR)]
            self.tuval.create_image(*self.dugme[:2], anchor="nw", tags="dugme")
            self.tuval.create_text(sag - d_en // 2, self.dugme[1] + d_boy // 2, text=yazi,
                                   fill=YAZI, font=("Segoe UI", 9))
        self.ciz(None)
        self.top.deiconify()
        self.top.update_idletasks()
        cap = self.px(20)
        USER32.SetWindowRgn(pencere.tanitici(self.top),
                            GDI32.CreateRoundRectRgn(0, 0, en + 1, boy + 1, cap, cap), True)
        self.top.focus_force()
        AcilirMenu.acik = self

    @classmethod
    def ac_kapa(cls, sahip, *gerisi):
        """Menüyü açar; aynı yerden zaten açıksa kapatır."""
        onceki = cls.acik
        if onceki:
            onceki.kapat()
        if not onceki or onceki.sahip is not sahip:
            # Tıklama olayı bitsin, yoksa ana pencere odağı geri alıp menüyü kapatır
            sahip.after(1, lambda: cls(sahip, *gerisi))

    def hangisi(self, x, y):
        """Farenin üstünde olduğu (sütun, satır)."""
        sutun, satir = x // self.sutun_en, (y - self.bosluk - self.baslik_boy) // self.satir
        if self.dugme and (self.dugme[0] <= x < self.dugme[2]
                           and self.dugme[1] <= y < self.dugme[3]):
            return "dugme"
        if 0 <= sutun < len(self.sutunlar) and 0 <= satir < len(self.sutunlar[sutun][1]):
            return sutun, satir
        return None

    def ciz(self, uzerinde):
        self.tuval.delete("satir")
        if self.dugme:
            self.tuval.itemconfigure("dugme",
                                     image=self.dugme_zeminleri[uzerinde == "dugme"])
        for s, (baslik, satirlar, secili, _) in enumerate(self.sutunlar):
            sol = s * self.sutun_en
            if baslik:
                self.tuval.create_text(sol + self.px(16), self.bosluk + self.baslik_boy // 2 + 1,
                                       text=baslik, anchor="w", fill=SOLUK, tags="satir",
                                       font=("Segoe UI", 9, "bold"))
            for i, (anahtar, yazi, renkler) in enumerate(satirlar):
                y = self.bosluk + self.baslik_boy + i * self.satir
                orta, x, renk = y + self.satir // 2, sol + self.px(16), YAZI
                if (s, i) == uzerinde:
                    renk = VURGU_YAZI
                    self.vurgu = ImageTk.PhotoImage(yuvarlak(
                        self.sutun_en - 2 * self.bosluk, self.satir, self.px(7), VURGU, dis=OLUK))
                    self.tuval.create_image(sol + self.bosluk, y, image=self.vurgu, anchor="nw",
                                            tags="satir")
                if renkler:   # temanın renklerini gösteren iki küçük daire
                    r = self.px(6)
                    for n, daire in enumerate(renkler):
                        dx = x + n * (r + self.px(3))
                        self.tuval.create_oval(dx, orta - r, dx + 2 * r, orta + r, fill=daire,
                                               outline=KENAR, tags="satir")
                    x += self.px(32)
                self.tuval.create_text(x, orta, text=yazi, anchor="w", fill=renk,
                                       font=("Segoe UI", 10), tags="satir")
                if anahtar == secili:
                    self.tuval.create_text(sol + self.sutun_en - self.px(18), orta, text="✓",
                                           fill=renk, font=("Segoe UI", 10, "bold"), tags="satir")

    def tikla(self, olay):
        secim = self.hangisi(olay.x, olay.y)
        if secim == "dugme":
            self.dugme_komutu(self)
        elif secim:
            _, satirlar, _, komut = self.sutunlar[secim[0]]
            self.kapat()
            komut(satirlar[secim[1]][0])

    def bildir(self, yazi, renk, kalici=False):
        """Düğmenin üstüne yazı yazar; kalıcı değilse 2 saniye sonra silikleşerek kaybolur."""
        if self.silinme:
            self.top.after_cancel(self.silinme)
            self.silinme = None
        self.tuval.delete("bildiri")
        x = (self.dugme[0] + self.dugme[2]) // 2
        self.tuval.create_text(x, self.dugme[1] - self.px(6), text=yazi, anchor="s", fill=renk,
                               font=("Segoe UI", 9, "bold"), tags="bildiri")
        if not kalici:
            self.silinme = self.top.after(2000, self.silikles, renk, 1)

    def silikles(self, renk, adim):
        if adim > 20:
            self.silinme = None
            self.tuval.delete("bildiri")
            return
        # Tk'de yazı saydam olamıyor: rengi menünün zeminine doğru kayar
        ara = Image.blend(Image.new("RGB", (1, 1), renk), Image.new("RGB", (1, 1), OLUK),
                          adim / 20).getpixel((0, 0))
        self.tuval.itemconfigure("bildiri", fill="#%02x%02x%02x" % ara)
        self.silinme = self.top.after(30, self.silikles, renk, adim + 1)

    def kapat(self):
        if AcilirMenu.acik is self:
            AcilirMenu.acik = None
            if self.silinme:
                self.top.after_cancel(self.silinme)
            self.top.destroy()


class GuncellemePenceresi:
    """Yeni sürümü haber verir; Evet denirse indirip programı yeniden başlatır."""

    def __init__(self, program, bilgi):
        self.program, self.bilgi, self.indirme = program, bilgi, None
        pencere = program.pencere
        self.kok, self.px = pencere.kok, pencere.px
        en, boy = self.en, self.boy = self.px(380), self.px(214)
        self.top = tk.Toplevel(self.kok, bg=ZEMIN)
        self.top.withdraw()
        self.top.overrideredirect(True)
        x, y, p_en, p_boy = pencere.dis_sinir()
        self.top.geometry(f"{en}x{boy}+{x + (p_en - en) // 2}+{y + (p_boy - boy) // 2}")
        self.tuval = tk.Canvas(self.top, bg=ZEMIN, highlightthickness=0)
        self.tuval.pack(fill="both", expand=True)
        zemin_koy(self.tuval, en, boy, self.px(14), ZEMIN, KENAR)
        self.tuval.create_image(self.px(24), self.px(34), image=pencere.kedi_foto, anchor="w")
        self.yaz(self.px(62), self.px(34), metin("yeni_surum"), YAZI, 13, "bold")
        for sira, (ad, surum, renk) in enumerate((("surumunuz", SURUM, YAZI),
                                                  ("yeni_surumunuz", bilgi["surum"], VURGU))):
            satir_y = self.px(74 + 24 * sira)
            self.yaz(self.px(24), satir_y, metin(ad), SOLUK, 10)
            self.yaz(self.px(190), satir_y, surum, renk, 11, "bold")
        self.top.bind("<Escape>", lambda _: self.kapat())
        self.top.protocol("WM_DELETE_WINDOW", self.kapat)
        self.top.bind("<Return>", lambda _: self.evet() if not self.indirme else None)
        self.sor(metin("guncelle_soru"), ("evet", self.evet), ("hayir", self.kapat))
        self.top.deiconify()
        self.top.update_idletasks()
        h, cap = pencere.tanitici(self.top), self.px(28)
        # Ana pencereye bağlı olsun: hep onun önünde dursun, onunla birlikte küçülsün
        USER32.SetWindowLongPtrW(h, -8, pencere.tanitici())
        USER32.SetWindowPos(h, None, 0, 0, 0, 0, 0x1 | 0x2 | 0x10)
        USER32.SetWindowRgn(h, GDI32.CreateRoundRectRgn(0, 0, en + 1, boy + 1, cap, cap), True)
        self.top.grab_set()   # yanıt verilene kadar arkadaki pencere tıklanmasın
        self.top.focus_force()

    def yaz(self, x, y, yazi, renk, boyut, *kalin, etiket=""):
        self.tuval.create_text(x, y, text=yazi, anchor="w", fill=renk, tags=etiket,
                               font=("Segoe UI", boyut, *kalin))

    def sor(self, yazi, *dugmeler):
        """Alttaki yazıyı ve düğmeleri değiştirir. İlk düğme vurgulu olur (tek değilse)."""
        for parca in self.tuval.winfo_children():
            parca.destroy()
        self.tuval.delete("alt")
        self.yaz(self.px(24), self.px(130), yazi, YAZI, 11, etiket="alt")
        x = self.en - self.px(20)
        for i, (ad, komut) in reversed(list(enumerate(dugmeler))):
            renkler = (("VURGU", "VURGU_UZERI", "VURGU_YAZI") if i == 0 and len(dugmeler) > 1
                       else ("OLUK", "KENAR", "YAZI"))
            dugme = YuvarlakDugme(self.tuval, ad, komut, self.program.pencere.olcek, renkler,
                                  ("Segoe UI", 10, "bold"), (24, 8), 10)
            self.tuval.create_window(x, self.boy - self.px(18), window=dugme, anchor="se",
                                     tags="alt")
            x -= dugme.en + self.px(10)

    def evet(self):
        self.indirme = Indirme(self.bilgi)
        self.sor("", ("iptal", self.kapat))
        self.indirme.start()
        self.ilerlet()

    def ilerlet(self):
        if not self.indirme or self.indirme.iptal:
            return
        if not self.indirme.is_alive():
            self.bitir()
            return
        oran = self.indirme.oran
        self.tuval.delete("ilerleme")
        self.yaz(self.px(24), self.px(130), metin("indiriliyor", yuzde=int(100 * oran)), YAZI, 11,
                 etiket=("alt", "ilerleme"))
        sol, sag, y = self.px(27), self.en - self.px(27), self.px(152)
        for son, renk in ((sag, OLUK), (sol + (sag - sol) * oran, VURGU)):
            self.tuval.create_line(sol, y, son, y, fill=renk, width=self.px(5), capstyle="round",
                                   tags=("alt", "ilerleme"))
        self.kok.after(50, self.ilerlet)

    def bitir(self):
        try:
            if not self.indirme.oldu:
                raise OSError
            yeni_surumu_baslat(self.indirme.yol, self.program.yol)
        except OSError:
            self.sor(metin("guncellenemedi"), ("kapat", self.kapat))
        else:
            self.kok.destroy()

    def kapat(self):
        if self.indirme:
            self.indirme.iptal = True
        self.top.destroy()


class Kalp:
    """Verilen noktadan yükselip solan piksel kalp."""

    SEKIL = (" ## ## ", "#######", "#######", " ##### ", "  ###  ", "   #   ")
    SAYDAM = "#010203"

    def __init__(self, pencere, x, y):
        self.kok, k = pencere.kok, pencere.px(3)
        self.yol = pencere.px(52)
        self.x = x - 7 * k // 2 + random.randint(-pencere.px(7), pencere.px(7))
        # Pencere ekranın tepesindeyse kalp dışarı çıkmasın diye aşağıdan başlat
        self.y = max(y - 6 * k, pencere.calisma_alani()[1] + self.yol)
        self.top = tk.Toplevel(self.kok, bg=self.SAYDAM)
        self.top.withdraw()
        self.top.overrideredirect(True)
        self.top.attributes("-topmost", True, "-transparentcolor", self.SAYDAM)
        tuval = tk.Canvas(self.top, width=7 * k, height=6 * k, bg=self.SAYDAM,
                          highlightthickness=0)
        tuval.pack()
        for sy, satir in enumerate(self.SEKIL):
            for sx, dolu in enumerate(satir):
                if dolu == "#":
                    renk = "#ffd0d6" if (sx, sy) == (1, 1) else "#ff4f6d"
                    tuval.create_rectangle(sx * k, sy * k, (sx + 1) * k, (sy + 1) * k, fill=renk,
                                           width=0)
        self.baslangic = time.perf_counter()
        self.yerlestir(0)
        self.top.deiconify()
        self.adim()

    def yerlestir(self, t):
        yukselme = self.yol * (1 - (1 - t) ** 2)
        self.top.geometry(f"+{self.x}+{round(self.y - yukselme)}")

    def adim(self):
        t = (time.perf_counter() - self.baslangic) / 1.1
        if t >= 1:
            self.top.destroy()
            return
        self.yerlestir(t)
        self.top.attributes("-alpha", min(1, 2 * (1 - t)))   # ikinci yarıda solar
        self.kok.after(12, self.adim)


class Kar:
    """Yılbaşında başlık çubuğuna yağan ve pencerenin üst kenarından sarkan kar.

    Tanelerin yeri yalnızca saate bağlıdır. Böylece hem Tk parçaları hem de geçiş animasyonları
    aynı karı çizer ve aralarında geçerken kar atlamaz. Yerler ana pencerenin soluna göredir;
    panel onun solunda (eksi tarafta) durur.
    """

    KATMAN = 7   # taneler, her biri kendi hızında inen bu kadar katmana dağıtılır

    def __init__(self, pencere):
        self.p, px = pencere, pencere.px
        self.sol, self.boy = pencere.panel_en, px(36)
        self.en = self.sol + USER32.GetSystemMetrics(78)   # bütün ekranların toplam genişliği
        self.gorunumler, self.dcler, self.tane_en = [], [], 0
        rasgele, kat, boy = random.Random(9), 4, self.boy
        resimler = [Image.new("L", (self.en * kat, boy * kat)) for _ in range(self.KATMAN)]
        for x in range(0, self.en, px(13)):
            c = ImageDraw.Draw(resimler[rasgele.randrange(self.KATMAN)])
            r = rasgele.choice((0.8, 1.1, 1.5, 2.0))
            x, y = (x + rasgele.uniform(0, px(13))) * kat, rasgele.uniform(0, boy) * kat
            for tur in (-boy * kat, 0, boy * kat):   # alttan taşan kısım üstten devam etsin
                k = r * self.p.olcek * kat
                c.ellipse((x - k, y + tur - k, x + k, y + tur + k), fill=int(140 + 45 * r))
        # (resim, saniyede kaç boy indiği, sallanma fazı)
        self.katmanlar = [(resim.resize((self.en, boy), Image.BOX), (9 + 2 * i) / 36, 2.4 * i)
                          for i, resim in enumerate(resimler)]
        solma = Image.new("L", (1, boy))   # yere yaklaşan tane solar
        solma.putdata([min(int(255 * 3 * (1 - (y + 1) / boy)), 255) for y in range(boy)])
        self.solma = solma.resize((self.en, boy))
        self.renklendir()

    def renklendir(self):
        """Resimleri temaya göre hazırlar; beyaz temada kar mavimsi gölgeyle seçilir."""
        beyaz = sum(int(ZEMIN[i:i + 2], 16) for i in (1, 3, 5)) > 600
        self.renk, golge = ("#9db4dc", "#a9bbdc") if beyaz else ("#ffffff", "#c9d6ee")
        self.ortu_resmi = self.ortu_ciz(golge)
        self.dcleri_sil()
        self.ciz()

    def ortu_ciz(self, golge):
        """Üst kenarda birikmiş, yer yer aşağı sarkan kar."""
        px, kat, rasgele = self.p.px, 4, random.Random(12)
        en, birim = self.en * kat, kat * self.p.olcek
        dalgalar = [(rasgele.uniform(.5, 1), 6.283 / (birim * rasgele.uniform(55, 420)),
                     rasgele.uniform(0, 6.3)) for _ in range(6)]
        toplam = sum(g for g, _, _ in dalgalar)
        kenar = [birim * (4.4 + 3.2 * sum(g * math.sin(x * f + p) for g, f, p in dalgalar) / toplam)
                 for x in range(0, en + 1, 2)]
        for _ in range(self.en // px(50)):   # damla gibi sarkan yerler
            orta, w = rasgele.randrange(len(kenar)), rasgele.uniform(1.1, 1.7) * birim
            uzunluk = rasgele.uniform(3, 6) * birim
            for i in range(max(int(orta - 2.2 * w), 0), min(int(orta + 2.2 * w), len(kenar))):
                kenar[i] += uzunluk * math.exp(-1.4 * ((i - orta) / w) ** 2)
        kenar = [(2 * i, min(max(y, 1.5 * birim), 10.5 * birim)) for i, y in enumerate(kenar)]
        resim = Image.new("RGBA", (en, px(13) * kat), golge + "00")
        c = ImageDraw.Draw(resim)
        c.polygon([(0, 0)] + [(x, y + 1.2 * birim) for x, y in kenar] + [(en, 0)], fill=golge)
        c.polygon([(0, 0)] + kenar + [(en, 0)], fill="white")
        return resim.resize((self.en, px(13)), Image.BOX)

    def taneler(self, bas, en):
        """bas'tan başlayan en genişliğindeki yerde tanelerin şu anki görüntüsü (maske)."""
        t, sonuc = time.perf_counter(), Image.new("L", (en, self.boy))
        for resim, hiz, faz in self.katmanlar:
            x = self.sol + bas - round(2.5 * self.p.olcek * math.sin(0.9 * t + faz))
            parca = resim.crop((x, 0, x + en, self.boy))
            parca = ImageChops.offset(parca, 0, int(hiz * t * self.boy) % self.boy)
            sonuc = ImageChops.lighter(sonuc, parca)
        return ImageChops.multiply(sonuc, self.solma.crop((0, 0, en, self.boy)))

    # --- Tk parçalarında ---

    def gorunum_ekle(self, tuval, panelde=None):
        """panelde: tuval panel penceresindeyse oradaki x'i"""
        self.gorunumler.append([tuval, panelde, None])

    def ciz(self):
        for gorunum in self.gorunumler:
            tuval, panelde, foto = gorunum
            en = tuval.winfo_width()
            if en < 2 or panelde is not None and not self.p.panel_su_an:
                continue
            if panelde is None:
                bas = 0 if tuval is self.p.baslik else tuval.winfo_x()
            else:
                bas = panelde - (0 if self.p.buyuk else self.sol)
            # Tk saydam resimleri yavaş çizer; hepsini tek bir düz resimde birleştir
            resim = Image.new("RGB", (en, self.boy), tuval["bg"])
            resim.paste(self.renk, (0, 0), self.taneler(bas, en))
            ortu = self.ortu_resmi.crop((bas + self.sol, 0, bas + self.sol + en,
                                         self.ortu_resmi.height))
            resim.paste(ortu, (0, 0), ortu)
            if foto and foto.width() == en:
                foto.paste(resim)
            else:
                gorunum[2] = foto = ImageTk.PhotoImage(resim)
                tuval.delete("kar")
                tuval.create_image(0, 0, image=foto, anchor="nw", tags="kar")
                tuval.tag_lower("kar")

    def yagdir(self):
        bas = time.perf_counter()
        if not self.p.animasyon and not USER32.IsIconic(self.p.tanitici()):
            self.ciz()
        gecen = int(1000 * (time.perf_counter() - bas))
        self.p.kok.after(max(33 - gecen, 10), self.yagdir)

    # --- geçiş animasyonlarında ---

    def dcleri_sil(self):
        for dc, resim, eski in self.dcler:
            GDI32.SelectObject(dc, eski)
            GDI32.DeleteObject(resim)
            GDI32.DeleteDC(dc)
        self.dcler = []

    def hazirla(self, en):
        """Resimleri, saydamlıklarıyla birlikte Windows'un çizebileceği hale getirir.

        en: animasyondaki en geniş pencere
        """
        if self.dcler and self.tane_en == en:
            return
        self.dcleri_sil()
        self.tane_en, self.tazelendi = en, 0
        taneler = Image.new("RGBA", (en + self.sol, self.boy))   # içi her karede yeniden dolar
        for resim in (taneler, self.ortu_resmi, self.p.kedi_resmi):
            nesne, bellek = saydam_tuval(resim)
            self.dcler.append(nesne)
            if resim is taneler:
                self.tane_bellek = bellek

    def bindir(self, hedef, sira, x, y, kx, ky, en, boy):
        HIZLI_MSIMG32.AlphaBlend(hedef, x, y, en, boy, self.dcler[sira][0], kx, ky, en, boy,
                                 255 << 16 | 1 << 24)

    def ortuyu_koy(self, hedef, en, ana_x):
        """ana_x: ana pencerenin sol kenarının görüntüdeki yeri"""
        self.bindir(hedef, 1, 0, 0, self.sol - ana_x, 0, en, self.ortu_resmi.height)

    def taneleri_tazele(self):
        """Tanelerin görüntüsünü, gerçek pencerede olduğu gibi saniyede en çok 30 kez yeniler."""
        simdi = time.perf_counter()
        if simdi - self.tazelendi < 0.03:
            return
        self.tazelendi = simdi
        maske = self.taneler(-self.sol, self.tane_en + self.sol)
        bantlar = [maske if self.renk[i:i + 2] == "ff" else
                   maske.point([v * int(self.renk[i:i + 2], 16) // 255 for v in range(256)])
                   for i in (5, 3, 1)]
        veri = Image.merge("RGBA", (*bantlar, maske)).tobytes()
        GDI32.GdiFlush()
        ctypes.memmove(self.tane_bellek, veri, len(veri))

    def basligi_ciz(self, hedef, en, ana_x, yazi_x, kaynak, k_en, k_yazi_x, yazi_en):
        """En piksel genişliğindeki başlık çubuğunu, yazı ve düğmeleri kaynaktan alarak çizer."""
        gecis, px = Gecis, self.p.px
        gecis.boya(hedef, 0, 0, en, self.boy, ZEMIN)
        # Kaynaktaki yazı ve simgeler, karın sarkabildiği yerin altından alınır
        ust, bas = px(11), px(44)
        gecis.kopyala(hedef, yazi_x + bas, ust, yazi_en - bas, px(16), kaynak, k_yazi_x + bas,
                      ust)
        for i in (1, 2, 3):
            x, kx = en - i * px(46), k_en - i * px(46)
            gecis.cek_uzat(hedef, x, 0, px(46), self.boy, kaynak, kx + 2, self.boy - 1, 1, 1)
            gecis.kopyala(hedef, x, px(12), px(46), px(13), kaynak, kx, px(12))
        self.bindir(hedef, 0, 0, 0, self.sol - ana_x, 0, en, self.boy)
        self.ortuyu_koy(hedef, en, ana_x)
        kedi = self.p.kedi_resmi
        self.bindir(hedef, 2, yazi_x + px(13), px(35) - kedi.height, 0, 0, *kedi.size)


class Pencere:
    """Windows'un beyaz başlığı yerine kendi başlığını çizen pencere.

    self.ana: pencerenin [x, y, en, boy] değeri. Ayar paneli ayrı bir penceredir ve bunun
    arkasından sola doğru çekmece gibi kayar. Kayarken yeniden boyanmadığı için iz bırakmaz.
    """

    def __init__(self, kok, baslik, en, boy, panel_en):
        self.kok = kok
        self.olcek = kok.winfo_fpixels("1i") / 96
        self.panel_en = self.px(panel_en)
        self.panel_acik, self.panel_su_an, self.kayma = False, 0, 0
        self.buyuk = False
        self.animasyon = None
        self.tutulan = None
        self.bolgeler, self.yerlesim = {}, None
        self.kayiyor = False                     # panel animasyonu sürüyor
        self.buyuk_alan = None                   # tam ekranken kapladığı alan
        self.hazir_gecis = None                  # başlığa basınca önden hazırlanan geçiş
        self.boyut_geciyor = False               # tam ekrana geçiş ya da çıkış sürüyor
        self.onizleme = None                     # üst kenara sürüklerken çıkan gölge
        self.icerigi_hazirla = lambda: None      # Program verir
        self.icerik_hazir = lambda: True
        self.olc = None                          # Program verir: içerikteki parçaların yeri
        self.genis_resim = None                  # Program verir: yakınken görünmeyen kenarlarıyla

        kok.withdraw()
        kok.title(baslik)
        kok.configure(bg=ZEMIN)
        kok.overrideredirect(True)
        sol, ust, sag, alt = self.calisma_alani()
        en, boy = self.px(en), min(self.px(boy), alt - ust - self.px(20))
        self.en_az = (self.px(510), min(self.px(690), boy))
        self.ana = [sol + (sag - sol - en) // 2, ust + (alt - ust - boy) // 2, en, boy]

        yilbasi = yilbasi_mi()
        self.baslik = tk.Canvas(kok, bg=ZEMIN, highlightthickness=0)
        self.kedi_resmi = kedi_ciz(self.px(31 if yilbasi else 27), sade=True, sapkali=yilbasi)
        self.kedi_foto = ImageTk.PhotoImage(self.kedi_resmi)
        yazi_en = tkfont.Font(font=("Segoe UI", 10)).measure(baslik) + 2
        # Karın arkalarından yağabilmesi için kedi ve yazı da tuval
        self.kedi, yazi = (tk.Canvas(self.baslik, width=en_, height=self.px(36), bg=ZEMIN,
                                     highlightthickness=0)
                           for en_ in (self.kedi_resmi.width, yazi_en))
        self.kedi.configure(cursor="hand2")
        self.kedi.create_image(0, self.px(35 if yilbasi else 32), image=self.kedi_foto,
                               anchor="sw", tags="kedi")
        yazi.create_text(1, self.px(18), text=baslik, fill=YAZI, font=("Segoe UI", 10),
                         anchor="w", tags="yazi")
        self.baslik_yazisi = yazi
        self.kedi.bind("<Button-1>", lambda _: Kalp(
            self, self.kedi.winfo_rootx() + self.kedi.winfo_width() // 2,
            self.kedi.winfo_rooty()))
        self.ikon_fotolari = [ImageTk.PhotoImage(r) for r in ikonlar()]
        kok.iconphoto(True, *self.ikon_fotolari)
        self.dugmeler = {}
        for ad, komut in (("kapat", kok.destroy), ("buyut", self.buyut_kucult),
                          ("indir", self.indir)):
            tus = tk.Canvas(self.baslik, width=self.px(46), height=self.px(36), bg=ZEMIN,
                            highlightthickness=0)
            tus.pack(side="right")
            tus.bind("<Enter>", lambda _, t=tus, a=ad: t.configure(
                bg="#d5485a" if a == "kapat" else OLUK))
            tus.bind("<Leave>", lambda _, t=tus: t.configure(bg=ZEMIN))
            tus.bind("<ButtonRelease-1>", lambda o, t=tus, k=komut: (
                k() if 0 <= o.x < t.winfo_width() and 0 <= o.y < t.winfo_height() else None))
            self.dugmeler[ad] = tus
        self.simgeleri_ciz()
        for parca in (self.baslik, yazi):
            parca.bind("<Button-1>", self.tut)
            parca.bind("<B1-Motion>", self.surukle)
            parca.bind("<ButtonRelease-1>", self.birak)
            parca.bind("<Double-Button-1>", lambda _: self.buyut_kucult())

        self.panel_pencere = tk.Toplevel(kok, bg=ZEMIN)
        self.panel_pencere.withdraw()
        self.panel_pencere.overrideredirect(True)
        self.panel_pencere.protocol("WM_DELETE_WINDOW", kok.destroy)   # Alt+F4 programı kapatsın
        govde = tk.Frame(self.panel_pencere, bg=ZEMIN)
        govde.place(x=0, y=0, width=self.panel_en, relheight=1)
        tepe = tk.Canvas(govde, bg=ZEMIN, height=self.px(36), width=1, highlightthickness=0)
        tepe.pack(fill="x")
        # Tam ekranda panelin sağında kalan parça
        yan = tk.Canvas(self.panel_pencere, bg=ZEMIN, highlightthickness=0)
        yan.place(x=self.panel_en, y=0, width=self.px(34), height=self.px(36))
        for parca in (tepe, yan):
            parca.bind("<Button-1>", self.tut)
            parca.bind("<B1-Motion>", self.surukle)
            parca.bind("<ButtonRelease-1>", self.birak)
        self.panel = tk.Frame(govde, bg=ZEMIN)
        self.panel.pack(fill="both", expand=True)
        # İkinci şerit yalnızca tam ekranda, panelin sağ kenarında görünür
        self.seritler = [tk.Canvas(ust, bg=ZEMIN, highlightthickness=0, cursor="hand2")
                         for ust in (kok, self.panel_pencere)]
        for serit in self.seritler:
            serit.bind("<Button-1>", lambda _: self.panel_ac_kapa())
            serit.bind("<Enter>", lambda _: self.seridi_ciz(True))
            serit.bind("<Leave>", lambda _: self.seridi_ciz())
            serit.bind("<Configure>", lambda _: self.seridi_ciz())
        self.icerik = tk.Frame(kok, bg=ZEMIN)

        self.tutamak_ekle(kok, ("sol", "sag", "alt", "sol alt", "sag alt"))
        self.tutamak_ekle(self.panel_pencere, ("sol", "alt", "sol alt"))

        self.kar = None
        if yilbasi:
            self.kar = Kar(self)
            for tuval in (self.baslik, self.kedi, yazi, *self.dugmeler.values()):
                self.kar.gorunum_ekle(tuval)
            self.kar.gorunum_ekle(tepe, panelde=0)
            self.kar.gorunum_ekle(yan, panelde=self.panel_en)
            kok.after(33, self.kar.yagdir)

        kok.geometry("+-9000+-9000")  # hazırlanırken görünmesin
        self.panel_pencere.geometry("+-9000+-9000")
        kok.deiconify()
        self.panel_pencere.deiconify()
        kok.update_idletasks()
        self.gorev_cubuguna_ekle()

    def px(self, deger):
        return int(deger * self.olcek)

    def tutamak_ekle(self, ust, yonler):
        """Kenarlara, pencereyi boyutlandırmak için görünmez şeritler koyar."""
        k, c = self.px(5), self.px(16)
        yerler = {
            "sol": ("sb_h_double_arrow", dict(x=0, y=self.px(36), width=k, relheight=1,
                                              height=-self.px(36) - c)),
            "sag": ("sb_h_double_arrow", dict(relx=1, x=-k, y=self.px(36), width=k, relheight=1,
                                              height=-self.px(36) - c)),
            "alt": ("sb_v_double_arrow", dict(x=0, rely=1, y=-k, relwidth=1, height=k)),
            "sol alt": ("size_ne_sw", dict(x=0, rely=1, y=-k, width=c, height=k)),
            "sag alt": ("size_nw_se", dict(relx=1, x=-c, rely=1, y=-k, width=c, height=k)),
        }
        for yon in yonler:
            imlec, yer = yerler[yon]
            t = tk.Frame(ust, bg=ZEMIN, cursor=imlec)
            t.bind("<Button-1>", self.tut)
            t.bind("<B1-Motion>", lambda o, y=yon: self.boyutlandir(o, y))
            t.place(**yer)
            t.lift()

    # --- Windows ile ilgili işler ---

    def tanitici(self, pencere=None):
        return USER32.GetAncestor((pencere or self.kok).winfo_id(), 2)

    def bolge(self, h, *yuvarlak_alan):
        """Pencerenin köşelerini yuvarlatır; alan verilmezse köşeli yapar."""
        if self.bolgeler.get(h) != yuvarlak_alan:
            self.bolgeler[h] = yuvarlak_alan
            cap = self.px(28)
            USER32.SetWindowRgn(h, GDI32.CreateRoundRectRgn(*yuvarlak_alan, cap, cap)
                                if yuvarlak_alan else None, True)

    def paneli_bagla(self, bagla):
        """Bağlıyken panel ana pencereyle birlikte öne gelir, küçülür ve geri açılır.

        Bağlı pencere hep üstte durur; arkadan kayabilmesi için animasyonda bağ çözülür.
        """
        ana, panel = self.tanitici(), self.tanitici(self.panel_pencere)
        USER32.SetWindowLongPtrW(panel, -8, ana if bagla else None)
        if bagla:
            # Bağlamak sırayı değiştirmez: panel hâlâ arkadaysa ana pencereyi onun altına al
            USER32.SetWindowPos(ana, panel, 0, 0, 0, 0, 0x1 | 0x2 | 0x10)
        else:
            # konum ve boyuta dokunmadan ana pencerenin hemen arkasında göster
            USER32.SetWindowPos(panel, ana, 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x40)

    def hep_ustte(self):
        """Başka bir araç pencereyi 'her zaman üstte' yapmış mı?"""
        return bool(USER32.GetWindowLongW(self.tanitici(), -20) & 0x8)

    def gorev_cubuguna_ekle(self):
        # Başlıksız pencereler görev çubuğunda çıkmaz, bunu elle istiyoruz.
        h = self.tanitici()
        USER32.ShowWindow(h, 0)
        ek = USER32.GetWindowLongW(h, -20)
        USER32.SetWindowLongW(h, -20, (ek & ~0x80) | 0x40000)   # TOOLWINDOW yok, APPWINDOW var
        stil = USER32.GetWindowLongW(h, -16)
        USER32.SetWindowLongW(h, -16, stil | 0x20000 | 0x80000)  # küçültülebilir + sistem menüsü
        panel = self.tanitici(self.panel_pencere)
        USER32.ShowWindow(panel, 0)
        for pencere in (h, panel):   # geçişlerde görünmez yapılabilsinler
            USER32.SetWindowLongW(pencere, -20,
                                  USER32.GetWindowLongW(pencere, -20) | 0x80000)
        self.gorunur(True)
        self.uygula()
        USER32.ShowWindow(h, 5)
        USER32.SetForegroundWindow(h)

    def gorunur(self, acik):
        for pencere in (self.kok, self.panel_pencere):
            USER32.SetLayeredWindowAttributes(self.tanitici(pencere), 0, 255 if acik else 0, 2)

    def calisma_alani(self, nokta=None):
        """Pencerenin (ya da verilen noktanın) ekranındaki, görev çubuğu dışında kalan alan."""
        if nokta is None:
            if self.buyuk:
                return self.buyuk_alan
            nokta = (0, 0)
            if hasattr(self, "ana"):
                nokta = self.ana[0] + self.ana[2] // 2, self.ana[1] + self.ana[3] // 2
        bilgi = EkranBilgisi(cbSize=ctypes.sizeof(EkranBilgisi))
        USER32.GetMonitorInfoW(USER32.MonitorFromPoint(wintypes.POINT(*nokta), 2),
                               ctypes.byref(bilgi))
        r = bilgi.rcWork
        return r.left, r.top, r.right, r.bottom

    def dis_sinir(self):
        """Panel dahil bütün programın ekrandaki (x, y, en, boy) değeri."""
        if self.buyuk:
            sol, ust, sag, alt = self.buyuk_alan
            return sol, ust, sag - sol, alt - ust
        p = self.panel_su_an
        x, y, en, boy = self.ana
        return x + round(self.kayma * p / self.panel_en) - p, y, en + p, boy

    def indir(self):
        USER32.ShowWindow(self.tanitici(), 6)

    # --- yerleşim ---

    def uygula(self):
        """Pencereyi ve içindeki bölümleri şu anki duruma göre yerleştirir."""
        p, tam, serit = self.panel_su_an, self.panel_en, self.px(34)
        ek = ic_x = baslik_x = 0
        if self.buyuk:
            # Ana pencere hep ekran boyunda durur, panel sol tarafının üstünü kaplar
            sol, ust, sag, alt = self.calisma_alani()
            x, y, en, boy = sol, ust, sag - sol, alt - ust
            ek = serit
            if p:
                ic_x, baslik_x = tam, tam + serit
            panel_x = sol
        else:
            x, y, en, boy = self.ana
            # Solda yer yoksa pencere açılırken gerektiği kadar sağa kayar
            x += round(self.kayma * p / tam)
            panel_x = x - p
        ana, panel = self.tanitici(), self.tanitici(self.panel_pencere)

        if self.yerlesim == (en, boy, ek, ic_x):
            # Yalnızca yer değişti: iki pencereyi aynı anda taşı ki aralarında boşluk görünmesin
            is_ = USER32.BeginDeferWindowPos(2)
            for h, hx in ((ana, x), (panel, panel_x)):
                is_ = USER32.DeferWindowPos(is_, h, None, hx, y, 0, 0, 0x1 | 0x4 | 0x10)
            USER32.EndDeferWindowPos(is_)
        else:
            self.yerlesim = (en, boy, ek, ic_x)
            self.kok.geometry(f"{en}x{boy}+{x}+{y}")
            self.panel_pencere.geometry(f"{tam + ek}x{boy}+{panel_x}+{y}")
            ust_boy, serit_boy = self.px(36), self.px(230)
            self.baslik.place(x=0, y=0, width=en, height=ust_boy)
            for tuval, sx in zip(self.seritler, (0, tam)):
                tuval.place(x=sx + self.px(7), y=ust_boy + (boy - ust_boy - serit_boy) // 2,
                            width=self.px(26), height=serit_boy)
            self.icerik.place(x=ic_x + serit, y=ust_boy, width=en - ic_x - serit,
                              height=boy - ust_boy)
            self.kedi.place(x=baslik_x + self.px(13), rely=0.5, anchor="w")
            self.baslik_yazisi.place(x=baslik_x + self.px(47), rely=0.5, anchor="w")
            self.kok.update_idletasks()

        tasma = -self.px(40)  # bu kadar dışarı taşan köşe düz görünür
        if self.buyuk:
            self.bolge(ana)
            self.bolge(panel)
        else:
            self.bolge(ana, tasma if p == tam else 0, 0, en + 1, boy + 1)
            self.bolge(panel, 0, 0, tam - tasma, boy + 1)

    def simgeleri_ciz(self):
        self.baslik_yazisi.itemconfigure("yazi", fill=YAZI)
        x, y, r = self.px(23), self.px(18), self.px(5)
        for ad, tus in self.dugmeler.items():
            tus.delete("simge")
            if ad == "kapat":
                tus.create_line(x - r, y - r, x + r + 1, y + r + 1, fill=YAZI, tags="simge")
                tus.create_line(x - r, y + r, x + r + 1, y - r - 1, fill=YAZI, tags="simge")
            elif ad == "indir":
                tus.create_line(x - r, y, x + r + 1, y, fill=YAZI, tags="simge")
            elif self.buyuk:
                tus.create_line(x - r + 2, y - r + 2, x - r + 2, y - r, x + r, y - r, x + r,
                                y + r - 2, x + r - 2, y + r - 2, fill=YAZI, tags="simge")
                tus.create_rectangle(x - r, y - r + 2, x + r - 2, y + r, outline=YAZI, tags="simge")
            else:
                tus.create_rectangle(x - r, y - r, x + r, y + r, outline=YAZI, tags="simge")

    def seridi_ciz(self, uzerinde=False):
        yon = -1 if self.panel_acik else 1  # kapalıyken sola bakan ok
        r = self.px(5)
        for tuval in self.seritler:
            x, y = tuval.winfo_width() / 2, tuval.winfo_height() / 2
            tuval.delete("all")
            zemin_koy(tuval, tuval.winfo_width(), tuval.winfo_height(), self.px(12),
                      OLUK if uzerinde else SERIT)
            tuval.create_text(x, y, text=metin("serit"), angle=270, fill=YAZI,
                              font=("Segoe UI", 10, "bold"))
            for ok_y in (y - self.px(80), y + self.px(80)):
                tuval.create_polygon(x - yon * r, ok_y, x + yon * r, ok_y - self.px(7),
                                     x + yon * r, ok_y + self.px(7), fill=VURGU, outline="")

    # --- panel animasyonu ---

    def panel_ac_kapa(self):
        if self.boyut_geciyor:
            return
        if self.buyuk:
            if not self.kayiyor:
                self.tam_ekranda_ac_kapa()
            return
        self.konumu_oku()
        self.panel_acik = not self.panel_acik
        suruyor = self.kayiyor
        self.kayiyor = True
        if suruyor:
            self.kok.after_cancel(self.animasyon)
        elif self.panel_acik:
            self.kayma = max(0, self.calisma_alani()[0] - (self.ana[0] - self.panel_en))
        else:
            USER32.SetForegroundWindow(self.tanitici())
        self.uygula()
        self.paneli_bagla(False)
        self.seridi_ciz()
        # Kısa bekleme: yeni yerleşim hareket başlamadan boyanmış olsun
        self.animasyon = self.kok.after(1 if suruyor else 40, lambda: self.animasyon_adimi(
            self.panel_su_an, self.panel_en if self.panel_acik else 0, time.perf_counter()))

    def tam_ekranda_ac_kapa(self):
        """Tam ekranda gerçek pencere bir kerede yerleşir, hareketi TamEkranGecisi çizer."""
        self.kayiyor = True
        gecis = TamEkranGecisi(self)
        gecis.baslat(self.panel_acik)
        self.panel_acik = not self.panel_acik
        self.panel_su_an = self.panel_en if self.panel_acik else 0
        self.uygula()
        self.paneli_bagla(True)
        panel = self.tanitici(self.panel_pencere)
        if self.panel_acik:   # panel, geçiş penceresinin altında kalarak görünsün
            USER32.SetWindowPos(panel, gecis.h if self.hep_ustte() else None, 0, 0, 0, 0,
                                0x1 | 0x2 | 0x10 | 0x40)
        else:
            USER32.SetForegroundWindow(self.tanitici())
            USER32.ShowWindow(panel, 0)
        self.seridi_ciz()

        def bitti():
            self.animasyon, self.kayiyor = None, False

        def basla():
            if not self.boyamayi_bitir():
                return
            gecis.cek(self.panel_acik)
            gecis.oynat(self.panel_acik, bitti)

        self.animasyon = self.kok.after(20, basla)

    def animasyon_adimi(self, bas, son, baslangic):
        t = min((time.perf_counter() - baslangic) / 0.28, 1)
        self.panel_su_an = round(bas + (son - bas) * (1 - (1 - t) ** 3))  # sona doğru yavaşlar
        self.kayiyor = t < 1
        self.uygula()
        if t < 1:
            self.animasyon = self.kok.after(4, self.animasyon_adimi, bas, son, baslangic)
            return
        self.animasyon = None
        if self.panel_acik:
            self.paneli_bagla(True)
        else:
            USER32.ShowWindow(self.tanitici(self.panel_pencere), 0)

    # --- taşıma ve boyutlandırma ---

    def konumu_oku(self):
        """Pencereyi Windows taşıdıysa (örn. Win+Shift+ok) yeni yerini öğren."""
        if not self.buyuk and not self.animasyon:
            self.ana[0] = (self.kok.winfo_x()
                           - round(self.kayma * self.panel_su_an / self.panel_en))
            self.ana[1] = self.kok.winfo_y()

    def tut(self, olay):
        self.konumu_oku()
        self.tutulan = (olay.x_root, olay.y_root, list(self.ana))
        self.hazir_gecisi_sil()
        if self.buyuk and not self.animasyon:
            self.hazir_gecis = BoyutGecisi(self)   # çekilirse geçiş beklemeden başlasın

    def hazir_gecisi_sil(self):
        if self.hazir_gecis:
            self.hazir_gecis.temizle()
            self.hazir_gecis = None

    def surukle(self, olay):
        if not self.tutulan or self.animasyon:   # geçiş sürerken fareyi BoyutGecisi izler
            return
        x, y, ana = self.tutulan
        if self.buyuk:
            if abs(olay.x_root - x) > 6 or abs(olay.y_root - y) > 6:
                self.cekip_kucult(olay)
            return
        self.ana[0], self.ana[1] = ana[0] + olay.x_root - x, ana[1] + olay.y_root - y
        self.uygula()
        self.onizle(self.ust_kenarda(olay))

    def birak(self, olay):
        """Pencere ekranın üst kenarında bırakıldıysa tam ekran yapar."""
        tutulan, self.tutulan = self.tutulan, None
        kenarda = self.onizleme is not None
        self.onizle(None)
        self.hazir_gecisi_sil()
        if not tutulan or not kenarda or self.buyuk or self.animasyon:
            return
        alan = self.calisma_alani((olay.x_root, olay.y_root))
        # Tam ekrandan çıkınca sürüklemeden önceki yerine dönsün; o yer başka ekrandaysa ortala
        self.ana = list(tutulan[2])
        if self.calisma_alani() != alan:
            self.ana[0] = (alan[0] + alan[2] - self.ana[2]) // 2
            self.ana[1] = (alan[1] + alan[3] - self.ana[3]) // 2
        self.buyut_kucult(alan)

    def ust_kenarda(self, olay):
        """Fare ekranın üst kenarındaysa o ekranın alanı, değilse None."""
        alan = self.calisma_alani((olay.x_root, olay.y_root))
        return alan if olay.y_root <= alan[1] + 2 else None

    def onizle(self, alan):
        """Bırakınca pencerenin kaplayacağı yeri gölge olarak gösterir."""
        if alan is None:
            if self.onizleme:
                self.onizleme.destroy()
                self.onizleme = None
        elif not self.onizleme:
            sol, ust, sag, alt = alan
            pay = self.px(8)
            en, boy = sag - sol - 2 * pay, alt - ust - 2 * pay
            self.onizleme = tk.Toplevel(self.kok, bg="black")
            self.onizleme.withdraw()
            self.onizleme.overrideredirect(True)
            self.onizleme.geometry(f"{en}x{boy}+{sol + pay}+{ust + pay}")
            self.onizleme.update_idletasks()
            cam_yap(self.tanitici(self.onizleme))
            self.onizleme.deiconify()
            self.onizleme.update_idletasks()
            USER32.SetWindowPos(self.tanitici(self.onizleme), self.tanitici(), 0, 0, 0, 0,
                                0x1 | 0x2 | 0x10)

    def cekip_kucult(self, olay):
        """Tam ekrandayken başlıktan çekilince pencereyi farenin altında küçültür."""
        x, y, _ = self.tutulan
        sol, ust, sag, _ = self.buyuk_alan
        p, en = self.panel_su_an, self.ana[2]
        if p and x - sol < p:      # panelin üstünden tutulmuş
            ana_x = olay.x_root - (x - sol) + p
        else:                      # başlığın aynı oranındaki yerinden tutulmuş gibi olsun
            oran = (x - sol - p) / (sag - sol - p)
            ana_x = olay.x_root - round(min(max(oran * en, self.px(60)), en - self.px(160)))
        ana_y = olay.y_root - (y - ust)
        self.buyut_kucult(ana=[ana_x, ana_y, en, self.ana[3]], fare=(olay.x_root, olay.y_root))
        self.tutulan = (olay.x_root, olay.y_root, list(self.ana))

    def boyutlandir(self, olay, yon):
        if not self.tutulan or self.buyuk or self.animasyon:
            return
        x, y, (ax, ay, en, boy) = self.tutulan
        dx, dy = olay.x_root - x, olay.y_root - y
        if "sag" in yon:
            self.ana[2] = max(en + dx, self.en_az[0])
        if "sol" in yon:
            self.ana[2] = max(en - dx, self.en_az[0])
            self.ana[0] = ax + en - self.ana[2]
        if "alt" in yon:
            self.ana[3] = max(boy + dy, self.en_az[1])
        self.uygula()

    def buyut_kucult(self, alan=None, ana=None, fare=None):
        """Tam ekrana geçer ya da çıkar. ana, fare: sürükleyerek çıkarken gelinecek yer."""
        if self.animasyon:
            return
        if alan is None:
            self.konumu_oku()
            self.tutulan = None  # çift tıklamanın devamı pencereyi sürüklemesin
        gecis, self.hazir_gecis = self.hazir_gecis or BoyutGecisi(self), None
        self.boyut_geciyor = self.kayiyor = True
        if self.buyuk:
            self.buyuk, self.buyuk_alan = False, None
            self.ana = ana or self.ana
            self.kayma = 0 if ana or not self.panel_su_an else max(
                0, self.calisma_alani()[0] - (self.ana[0] - self.panel_en))
        else:
            self.buyuk_alan = alan or self.calisma_alani()
            self.buyuk = True
        gecis.basla(fare)   # hareket hemen başlar, pencere bu arada görünmeden hazırlanır
        self.simgeleri_ciz()
        self.uygula()
        baslangic = time.perf_counter()

        def hazirla():
            self.icerigi_hazirla()
            bekle()

        def bekle():
            # Resmin yeni boyuttaki hali geçişe yetişsin, ama uzun sürerse (GIF) bekleme
            if not self.icerik_hazir() and time.perf_counter() - baslangic < 0.2:
                self.animasyon = self.kok.after(4, bekle)
            elif self.boyamayi_bitir():
                gecis.yenisi_hazir()
                bitmesini_bekle()

        def bitmesini_bekle():
            if not gecis.oynadi.is_set():
                self.animasyon = self.kok.after(3, bitmesini_bekle)
                return
            if fare:   # pencereyi, geçişin fareyi izleyerek geldiği yere koy
                x, y = gecis.dur()
                self.ana[:2] = x + self.panel_su_an, y
                self.uygula()
            self.gorunur(True)
            ctypes.windll.dwmapi.DwmFlush()
            gecis.kapat()
            self.animasyon, self.boyut_geciyor, self.kayiyor = None, False, False

        self.kok.update_idletasks()
        self.animasyon = self.kok.after(1, hazirla)

    def boyamayi_bitir(self):
        """Ekran görüntüsünden önce her şeyi boyatır. Program kapandıysa False döner."""
        if self.kar:
            self.kar.ciz()   # yeni genişliğe göre
        for pencere in (self.kok, self.panel_pencere):
            USER32.RedrawWindow(self.tanitici(pencere), None, None, 0x1 | 0x80 | 0x100)
        self.kok.update()
        if not self.kok.children:
            return False
        ctypes.windll.dwmapi.DwmFlush()
        return True


def fare_durumu():
    """Farenin yeri ve sol tuşunun basılı olup olmadığı (x, y, basılı)."""
    nokta = wintypes.POINT()
    HIZLI_USER32.GetCursorPos(ctypes.byref(nokta))
    tus = 2 if HIZLI_USER32.GetSystemMetrics(23) else 1   # solaklar için tuşlar yer değiştirmiş
    return nokta.x, nokta.y, bool(HIZLI_USER32.GetAsyncKeyState(tus) & 0x8000)


def yumusat(t):
    """0-1 arası ilerlemeyi yavaş başlayıp yavaş bitirir."""
    return t * t * (3 - 2 * t)


def kaymayi_sinirla(kayik, boy, yer):
    """Resmin ortasının kaç piksel kayacağı; yer'den büyük resmin kenarı içeri girmez."""
    fazla = max(boy - yer, 0) / 2
    return min(max(kayik * boy, -fazla), fazla)


def zoom_orani(yer):
    """Sütundaki yer (0 alt, 1 üst) -> yakınlaştırma; tam ortası 1."""
    sinir = ZOOM_EN_COK if yer > 0.5 else 1 / ZOOM_EN_AZ
    return sinir ** (2 * yer - 1)


def zoom_yeri(oran):
    sinir = ZOOM_EN_COK if oran > 1 else 1 / ZOOM_EN_AZ
    return (math.log(oran) / math.log(sinir) + 1) / 2


def sigdir(boyut, en, boy, pay):
    """Resmin, kenarlarından pay kadar boşluk kalan alana oranı bozulmadan sığan boyutu."""
    oran = min(max(en - 2 * pay, 50) / boyut[0], max(boy - 2 * pay, 50) / boyut[1], 1)
    return max(round(boyut[0] * oran), 1), max(round(boyut[1] * oran), 1)


def cam_yap(h):
    """Siyah pencereyi, Windows'un pencere yerleştirirken gösterdiği buzlu cama çevirir."""
    class Renk(ctypes.Structure):
        _fields_ = [("durum", ctypes.c_int), ("bayrak", ctypes.c_int),
                    ("renk", ctypes.c_uint), ("canlandirma", ctypes.c_int)]

    class Veri(ctypes.Structure):
        _fields_ = [("ozellik", ctypes.c_int), ("veri", ctypes.c_void_p),
                    ("boyut", ctypes.c_size_t)]

    renk = Renk(3, 0, 0, 0)   # arkasını bulanıklaştır
    veri = Veri(19, ctypes.cast(ctypes.byref(renk), ctypes.c_void_p), ctypes.sizeof(renk))
    try:
        oldu = ctypes.windll.user32.SetWindowCompositionAttribute(wintypes.HWND(h),
                                                                  ctypes.byref(veri))
    except AttributeError:
        oldu = False
    if not oldu:   # bu Windows desteklemiyorsa düz yarı saydam olsun
        USER32.SetWindowLongW(h, -20, USER32.GetWindowLongW(h, -20) | 0x80000)
        USER32.SetLayeredWindowAttributes(h, 0, 90, 2)


def saydam_tuval(resim):
    """RGBA resmi AlphaBlend'in çizebileceği hale getirir: (dc, bitmap, eski bitmap), bellek."""
    baslik = (ctypes.c_uint32 * 10)(40, resim.width, 2 ** 32 - resim.height, 1 | 32 << 16)
    bellek, dc = ctypes.c_void_p(), GDI32.CreateCompatibleDC(None)
    bitmap = GDI32.CreateDIBSection(dc, baslik, 0, ctypes.byref(bellek), None, 0)
    veri = resim.convert("RGBa").tobytes("raw", "BGRa")
    ctypes.memmove(bellek, veri, len(veri))
    return (dc, bitmap, GDI32.SelectObject(dc, bitmap)), bellek


class Gecis:
    """Animasyonu, asıl pencerenin görüntülerinden ayrı bir pencereye çizen sınıfların ortağı.

    Asıl pencere bu sırada bir kerede son haline getirilir; yeniden boyanması görülmez.
    """

    def __init__(self, pencere):
        self.p, self.nesneler = pencere, []
        self.ekran = USER32.GetDC(None)

    def pencere_ac(self):
        # LAYERED | TOOLWINDOW | TOPMOST | NOACTIVATE | TRANSPARENT, WS_POPUP
        self.h = USER32.CreateWindowExW(0x80000 | 0x80 | 0x8 | 0x8000000 | 0x20, "STATIC", None,
                                        0x80000000, 0, 0, 1, 1, None, None, None, None)

    def tuval(self, en, boy):
        dc = GDI32.CreateCompatibleDC(self.ekran)
        resim = GDI32.CreateCompatibleBitmap(self.ekran, en, boy)
        self.nesneler.append((dc, resim, GDI32.SelectObject(dc, resim)))
        return dc

    def yakala(self):
        """Programın (panel dahil) şu anki görüntüsü."""
        p, acik = self.p, self.p.panel_acik
        _, _, en, boy = p.dis_sinir()
        dc = self.tuval(en, boy)
        kaynaklar = [(p.kok, 0 if p.buyuk else p.panel_su_an)]
        if acik:
            kaynaklar.append((p.panel_pencere, 0))
        for pencere, x in kaynaklar:
            w, h = pencere.winfo_width(), pencere.winfo_height()
            ara = self.tuval(w, h)
            USER32.PrintWindow(p.tanitici(pencere), ara, 2)
            self.kopyala(dc, x, 0, w, h, ara, 0, 0)
        return dc

    def zoomu_ayir(self, dc, yer):
        """Zoom göstergesini görüntüden ayrı saklar, yerine altındaki resmi koyar.

        Resim büyürken ya da kayarken gösterge köşede, aynı boyda kalsın.
        """
        if yer["zoom"]:
            self.zoom_katmani(dc, yer)
            ImageWin.Dib(yer["zoom_alti"]).draw(ImageWin.HDC(dc), yer["zoom"])

    def zoom_katmani(self, dc, yer):
        """Zoom göstergesinin AlphaBlend ile çizilecek halini yer["zoom_dc"]'ye koyar."""
        x, y, x2, _ = yer["zoom"]
        nesne, bellek = saydam_tuval(yer["zoom_resmi"])
        self.nesneler.append(nesne)
        yer["zoom_dc"] = nesne[0]
        # Oran yazısı ekrandakinin aynısı olsun; altı dolu olduğu için saydamlığı yok
        ix, iy, ix2, iy2 = yer["zoom_yazisi"]
        self.kopyala(nesne[0], ix, iy, ix2 - ix, iy2 - iy, dc, x + ix, y + iy)
        GDI32.GdiFlush()
        for satir in range(iy, iy2):
            for sutun in range(ix, ix2):
                ctypes.memset(bellek.value + (satir * (x2 - x) + sutun) * 4 + 3, 255, 1)

    def ustekileri_koy(self, kare, kaynak, yer, kayma, dx, dy):
        """Görünüm seçicisini kayma kadar, zoom göstergesini dx, dy kadar ötede çizer."""
        if yer["secici"]:
            x, y, x2, y2 = yer["secici"]
            self.kopyala(kare, x + kayma, y, x2 - x, y2 - y, kaynak, x, y)
        if yer["zoom"]:
            x, y, x2, y2 = yer["zoom"]
            HIZLI_MSIMG32.AlphaBlend(kare, x + dx, y + dy, x2 - x, y2 - y, yer["zoom_dc"], 0, 0,
                                     x2 - x, y2 - y, 255 << 16 | 1 << 24)

    # HIZLI ile çağrılanlar Python kilidini bırakmaz. Çok kısa sürerler; her seferinde kilidi
    # geri almayı beklemek, pencere aynı anda hazırlanırken animasyonu yavaşlatırdı.
    @staticmethod
    def kopyala(hedef, x, y, en, boy, kaynak, kx, ky):
        if en > 0 and boy > 0:
            HIZLI_GDI32.BitBlt(hedef, x, y, en, boy, kaynak, kx, ky, 0xCC0020)

    @staticmethod
    def cek_uzat(hedef, x, y, en, boy, kaynak, kx, ky, k_en, k_boy):
        if en > 0 and boy > 0:
            HIZLI_GDI32.StretchBlt(hedef, x, y, en, boy, kaynak, kx, ky, k_en, k_boy, 0xCC0020)

    def cubuk_ciz(self, hedef, x, y, en, kaynak, yer):
        """Detay sürgüsünü en piksel genişliğinde çizer; yuvarlak tutamağı esnemez."""
        cx, cy, cx2, cy2 = yer["cubuk"]
        ilk_en, boy, r = cx2 - cx, cy2 - cy, self.p.px(7)
        k0, k1 = (r + yer["oran"] * (e - 2 * r) for e in (ilk_en, en))
        self.boya(hedef, x, y, x + en, y + boy, ZEMIN)
        uc, kalin = r + 1, self.p.px(5)
        sol_temiz, sag_temiz = k0 - r - 1 > uc, k0 + r + 1 < ilk_en - uc
        for temiz, bas, son, sutun, renk in ((sol_temiz, r, round(k1), uc - 1, VURGU),
                                             (sag_temiz, round(k1), en - r, ilk_en - uc, OLUK)):
            if temiz:
                self.cek_uzat(hedef, x + bas, y, son - bas, boy, kaynak, cx + sutun, cy, 1, boy)
            else:
                ust = y + (boy - kalin + 1) // 2
                self.boya(hedef, x + bas, ust, x + son, ust + kalin, renk)
        if sol_temiz:
            self.kopyala(hedef, x, y, uc, boy, kaynak, cx, cy)
        if sag_temiz:
            self.kopyala(hedef, x + en - uc, y, uc, boy, kaynak, cx2 - uc, cy)
        tutamak = max(int(k0) - r - 1, 0)
        self.kopyala(hedef, x + min(max(round(tutamak + k1 - k0), 0), en - 2 * r - 3), y,
                     min(2 * r + 3, ilk_en - tutamak), boy, kaynak, cx + tutamak, cy)

    @staticmethod
    def boya(dc, x, y, x2, y2, renk):
        firca = HIZLI_GDI32.CreateSolidBrush(int(renk[5:7] + renk[3:5] + renk[1:3], 16))
        HIZLI_USER32.FillRect(dc, ctypes.byref(wintypes.RECT(x, y, x2, y2)), firca)
        HIZLI_GDI32.DeleteObject(firca)

    def goster(self, dc, x, y, en, boy):
        USER32.UpdateLayeredWindow(
            self.h, None, ctypes.byref(wintypes.POINT(x, y)), ctypes.byref(wintypes.SIZE(en, boy)),
            dc, ctypes.byref(wintypes.POINT(0, 0)), 0, None, 4)

    def zamanla(self, sure, ciz, bitince):
        """ciz(oran) işlevini 0'dan 1'e, sona doğru yavaşlayarak çağırır."""
        baslangic = time.perf_counter()

        def adim():
            t = min((time.perf_counter() - baslangic) / sure, 1)
            if t == 1:
                bitince()
                return
            ciz(1 - (1 - t) ** 3)
            self.p.animasyon = self.p.kok.after(2, adim)

        adim()

    def temizle(self):
        for dc, resim, eski in self.nesneler:
            GDI32.SelectObject(dc, eski)
            GDI32.DeleteObject(resim)
            GDI32.DeleteDC(dc)
        USER32.ReleaseDC(None, self.ekran)


class BoyutGecisi(Gecis):
    """Tam ekrana geçiş ve çıkış.

    Her kare, eski görüntünün parçaları o anki boyuta göre yerleştirilerek çizilir; yazılar ve
    düğmeler esnemez. Ayrı bir iş parçacığında çalışır, asıl pencere yeniden yerleşirken takılmaz.
    """

    GECME = 0.08   # yeni görüntüye dönüşmenin süresi (saniye)

    def __init__(self, pencere):
        super().__init__(pencere)
        self.ilk, self.ilk_buyuk = pencere.dis_sinir(), pencere.buyuk
        self.panel, self.ilk_baslik = pencere.panel_su_an, self.baslik_yeri()
        self.eski, self.yer = self.yakala(), pencere.olc()
        genis = self.yer["yakin"] and pencere.genis_resim()
        if genis:   # yakınlaştırılmış resmin, pencere büyüyünce görünecek yerleri de hazır olsun
            resim, self.yer["resim"] = genis
            self.genis = self.tuval(*resim.size)
            ImageWin.Dib(resim).draw(ImageWin.HDC(self.genis), (0, 0, *resim.size))
        if not pencere.buyuk:
            self.koseleri_doldur(self.eski, self.ilk)
            # ölçüler ana pencereye göre; görüntüde solunda panel de var
            for ad in ("alan", "cubuk", "resim", "secici", "zoom"):
                if self.yer[ad]:
                    x, y, x2, y2 = self.yer[ad]
                    self.yer[ad] = x + self.panel, y, x2 + self.panel, y2
        self.zoomu_ayir(self.eski, self.yer)
        self.yeni, self.izle, self.son_cizilen = None, None, None
        self.gosterildi, self.oynadi, self.bitir, self.durdur, self.durdu = (
            threading.Event() for _ in range(5))

    def baslik_yeri(self):
        p = self.p
        return p.panel_su_an + (p.px(34) if p.buyuk and p.panel_su_an else 0)

    def basla(self, fare=None):
        """Pencerenin yeni durumu belli olunca hareketi başlatır. fare: çekilen noktası."""
        self.hedef, self.son_baslik = self.p.dis_sinir(), self.baslik_yeri()
        self.sure = 0.15 if fare else 0.22
        if fare:
            self.izle = self.hedef[0] - fare[0], self.hedef[1] - fare[1]
        self.kare = self.tuval(max(self.ilk[2], self.hedef[2]), max(self.ilk[3], self.hedef[3]))
        GDI32.SetStretchBltMode(self.kare, 3)
        if self.p.kar:
            self.p.kar.hazirla(max(self.ilk[2], self.hedef[2]))
            self.p.kar.taneleri_tazele()
        self.is_parcasi = threading.Thread(target=self.oynat, daemon=True)
        self.is_parcasi.start()
        self.gosterildi.wait(0.5)
        self.p.gorunur(False)

    def yenisi_hazir(self):
        yeni = self.yakala()
        if self.ilk_buyuk:
            self.koseleri_doldur(yeni, self.hedef)
            if self.p.kar:
                self.p.kar.ortuyu_koy(yeni, self.hedef[2], self.panel)
        self.yeni = yeni, time.perf_counter()

    def dur(self):
        """Fareyi izlemeyi bırakır, durduğu yeri verir."""
        self.durdur.set()
        self.durdu.wait(0.5)
        return self.hedef[:2]

    def kapat(self):
        self.bitir.set()
        self.is_parcasi.join(1)
        self.temizle()

    def koseleri_doldur(self, dc, sinir):
        """Yuvarlak köşelerin dışında kalan siyah pikselleri zemin rengiyle kapatır."""
        _, _, en, boy = sinir
        r = self.p.px(14)
        for y in range(r):
            x = r - int((r * r - (r - y) ** 2) ** 0.5) + 1
            for sol, sag in ((0, x), (en - x, en)):
                self.boya(dc, sol, y, sag, y + 1, ZEMIN)
                self.boya(dc, sol, boy - 1 - y, sag, boy - y, ZEMIN)

    def kose(self, yuvarlaklik, en, boy):
        cap = round(self.p.px(28) * yuvarlaklik)
        USER32.SetWindowRgn(self.h, GDI32.CreateRoundRectRgn(0, 0, en + 1, boy + 1, cap, cap),
                            False)

    def oynat(self):
        try:
            self.pencere_ac()
            self.kare_ciz(0)
            USER32.ShowWindow(self.h, 8)
            ctypes.windll.dwmapi.DwmFlush()
            self.gosterildi.set()
            baslangic, bitis = time.perf_counter(), None
            while not self.bitir.is_set():
                simdi = time.perf_counter()
                t = min((simdi - baslangic) / self.sure, 1)
                if self.izle and not self.durdur.is_set():
                    x, y, basili = fare_durumu()
                    self.hedef = (x + self.izle[0], y + self.izle[1], *self.hedef[2:])
                    if not basili:   # bırakıldı: olduğu yerde kalsın
                        self.izle = None
                gecme = 0
                if t == 1 and self.yeni:
                    bitis = bitis or simdi
                    gecme = min((simdi - bitis) / self.GECME, 1)
                self.kare_ciz(1 - (1 - t) ** 3, gecme)
                if gecme == 1:
                    self.oynadi.set()
                if self.durdur.is_set():
                    self.durdu.set()
                ctypes.windll.dwmapi.DwmFlush()   # ekranın yenilenmesini bekle
            USER32.DestroyWindow(self.h)
        finally:   # bir hata olsa bile asıl pencere görünmez kalmasın
            for olay in (self.gosterildi, self.oynadi, self.durdu):
                olay.set()

    def kare_ciz(self, oran, gecme=0):
        x, y, en, boy = (round(a + (b - a) * oran) for a, b in zip(self.ilk, self.hedef))
        if self.p.kar and not gecme and self.son_cizilen == (en, boy, 0):
            # Yalnızca kar kımıldıyor. Pencere büyüyüp küçülürken taneler yeniden hesaplanmaz,
            # o sırada asıl pencere de hazırlandığı için animasyonu yavaşlatırdı.
            self.p.kar.taneleri_tazele()
            self.karli_baslik(en, oran)
        elif self.son_cizilen != (en, boy, gecme):
            self.son_cizilen = en, boy, gecme
            if gecme < 1:
                self.yerlestir(en, boy, oran)
            if gecme == 1:
                self.kopyala(self.kare, 0, 0, en, boy, self.yeni[0], 0, 0)
            elif gecme:
                MSIMG32.AlphaBlend(self.kare, 0, 0, en, boy, self.yeni[0], 0, 0, en, boy,
                                   round(255 * gecme) << 16)
        # Köşe kesimi pencereden önce küçülürse ya da sonra büyürse bir an kenarı kırpar
        yuvarlaklik = oran if self.ilk_buyuk else 1 - oran
        if not self.ilk_buyuk:
            self.kose(yuvarlaklik, en, boy)
        self.goster(self.kare, x, y, en, boy)
        if self.ilk_buyuk:
            self.kose(yuvarlaklik, en, boy)

    def karli_baslik(self, en, oran):
        self.p.kar.basligi_ciz(
            self.kare, en, round(self.panel * (oran if self.ilk_buyuk else 1 - oran)),
            round(self.ilk_baslik + (self.son_baslik - self.ilk_baslik) * oran), self.eski,
            self.ilk[2], self.ilk_baslik, self.yer["baslik_en"])

    def yerlestir(self, en, boy, oran):
        """Eski görüntünün parçalarını en x boy boyutundaki pencerede olacakları yere koyar."""
        px, p, yer, kare, eski = self.p.px, self.panel, self.yer, self.kare, self.eski
        _, _, ilk_en, ilk_boy = self.ilk
        d_en, d_boy = en - ilk_en, boy - ilk_boy
        baslik, sol = px(36), p + px(34)
        self.boya(kare, 0, 0, en, boy, ZEMIN)

        # Başlık: kedi ve ad solda, düğmeler sağda
        if self.p.kar:
            self.karli_baslik(en, oran)
        else:
            baslik_x = round(self.ilk_baslik + (self.son_baslik - self.ilk_baslik) * oran)
            self.kopyala(kare, baslik_x, 0, yer["baslik_en"], baslik, eski, self.ilk_baslik, 0)
            self.kopyala(kare, en - 3 * px(46), 0, 3 * px(46), baslik, eski,
                         ilk_en - 3 * px(46), 0)

        # Panel: satırların arası açılıp kapanır
        if p:
            tablo_y, tablo_boy, satirlar = yer["satirlar"]
            self.kopyala(kare, 0, baslik, p, tablo_y - baslik, eski, 0, baslik)
            # Tk, tablodaki fazla yeri satırlara böyle bölüştürür
            fazla, n, ust = tablo_boy - sum(satirlar), len(satirlar), tablo_y
            for i, dogal in enumerate(satirlar):
                (y, h), (yeni_y, yeni_h) = (
                    (ust + f * i // n, dogal + f * (i + 1) // n - f * i // n)
                    for f in (fazla, fazla + d_boy))
                ortak = min(h, yeni_h)
                self.kopyala(kare, 0, yeni_y + yeni_h // 2 - ortak // 2, p, ortak,
                             eski, 0, y + h // 2 - ortak // 2)
                ust += dogal
        serit_boy = px(230)
        ilk_y, y = (baslik + (b - baslik - serit_boy) // 2 for b in (ilk_boy, boy))
        self.kopyala(kare, p + px(7), y, px(26), serit_boy, eski, p + px(7), ilk_y)

        # Resim alanının çerçevesi
        ax, ay, ax2, ay2 = yer["alan"]
        bx2, by2, r, ic, ince = ax2 + d_en, ay2 + d_boy, px(16), px(12), px(4)
        self.boya(kare, ax, ay, bx2, by2, PANEL)
        for hx, kx in ((ax, ax), (bx2 - r, ax2 - r)):
            for hy, ky in ((ay, ay), (by2 - r, ay2 - r)):
                self.kopyala(kare, hx, hy, r, r, eski, kx, ky)
        for hy, ky in ((ay, ay), (by2 - ince, ay2 - ince)):
            self.cek_uzat(kare, ax + r, hy, bx2 - ax - 2 * r, ince, eski, ax + r, ky, 1, ince)
        for hx, kx in ((ax, ax), (bx2 - ince, ax2 - ince)):
            self.cek_uzat(kare, hx, ay + r, ince, by2 - ay - 2 * r, eski, kx, ay + r, ince, 1)
        self.boya(kare, ax + ic, ay + ic, bx2 - ic, by2 - ic, PANEL)

        # Resim oranını koruyarak büyür; karşılama yazısı aynı boyda kalır
        rx, ry, rx2, ry2 = yer["resim"]
        r_en, r_boy = rx2 - rx, ry2 - ry
        dx, dy = (bx2 - ax) // 2 - (ax2 - ax) // 2, (by2 - ay) // 2 - (ay2 - ay) // 2
        if yer["boyut"]:
            ust = ay + yer["ust"]
            y_en, y_boy = sigdir(yer["boyut"], bx2 - ax, by2 - ust, 12)
            x, y = ax + (bx2 - ax) // 2 - y_en // 2, ust + (by2 - ust) // 2 - y_boy // 2
            if yer["yakin"]:   # resmin yalnızca bir kısmı görünüyor: aynı kısım aynı oranda büyür
                zoom, kayik_x, kayik_y = yer["yakin"]
                oran = y_en / sigdir(yer["boyut"], ax2 - ax, ay2 - ust, 12)[0]
                tam_en, tam_boy = y_en * zoom, y_boy * zoom
                y_en, y_boy = round(r_en * oran), round(r_boy * oran)
                x = round(ax + (bx2 - ax) / 2 + (rx - ax - (ax2 - ax) / 2) * oran)
                y = round(ust + (by2 - ust) / 2 + (ry - ust - (ay2 - ust) / 2) * oran)
                # kenarı içeri girecekse, yeni boyutta olacağı gibi kaydır
                x += round(kaymayi_sinirla(kayik_x, tam_en, bx2 - ax - 24) - kayik_x * tam_en)
                y += round(kaymayi_sinirla(kayik_y, tam_boy, by2 - ust - 24) - kayik_y * tam_boy)
                # çerçevenin dışına taşan kısmı çizme
                sol_k, ust_k = max(ax + ic - x, 0), max(ust + ic - y, 0)
                sag_k, alt_k = max(x + y_en - bx2 + ic, 0), max(y + y_boy - by2 + ic, 0)
                rx, ry = rx + round(sol_k / oran), ry + round(ust_k / oran)
                r_en -= round((sol_k + sag_k) / oran)
                r_boy -= round((ust_k + alt_k) / oran)
                x, y, y_en, y_boy = (x + sol_k, y + ust_k, y_en - sol_k - sag_k,
                                     y_boy - ust_k - alt_k)
                eski_resim, rx, ry = self.genis, rx - yer["resim"][0], ry - yer["resim"][1]
            else:
                eski_resim = eski
            if min(r_en, r_boy, y_en, y_boy) > 0:
                GDI32.StretchBlt(kare, x, y, y_en, y_boy, eski_resim, rx, ry, r_en, r_boy,
                                 0xCC0020)
            self.ustekileri_koy(kare, eski, yer, dx, d_en, d_boy)
        else:
            kirp = max(ax + ince - rx - dx, 0)   # dar pencerede çerçevenin dışına taşmasın
            self.kopyala(kare, rx + dx + kirp, ry + dy, r_en - 2 * kirp, r_boy, eski,
                         rx + kirp, ry)

        # Alt satırlar: durum yazısı ve Detay solda, Kaydet sağda, aradaki sürgü uzar
        cx, cy, cx2, cy2 = yer["cubuk"]
        self.kopyala(kare, sol, by2, min(en, ilk_en) - sol - px(8), cy - px(12) - ay2, eski,
                     sol, ay2)
        self.kopyala(kare, sol, cy - px(12) + d_boy, cx - sol, ilk_boy - cy + px(12), eski,
                     sol, cy - px(12))
        self.kopyala(kare, cx2 + d_en, cy - px(12) + d_boy, ilk_en - cx2, ilk_boy - cy + px(12),
                     eski, cx2, cy - px(12))
        self.cubuk_ciz(kare, cx, cy + d_boy, cx2 - cx + d_en, eski, yer)


class TamEkranGecisi(Gecis):
    """Tam ekranda panelin açılıp kapanma animasyonu.

    Pencerenin kapalı ve açık halinin görüntüsünü alır, aradaki kareleri bunlardan parça parça
    kopyalayarak her şeyin üstündeki ayrı bir pencereye çizer. Asıl pencere bu sırada kımıldamaz.
    """

    def __init__(self, pencere):
        super().__init__(pencere)
        self.pencere_ac()
        self.sinir = pencere.dis_sinir()
        _, _, self.en, self.boy = self.sinir
        self.goruntu, self.yer = {}, {}
        self.kare = self.tuval(self.en, self.boy)
        if pencere.kar:
            pencere.kar.hazirla(self.en)

    def cek(self, acik):
        """Pencerenin şu anki halini saklar."""
        self.goruntu[acik], self.yer[acik] = self.yakala(), self.p.olc()

    def kapat(self):
        USER32.DestroyWindow(self.h)
        self.temizle()

    def baslat(self, acik):
        self.cek(acik)
        self.goster(self.goruntu[acik], *self.sinir)
        USER32.ShowWindow(self.h, 8)

    def ciz(self, p):
        """Panelin p piksel açık olduğu kare."""
        px, tam = self.p.px, self.p.panel_en
        serit, baslik = px(34), px(36)
        kapali, acik = self.goruntu[False], self.goruntu[True]
        yer = self.yer[False]
        ax, ay, ax2, ay2 = yer["alan"]
        if yer["zoom"] and "zoom_dc" not in yer:
            self.zoomu_ayir(kapali, yer)
        self.kopyala(self.kare, 0, 0, self.en, self.boy, kapali, 0, 0)

        # Resim, görünen alanın ortasında kalacak şekilde kayar (çerçevenin dışına taşmadan)
        rx, ry, rx2, ry2 = yer["resim"]
        self.boya(self.kare, rx, ry, rx2, ry2, PANEL)
        kayma = p // 2
        if yer["yakin"] and len(self.yer) == 2:   # kenara dayanmış resim ortalanarak kaymaz
            kayma = round(p / tam * (self.yer[True]["orta_x"] - yer["orta_x"]))
        kayik = rx + kayma
        self.kopyala(self.kare, kayik, ry, min(rx2 - rx, ax2 - px(12) - kayik), ry2 - ry, kapali,
                     rx, ry)
        if yer["secici"]:
            self.boya(self.kare, *yer["secici"], PANEL)
        self.ustekileri_koy(self.kare, kapali, yer, p // 2, 0, 0)

        # Alt satırlar: yazılar panelle birlikte kayar, Detay çubuğu kısalır
        self.boya(self.kare, 0, ay2, yer["cubuk"][2], self.boy, ZEMIN)
        cx, cy, cx2, cy2 = yer["cubuk"]
        self.kopyala(self.kare, p + serit, ay2, self.en - p - serit, cy - px(12) - ay2, kapali,
                     serit, ay2)
        self.kopyala(self.kare, p + serit, cy - px(12), cx - serit, self.boy - cy + px(12),
                     kapali, serit, cy - px(12))
        self.cubuk_ciz(self.kare, cx + p, cy, cx2 - cx - p, kapali, yer)

        # Panel, şerit ve önizleme çerçevesinin sol kenarı
        kenar = ax - serit + px(16)
        self.kopyala(self.kare, 0, baslik, p + serit, self.boy - baslik, acik, tam - p, baslik)
        self.kopyala(self.kare, p + serit, ay, kenar, px(16), acik, tam + serit, ay)
        self.kopyala(self.kare, p + serit, ay + px(16), ax - serit + 2, ay2 - ay - px(32), acik,
                     tam + serit, ay + px(16))
        self.kopyala(self.kare, p + serit, ay2 - px(16), kenar, px(16), acik, tam + serit,
                     ay2 - px(16))

        # Başlıktaki kedi ve yazı
        bx, b_en = round(p * (tam + serit) / tam), px(160)
        if self.p.kar:
            self.p.kar.taneleri_tazele()
            self.p.kar.basligi_ciz(self.kare, self.en, 0, bx, kapali, self.en, 0,
                                   yer["baslik_en"])
        else:
            self.boya(self.kare, 0, 0, bx + b_en, baslik, ZEMIN)
            self.kopyala(self.kare, bx, 0, b_en, baslik, kapali, 0, 0)

    def oynat(self, aciliyor, bitince):
        def ciz(oran):
            self.ciz(round(self.p.panel_en * (oran if aciliyor else 1 - oran)))
            self.goster(self.kare, *self.sinir)

        self.zamanla(0.28, ciz, lambda: (self.kapat(), bitince()))


class GorunumGecisi(Gecis):
    """Resim ile yazı görünümleri arasındaki geçiş.

    Eskisi yana kayıp silinirken yenisi öbür yandan belirir. Resim alanının tam üstündeki ayrı
    bir pencereye, ayrı bir iş parçacığında çizilir: tam ekranda da akıcı kalır.
    """

    SURE = 0.28

    def __init__(self, pencere, alan, kutu, eski, yeni, yon, zoom):
        """eski: resim ya da yarıda kalan geçiş. zoom: (yeri, saydam resmi, yazısının yeri)"""
        super().__init__(pencere)
        self.alan, self.kutu, self.yon = alan, kutu, yon
        self.en, self.boy = kutu[2] - kutu[0], kutu[3] - kutu[1]
        self.mesafe, self.zemin = pencere.px(70), PANEL
        self.kare, self.ara, self.son = (self.tuval(self.en, self.boy) for _ in range(3))
        self.eski, self.yeni = (self.tuval(self.en, self.boy) for _ in range(2))
        self.yuklenecek = [(self.yeni, yeni)]
        if isinstance(eski, GorunumGecisi):
            self.kopyala(self.eski, 0, 0, self.en, self.boy, eski.kare, 0, 0)
        else:
            self.yuklenecek.append((self.eski, eski))
        ekran = USER32.GetDC(alan)
        self.zoom = {"zoom": zoom[0], "zoom_resmi": zoom[1], "zoom_yazisi": zoom[2]}
        self.zoom_katmani(ekran, self.zoom)
        USER32.ReleaseDC(alan, ekran)
        self.dur, self.don, self.dondu, self.gosterildi, self.bitti = (
            threading.Event() for _ in range(5))
        self.is_parcasi = threading.Thread(target=self.oynat, daemon=True)
        self.is_parcasi.start()

    def oynat(self):
        try:
            for dc, resim in self.yuklenecek:
                ImageWin.Dib(resim).draw(ImageWin.HDC(dc), (0, 0, *resim.size))
            self.pencere_ac()
            baslangic, t = None, 0
            while not self.don.is_set():
                self.ciz(yumusat(t))
                yer = wintypes.POINT(self.kutu[0], self.kutu[1])
                USER32.ClientToScreen(self.alan, ctypes.byref(yer))   # pencere taşınırsa izle
                self.goster(self.son, yer.x, yer.y, self.en, self.boy)
                if baslangic is None:
                    USER32.ShowWindow(self.h, 8)
                    self.gosterildi.set()
                    baslangic = time.perf_counter()
                ctypes.windll.dwmapi.DwmFlush()
                if t == 1:
                    break
                t = min((time.perf_counter() - baslangic) / self.SURE, 1)
            self.dondu.set()
            self.bitti.set()
            self.dur.wait(1)   # altındaki asıl görüntü hazır olunca kapatılır
            USER32.DestroyWindow(self.h)
        finally:
            self.dondu.set()
            self.gosterildi.set()
            self.bitti.set()

    def ciz(self, oran):
        en, boy = self.en, self.boy
        for dc, kaynak, x in ((self.kare, self.eski, -self.yon * round(self.mesafe * oran)),
                              (self.ara, self.yeni, self.yon * round(self.mesafe * (1 - oran)))):
            self.boya(dc, 0, 0, en, boy, self.zemin)
            self.kopyala(dc, max(x, 0), 0, en - abs(x), boy, kaynak, max(-x, 0), 0)
        MSIMG32.AlphaBlend(self.kare, 0, 0, en, boy, self.ara, 0, 0, en, boy,
                           round(255 * oran) << 16)
        self.kopyala(self.son, 0, 0, en, boy, self.kare, 0, 0)
        x, y, x2, y2 = self.zoom["zoom"]
        HIZLI_MSIMG32.AlphaBlend(self.son, x - self.kutu[0], y - self.kutu[1], x2 - x, y2 - y,
                                 self.zoom["zoom_dc"], 0, 0, x2 - x, y2 - y, 255 << 16 | 1 << 24)

    def durdur_cizimi(self):
        """Animasyonu o anki karesinde dondurur; pencere kapat çağrılana kadar durur."""
        self.don.set()
        self.dondu.wait(0.3)

    def kapat(self):
        self.dur.set()
        self.don.set()
        self.is_parcasi.join(1)
        self.temizle()


class EkranBilgisi(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


USER32 = ctypes.WinDLL("user32", use_last_error=True)
KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True)
USER32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.DWORD, wintypes.BYTE,
                                              wintypes.DWORD]
USER32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
GDI32 = ctypes.WinDLL("gdi32")
MSIMG32 = ctypes.WinDLL("msimg32")
HIZLI_USER32, HIZLI_GDI32 = ctypes.PyDLL("user32"), ctypes.PyDLL("gdi32")
HIZLI_MSIMG32 = ctypes.PyDLL("msimg32")
H, SAYI = wintypes.HANDLE, ctypes.c_int
for kitap, ad, sonuc, *girdiler in (
        (USER32, "GetDC", H, H), (USER32, "ReleaseDC", SAYI, H, H),
        (USER32, "RedrawWindow", SAYI, H, ctypes.c_void_p, H, wintypes.UINT),
        (USER32, "PrintWindow", SAYI, H, H, wintypes.UINT),
        (USER32, "FillRect", SAYI, H, ctypes.c_void_p, H), (USER32, "DestroyWindow", SAYI, H),
        (USER32, "CreateWindowExW", H, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR,
         wintypes.DWORD, SAYI, SAYI, SAYI, SAYI, H, H, H, ctypes.c_void_p),
        (USER32, "UpdateLayeredWindow", SAYI, H, H, ctypes.c_void_p, ctypes.c_void_p, H,
         ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD),
        (GDI32, "CreateCompatibleDC", H, H), (GDI32, "CreateCompatibleBitmap", H, H, SAYI, SAYI),
        (GDI32, "SelectObject", H, H, H), (GDI32, "DeleteObject", SAYI, H),
        (GDI32, "DeleteDC", SAYI, H), (GDI32, "CreateSolidBrush", H, wintypes.DWORD),
        (GDI32, "BitBlt", SAYI, H, SAYI, SAYI, SAYI, SAYI, H, SAYI, SAYI, wintypes.DWORD),
        (GDI32, "CreateDIBSection", H, H, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, H,
         wintypes.DWORD),
        (GDI32, "SetStretchBltMode", SAYI, H, SAYI),
        (MSIMG32, "AlphaBlend", SAYI, H, SAYI, SAYI, SAYI, SAYI, H, SAYI, SAYI, SAYI, SAYI,
         wintypes.DWORD),
        (GDI32, "StretchBlt", SAYI, H, SAYI, SAYI, SAYI, SAYI, H, SAYI, SAYI, SAYI, SAYI,
         wintypes.DWORD)):
    for k in (kitap, {USER32: HIZLI_USER32, GDI32: HIZLI_GDI32,
                      MSIMG32: HIZLI_MSIMG32}[kitap]):
        islev = getattr(k, ad)
        islev.restype, islev.argtypes = sonuc, girdiler
USER32.OpenClipboard.argtypes = [wintypes.HWND]
USER32.GetClipboardData.argtypes, USER32.GetClipboardData.restype = [wintypes.UINT], H
USER32.SetClipboardData.argtypes, USER32.SetClipboardData.restype = [wintypes.UINT, H], H
USER32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
USER32.WindowFromPoint.argtypes, USER32.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
USER32.GetForegroundWindow.restype = wintypes.HWND
USER32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
USER32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND] + [wintypes.UINT] * 3
USER32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND] + [wintypes.UINT] * 2
USER32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
USER32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
USER32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM,
                                      wintypes.LPARAM]
KERNEL32.GlobalAlloc.argtypes, KERNEL32.GlobalAlloc.restype = [wintypes.UINT, ctypes.c_size_t], H
KERNEL32.GlobalLock.argtypes, KERNEL32.GlobalLock.restype = [H], ctypes.c_void_p
KERNEL32.GlobalSize.argtypes, KERNEL32.GlobalSize.restype = [H], ctypes.c_size_t
KERNEL32.GlobalUnlock.argtypes = KERNEL32.GlobalFree.argtypes = [H]
GDI32.CreateRoundRectRgn.restype = wintypes.HRGN
USER32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
USER32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
USER32.BeginDeferWindowPos.restype = wintypes.HANDLE
USER32.DeferWindowPos.argtypes = ([wintypes.HANDLE, wintypes.HWND, wintypes.HWND]
                                  + [ctypes.c_int] * 4 + [wintypes.UINT])
USER32.DeferWindowPos.restype = wintypes.HANDLE
USER32.EndDeferWindowPos.argtypes = [wintypes.HANDLE]
USER32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
USER32.GetAncestor.restype = wintypes.HWND
USER32.IsIconic.argtypes = USER32.IsWindowEnabled.argtypes = [wintypes.HWND]
USER32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
USER32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
USER32.SetForegroundWindow.argtypes = [wintypes.HWND]
USER32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
USER32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
USER32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
USER32.MonitorFromPoint.restype = wintypes.HMONITOR
USER32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(EkranBilgisi)]


class Program:
    def __init__(self, kok):
        self.kok = kok
        self.yol = None
        self.resim = None       # çevrilmiş resim (ResimGorunumu)
        self.fotolar, self.foto_anahtari, self.sira = {}, None, 0
        self.gorunum, self.gosterilen = "resim", None   # seçili olan, ekranda duran (nesne)
        self.yazilar = {}       # görünüm -> (neye göre hazırlandığı, YaziGorunumu)
        self.zoom, self.zoom_hedefi, self.zoom_odagi = 1.0, 1.0, None
        self.kayik_x = self.kayik_y = 0.0   # resmin ortasının kayması, resmin boyuna oranla
        self.zoom_isi = self.sutun_isi = self.gizleme_isi = self.gecis_isi = None
        self.sutun_gorunur, self.sutun_hedefi = 0.0, 0
        self.son_parca, self.basilan = None, None
        self.gosterilen_is = 0
        self.is_no = 0          # yeni iş başlayınca eskisi geçersiz olur
        self.oynatma = None
        self.bekleyen = None
        self.kaydediyor = False
        self.yapistiriliyor = False
        self.guncelleme, self.kontrol_ediliyor = None, False
        self.kuyruk = queue.Queue()
        self.surguler, self.secenekler = {}, {}
        self.dugmeler, self.liste_cizimleri = [], []
        self.tema = "Orijinal"
        self.durum_bilgisi = ("hosgeldin", {})

        self.pencere = Pencere(kok, "ASCII-Cat", en=560, boy=800, panel_en=370)
        ic = self.pencere.icerik

        alt = tk.Frame(ic, bg=ZEMIN)
        alt.pack(side="bottom", fill="x", padx=16, pady=(0, 16))
        self.durum = tk.Label(ic, bg=ZEMIN, fg=SOLUK, font=("Segoe UI", 10), anchor="nw",
                              justify="left", height=2)
        self.durum.pack(side="bottom", fill="x", padx=16, pady=8)
        self.durum.bind("<Configure>", lambda o: self.durum.configure(wraplength=o.width - 4))

        tk.Label(alt, text=metin("detay"), bg=ZEMIN, fg=YAZI, font=("Segoe UI", 11)).pack(side="left")
        olcek = self.pencere.olcek
        self.dugme = YuvarlakDugme(alt, "kaydet", self.kaydet, olcek,
                                   ("VURGU", "VURGU_UZERI", "VURGU_YAZI"),
                                   ("Segoe UI", 11, "bold"), (28, 11), 12)
        self.kopyala_dugmesi = YuvarlakDugme(alt, "kopyala", lambda: None, olcek,
                                             ("OLUK", "KENAR", "YAZI"),
                                             ("Segoe UI", 10), (14, 12), 12)
        self.kopyala_dugmesi.bind("<Button-1>", lambda _: self.kopya_menusu())
        self.dugmeler += self.dugme, self.kopyala_dugmesi
        self.dugmeleri_ac(False)
        self.dugme.pack(side="right")
        self.kopyala_dugmesi.pack(side="right", padx=(0, 8))
        self.surguler["detay"] = Surgu(alt, 20, 200, VARSAYILAN["detay"], self.yenile_gecikmeli,
                                       self.pencere.olcek)
        self.surguler["detay"].pack(side="left", fill="x", expand=True, padx=12)

        self.alan = tk.Canvas(ic, bg=ZEMIN, highlightthickness=0, cursor="hand2")
        self.surukleniyor = False
        self.alan.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        self.secici_yeri, self.secici_uzeri = 0.0, None
        self.alan.bind("<Button-1>", self.alana_bas)
        self.alan.bind("<B1-Motion>", self.alanda_cek)
        self.alan.bind("<ButtonRelease-1>", self.alani_birak)
        self.alan.bind("<Motion>", self.alanda_gez)
        self.alan.bind("<Leave>", lambda _: self.alanda_gez())
        self.alan.bind("<MouseWheel>", self.tekerlek)
        self.alan.bind("<Button-2>", lambda _: self.zoom_yap(1))
        self.alan.bind("<Configure>", self.boyut_degisti)
        self.paneli_kur()
        self.pencere.kedi.bind("<Button-3>", lambda _: AcilirMenu.ac_kapa(
            self.pencere.kedi, self.pencere, (
                (metin("tema"), [(ad, metin(ad), (t["ZEMIN"], t["VURGU"]))
                                 for ad, t in TEMALAR.items()], self.tema, self.tema_sec),
                (metin("dil"), [(kod, ad, None) for kod, ad in DILLER.items()], DIL,
                 self.dil_sec)), self.pencere.px(170), f"v{SURUM}", False,
            # yalnızca exe kendini güncelleyebilir
            (metin("guncelleme_ara"), self.guncelleme_kontrol)
            if getattr(sys, "frozen", False) else None))

        # Kutunun dışına tıklanınca yazılan sayı geçerli olsun
        for pencere in (kok, self.pencere.panel_pencere):
            pencere.bind("<Button-1>", lambda o, p=pencere: None if isinstance(o.widget, tk.Entry)
                         else p.focus_set())
            pencere.bind("<Control-KeyPress>", self.kisayol)
            pencere.drop_target_register(DND_FILES)
            pencere.dnd_bind("<<DropEnter>>", self.ustunde)
            pencere.dnd_bind("<<DropLeave>>", self.ayrildi)
            pencere.dnd_bind("<<Drop>>", self.birakildi)

        self.durum_yaz("hosgeldin")
        self.pencere.olc = self.parca_yerleri
        self.pencere.genis_resim = self.genis_resim
        self.pencere.icerigi_hazirla = self.icerigi_boyutla
        self.pencere.icerik_hazir = lambda: not self.yol or self.gosterilen_is == self.is_no
        self.kuyrugu_oku()
        self.kisayollar = Kisayollar(lambda tus: self.kuyruk.put(("kisayol", None, tus, None)))
        self.fareyi_izle()
        threading.Thread(target=eski_gecicileri_sil, daemon=True).start()
        kayit = self.kayitli_ayarlar()
        if kayit["tema"] != self.tema:
            self.tema_sec(kayit["tema"], hatirla=False)
        if kayit["dil"] != DIL:
            self.dil_sec(kayit["dil"], hatirla=False)

        if getattr(sys, "frozen", False):   # yalnızca exe kendini güncelleyebilir
            threading.Thread(target=eski_surumu_temizle, daemon=True).start()
            threading.Thread(target=lambda: self.kuyruk.put(
                ("guncelleme", None, guncelleme_ara(), None)), daemon=True).start()

    def guncelleme_kontrol(self, menu):
        """Kedi menüsündeki düğme: GitHub'a bakar, sonucu menüde ya da soru penceresinde gösterir."""
        menu.bildir(metin("araniyor"), SOLUK, kalici=True)
        if self.kontrol_ediliyor:
            return
        self.kontrol_ediliyor = True

        def bak():
            try:
                self.kuyruk.put(("kontrol", None, guncelleme_sorgula(), None))
            except Exception as hata:
                sebep = "baglanti_yok"
                if isinstance(hata, ssl.SSLError):
                    sebep = "sertifika_hatasi"
                elif isinstance(hata, urllib.error.HTTPError) and hata.code in (403, 429):
                    sebep = "sinir_doldu"
                self.kuyruk.put(("kontrol", None, sebep, None))

        threading.Thread(target=bak, daemon=True).start()

    def kontrol_bitti(self, sonuc):
        self.kontrol_ediliyor = False
        menu = AcilirMenu.acik
        if isinstance(sonuc, dict):
            if menu:
                menu.kapat()
            self.guncelleme_sor(sonuc)
        elif menu and menu.dugme:   # menü bu arada kapandıysa söylenecek bir şey yok
            menu.bildir(metin(sonuc or "guncel"), UYARI if sonuc else YAZI)

    def guncelleme_sor(self, bilgi):
        """Kullanıcı bir işin ortasındaysa bitirmesini bekleyip güncellemeyi sorar."""
        if self.guncelleme and self.guncelleme.top.winfo_exists():   # zaten soruluyor
            return
        h = self.pencere.tanitici()
        if (self.pencere.animasyon or self.kaydediyor or AcilirMenu.acik or fare_durumu()[2]
                or USER32.IsIconic(h) or not USER32.IsWindowEnabled(h)):   # dosya penceresi açık
            self.kok.after(300, self.guncelleme_sor, bilgi)
        else:
            self.guncelleme = GuncellemePenceresi(self, bilgi)

    # --- tema ve dil ---

    def tema_sec(self, ad, hatirla=True):
        yeni_renk = {eski: TEMALAR[ad][isim] for isim, eski in TEMALAR[self.tema].items()}
        self.tema = ad
        globals().update(TEMALAR[ad])

        def boya(parca):
            for secenek in ("bg", "fg", "activebackground", "activeforeground", "selectcolor",
                            "insertbackground", "disabledbackground", "disabledforeground"):
                try:
                    yeni = yeni_renk.get(str(parca[secenek]))
                except tk.TclError:   # bu parçada böyle bir renk yok
                    continue
                if yeni:
                    parca.configure(**{secenek: yeni})
            for alt_parca in parca.winfo_children():
                boya(alt_parca)

        boya(self.kok)
        for foto, resim in zip(self.isaretler, self.isaret_resimleri()):
            foto.paste(resim)
        for parca in (*self.surguler.values(), *self.dugmeler):
            parca.boya()
        for ciz in self.liste_cizimleri:
            ciz()
        self.pencere.simgeleri_ciz()
        self.pencere.seridi_ciz()
        if self.pencere.kar:
            self.pencere.kar.renklendir()
        self.boyut_degisti()
        if hatirla:
            self.ayarlari_yaz()

    def dil_sec(self, dil, hatirla=True):
        global DIL
        cevir = {metin(a): metin(a, dil) for a, m in METINLER.items() if "{" not in m[0]}
        DIL = dil

        def yaz(parca):
            if isinstance(parca, (tk.Label, tk.Checkbutton)):
                eski = str(parca["text"])
                if eski.strip() in cevir:   # seçim kutularının yazısı boşlukla başlıyor
                    parca.configure(text=eski.replace(eski.strip(), cevir[eski.strip()]))
            for alt_parca in parca.winfo_children():
                yaz(alt_parca)

        yaz(self.kok)
        for dugme in self.dugmeler:
            dugme.yaz()
        for ciz in self.liste_cizimleri:
            ciz()
        self.pencere.seridi_ciz()
        self.seciciyi_ciz()
        self.durum_yaz(self.durum_bilgisi[0], **self.durum_bilgisi[1])
        if not self.yol:
            self.karsilama()
        if hatirla:
            self.ayarlari_yaz()

    def ayarlari_yaz(self):
        try:
            os.makedirs(os.path.dirname(AYAR_DOSYASI), exist_ok=True)
            with open(AYAR_DOSYASI, "w", encoding="utf-8") as dosya:
                json.dump({"tema": self.tema, "dil": DIL}, dosya, ensure_ascii=False)
        except OSError:
            pass   # hatırlanamazsa da program çalışmaya devam etsin

    def kayitli_ayarlar(self):
        try:
            with open(AYAR_DOSYASI, encoding="utf-8") as dosya:
                kayit = dict(json.load(dosya))
        except (OSError, ValueError, TypeError):
            kayit = {}
        tema, dil = str(kayit.get("tema")), str(kayit.get("dil"))
        tema = {"Eski": "Blue"}.get(tema, tema)   # temanın önceki adı
        return {"tema": tema if tema in TEMALAR else "Orijinal",
                "dil": dil if dil in DILLER else "en"}

    # --- ayarlar ---

    def paneli_kur(self):
        panel = self.pencere.panel
        ust = tk.Frame(panel, bg=ZEMIN)
        ust.pack(fill="x", padx=(18, 14), pady=(10, 6))
        tk.Label(ust, text=metin("panel"), bg=ZEMIN, fg=YAZI,
                 font=("Segoe UI", 13, "bold")).pack(side="left")
        sifirla = YuvarlakDugme(ust, "sifirla", self.varsayilana_don, self.pencere.olcek,
                      ("OLUK", "KENAR", "YAZI"), ("Segoe UI", 9), (12, 6), 9)
        sifirla.pack(side="right")
        self.dugmeler.append(sifirla)
        self.isaretler = [ImageTk.PhotoImage(r) for r in self.isaret_resimleri()]
        self.tablo = tablo = tk.Frame(panel, bg=ZEMIN)
        tablo.pack(fill="both", expand=True, padx=(18, 14), pady=(0, 14))
        tablo.columnconfigure(1, weight=1)

        # (ayar adı, en az, en çok, birim, açma kutusunun ayarı)
        satirlar = [
            ("parlaklik", 0, 200, "%", None),
            ("kontrast", 0, 200, "%", None),
            ("doygunluk", 0, 300, "%", None),
            ("ton", 0, 360, "°", None),
            ("gri", 0, 100, "%", None),
            ("sepya", 0, 100, "%", None),
            ("ters", 0, 100, "%", None),
            ("esik", 0, 255, "", "esik_acik"),
            ("keskin", 1, 20, "", "keskin_acik"),
            ("kenar", 1, 5, "", "kenar_acik"),
            ("gradyan", tuple(GRADYANLAR)),
            ("bosluk", 0, 10, "", None),
            ("kalite", KALITELER),
            ("cerceve", 0, 200, "px", None),
        ]
        for i, (ad, *gerisi) in enumerate(satirlar):
            yazi = metin(ad)
            tablo.rowconfigure(i, weight=1)
            if len(gerisi) == 1:
                self.etiket(tablo, yazi).grid(row=i, column=0, sticky="w")
                self.secenekler[ad] = degisken = tk.StringVar(value=VARSAYILAN[ad])
                self.acilir_liste(tablo, degisken, gerisi[0]).grid(row=i, column=1, sticky="ew",
                                                                  padx=(10, 0))
                continue
            en_az, en_cok, birim, kutu = gerisi
            surgu = Surgu(tablo, en_az, en_cok, VARSAYILAN[ad], self.yenile_gecikmeli,
                          self.pencere.olcek, birim)
            surgu.grid(row=i, column=1, sticky="ew", padx=(10, 0))
            self.surguler[ad] = surgu
            if kutu:
                self.secenekler[kutu] = degisken = tk.BooleanVar(value=VARSAYILAN[kutu])
                tk.Checkbutton(tablo, text=" " + yazi, variable=degisken, bg=ZEMIN, fg=YAZI,
                               image=self.isaretler[0], selectimage=self.isaretler[1],
                               compound="left", indicatoron=False, offrelief="flat",
                               relief="flat", overrelief="flat", selectcolor=ZEMIN,
                               activebackground=ZEMIN, activeforeground=YAZI,
                               font=("Segoe UI", 10), padx=0, bd=0, highlightthickness=0,
                               cursor="hand2",
                               command=lambda s=surgu, d=degisken: (
                                   s.kutuyu_oku(), s.ac_kapa(d.get()), self.yenile_gecikmeli())
                               ).grid(row=i, column=0, sticky="w")
                surgu.ac_kapa(degisken.get())
            else:
                self.etiket(tablo, yazi).grid(row=i, column=0, sticky="w")

    def isaret_resimleri(self):
        """Seçim kutusunun boş ve işaretli halleri."""
        n = self.pencere.px(17)
        bos = yuvarlak(n, n, self.pencere.px(5), OLUK, KENAR)
        dolu = yuvarlak(n, n, self.pencere.px(5), VURGU).resize((n * 4, n * 4))
        ImageDraw.Draw(dolu).line([(n * 4 * x, n * 4 * y) for x, y in
                                   ((0.25, 0.52), (0.43, 0.70), (0.76, 0.32))],
                                  fill=VURGU_YAZI, width=n // 2, joint="curve")
        return bos, dolu.resize((n, n), Image.BOX)

    def etiket(self, ust, yazi):
        return tk.Label(ust, text=yazi, bg=ZEMIN, fg=YAZI, font=("Segoe UI", 10))

    def acilir_liste(self, ust, degisken, secenekler):
        kutu = tk.Canvas(ust, width=10, height=self.pencere.px(30), bg=ZEMIN,
                         highlightthickness=0, cursor="hand2")
        def sec(secilen):
            degisken.set(secilen)
            self.yenile_gecikmeli()

        def ciz(*_, uzerinde=False):
            en, boy = kutu.winfo_width(), kutu.winfo_height()
            kutu.delete("all")
            zemin_koy(kutu, en, boy, self.pencere.px(8), OLUK,
                      VURGU if uzerinde else KENAR)
            kutu.create_text(self.pencere.px(10), boy // 2, text=metin(degisken.get()), anchor="w",
                             fill=YAZI, font=("Segoe UI", 10))
            kutu.create_text(en - self.pencere.px(14), boy // 2, text="▾", fill=SOLUK,
                             font=("Segoe UI", 10))

        degisken.trace_add("write", ciz)
        kutu.bind("<Configure>", ciz)
        kutu.bind("<Enter>", lambda _: ciz(uzerinde=True))
        kutu.bind("<Leave>", ciz)
        kutu.bind("<Button-1>", lambda _: AcilirMenu.ac_kapa(
            kutu, self.pencere, ((None, [(ad, metin(ad), None) for ad in secenekler],
                                  degisken.get(), sec),), kutu.winfo_width()))
        self.liste_cizimleri.append(ciz)
        return kutu

    def ayarlar(self):
        return {**{ad: s.deger for ad, s in self.surguler.items()},
                **{ad: d.get() for ad, d in self.secenekler.items()}}

    def varsayilana_don(self):
        for ad, degisken in self.secenekler.items():
            degisken.set(VARSAYILAN[ad])
        for ad, surgu in self.surguler.items():
            if ad != "detay":
                surgu.ayarla(VARSAYILAN[ad], haber_ver=False)
            if ad + "_acik" in VARSAYILAN:
                surgu.ac_kapa(VARSAYILAN[ad + "_acik"])
        self.yenile_gecikmeli()

    def durum_yaz(self, anahtar, **bilgi):
        self.durum_bilgisi = (anahtar, bilgi)   # dil değişince yeniden yazmak için
        if "ad" in bilgi and not bilgi["ad"]:
            bilgi = {**bilgi, "ad": metin("yapistirilan")}
        self.durum.configure(text=metin(anahtar, **bilgi),
                             fg=UYARI if anahtar.endswith("_kuculdu") else SOLUK)

    # --- resim alma ---

    def ustunde(self, olay):
        self.alani_ciz(True)
        return COPY

    def ayrildi(self, olay=None):
        self.alani_ciz(False)

    def birakildi(self, olay):
        self.ayrildi()
        dosyalar = self.kok.tk.splitlist(olay.data)
        if dosyalar:
            # Explorer'ı bekletmemek için olay bittikten sonra aç
            self.kok.after_idle(self.ac, dosyalar[0])
        return COPY

    def sec(self):
        yol = filedialog.askopenfilename(
            parent=self.kok, title=metin("resim_sec"),
            filetypes=[(metin("resimler"), UZANTILAR), (metin("tum_dosyalar"), "*.*")])
        if yol:
            self.ac(yol)

    def ac(self, yol):
        try:
            with Image.open(yol) as resim:
                resim.load()
        except Exception:
            messagebox.showerror(metin("acilamadi"), metin("acilamadi_uzun", yol=yol),
                                 parent=self.kok)
            return
        self.yol, self.sira = os.path.abspath(yol), 0
        self.zoom = self.zoom_hedefi = 1.0
        self.kayik_x = self.kayik_y = 0.0
        self.dugmeleri_ac(False)
        self.yenile()

    # --- Ctrl+C ve Ctrl+V ---

    def kisayol(self, olay):
        """Pencere öndeyken basılan tuşlar. Sayı kutusundaki yazı kopyalanıp yapıştırılabilsin."""
        kutu = olay.widget if isinstance(olay.widget, tk.Entry) else None
        if olay.state & 0x20000:   # AltGr de Ctrl sayılır
            return
        if olay.keycode == 0x43 and not (kutu and kutu.selection_present()):
            self.resmi_kopyala()
        elif olay.keycode == 0x56 and not (
                kutu and USER32.IsClipboardFormatAvailable(Pano.YAZI)):
            self.yapistir()

    def fareyi_izle(self):
        """Başka program öndeyken fare bu penceredeyse kısayolları açar, çıkınca kapatır."""
        c = v = False
        nokta, surec = wintypes.POINT(), wintypes.DWORD()
        USER32.GetCursorPos(ctypes.byref(nokta))
        ustteki = USER32.GetAncestor(USER32.WindowFromPoint(nokta), 2)
        bizim = self.pencere.tanitici(), self.pencere.tanitici(self.pencere.panel_pencere)
        if ustteki in bizim and USER32.IsWindowEnabled(bizim[0]):
            USER32.GetWindowThreadProcessId(USER32.GetForegroundWindow(), ctypes.byref(surec))
            if surec.value != os.getpid():
                c = self.kopyala_dugmesi["state"] != "disabled"
                v = Pano.resim_var()
        self.kisayollar.iste(c, v)
        self.kok.after(50, self.fareyi_izle)

    def yapistir(self):
        if self.yapistiriliyor:
            return
        self.yapistiriliyor, self.onceki_durum = True, self.durum_bilgisi
        self.durum_yaz("yapistiriliyor")

        def al():
            try:
                self.kuyruk.put(("yapistirildi", None, panodan_al(), None))
            except Exception as hata:
                self.kuyruk.put(("yapistirma_hatasi", None, str(hata), None))

        threading.Thread(target=al, daemon=True).start()

    def yapistirilan_mi(self):
        return os.path.dirname(os.path.dirname(self.yol)) == os.path.abspath(GECICI_KLASOR)

    def resmi_kopyala(self):
        """Sonucu resim olarak (hareketliyse GIF dosyası olarak) panoya koyar."""
        if self.kopyala_dugmesi["state"] == "disabled":
            return
        if self.gorunum != "resim":   # ekranda ne görünüyorsa o kopyalanır
            self.kopyala(self.gorunum)
            return
        ayar, yol, hareketli = self.son_ayarlar(), self.yol, self.hareketli()
        ad = metin("yapistirilan") if self.yapistirilan_mi() else os.path.splitext(
            os.path.basename(yol))[0]

        def yap():
            if hareketli:
                return "gif_kopyalandi", pano_gifi(yol, ayar, ad), {}
            veriler, (en, boy) = pano_resmi(yol, ayar)
            return "resim_kopyalandi", veriler, {"en": en, "boy": boy}

        self.durum_yaz("kopyalaniyor")
        self.arkada_yap("resim_kopyalandi", "kopya_hatasi", yap)

    def resmi_panoya_koy(self, durum, veriler, bilgi):
        try:
            with Pano(self.pencere.tanitici()) as pano:
                pano.yaz(veriler)
        except (OSError, MemoryError) as hata:
            self.durum_yaz("kopyalanamadi", hata=hata)
        else:
            self.durum_yaz(durum, **bilgi)

    # --- önizleme ---

    def alani_ciz(self, surukleniyor=None):
        if surukleniyor is not None:
            self.surukleniyor = surukleniyor
        zemin_koy(self.alan, self.alan.winfo_width(), self.alan.winfo_height(),
                  self.pencere.px(14), PANEL, VURGU if self.surukleniyor else KENAR)

    def orta(self):
        return self.alan.winfo_width() // 2, self.alan.winfo_height() // 2

    def parca_yerleri(self):
        """Tam ekran animasyonunun taşıyacağı parçaların pencere içindeki yerleri."""
        def yer(parca):
            x = parca.winfo_rootx() - self.kok.winfo_rootx()
            y = parca.winfo_rooty() - self.kok.winfo_rooty()
            return x, y, x + parca.winfo_width(), y + parca.winfo_height()

        def tasi(kutu):
            return kutu and tuple(k + alan[i % 2] for i, k in enumerate(kutu))

        self.gecisi_bitir()
        alan, zoom = yer(self.alan), self.alan.bbox("zoom")
        x, y, x2, y2 = self.alan.bbox("icerik")
        yazi, detay = self.pencere.baslik_yazisi, self.surguler["detay"]
        ust = self.tablo.winfo_rooty() - self.kok.winfo_rooty()
        satirlar = [max(parca.winfo_reqheight() for parca in self.tablo.grid_slaves(row=i))
                    for i in range(self.tablo.grid_size()[1])]
        return {"alan": alan, "cubuk": yer(detay.cubuk),
                "oran": (detay.deger - detay.alt_sinir) / (detay.ust_sinir - detay.alt_sinir),
                "baslik_en": self.pencere.px(47) + yazi.winfo_width(),
                "satirlar": (ust, self.tablo.winfo_height(), satirlar),
                "boyut": self.gosterilen.boyut if self.gosterilen else None,
                "ust": self.ust_bosluk() - 12, "yakin": self.zoom != 1 and (self.zoom, self.kayik_x, self.kayik_y),
                "secici": tasi(self.alan.bbox("secici")), "zoom": tasi(zoom),
                "zoom_alti": zoom and self.sahne(zoom), **(self.zoom_katmani() if zoom else {}),
                "orta_x": alan[0] + self.icerik_ortasi()[0] if self.gosterilen else None,
                "resim": tasi((x, y, x2, y2))}

    def ortala(self):
        if self.gosterilen:
            x, y = self.gorus_ortasi()
            if self.son_parca:
                self.alan.coords("icerik", x + self.son_parca[1], y + self.son_parca[2])
        else:
            self.karsilama()

    def boyut_degisti(self, olay=None):
        self.alani_ciz()
        if self.gosterilen and not self.pencere.boyut_geciyor:
            self.ciz(hizli=True)
        else:
            self.gecisi_bitir()
            self.ortala()
        self.seciciyi_ciz()
        self.zoomu_ciz()
        self.yenile_gecikmeli()

    def karsilama(self):
        self.alan.delete("icerik")
        x, y = self.orta()
        self.alan.create_text(x, y - 18, text=metin("birak"), fill=YAZI,
                              font=("Segoe UI", 18, "bold"), tags="icerik")
        self.alan.create_text(x, y + 22, text=metin("tikla"), fill=SOLUK,
                              font=("Segoe UI", 12), tags="icerik")

    def icerigi_boyutla(self):
        """Pencere tam ekrana geçince ya da çıkınca resmi yeni alana uydurur."""
        if self.yol:
            if self.gosterilen:
                self.oynat(self.sira)
                self.seciciyi_ciz()
                self.zoomu_ciz()
            self.yenile(hemen=True)

    def yenile_gecikmeli(self):
        if not self.yol:
            return
        if self.bekleyen:
            self.kok.after_cancel(self.bekleyen)
        self.bekleyen = self.kok.after(200, self.yenile)

    def yenile(self, hemen=False):
        if self.bekleyen:
            self.kok.after_cancel(self.bekleyen)
            self.bekleyen = None
        if self.pencere.kayiyor and not hemen:   # animasyon sürerken işlemciyi meşgul etme
            self.yenile_gecikmeli()
            return
        self.is_no += 1
        self.durum_yaz("cevriliyor")
        sinir = (max(self.alan.winfo_width() - 24, 50),
                 max(self.alan.winfo_height() - self.ust_bosluk() - 12, 50))
        threading.Thread(target=self.onizleme_isi, daemon=True,
                         args=(self.is_no, self.yol, self.ayarlar(), sinir, self.gorunum,
                               self.sira)).start()

    def onizleme_isi(self, no, yol, ayar, sinir, gorunum, sira):
        try:
            resim = ResimGorunumu(yol, ayar, sinir, lambda: no != self.is_no)
            if no != self.is_no:
                return
            if gorunum != "resim":
                self.yaziyi_hazirla(yol, ayar, gorunum, sira)
            self.kuyruk.put(("onizleme", no, resim, ayar))
        except Exception as hata:
            self.kuyruk.put(("hata", no, str(hata), None))

    def yaziyi_hazirla(self, yol, ayar, gorunum, sira):
        """Yazı önizlemesi; ayarlar ve kare aynıysa eskisi kullanılır. Arka planda çalışır."""
        anahtar = yol, sira, DIL, tuple(sorted(ayar.items()))
        onceki = self.yazilar.get(gorunum)
        if onceki and onceki[0] == anahtar:
            return onceki[1]
        yazi = yazi_gorunumu(yol, ayar, gorunum, sira)
        self.yazilar[gorunum] = anahtar, yazi
        return yazi

    def hareketli(self):
        return bool(self.resim) and len(self.resim.kareler) > 1

    def goster(self, resim, ayar):
        """Yeni çevrilen resmi (ya da yazı görünümündeysek yazısını) gösterir."""
        self.resim, self.cevrilen_ayar = resim, ayar
        self.fotolar = {}
        if not self.kaydediyor:
            self.dugmeleri_ac(True)
        if self.gorunum == "resim":
            self.gosterilen, self.sira = resim, 0
            self.oynat(0)
        else:
            self.sira = min(self.sira, len(resim.kareler) - 1)
            if self.gosterilen is None:   # dosya yazı görünümündeyken açıldı
                self.gosterilen = self.yazilar[self.gorunum][1]
                self.ciz()
            self.gorunumu_iste()
        self.seciciyi_ciz()
        self.zoomu_ciz()
        self.durumu_yenile()

    def durumu_yenile(self):
        if self.gorunum != "resim":
            if isinstance(self.gosterilen, YaziGorunumu) and self.gosterilen.tur == self.gorunum:
                self.durum_yaz(self.gosterilen.durum, **self.gosterilen.bilgi)
            return
        en, boy = self.resim.boyut
        self.durum_yaz("gif" if self.hareketli() else "resim",
                       ad=None if self.yapistirilan_mi() else os.path.basename(self.yol),
                       en=en, boy=boy, kare=len(self.resim.kareler))

    def oynat(self, sira):
        """Kareyi çizer, hareketli resimse sıradakini kurar. Yazı görünümünde kare değişmez."""
        if self.oynatma:
            self.kok.after_cancel(self.oynatma)
            self.oynatma = None
        self.sira = sira
        self.ciz()
        if self.gosterilen is self.resim and self.hareketli():
            self.oynatma = self.kok.after(self.resim.kareler[sira][1], self.oynat,
                                          (sira + 1) % len(self.resim.kareler))

    # --- çizim ve yakınlaştırma ---

    def ust_bosluk(self):
        """Görünüm seçicisine ayrılan yer."""
        return self.pencere.px(48)

    def alan_boyutu(self):
        return self.alan.winfo_width(), self.alan.winfo_height()

    def gorus(self, alan=None):
        """Resmin görünebileceği alan (x, y, x2, y2)."""
        en, boy = alan or self.alan_boyutu()
        ust = self.ust_bosluk()
        return 12, ust, max(en - 12, 62), max(boy - 12, ust + 50)

    def gorus_ortasi(self, alan=None):
        en, boy = alan or self.alan_boyutu()
        ust = self.ust_bosluk() - 12   # tam ekran geçişindeki hesapla aynı
        return en // 2, ust + (boy - ust) // 2

    def tam_boyut(self, icerik=None, alan=None):
        """Resmin, şu anki yakınlaştırmayla kırpılmamış boyutu."""
        en, boy = alan or self.alan_boyutu()
        ust = self.ust_bosluk() - 12
        en, boy = sigdir((icerik or self.gosterilen).boyut, en, boy - ust, 12)
        return max(en * self.zoom, 1), max(boy * self.zoom, 1)

    def ciz(self, hizli=False):
        """Seçili içeriğin görünen kısmını çizer."""
        self.gecisi_bitir()
        self.parcayi_koy(*self.parca_hazirla(hizli))

    def parca_hazirla(self, hizli=False):
        """(resim, ortasının görüş ortasına uzaklığı x, y)"""
        kutu, tam, boyut, dx, dy, kayiklar = self.parca_olcusu(self.gosterilen)
        self.kayik_x, self.kayik_y = kayiklar
        anahtar = kutu, boyut, hizli
        if anahtar != self.foto_anahtari:
            self.foto_anahtari, self.fotolar = anahtar, {}
        sira = self.sira if self.gosterilen is self.resim else 0
        parca = self.fotolar.get((id(self.gosterilen), sira))
        if not parca:
            parca = self.gosterilen.kes(sira, kutu, tam, boyut, hizli)
            parca = self.fotolar[id(self.gosterilen), sira] = parca, ImageTk.PhotoImage(parca)
        return parca, dx, dy

    def parca_olcusu(self, icerik, alan=None):
        """İçeriğin görünen kısmı: kutusu (oranlar), kırpılmamış boyutu, boyutu, yeri, kayması."""
        x1, y1, x2, y2 = self.gorus(alan)
        ox, oy = self.gorus_ortasi(alan)
        tam = self.tam_boyut(icerik, alan)
        kutu, yerler, kayiklar = [0, 0, 1, 1], [], []
        for i, (boy, bas, son, orta, kayik) in enumerate((
                (tam[0], x1, x2, ox, self.kayik_x), (tam[1], y1, y2, oy, self.kayik_y))):
            kayik = kaymayi_sinirla(kayik, boy, son - bas) / boy
            kayiklar.append(kayik)
            sol = orta - boy / 2 + kayik * boy
            if boy <= son - bas + 2:
                yerler.append((0, round(boy)))
            else:
                kutu[i], kutu[i + 2] = max((bas - sol) / boy, 0), min((son - sol) / boy, 1)
                yerler.append(((bas + son) // 2 - orta, son - bas))
        boyut = max(yerler[0][1], 1), max(yerler[1][1], 1)
        return tuple(kutu), tam, boyut, yerler[0][0], yerler[1][0], kayiklar

    def parcayi_koy(self, parca, dx, dy):
        self.son_parca = parca, dx, dy
        x, y = self.gorus_ortasi()
        self.alan.delete("icerik")
        self.alan.create_image(x + dx, y + dy, image=parca[1], tags="icerik")
        self.alan.tag_raise("zoom")

    def icerik_ortasi(self):
        """Resmin ortasının alandaki yeri."""
        (en, boy), (x, y) = self.tam_boyut(), self.gorus_ortasi()
        return x + self.kayik_x * en, y + self.kayik_y * boy

    def genis_resim(self):
        """Yakınlaştırılmış resmin çevresiyle birlikte hali ve pencere içindeki yeri."""
        (en, boy), (ox, oy), (x1, y1, x2, y2) = self.tam_boyut(), self.icerik_ortasi(), self.gorus()
        # Küçülürken üstten ve alttan, büyürken en çok yanlardan yeni yerler görünür
        yan, ust = (0, 0.5) if self.pencere.buyuk else (2, 0.15)
        yan, ust = yan * (x2 - x1), ust * (y2 - y1)
        sol, tepe = ox - en / 2, oy - boy / 2
        kx, ky = max(x1 - yan, sol), max(y1 - ust, tepe)
        kx2, ky2 = min(x2 + yan, sol + en), min(y2 + ust, tepe + boy)
        kutu = (kx - sol) / en, (ky - tepe) / boy, (kx2 - sol) / en, (ky2 - tepe) / boy
        kutu = tuple(min(max(k, 0), 1) for k in kutu)
        boyut = max(round(kx2 - kx), 1), max(round(ky2 - ky), 1)
        resim = self.gosterilen.kes(self.sira if self.gosterilen is self.resim else 0, kutu,
                                    (en, boy), boyut, hizli=True)
        x = round(kx) + self.alan.winfo_rootx() - self.kok.winfo_rootx()
        y = round(ky) + self.alan.winfo_rooty() - self.kok.winfo_rooty()
        return resim, (x, y, x + resim.width, y + resim.height)

    def zoom_katmani(self):
        """Zoom göstergesinin saydam resmi ve içinde oran yazısının yeri."""
        sutun, oran = self.sutun_olcusu()
        x, y, x2, y2 = self.alan.bbox("zoom")
        katman = Image.new("RGBA", (x2 - x, y2 - y))
        katman.paste(self.saydam_kutu(oran[2] - oran[0], oran[3] - oran[1], self.pencere.px(8)),
                     (oran[0] - x, oran[1] - y))
        if self.sutun_gorunur > 0:
            katman.paste(self.sutun_resmi(sutun[2] - sutun[0], sutun[3] - sutun[1]),
                         (sutun[0] - x, sutun[1] - y))
        pay = self.pencere.px(5)
        return {"zoom_resmi": katman, "zoom_yazisi": (
            oran[0] - x + pay, oran[1] - y + pay, oran[2] - x - pay, oran[3] - y - pay)}

    def gecis_suruyor(self):
        """Tam ekran animasyonu sürerken ekran görüntüsü değişmesin diye zoom bekler."""
        p = self.pencere
        return p.boyut_geciyor or p.buyuk and p.kayiyor

    def sahne(self, kutu, icerik=None):
        """Alanın kutu içinde kalan kısmı, üstündeki göstergeler olmadan.

        icerik: şu ankinin yerine çizilecek (resim, x, y)
        """
        resim = Image.new("RGB", (kutu[2] - kutu[0], kutu[3] - kutu[1]), PANEL)
        if not icerik and self.son_parca:
            icerik = self.son_parca[0][0], *self.son_parca[1:]
        if icerik:
            parca, dx, dy = icerik
            x, y = self.gorus_ortasi()
            resim.paste(parca, (x + dx - parca.width // 2 - kutu[0],
                                y + dy - parca.height // 2 - kutu[1]))
        return resim

    def tekerlek(self, olay):
        if self.gosterilen:
            self.zoom_yap(self.zoom_hedefi * 2 ** (olay.delta / 480), (olay.x, olay.y))

    def zoom_yap(self, hedef, odak=None):
        """Yumuşakça yakınlaşır; odak (fare) altındaki yer sabit kalır."""
        if not self.gosterilen:
            return
        hedef = min(max(hedef, ZOOM_EN_AZ), ZOOM_EN_COK)
        self.zoom_hedefi = 1.0 if abs(hedef - 1) < 0.01 else hedef
        self.zoom_odagi = odak or self.gorus_ortasi()
        self.sutunu_goster()
        if not self.zoom_isi:
            self.zoom_ani = time.perf_counter()
            self.zoom_adimi()

    def zoom_adimi(self):
        simdi = time.perf_counter()
        if self.gecis_suruyor():
            self.zoom_ani, self.zoom_isi = simdi, self.kok.after(15, self.zoom_adimi)
            return
        gecen, self.zoom_ani = simdi - self.zoom_ani, simdi
        kalan = math.log(self.zoom_hedefi / self.zoom)
        bitti = abs(kalan) < 0.004
        yeni = self.zoom_hedefi if bitti else self.zoom * math.exp(
            kalan * (1 - math.exp(-max(gecen, 0.008) / 0.06)))
        self.zoomu_ayarla(yeni)
        self.ciz(hizli=not bitti)
        self.zoomu_ciz()
        self.zoom_isi = None if bitti else self.kok.after(8, self.zoom_adimi)

    def zoomu_ayarla(self, yeni):
        ortalar, eski = self.gorus_ortasi(), self.tam_boyut()
        self.zoom = yeni
        kayiklar = []
        for odak, orta, boy, yeni_boy, kayik in zip(self.zoom_odagi, ortalar, eski,
                                                    self.tam_boyut(),
                                                    (self.kayik_x, self.kayik_y)):
            nokta = (odak - orta) / boy - kayik   # odağın resmin ortasına uzaklığı
            kayiklar.append((odak - orta) / yeni_boy - nokta)
        self.kayik_x, self.kayik_y = kayiklar   # sınırlarını parca_hazirla uygular

    def sutun_olcusu(self):
        """Zoom sütununun ve altındaki oran kutusunun yerleri."""
        px = self.pencere.px
        _, y, x2, y2 = self.gorus()
        x2, y2 = x2 - px(6), y2 - px(6)
        kutu = x2 - px(52), y2 - px(24), x2, y2
        alt = kutu[1] - px(6)
        return (x2 - px(39), max(alt - px(190), y), x2 - px(13), alt), kutu

    def zoomu_ciz(self):
        """Oran kutusu hep durur, üstündeki sütun sutun_gorunur kadar belirgindir."""
        self.alan.delete("zoom")
        if not self.gosterilen:
            return
        px = self.pencere.px
        sutun, (x, y, x2, y2) = self.sutun_olcusu()
        anahtar = OLUK, KENAR, x2 - x
        if getattr(self, "oran_anahtari", None) != anahtar:
            self.oran_anahtari = anahtar
            self.oran_foto = ImageTk.PhotoImage(self.saydam_kutu(x2 - x, y2 - y, px(8)))
        self.alan.create_image(x, y, image=self.oran_foto, anchor="nw", tags="zoom")
        self.alan.create_text((x + x2) // 2, (y + y2) // 2, text=f"{round(self.zoom * 100)}%",
                              fill=YAZI, font=("Segoe UI", 9), tags="zoom")
        if self.sutun_gorunur > 0:
            x, y, x2, y2 = sutun
            self.sutun_foto = ImageTk.PhotoImage(self.sutun_resmi(x2 - x, y2 - y))
            self.alan.create_image(x, y, image=self.sutun_foto, anchor="nw", tags="zoom")

    @staticmethod
    def saydam_kutu(en, boy, r):
        maske = yuvarlak(en, boy, int(r), "white", None, "black").convert("L")
        resim = yuvarlak(en, boy, int(r), OLUK, KENAR, OLUK).convert("RGBA")
        resim.putalpha(maske)
        return resim

    def sutun_resmi(self, en, boy):
        resim, kat = self.saydam_kutu(en, boy, self.pencere.px(10)), 3
        px = self.pencere.olcek * kat
        ince = Image.new("RGBA", (en * kat, boy * kat), OLUK)
        cizim = ImageDraw.Draw(ince)
        orta, pay = en * kat / 2, 14 * px
        uzun = boy * kat - 2 * pay
        y = pay + uzun * (1 - zoom_yeri(self.zoom))
        cizim.rounded_rectangle((orta - 2 * px, pay, orta + 2 * px, pay + uzun), 2 * px, KENAR)
        cizim.rectangle((orta - 2 * px, min(y, pay + uzun / 2), orta + 2 * px,
                         max(y, pay + uzun / 2)), VURGU)
        cizim.rectangle((orta - 7 * px, pay + uzun / 2 - px / 2, orta + 7 * px,
                         pay + uzun / 2 + px / 2), SOLUK)   # %100
        cizim.ellipse((orta - 6 * px, y - 6 * px, orta + 6 * px, y + 6 * px), VURGU)
        ince = ince.resize((en, boy), Image.BOX)
        ic = self.pencere.px(5)
        resim.paste(ince.crop((ic, ic, en - ic, boy - ic)), (ic, ic))
        if self.sutun_gorunur < 1:
            oran = yumusat(self.sutun_gorunur)
            resim.putalpha(resim.getchannel("A").point(lambda a: round(a * oran)))
        return resim

    def sutunu_goster(self):
        """Sütunu belirtir; iki saniye yakınlaştırma yapılmazsa kaybolur."""
        if self.gizleme_isi:
            self.kok.after_cancel(self.gizleme_isi)
        self.gizleme_isi = self.kok.after(2000, self.sutunu_soldur, 0)
        self.sutunu_soldur(1)

    def sutunu_soldur(self, hedef):
        self.sutun_hedefi = hedef
        if not hedef:
            self.gizleme_isi = None
            if self.basilan and self.basilan[0] == "sutun":   # hâlâ tutuluyor
                self.gizleme_isi = self.kok.after(2000, self.sutunu_soldur, 0)
                return
        if not self.sutun_isi:
            self.sutun_ani = time.perf_counter()
            self.sutun_isi = self.kok.after(8, self.sutun_adimi)

    def sutun_adimi(self):
        simdi = time.perf_counter()
        if self.gecis_suruyor():
            self.sutun_ani, self.sutun_isi = simdi, self.kok.after(15, self.sutun_adimi)
            return
        gecen, self.sutun_ani = simdi - self.sutun_ani, simdi
        if self.sutun_hedefi:
            self.sutun_gorunur = min(self.sutun_gorunur + gecen / 0.18, 1)
        else:
            self.sutun_gorunur = max(self.sutun_gorunur - gecen / 0.4, 0)
        self.zoomu_ciz()
        bitti = self.sutun_gorunur == self.sutun_hedefi
        self.sutun_isi = None if bitti else self.kok.after(12, self.sutun_adimi)

    # --- görünüm seçici ---

    def secici_olcusu(self):
        """(x, y, bir düğmenin genişliği, yükseklik)"""
        px, tip = self.pencere.px, tkfont.Font(font=("Segoe UI", 10))
        bir = max(tip.measure(metin("gorunum_" + ad)) for ad in GORUNUMLER) + px(28)
        return self.alan.winfo_width() // 2 - bir * 3 // 2, px(10), bir, px(30)

    def seciciyi_ciz(self):
        self.alan.delete("secici")
        if not self.gosterilen:
            return
        x, y, bir, boy = self.secici_olcusu()
        pay, r = self.pencere.px(3), self.pencere.px(10)
        anahtar = bir, boy, OLUK, VURGU, PANEL
        if getattr(self, "secici_anahtari", None) != anahtar:
            self.secici_anahtari = anahtar
            self.secici_fotolari = (
                ImageTk.PhotoImage(yuvarlak(bir * 3, boy, r, OLUK, KENAR, PANEL)),
                ImageTk.PhotoImage(yuvarlak(bir - 2 * pay, boy - 2 * pay, r - pay, VURGU, None,
                                            OLUK)))
        self.alan.create_image(x, y, image=self.secici_fotolari[0], anchor="nw", tags="secici")
        self.alan.create_image(x + pay + round(bir * self.secici_yeri), y + pay, anchor="nw",
                               image=self.secici_fotolari[1], tags="secici")
        for i, ad in enumerate(GORUNUMLER):
            renk = (VURGU_YAZI if abs(self.secici_yeri - i) < 0.5 else
                    YAZI if self.secici_uzeri == i else SOLUK)
            self.alan.create_text(x + bir * i + bir // 2, y + boy // 2, fill=renk, tags="secici",
                                  text=metin("gorunum_" + ad), font=("Segoe UI", 10))

    def gorunum_sec(self, gorunum):
        if gorunum == self.gorunum or not self.resim:
            return
        self.gorunum = gorunum
        if self.oynatma:
            self.kok.after_cancel(self.oynatma)
            self.oynatma = None
        self.secici_basi, self.secici_sonu = self.secici_yeri, GORUNUMLER.index(gorunum)
        self.secici_ani = time.perf_counter()
        self.secici_adimi(self.secici_ani)
        self.gorunumu_iste()

    def secici_adimi(self, no):
        if no != self.secici_ani:   # bu arada başka düğmeye basıldı
            return
        t = min((time.perf_counter() - no) / 0.26, 1)
        self.secici_yeri = self.secici_basi + (self.secici_sonu - self.secici_basi) * yumusat(t)
        self.seciciyi_ciz()
        if t < 1:
            self.kok.after(8, self.secici_adimi, no)

    def gorunumu_iste(self):
        """Seçili görünümün ekrana gelecek halini arka planda hazırlatır."""
        no, yol, ayar, resim = self.is_no, self.yol, self.cevrilen_ayar, self.resim
        gorunum, sira, alan = self.gorunum, self.sira, self.alan_boyutu()

        def hazirla():
            try:
                yeni = resim if gorunum == "resim" else self.yaziyi_hazirla(yol, ayar, gorunum, sira)
                kutu, tam, boyut, *_ = self.parca_olcusu(yeni, alan)
                parca = yeni.kes(sira if yeni is resim else 0, kutu, tam, boyut)
                self.kuyruk.put(("gorunum", no, (gorunum, yeni, (kutu, boyut, False), sira, parca),
                                 None))
            except Exception as hata:
                self.kuyruk.put(("gorunum_hatasi", no, str(hata), gorunum))

        threading.Thread(target=hazirla, daemon=True).start()

    def gorunum_geldi(self, gorunum, yeni, anahtar, sira, parca):
        if gorunum != self.gorunum:
            return
        if gorunum != "resim" and getattr(self.gosterilen, "tur", None) == gorunum:
            self.gosterilen, self.fotolar = yeni, {}   # aynı görünümün yeni hali
            self.ciz()
            self.durumu_yenile()
            return
        kutu, tam, boyut, dx, dy, _ = self.parca_olcusu(yeni)
        if (kutu, boyut, False) != anahtar:   # bu arada pencere ya da zoom değişti
            parca = yeni.kes(sira if yeni is self.resim else 0, kutu, tam, boyut)
        self.gecis_yap(yeni, parca, dx, dy)

    def gecis_yap(self, yeni, parca, dx, dy):
        """Eski içerikten yenisine geçişi oynatır; yenisi alana geçiş bitince konur."""
        sira = {"resim": 0, "discord": 1, "duz_yazi": 2}
        yon = (1 if sira[getattr(yeni, "tur", "resim")]
               > sira[getattr(self.gosterilen, "tur", "resim")] else -1)
        kutu, onceki, self.gecis_isi = self.gorus(), self.gecis_isi, None
        if onceki:   # geçiş sürerken basıldıysa o anki ara görüntüden devam et
            self.kok.after_cancel(self.gecis_bekleme)
            onceki.durdur_cizimi()
        eski = onceki if onceki and onceki.kutu == kutu else self.sahne(kutu)
        self.gosterilen, yenisi = yeni, self.sahne(kutu, (parca, dx, dy))
        katman = self.zoom_katmani()
        gecis = GorunumGecisi(self.pencere, self.alan.winfo_id(), kutu, eski, yenisi, yon,
                              (self.alan.bbox("zoom"), katman["zoom_resmi"],
                               katman["zoom_yazisi"]))
        if onceki:
            gecis.gosterildi.wait(0.3)
            onceki.kapat()
        self.durumu_yenile()
        self.gecis_isi = gecis
        self.gecis_bekleme = self.kok.after(20, self.gecisi_bekle)

    def gecisi_bekle(self):
        if self.gecis_isi.bitti.is_set():
            self.gecisi_bitir()
        else:
            self.gecis_bekleme = self.kok.after(8, self.gecisi_bekle)

    def gecisi_bitir(self):
        """Süren görünüm geçişini sonuna götürür."""
        if self.gecis_isi:
            gecis, self.gecis_isi = self.gecis_isi, None
            self.kok.after_cancel(self.gecis_bekleme)
            self.oynat(self.sira)
            self.kok.update_idletasks()   # üstteki kalkmadan altındaki çizilmiş olsun
            gecis.kapat()

    # --- resim alanında fare ---

    def neresi(self, x, y):
        """Farenin altındaki parça: ("secici", sıra), ("sutun",), ("oran",) ya da ("resim",)"""
        if self.gosterilen:
            sx, sy, bir, boy = self.secici_olcusu()
            if sx <= x < sx + 3 * bir and sy <= y < sy + boy:
                return "secici", (x - sx) // bir
            sutun, oran = self.sutun_olcusu()
            if oran[0] <= x < oran[2] and oran[1] <= y < oran[3]:
                return ("oran",)
            if (self.sutun_gorunur > 0.3 and sutun[0] <= x < sutun[2]
                    and sutun[1] <= y < sutun[3]):
                return ("sutun",)
        return ("resim",)

    def alana_bas(self, olay):
        self.basilan = (*self.neresi(olay.x, olay.y)[:1], olay.x, olay.y)
        self.cekildi = False
        if self.basilan[0] == "sutun":
            self.alanda_cek(olay)

    def alanda_cek(self, olay):
        if not self.basilan:
            return
        ne, x, y = self.basilan
        if ne == "sutun":
            _, y1, _, y2 = self.sutun_olcusu()[0]
            pay = self.pencere.px(14)
            yer = min(max((y2 - pay - olay.y) / (y2 - y1 - 2 * pay), 0), 1)
            self.zoom_yap(1 if abs(yer - 0.5) < 0.025 else zoom_orani(yer))   # %100'e yapışsın
        elif ne == "resim" and self.gosterilen:
            if not self.cekildi and max(abs(olay.x - x), abs(olay.y - y)) < 5:
                return
            self.cekildi = True
            en, boy = self.tam_boyut()
            x1, y1, x2, y2 = self.gorus()
            if en > x2 - x1 + 2 or boy > y2 - y1 + 2:
                self.alan.configure(cursor="fleur")
                self.kayik_x += (olay.x - x) / en
                self.kayik_y += (olay.y - y) / boy
                self.ciz(hizli=True)
            self.basilan = ne, olay.x, olay.y

    def alani_birak(self, olay):
        basilan, self.basilan = self.basilan, None
        if not basilan:
            return
        self.alan.configure(cursor="hand2")
        ne = self.neresi(olay.x, olay.y)
        if self.cekildi:
            self.ciz()
        elif ne[0] == basilan[0]:
            if ne[0] == "secici":
                self.gorunum_sec(GORUNUMLER[ne[1]])
            elif ne[0] == "oran":
                self.zoom_yap(1)
            elif ne[0] == "resim":
                self.sec()

    def alanda_gez(self, olay=None):
        ne = self.neresi(olay.x, olay.y) if olay else ("resim",)
        uzeri = ne[1] if ne[0] == "secici" else None
        if uzeri != self.secici_uzeri:
            self.secici_uzeri = uzeri
            self.seciciyi_ciz()

    # --- kaydetme ve kopyalama ---

    def dugmeleri_ac(self, acik):
        for dugme in (self.dugme, self.kopyala_dugmesi):
            dugme.configure(state="normal" if acik else "disabled")

    def son_ayarlar(self):
        for surgu in self.surguler.values():
            surgu.kutuyu_oku()  # Enter'a basılmadan bırakılan sayıları da al
        return self.ayarlar()

    def kaydet(self):
        ayar, sira = self.son_ayarlar(), self.sira
        klasor, dosya = os.path.split(self.yol)
        if self.yapistirilan_mi():   # geçici klasör yerine Resimler'i öner
            klasor = os.path.join(os.path.expanduser("~"), "Pictures")
            klasor, dosya = klasor if os.path.isdir(klasor) else "", metin("yapistirilan")
        uzanti = ".gif" if self.hareketli() else ".png"
        tur = tk.StringVar(self.kok)
        secilen = filedialog.asksaveasfilename(
            parent=self.kok, title=metin("kaydet"), initialdir=klasor,
            initialfile=os.path.splitext(dosya)[0] + "_ascii" + uzanti,
            defaultextension=uzanti, typevariable=tur,
            filetypes=[(uzanti[1:].upper(), "*" + uzanti), (metin("yazi_dosyasi"), "*.txt")])
        if not secilen:
            return
        ad, son = os.path.splitext(secilen)
        yazi = son.lower() == ".txt" or tur.get() == metin("yazi_dosyasi")
        istenen = ".txt" if yazi else uzanti
        hedef = secilen
        if son.lower() != istenen:
            hedef = (ad if son.lower() == uzanti else secilen) + istenen
            if os.path.exists(hedef) and not messagebox.askyesno(
                    metin("uzerine"), metin("uzerine_uzun", ad=os.path.basename(hedef)),
                    parent=self.kok):
                return
        self.durum_yaz("kaydediliyor")
        self.arkada_yap("kaydedildi", "kayit_hatasi",
                        lambda yol=self.yol: (kaydet(yol, hedef, ayar, sira), hedef)[1])

    def kopya_menusu(self):
        if self.kopyala_dugmesi["state"] != "disabled":
            AcilirMenu.ac_kapa(self.kopyala_dugmesi, self.pencere, (
                (None, [(ad, metin(ad), None) for ad in ("discord", "duz_yazi")], None,
                 self.kopyala),), self.pencere.px(170), None, True)

    def kopyala(self, bicim):
        """Ekranda görünen kareyi yazı olarak panoya koyar."""
        if self.kaydediyor or not self.yol:
            return
        ayar, sira, yol = self.son_ayarlar(), self.sira, self.yol
        if bicim == "discord":
            def yap():
                yazi, kuculdu = discord_yazisi(yol, ayar, sira)
                return "discord_kuculdu" if kuculdu else "discord_kopyalandi", yazi
        else:
            def yap():
                return "kopyalandi", yaziya_cevir(yol, ayar, sira)
        self.durum_yaz("cevriliyor")
        self.arkada_yap("kopyalandi", "kopya_hatasi", yap)

    def arkada_yap(self, tamam, hata_turu, yap):
        self.kaydediyor = True
        self.dugmeleri_ac(False)

        def calis():
            try:
                self.kuyruk.put((tamam, None, yap(), None))
            except Exception as hata:
                self.kuyruk.put((hata_turu, None, str(hata), None))

        threading.Thread(target=calis, daemon=True).start()

    def panoya_koy(self, durum, yazi):
        if not yazi:
            self.durum_yaz("yazi_bos")
            return
        try:
            self.kok.clipboard_clear()
            self.kok.clipboard_append(yazi)
        except tk.TclError as hata:
            self.durum_yaz("kopyalanamadi", hata=hata)
            return
        satirlar = yazi.split("\n")
        if durum != "kopyalandi":
            satirlar = satirlar[1:-1]   # ters tırnakları sayma
        self.durum_yaz(durum, en=max(map(len, satirlar)), boy=len(satirlar),
                       sayi=len(yazi))

    # --- arka plan işlerinin sonuçları ---

    def kuyrugu_oku(self):
        try:
            while True:
                self.sonuc(*self.kuyruk.get_nowait())
        except queue.Empty:
            pass
        self.kok.after(15, self.kuyrugu_oku)

    def sonuc(self, tur, no, veri, boyut):
        if tur == "kisayol":
            self.resmi_kopyala() if veri == 0x43 else self.yapistir()
        elif tur in ("yapistirildi", "yapistirma_hatasi"):
            self.yapistiriliyor = False
            if tur == "yapistirma_hatasi":
                self.durum_yaz("yapistirilamadi", hata=veri)
            elif not veri:
                self.durum_yaz("pano_bos")
            else:
                self.durum_yaz(self.onceki_durum[0], **self.onceki_durum[1])   # açılamazsa kalsın
                self.ac(veri)
        elif tur == "kontrol":
            self.kontrol_bitti(veri)
        elif tur == "guncelleme":
            if veri:
                self.guncelleme_sor(veri)
        elif tur in ("kaydedildi", "kayit_hatasi", "kopyalandi", "resim_kopyalandi",
                     "kopya_hatasi"):
            self.kaydediyor = False
            self.dugmeleri_ac(True)
            if tur == "kopyalandi":
                self.panoya_koy(*veri)
            elif tur == "resim_kopyalandi":
                self.resmi_panoya_koy(*veri)
            elif tur == "kopya_hatasi":
                self.durum_yaz("kopyalanamadi", hata=veri)
            elif tur == "kaydedildi":
                self.durum_yaz("kaydedildi", yol=veri)
            else:
                self.durum_yaz("kaydedilemedi")
                self.kok.after_idle(lambda: messagebox.showerror(metin("kaydedilemedi"), veri,
                                                                parent=self.kok))
        elif tur in ("gorunum", "gorunum_hatasi"):
            if no == self.is_no and tur == "gorunum":
                self.gorunum_geldi(*veri)
            elif no == self.is_no and boyut == self.gorunum:
                self.durum_yaz("cevrilemedi", hata=veri)
        elif no == self.is_no:
            self.gosterilen_is = no
            if tur == "onizleme":
                self.goster(veri, boyut)
            else:
                self.durum_yaz("cevrilemedi", hata=veri)


def main():
    sys.setswitchinterval(0.001)   # geçiş animasyonu, pencere hazırlanırken sıra beklemesin
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # yazılar bulanık olmasın
    except (AttributeError, OSError):
        pass
    kok = TkinterDnD.Tk()
    program = Program(kok)
    if len(sys.argv) > 1:  # resim exe simgesinin üstüne bırakıldıysa
        kok.after(200, program.ac, sys.argv[1])
    kok.mainloop()


if __name__ == "__main__":
    main()
