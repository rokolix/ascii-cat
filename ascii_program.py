# ASCII-Cat - resimleri ASCII'ye çeviren pencereli program
# Resmi pencereye sürükle ya da alana tıklayıp seç, sonra kaydet.
import ctypes
import json
import os
import queue
import random
import sys
import threading
import time
import tkinter as tk
from ctypes import wintypes
from tkinter import filedialog, messagebox
from tkinter import font as tkfont

from PIL import (Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps,
                 ImageSequence, ImageTk)
from tkinterdnd2 import COPY, DND_FILES, TkinterDnD

HUCRE = 12           # her harfin kapladığı alan (piksel)

# Temalar. Bir temanın içinde iki renk birbirinin aynısı olmamalı: tema değişirken
# parçaların yeni rengi eskisine bakılarak bulunuyor.
RENK_ADLARI = ("ZEMIN", "PANEL", "YAZI", "SOLUK", "VURGU", "VURGU_UZERI", "VURGU_YAZI", "KENAR",
               "OLUK", "SERIT", "PASIF", "PASIF_YAZI", "DUGME_PASIF", "DUGME_PASIF_YAZI")
TEMALAR = {ad: dict(zip(RENK_ADLARI, renkler.split())) for ad, renkler in {
    "Orijinal": "#181a28 #0b0c12 #fff1ea #b0a4aa #ff8a70 #ffa58a #1b1d29 #4a4054 "
                "#2d2a3c #242336 #544e60 #756d7e #4a3640 #a8949a",
    "Blue": "#15161c #000000 #e8e8ee #9a9cab #5b7cfa #6f8bff #ffffff #3a3d4d "
            "#2a2c38 #1f212b #4a4c59 #5d5f6e #2b3150 #8d90a3",
    "White": "#fbfbfd #eceef3 #1d1f28 #636675 #d94f3a #e8644f #ffffff #cdd0da "
             "#e3e5ec #f0f1f5 #b9bcc8 #a3a6b3 #f1cdc6 #a0675c",
    "Dark": "#121212 #000000 #f2f2f2 #a0a0a0 #e4e4e4 #ffffff #141414 #3c3c3c "
            "#2a2a2a #1d1d1d #4d4d4d #666666 #333333 #8a8a8a",
}.items()}
globals().update(TEMALAR["Orijinal"])
AYAR_DOSYASI = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                            "ASCII Cevirici", "ayarlar.json")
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
    "serit": ("MORE SETTINGS", "EK AYARLAR"),
    "panel": ("More settings", "Ek ayarlar"),
    "sifirla": ("Reset", "Varsayılana dön"),
    "tema": ("Theme", "Tema"),
    "dil": ("Language", "Dil"),
    "birak": ("Drag and drop an image here", "Resmi buraya sürükleyip bırak"),
    "tikla": ("or click to choose one", "ya da seçmek için tıkla"),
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
    "resim": ("{ad}  ({en}x{boy} pixels)\nDrag or click for another image.",
              "{ad}  ({en}x{boy} piksel)\nBaşka resim için sürükle ya da tıkla."),
    "gif": ("{ad}  ({en}x{boy} pixels, {kare} frames)\nDrag or click for another image.",
            "{ad}  ({en}x{boy} piksel, {kare} kare)\nBaşka resim için sürükle ya da tıkla."),
    "cevrilemedi": ("Could not convert: {hata}", "Çevrilemedi: {hata}"),
    "kaydediliyor": ("Saving...", "Kaydediliyor..."),
    "kaydedildi": ("Saved: {yol}", "Kaydedildi: {yol}"),
    "kaydedilemedi": ("Could not save", "Kaydedilemedi"),
    # açılan pencereler
    "resim_sec": ("Choose an image", "Resim seç"),
    "resimler": ("Images", "Resimler"),
    "tum_dosyalar": ("All files", "Tüm dosyalar"),
    "acilamadi": ("Could not open", "Açılamadı"),
    "acilamadi_uzun": ("This file could not be opened as an image:\n{yol}",
                       "Bu dosya resim olarak açılamadı:\n{yol}"),
    "uzerine": ("Overwrite", "Üzerine yaz"),
    "uzerine_uzun": ("{ad} already exists. Overwrite it?",
                     "{ad} zaten var. Üzerine yazılsın mı?"),
}
DIL = "en"


