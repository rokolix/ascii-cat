# ASCII Çevirici

Resimleri ve hareketli GIF'leri renkli ASCII sanatına çeviren küçük bir Windows programı.

## İndir

**[ASCII-Cevirici.exe](../../releases/latest/download/ASCII-Cevirici.exe)** dosyasını indirip çift tıkla. Kurulum gerekmez. 64-bit Windows 10 veya 11 ister.

Program imzasız olduğu için Windows "Bilgisayarınızı korudu" uyarısı gösterebilir. "Ek bilgi" → "Yine de çalıştır" ile açılır.

## Kullanım

1. Resmi pencereye sürükleyip bırak ya da resim alanına tıklayıp seç.
2. **Detay** ile harf sayısını ayarla. Sayıyı kutuya elle de yazabilirsin.
3. Parlaklık, kontrast, kenar algılama gibi ek ayarlar için soldaki **MORE SETTINGS** şeridine tıkla.
4. **Kaydet**'e bas. GIF'ler hareketli GIF, diğer resimler PNG olarak kaydedilir.

PNG, JPG, GIF, BMP, WEBP ve TIFF açar.

## Kaynak koddan çalıştırma

Windows ve Python 3 gerekir.

```
pip install pillow tkinterdnd2
python ascii_program.py
```

Exe oluşturmak için:

```
pip install pyinstaller
pyinstaller --onefile --windowed --name "ASCII-Cevirici" --collect-all tkinterdnd2 ascii_program.py
```
