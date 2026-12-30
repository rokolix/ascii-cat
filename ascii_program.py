# ASCII Çevirici - pencereli sürüm
# Resmi pencereye sürükle ya da alana tıklayıp seç, sonra kaydet.
import ctypes
import os
import queue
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

ZEMIN, PANEL, YAZI, SOLUK, VURGU = "#15161c", "#000000", "#e8e8ee", "#9a9cab", "#5b7cfa"
KENAR, OLUK = "#3a3d4d", "#2a2c38"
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

def yuvarlak(en, boy, r, renk, kenar=None, dis=ZEMIN):
    """Köşeleri yumuşatılmış, isteğe bağlı kenarlıklı dikdörtgen resmi."""
    # Yalnızca köşeler büyük çizilip küçültülür, ortası uzatılır: büyük alanlarda da hızlı
    k, kat = r + 2, 4
    n_en, n_boy = min(en, 2 * k + 1), min(boy, 2 * k + 1)
    resim = Image.new("RGB", (n_en * kat, n_boy * kat), dis)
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
    def __init__(self, ust, yazi, komut, olcek, renk, uzeri, yazi_tipi, dolgu, r):
        tip = tkfont.Font(font=yazi_tipi)
        self.en = tip.measure(yazi) + int(2 * dolgu[0] * olcek)
        self.boy = tip.metrics("linespace") + int(2 * dolgu[1] * olcek)
        super().__init__(ust, width=self.en, height=self.boy, bg=ZEMIN, highlightthickness=0,
                         cursor="hand2")
        self.renk, self.uzeri, self.r, self.komut = renk, uzeri, r * olcek, komut
        self.create_text(self.en // 2, self.boy // 2, text=yazi, font=yazi_tipi, fill="white",
                         disabledfill="#8d90a3")
        self.boya()
        self.bind("<Enter>", lambda _: self.boya(True))
        self.bind("<Leave>", lambda _: self.boya())
        self.bind("<ButtonRelease-1>", self.birak)

    def boya(self, uzerinde=False):
        if self["state"] == "disabled":
            renk = "#2b3150"
        else:
            renk = self.uzeri if uzerinde else self.renk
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
                             disabledbackground=ZEMIN, disabledforeground="#5d5f6e",
                             font=("Segoe UI", 10))
        self.kutu_zemin.create_window(self.kutu_en // 2, self.kutu_boy // 2, window=self.kutu)
        self.kutuyu_ciz()
        self.kutu.bind("<FocusIn>", lambda _: self.kutuyu_ciz(VURGU))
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

    def kutuyu_ciz(self, kenar=KENAR):
        zemin_koy(self.kutu_zemin, self.kutu_en, self.kutu_boy, 7 * self.olcek,
                  OLUK if self.acik else ZEMIN, kenar)

    def ciz(self):
        en, boy, r = self.cubuk.winfo_width(), self.cubuk.winfo_height(), 7 * self.olcek
        oran = (self.deger - self.alt_sinir) / (self.ust_sinir - self.alt_sinir)
        x, y = r + oran * (en - 2 * r), boy / 2
        renk = VURGU if self.acik else "#4a4c59"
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
        self.dugmeler = {}
        for ad, komut in (("kapat", kok.destroy), ("buyut", self.buyut_kucult),
                          ("indir", self.indir)):
            tus = tk.Canvas(self.baslik, width=self.px(46), height=self.px(36), bg=ZEMIN,
                            highlightthickness=0)
            tus.pack(side="right")
            uzeri = "#c93545" if ad == "kapat" else OLUK
            tus.bind("<Enter>", lambda _, t=tus, r=uzeri: t.configure(bg=r))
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
        tepe = tk.Frame(self.panel_pencere, bg=ZEMIN, height=self.px(36))
        tepe.pack(fill="x")
        tepe.bind("<Button-1>", self.tut)
        tepe.bind("<B1-Motion>", self.surukle)
        self.panel = tk.Frame(self.panel_pencere, bg=ZEMIN)
        self.panel.pack(fill="both", expand=True)
        self.serit = tk.Canvas(kok, bg=ZEMIN, highlightthickness=0, cursor="hand2")
        self.serit_renk = "#1f212b"
        self.serit.bind("<Button-1>", lambda _: self.panel_ac_kapa())
        self.serit.bind("<Enter>", lambda _: self.seridi_ciz(OLUK))
        self.serit.bind("<Leave>", lambda _: self.seridi_ciz("#1f212b"))
        self.serit.bind("<Configure>", lambda _: self.seridi_ciz())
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
        p, tam = self.panel_su_an, self.panel_en
        if self.buyuk:
            sol, ust, sag, alt = self.calisma_alani()
            x, y, en, boy = sol + p, ust, sag - sol - p, alt - ust
            panel_x = sol
        else:
            x, y, en, boy = self.ana
            # Solda yer yoksa pencere açılırken gerektiği kadar sağa kayar
            x += round(self.kayma * p / tam)
            panel_x = x - p
        ana, panel = self.tanitici(), self.tanitici(self.panel_pencere)

        if self.yerlesim == (en, boy):
            # Yalnızca yer değişti: iki pencereyi aynı anda taşı ki aralarında boşluk görünmesin
            is_ = USER32.BeginDeferWindowPos(2)
            for h, hx in ((ana, x), (panel, panel_x)):
                is_ = USER32.DeferWindowPos(is_, h, None, hx, y, 0, 0, 0x1 | 0x4 | 0x10)
            USER32.EndDeferWindowPos(is_)
        else:
            self.yerlesim = (en, boy)
            self.kok.geometry(f"{en}x{boy}+{x}+{y}")
            self.panel_pencere.geometry(f"{tam}x{boy}+{panel_x}+{y}")
            ust_boy, serit, serit_boy = self.px(36), self.px(34), self.px(230)
            self.baslik.place(x=0, y=0, width=en, height=ust_boy)
            self.baslik_yazisi.place(x=self.px(16), rely=0.5, anchor="w")
            self.serit.place(x=self.px(7), y=ust_boy + (boy - ust_boy - serit_boy) // 2,
                             width=self.px(26), height=serit_boy)
            self.icerik.place(x=serit, y=ust_boy, width=en - serit, height=boy - ust_boy)
            self.kok.update_idletasks()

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

    def seridi_ciz(self, renk=None):
        self.serit_renk = renk or self.serit_renk
        x, y = self.serit.winfo_width() / 2, self.serit.winfo_height() / 2
        self.serit.delete("all")
        zemin_koy(self.serit, self.serit.winfo_width(), self.serit.winfo_height(), self.px(12),
                  self.serit_renk)
        self.serit.create_text(x, y, text="MORE SETTINGS", angle=270, fill=YAZI,
                               font=("Segoe UI", 10, "bold"))
        yon = -1 if self.panel_acik else 1  # kapalıyken sola bakan ok
        r = self.px(5)
        for ok_y in (y - self.px(80), y + self.px(80)):
            self.serit.create_polygon(x - yon * r, ok_y, x + yon * r, ok_y - self.px(7),
                                      x + yon * r, ok_y + self.px(7), fill=VURGU)

    # --- panel animasyonu ---

    def panel_ac_kapa(self):
        self.konumu_oku()
        self.panel_acik = not self.panel_acik
        gecikme = 0
        if self.animasyon:
            self.kok.after_cancel(self.animasyon)
        elif self.panel_acik:
            self.kayma = max(0, self.calisma_alani()[0] - (self.ana[0] - self.panel_en))
            self.uygula()
            gecikme = 40  # panel arkada, görünmeden önce boyansın
        else:
            USER32.SetForegroundWindow(self.tanitici())
        self.paneli_bagla(False)
        self.seridi_ciz()
        self.animasyon = self.kok.after(gecikme, lambda: self.animasyon_adimi(
            self.panel_su_an, self.panel_en if self.panel_acik else 0, time.perf_counter()))

    def animasyon_adimi(self, bas, son, baslangic):
        t = min((time.perf_counter() - baslangic) / 0.28, 1)
        self.panel_su_an = round(bas + (son - bas) * (1 - (1 - t) ** 3))  # sona doğru yavaşlar
        self.uygula()
        if t < 1:
            self.animasyon = self.kok.after(1, self.animasyon_adimi, bas, son, baslangic)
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


class EkranBilgisi(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


USER32 = ctypes.WinDLL("user32")
USER32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
GDI32 = ctypes.WinDLL("gdi32")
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

        self.pencere = Pencere(kok, "ASCII Çevirici", en=560, boy=800, panel_en=370)
        ic = self.pencere.icerik

        alt = tk.Frame(ic, bg=ZEMIN)
        alt.pack(side="bottom", fill="x", padx=16, pady=(0, 16))
        self.durum = tk.Label(ic, bg=ZEMIN, fg=SOLUK, font=("Segoe UI", 10), anchor="nw",
                              justify="left", height=2)
        self.durum.pack(side="bottom", fill="x", padx=16, pady=8)
        self.durum.bind("<Configure>", lambda o: self.durum.configure(wraplength=o.width - 4))

        tk.Label(alt, text="Detay", bg=ZEMIN, fg=YAZI, font=("Segoe UI", 11)).pack(side="left")
        olcek = self.pencere.olcek
        self.dugme = YuvarlakDugme(alt, "Kaydet", self.kaydet, olcek, VURGU, "#6f8bff",
                                   ("Segoe UI", 11, "bold"), (28, 11), 12)
        self.dugme.configure(state="disabled")
        self.dugme.pack(side="right")
        self.surguler["detay"] = Surgu(alt, 20, 200, VARSAYILAN["detay"], self.yenile_gecikmeli,
                                       self.pencere.olcek)
        self.surguler["detay"].pack(side="left", fill="x", expand=True, padx=12)

        self.alan = tk.Canvas(ic, bg=ZEMIN, highlightthickness=0, cursor="hand2")
        self.alan_kenari = KENAR
        self.alan.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        self.alan.bind("<Button-1>", lambda _: self.sec())
        self.alan.bind("<Configure>", self.boyut_degisti)
        self.paneli_kur()

        # Kutunun dışına tıklanınca yazılan sayı geçerli olsun
        for pencere in (kok, self.pencere.panel_pencere):
            pencere.bind("<Button-1>", lambda o, p=pencere: None if isinstance(o.widget, tk.Entry)
                         else p.focus_set())
            pencere.drop_target_register(DND_FILES)
            pencere.dnd_bind("<<DropEnter>>", self.ustunde)
            pencere.dnd_bind("<<DropLeave>>", self.ayrildi)
            pencere.dnd_bind("<<Drop>>", self.birakildi)

        self.durum_yaz("PNG, JPG, GIF, BMP, WEBP açılır. Hareketli GIF'ler hareketli kalır.")
        self.kuyrugu_oku()

    # --- ayarlar ---

    def paneli_kur(self):
        panel = self.pencere.panel
        ust = tk.Frame(panel, bg=ZEMIN)
        ust.pack(fill="x", padx=(18, 14), pady=(10, 6))
        tk.Label(ust, text="Ek ayarlar", bg=ZEMIN, fg=YAZI,
                 font=("Segoe UI", 13, "bold")).pack(side="left")
        YuvarlakDugme(ust, "Varsayılana dön", self.varsayilana_don, self.pencere.olcek, OLUK,
                      KENAR, ("Segoe UI", 9), (12, 6), 9).pack(side="right")
        self.isaretler = [ImageTk.PhotoImage(r) for r in self.isaret_resimleri()]
        tablo = tk.Frame(panel, bg=ZEMIN)
        tablo.pack(fill="both", expand=True, padx=(18, 14), pady=(0, 14))
        tablo.columnconfigure(1, weight=1)

        # (yazı, ayar adı, en az, en çok, birim, açma kutusunun ayarı)
        satirlar = [
            ("Parlaklık", "parlaklik", 0, 200, "%", None),
            ("Kontrast", "kontrast", 0, 200, "%", None),
            ("Doygunluk", "doygunluk", 0, 300, "%", None),
            ("Renk tonu", "ton", 0, 360, "°", None),
            ("Gri ton", "gri", 0, 100, "%", None),
            ("Sepya", "sepya", 0, 100, "%", None),
            ("Renkleri ters çevir", "ters", 0, 100, "%", None),
            ("Eşikleme", "esik", 0, 255, "", "esik_acik"),
            ("Keskinlik", "keskin", 1, 20, "", "keskin_acik"),
            ("Kenar algılama", "kenar", 1, 5, "", "kenar_acik"),
            ("ASCII gradyanı", "gradyan", tuple(GRADYANLAR)),
            ("Boşluk yoğunluğu", "bosluk", 0, 10, "", None),
            ("Kalite iyileştirme", "kalite", KALITELER),
            ("Şeffaf çerçeve", "cerceve", 0, 200, "px", None),
        ]
        for i, (yazi, ad, *gerisi) in enumerate(satirlar):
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
                                  fill="white", width=n // 2, joint="curve")
        return bos, dolu.resize((n, n), Image.BOX)

    def etiket(self, ust, yazi):
        return tk.Label(ust, text=yazi, bg=ZEMIN, fg=YAZI, font=("Segoe UI", 10))

    def acilir_liste(self, ust, degisken, secenekler):
        kutu = tk.Canvas(ust, width=10, height=self.pencere.px(30), bg=ZEMIN,
                         highlightthickness=0, cursor="hand2")
        menu = tk.Menu(kutu, tearoff=False, bg=OLUK, fg=YAZI, activebackground=VURGU,
                       activeforeground="white", selectcolor=YAZI, bd=0, font=("Segoe UI", 10))
        for secenek in secenekler:
            menu.add_radiobutton(label=secenek, variable=degisken, value=secenek,
                                 command=self.yenile_gecikmeli)

        def ciz(*_, kenar=KENAR):
            en, boy = kutu.winfo_width(), kutu.winfo_height()
            kutu.delete("all")
            zemin_koy(kutu, en, boy, self.pencere.px(8), OLUK, kenar)
            kutu.create_text(self.pencere.px(10), boy // 2, text=degisken.get(), anchor="w",
                             fill=YAZI, font=("Segoe UI", 10))
            kutu.create_text(en - self.pencere.px(14), boy // 2, text="▾", fill=SOLUK,
                             font=("Segoe UI", 10))

        degisken.trace_add("write", ciz)
        kutu.bind("<Configure>", ciz)
        kutu.bind("<Enter>", lambda _: ciz(kenar=VURGU))
        kutu.bind("<Leave>", ciz)
        kutu.bind("<Button-1>", lambda _: menu.tk_popup(kutu.winfo_rootx(), kutu.winfo_rooty()
                                                        + kutu.winfo_height()))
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

    def durum_yaz(self, metin):
        self.durum.configure(text=metin)

    # --- resim alma ---

    def ustunde(self, olay):
        self.alani_ciz(VURGU)
        return COPY

    def ayrildi(self, olay=None):
        self.alani_ciz(KENAR)

    def birakildi(self, olay):
        self.ayrildi()
        dosyalar = self.kok.tk.splitlist(olay.data)
        if dosyalar:
            # Explorer'ı bekletmemek için olay bittikten sonra aç
            self.kok.after_idle(self.ac, dosyalar[0])
        return COPY

    def sec(self):
        yol = filedialog.askopenfilename(
            parent=self.kok, title="Resim seç",
            filetypes=[("Resimler", UZANTILAR), ("Tüm dosyalar", "*.*")])
        if yol:
            self.ac(yol)

    def ac(self, yol):
        try:
            with Image.open(yol) as resim:
                resim.load()
        except Exception:
            messagebox.showerror("Açılamadı", f"Bu dosya resim olarak açılamadı:\n{yol}",
                                 parent=self.kok)
            return
        self.yol = os.path.abspath(yol)
        self.dugme.configure(state="disabled")
        self.yenile()

    # --- önizleme ---

    def alani_ciz(self, kenar=None):
        self.alan_kenari = kenar or self.alan_kenari
        zemin_koy(self.alan, self.alan.winfo_width(), self.alan.winfo_height(),
                  self.pencere.px(14), PANEL, self.alan_kenari)

    def boyut_degisti(self, olay=None):
        self.alani_ciz()
        if self.yol:
            self.yenile_gecikmeli()
        else:
            self.karsilama()

    def karsilama(self):
        self.alan.delete("icerik")
        x, y = self.alan.winfo_width() // 2, self.alan.winfo_height() // 2
        self.alan.create_text(x, y - 18, text="Resmi buraya sürükleyip bırak", fill=YAZI,
                              font=("Segoe UI", 18, "bold"), tags="icerik")
        self.alan.create_text(x, y + 22, text="ya da seçmek için tıkla", fill=SOLUK,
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
        self.is_no += 1
        self.durum_yaz("Çevriliyor...")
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
        kare_bilgi = f", {len(kareler)} kare" if len(kareler) > 1 else ""
        self.durum_yaz(f"{os.path.basename(self.yol)}  ({boyut[0]}x{boyut[1]} piksel{kare_bilgi})"
                       "\nBaşka resim için sürükle ya da tıkla.")

    def oynat(self, sira):
        foto, sure = self.kareler[sira]
        self.alan.delete("icerik")
        self.alan.create_image(self.alan.winfo_width() // 2, self.alan.winfo_height() // 2,
                               image=foto, tags="icerik")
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
            parent=self.kok, title="Kaydet", initialdir=klasor,
            initialfile=os.path.splitext(dosya)[0] + "_ascii" + uzanti,
            defaultextension=uzanti, filetypes=[(uzanti[1:].upper(), "*" + uzanti)])
        if not hedef:
            return
        if not hedef.lower().endswith(uzanti):
            hedef += uzanti
            if os.path.exists(hedef) and not messagebox.askyesno(
                    "Üzerine yaz", f"{os.path.basename(hedef)} zaten var. Üzerine yazılsın mı?",
                    parent=self.kok):
                return
        self.kaydediyor = True
        self.dugme.configure(state="disabled")
        self.durum_yaz("Kaydediliyor...")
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
                self.durum_yaz(f"Kaydedildi: {veri}")
            else:
                self.durum_yaz("Kaydedilemedi.")
                self.kok.after_idle(lambda: messagebox.showerror("Kaydedilemedi", veri,
                                                                parent=self.kok))
        elif no == self.is_no:
            if tur == "onizleme":
                self.goster(veri, boyut)
            else:
                self.durum_yaz(f"Çevrilemedi: {veri}")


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