def metin(anahtar, dil=None, **bilgi):
    return METINLER[anahtar][list(DILLER).index(dil or DIL)].format(**bilgi)


# ---------- dönüştürme ----------

def font_bul():
    for ad in ("consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"):
        try:
            return ImageFont.truetype(ad, 14)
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


def cevir(resim, ayar, hafiza):
    resim = resim.convert("RGBA")
    yumusak = ayar["kalite"] in ("Yumuşak küçültme", "İkisi birden")
    resim.thumbnail((ayar["detay"], ayar["detay"]), Image.LANCZOS if yumusak else Image.NEAREST)
    boyut = (resim.width * HUCRE, resim.height * HUCRE)
    # Boşluklar koyu uca eklenir: arttıkça koyu yerler siyah kalır
    harfler = " " * ayar["bosluk"] + GRADYANLAR[ayar["gradyan"]]
    if hafiza.get("boyut") != boyut:
        hafiza["boyut"] = boyut
        hafiza["desenler"] = {h: harf_deseni(h, *resim.size) for h in set(harfler) - {" "}}

    dolu = resim.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    rgb = renkleri_ayarla(resim.convert("RGB"), dolu, ayar, hafiza)
    if ayar["kenar_acik"]:
        dolu = kenarlari_bul(rgb, dolu, ayar["kenar"])
    parlaklik = gri_yap(rgb)

    maske = Image.new("L", boyut)
    for i, harf in enumerate(harfler):
        if harf == " ":
            continue
        secim = parlaklik.point([255 if p * len(harfler) // 256 == i else 0 for p in range(256)])
        secim = ImageChops.multiply(secim, dolu)
        if secim.getbbox():
            maske.paste(hafiza["desenler"][harf], mask=secim.resize(boyut, Image.NEAREST))

    renk = rgb.point(lambda k: max(k, 45)).resize(boyut, Image.NEAREST)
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


def kaydet(yol, hedef, ayar):
    # Önce geçici dosyaya yaz: hata olursa eski dosya bozulmasın.
    gecici = hedef + ".tmp"
    try:
        if hedef.lower().endswith(".gif"):
            kareler, sureler = zip(*kareleri_cevir(yol, ayar))
            kareler[0].save(gecici, format="GIF", save_all=True, append_images=kareler[1:],
                            duration=list(sureler), loop=0)
        else:
            kare, _ = next(kareleri_cevir(yol, ayar))
            kare.save(gecici, format="PNG")
        os.replace(gecici, hedef)
    finally:
        if os.path.exists(gecici):
            os.remove(gecici)


# ---------- pencere ----------

def kedi_ciz(n, zeminli=False, sade=False):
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
        if self["state"] == "disabled":
            renk = DUGME_PASIF
        elif uzerinde:
            renk = uzeri
        self.itemconfigure("yazi", fill=yazi, disabledfill=DUGME_PASIF_YAZI)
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

    def __init__(self, sahip, pencere, sutunlar, en):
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
            y = sahip.winfo_rooty() - boy - self.px(4)
        self.top.geometry(f"{en}x{boy}+{x}+{y}")
        self.boy = boy
        self.tuval = tk.Canvas(self.top, bg=ZEMIN, highlightthickness=0, cursor="hand2")
        self.tuval.pack(fill="both", expand=True)
        self.tuval.bind("<Motion>", lambda o: self.ciz(self.hangisi(o.x, o.y)))
        self.tuval.bind("<Leave>", lambda _: self.ciz(None))
        self.tuval.bind("<ButtonRelease-1>", self.tikla)
        self.top.bind("<Escape>", lambda _: self.kapat())
        self.top.bind("<FocusOut>", lambda _: self.kapat())
        zemin_koy(self.tuval, en, boy, self.px(10), OLUK, KENAR)
        for i in range(1, len(sutunlar)):
            self.tuval.create_line(i * self.sutun_en, self.px(12), i * self.sutun_en,
                                   boy - self.px(12), fill=KENAR)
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
        if 0 <= sutun < len(self.sutunlar) and 0 <= satir < len(self.sutunlar[sutun][1]):
            return sutun, satir
        return None

    def ciz(self, uzerinde):
        self.tuval.delete("satir")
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
        if secim:
            _, satirlar, _, komut = self.sutunlar[secim[0]]
            self.kapat()
            komut(satirlar[secim[1]][0])

    def kapat(self):
        if AcilirMenu.acik is self:
            AcilirMenu.acik = None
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
        self.olc = None                          # Program verir: içerikteki parçaların yeri

        kok.withdraw()
        kok.title(baslik)
        kok.configure(bg=ZEMIN)
        kok.overrideredirect(True)
        sol, ust, sag, alt = self.calisma_alani()
        en, boy = self.px(en), min(self.px(boy), alt - ust - self.px(20))
        self.en_az = (self.px(430), min(self.px(690), boy))
        self.ana = [sol + (sag - sol - en) // 2, ust + (alt - ust - boy) // 2, en, boy]

        self.baslik = tk.Frame(kok, bg=ZEMIN)
        yazi = tk.Label(self.baslik, text=baslik, bg=ZEMIN, fg=YAZI, font=("Segoe UI", 10))
        self.baslik_yazisi = yazi
        self.kedi_foto = ImageTk.PhotoImage(kedi_ciz(self.px(27), sade=True))
        self.kedi = tk.Label(self.baslik, image=self.kedi_foto, bg=ZEMIN, bd=0, cursor="hand2")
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
            parca.bind("<Double-Button-1>", lambda _: self.buyut_kucult())

        self.panel_pencere = tk.Toplevel(kok, bg=ZEMIN)
        self.panel_pencere.withdraw()
        self.panel_pencere.overrideredirect(True)
        govde = tk.Frame(self.panel_pencere, bg=ZEMIN)
        govde.place(x=0, y=0, width=self.panel_en, relheight=1)
        tepe = tk.Frame(govde, bg=ZEMIN, height=self.px(36))
        tepe.pack(fill="x")
        tepe.bind("<Button-1>", self.tut)
        tepe.bind("<B1-Motion>", self.surukle)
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
        if not bagla:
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
        USER32.ShowWindow(self.tanitici(self.panel_pencere), 0)
        self.uygula()
        USER32.ShowWindow(h, 5)
        USER32.SetForegroundWindow(h)

    def calisma_alani(self):
        """Pencerenin bulunduğu ekranın görev çubuğu dışındaki alanı."""
        if hasattr(self, "ana"):
            x, y = self.ana[0] + self.ana[2] // 2, self.ana[1] + self.ana[3] // 2
        else:
            x, y = 0, 0
        bilgi = EkranBilgisi(cbSize=ctypes.sizeof(EkranBilgisi))
        USER32.GetMonitorInfoW(USER32.MonitorFromPoint(wintypes.POINT(x, y), 2),
                               ctypes.byref(bilgi))
        r = bilgi.rcWork
        return r.left, r.top, r.right, r.bottom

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
            self.kok.update_idletasks()
        self.kedi.place(x=baslik_x + self.px(13), rely=0.5, anchor="w")
        self.baslik_yazisi.place(x=baslik_x + self.px(47), rely=0.5, anchor="w")

        tasma = -self.px(40)  # bu kadar dışarı taşan köşe düz görünür
        if self.buyuk:
            self.bolge(ana)
            self.bolge(panel)
        else:
            self.bolge(ana, tasma if p == tam else 0, 0, en + 1, boy + 1)
            self.bolge(panel, 0, 0, tam - tasma, boy + 1)

    def simgeleri_ciz(self):
        x, y, r = self.px(23), self.px(18), self.px(5)
        for ad, tus in self.dugmeler.items():
            tus.delete("all")
            if ad == "kapat":
                tus.create_line(x - r, y - r, x + r + 1, y + r + 1, fill=YAZI)
                tus.create_line(x - r, y + r, x + r + 1, y - r - 1, fill=YAZI)
            elif ad == "indir":
                tus.create_line(x - r, y, x + r + 1, y, fill=YAZI)
            elif self.buyuk:
                tus.create_line(x - r + 2, y - r + 2, x - r + 2, y - r, x + r, y - r, x + r,
                                y + r - 2, x + r - 2, y + r - 2, fill=YAZI)
                tus.create_rectangle(x - r, y - r + 2, x + r - 2, y + r, outline=YAZI)
            else:
                tus.create_rectangle(x - r, y - r, x + r, y + r, outline=YAZI)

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
        gecis.cek(self.panel_acik)
        self.panel_acik = not self.panel_acik
        gecis.goster()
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
            # Görüntü alınmadan önce her şeyin boyanması kesin bitsin
            for h in (self.tanitici(), panel):
                USER32.RedrawWindow(h, None, None, 0x1 | 0x80 | 0x100)
            self.kok.update()
            if not self.kok.children:   # bu arada program kapatıldı
                return
            ctypes.windll.dwmapi.DwmFlush()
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

    def surukle(self, olay):
        if self.tutulan and not self.buyuk and not self.animasyon:
            x, y, ana = self.tutulan
            self.ana[0], self.ana[1] = ana[0] + olay.x_root - x, ana[1] + olay.y_root - y
            self.uygula()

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

    def buyut_kucult(self):
        if self.animasyon:
            return
        self.konumu_oku()
        self.tutulan = None  # çift tıklamanın devamı pencereyi sürüklemesin
        self.buyuk = not self.buyuk
        self.simgeleri_ciz()
        self.uygula()


class TamEkranGecisi:
    """Tam ekranda panelin açılıp kapanma animasyonu.

    Pencerenin kapalı ve açık halinin görüntüsünü alır, aradaki kareleri bunlardan parça parça
    kopyalayarak her şeyin üstündeki ayrı bir pencereye çizer. Asıl pencere bu sırada kımıldamaz.
    """

    def __init__(self, pencere):
        self.p = pencere
        self.sol, self.ust, sag, alt = pencere.calisma_alani()
        self.en, self.boy = sag - self.sol, alt - self.ust
        self.goruntu, self.yer, self.nesneler = {}, {}, []
        self.ekran = USER32.GetDC(None)
        self.kare = self.tuval()
        # LAYERED | TOOLWINDOW | TOPMOST | NOACTIVATE | TRANSPARENT, WS_POPUP
        self.h = USER32.CreateWindowExW(0x80000 | 0x80 | 0x8 | 0x8000000 | 0x20, "STATIC", None,
                                        0x80000000, self.sol, self.ust, self.en, self.boy,
                                        None, None, None, None)

    def tuval(self):
        dc = GDI32.CreateCompatibleDC(self.ekran)
        resim = GDI32.CreateCompatibleBitmap(self.ekran, self.en, self.boy)
        eski = GDI32.SelectObject(dc, resim)
        self.nesneler.append((dc, resim, eski))
        return dc

    def cek(self, acik):
        """Pencerenin şu anki halini saklar."""
        dc = self.tuval()
        USER32.PrintWindow(self.p.tanitici(), dc, 2)
        if acik:
            ara = self.tuval()
            USER32.PrintWindow(self.p.tanitici(self.p.panel_pencere), ara, 2)
            self.kopyala(dc, 0, 0, self.p.panel_en + self.p.px(34), self.boy, ara, 0, 0)
        self.goruntu[acik], self.yer[acik] = dc, self.p.olc()
        self.son = dc

    def kopyala(self, hedef, x, y, en, boy, kaynak, kx, ky):
        GDI32.BitBlt(hedef, x, y, en, boy, kaynak, kx, ky, 0xCC0020)

    def boya(self, x, y, x2, y2, renk):
        firca = GDI32.CreateSolidBrush(int(renk[5:7] + renk[3:5] + renk[1:3], 16))
        USER32.FillRect(self.kare, ctypes.byref(wintypes.RECT(x, y, x2, y2)), firca)
        GDI32.DeleteObject(firca)

    def goster(self, dc=None):
        USER32.UpdateLayeredWindow(
            self.h, None, ctypes.byref(wintypes.POINT(self.sol, self.ust)),
            ctypes.byref(wintypes.SIZE(self.en, self.boy)), dc or self.son,
            ctypes.byref(wintypes.POINT(0, 0)), 0, None, 4)
        USER32.ShowWindow(self.h, 8)

    def ciz(self, p):
        """Panelin p piksel açık olduğu kare."""
        px, tam = self.p.px, self.p.panel_en
        serit, baslik = px(34), px(36)
        kapali, acik = self.goruntu[False], self.goruntu[True]
        yer = self.yer[False]
        ax, ay, ax2, ay2 = yer["alan"]
        self.kopyala(self.kare, 0, 0, self.en, self.boy, kapali, 0, 0)

        # Resim, görünen alanın ortasında kalacak şekilde kayar (çerçevenin dışına taşmadan)
        rx, ry, rx2, ry2 = yer["resim"]
        self.boya(rx, ry, rx2, ry2, PANEL)
        kayik = rx + p // 2
        self.kopyala(self.kare, kayik, ry, min(rx2 - rx, ax2 - 2 - kayik), ry2 - ry, kapali,
                     rx, ry)

        # Alt satırlar: yazılar panelle birlikte kayar, Detay çubuğu kısalır
        self.boya(0, ay2, yer["cubuk"][2], self.boy, ZEMIN)
        cx, cy, cx2, cy2 = yer["cubuk"]
        self.kopyala(self.kare, p + serit, ay2, self.en - p - serit, cy - px(12) - ay2, kapali,
                     serit, ay2)
        self.kopyala(self.kare, p + serit, cy - px(12), cx - serit, self.boy - cy + px(12),
                     kapali, serit, cy - px(12))
        GDI32.StretchBlt(self.kare, cx + p, cy, cx2 - cx - p, cy2 - cy, kapali, cx, cy,
                         cx2 - cx, cy2 - cy, 0xCC0020)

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
        self.boya(0, 0, bx + b_en, baslik, ZEMIN)
        self.kopyala(self.kare, bx, 0, b_en, baslik, kapali, 0, 0)

    def oynat(self, aciliyor, bitince):
        baslangic = time.perf_counter()

        def adim():
            t = min((time.perf_counter() - baslangic) / 0.28, 1)
            oran = 1 - (1 - t) ** 3
            if t == 1:
                self.kapat()
                bitince()
                return
            self.ciz(round(self.p.panel_en * (oran if aciliyor else 1 - oran)))
            self.goster(self.kare)
            self.p.kok.after(4, adim)

        adim()

    def kapat(self):
        USER32.DestroyWindow(self.h)
        for dc, resim, eski in self.nesneler:
            GDI32.SelectObject(dc, eski)
            GDI32.DeleteObject(resim)
            GDI32.DeleteDC(dc)
        USER32.ReleaseDC(None, self.ekran)


class EkranBilgisi(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


USER32 = ctypes.WinDLL("user32")
USER32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
GDI32 = ctypes.WinDLL("gdi32")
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
        (GDI32, "StretchBlt", SAYI, H, SAYI, SAYI, SAYI, SAYI, H, SAYI, SAYI, SAYI, SAYI,
         wintypes.DWORD)):
    islev = getattr(kitap, ad)
    islev.restype, islev.argtypes = sonuc, girdiler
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
        self.kareler = []
        self.is_no = 0          # yeni iş başlayınca eskisi geçersiz olur
        self.oynatma = None
        self.bekleyen = None
        self.kaydediyor = False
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
        self.dugme.configure(state="disabled")
        self.dugmeler.append(self.dugme)
        self.dugme.pack(side="right")
        self.surguler["detay"] = Surgu(alt, 20, 200, VARSAYILAN["detay"], self.yenile_gecikmeli,
                                       self.pencere.olcek)
        self.surguler["detay"].pack(side="left", fill="x", expand=True, padx=12)

        self.alan = tk.Canvas(ic, bg=ZEMIN, highlightthickness=0, cursor="hand2")
        self.surukleniyor = False
        self.alan.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        self.alan.bind("<Button-1>", lambda _: self.sec())
        self.alan.bind("<Configure>", self.boyut_degisti)
        self.paneli_kur()
        self.pencere.kedi.bind("<Button-3>", lambda _: AcilirMenu.ac_kapa(
            self.pencere.kedi, self.pencere, (
                (metin("tema"), [(ad, metin(ad), (t["ZEMIN"], t["VURGU"]))
                                 for ad, t in TEMALAR.items()], self.tema, self.tema_sec),
                (metin("dil"), [(kod, ad, None) for kod, ad in DILLER.items()], DIL,
                 self.dil_sec)), self.pencere.px(150)))

        # Kutunun dışına tıklanınca yazılan sayı geçerli olsun
        for pencere in (kok, self.pencere.panel_pencere):
            pencere.bind("<Button-1>", lambda o, p=pencere: None if isinstance(o.widget, tk.Entry)
                         else p.focus_set())
            pencere.drop_target_register(DND_FILES)
            pencere.dnd_bind("<<DropEnter>>", self.ustunde)
            pencere.dnd_bind("<<DropLeave>>", self.ayrildi)
            pencere.dnd_bind("<<Drop>>", self.birakildi)

        self.durum_yaz("hosgeldin")
        self.pencere.olc = self.parca_yerleri
        self.kuyrugu_oku()
        kayit = self.kayitli_ayarlar()
        if kayit["tema"] != self.tema:
            self.tema_sec(kayit["tema"], hatirla=False)
        if kayit["dil"] != DIL:
            self.dil_sec(kayit["dil"], hatirla=False)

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
        tablo = tk.Frame(panel, bg=ZEMIN)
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
        self.durum.configure(text=metin(anahtar, **bilgi))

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
        self.yol = os.path.abspath(yol)
        self.dugme.configure(state="disabled")
        self.yenile()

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

        alan = yer(self.alan)
        x, y, x2, y2 = self.alan.bbox("icerik")
        return {"alan": alan, "cubuk": yer(self.surguler["detay"].cubuk),
                "resim": (alan[0] + x, alan[1] + y, alan[0] + x2, alan[1] + y2)}

    def ortala(self):
        x, y = self.orta()
        if self.yol and self.kareler:
            self.alan.coords("icerik", x, y)
        else:
            self.karsilama()

    def boyut_degisti(self, olay=None):
        self.alani_ciz()
        self.ortala()
        self.yenile_gecikmeli()

    def karsilama(self):
        self.alan.delete("icerik")
        x, y = self.orta()
        self.alan.create_text(x, y - 18, text=metin("birak"), fill=YAZI,
                              font=("Segoe UI", 18, "bold"), tags="icerik")
        self.alan.create_text(x, y + 22, text=metin("tikla"), fill=SOLUK,
                              font=("Segoe UI", 12), tags="icerik")

    def yenile_gecikmeli(self):
        if not self.yol:
            return
        if self.bekleyen:
            self.kok.after_cancel(self.bekleyen)
        self.bekleyen = self.kok.after(200, self.yenile)

    def yenile(self):
        if self.bekleyen:
            self.kok.after_cancel(self.bekleyen)
            self.bekleyen = None
        if self.pencere.kayiyor:   # animasyon sürerken işlemciyi meşgul etme
            self.yenile_gecikmeli()
            return
        self.is_no += 1
        self.durum_yaz("cevriliyor")
        sinir = (max(self.alan.winfo_width() - 24, 50), max(self.alan.winfo_height() - 24, 50))
        threading.Thread(target=self.onizleme_isi, daemon=True,
                         args=(self.is_no, self.yol, self.ayarlar(), sinir)).start()

    def onizleme_isi(self, no, yol, ayar, sinir):
        try:
            kareler, boyut = [], None
            for kare, sure in kareleri_cevir(yol, ayar):
                if no != self.is_no:
                    return
                boyut = kare.size
                kare.thumbnail(sinir, Image.LANCZOS)
                if kare.mode == "RGBA":  # şeffaf çerçeve önizlemede gri görünsün
                    zemin = Image.new("RGBA", kare.size, KENAR)
                    kare = Image.alpha_composite(zemin, kare).convert("RGB")
                kareler.append((kare, sure))
            self.kuyruk.put(("onizleme", no, kareler, boyut))
        except Exception as hata:
            self.kuyruk.put(("hata", no, str(hata), None))

    def goster(self, kareler, boyut):
        if self.oynatma:
            self.kok.after_cancel(self.oynatma)
            self.oynatma = None
        # Çok hızlı/0 süreli kareler tarayıcılardaki gibi 100 ms sayılır
        self.kareler = [(ImageTk.PhotoImage(k), int(s) if s > 10 else 100) for k, s in kareler]
        self.oynat(0)
        if not self.kaydediyor:
            self.dugme.configure(state="normal")
        self.durum_yaz("gif" if len(kareler) > 1 else "resim", ad=os.path.basename(self.yol),
                       en=boyut[0], boy=boyut[1], kare=len(kareler))

    def oynat(self, sira):
        foto, sure = self.kareler[sira]
        self.alan.delete("icerik")
        self.alan.create_image(*self.orta(), image=foto, tags="icerik")
        if len(self.kareler) > 1:
            self.oynatma = self.kok.after(sure, self.oynat, (sira + 1) % len(self.kareler))

    # --- kaydetme ---

    def kaydet(self):
        for surgu in self.surguler.values():
            surgu.kutuyu_oku()  # Enter'a basılmadan bırakılan sayıları da al
        ayar = self.ayarlar()
        klasor, dosya = os.path.split(self.yol)
        uzanti = ".gif" if len(self.kareler) > 1 else ".png"
        hedef = filedialog.asksaveasfilename(
            parent=self.kok, title=metin("kaydet"), initialdir=klasor,
            initialfile=os.path.splitext(dosya)[0] + "_ascii" + uzanti,
            defaultextension=uzanti, filetypes=[(uzanti[1:].upper(), "*" + uzanti)])
        if not hedef:
            return
        if not hedef.lower().endswith(uzanti):
            hedef += uzanti
            if os.path.exists(hedef) and not messagebox.askyesno(
                    metin("uzerine"), metin("uzerine_uzun", ad=os.path.basename(hedef)),
                    parent=self.kok):
                return
        self.kaydediyor = True
        self.dugme.configure(state="disabled")
        self.durum_yaz("kaydediliyor")
        threading.Thread(target=self.kayit_isi, daemon=True,
                         args=(self.yol, hedef, ayar)).start()

    def kayit_isi(self, yol, hedef, ayar):
        try:
            kaydet(yol, hedef, ayar)
            self.kuyruk.put(("kaydedildi", None, hedef, None))
        except Exception as hata:
            self.kuyruk.put(("kayit_hatasi", None, str(hata), None))

    # --- arka plan işlerinin sonuçları ---

    def kuyrugu_oku(self):
        try:
            while True:
                self.sonuc(*self.kuyruk.get_nowait())
        except queue.Empty:
            pass
        self.kok.after(40, self.kuyrugu_oku)

    def sonuc(self, tur, no, veri, boyut):
        if tur in ("kaydedildi", "kayit_hatasi"):
            self.kaydediyor = False
            self.dugme.configure(state="normal")
            if tur == "kaydedildi":
                self.durum_yaz("kaydedildi", yol=veri)
            else:
                self.durum_yaz("kaydedilemedi")
                self.kok.after_idle(lambda: messagebox.showerror(metin("kaydedilemedi"), veri,
                                                                parent=self.kok))
        elif no == self.is_no:
            if tur == "onizleme":
                self.goster(veri, boyut)
            else:
                self.durum_yaz("cevrilemedi", hata=veri)


def main():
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
