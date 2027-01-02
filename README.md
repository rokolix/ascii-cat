<div align="center">

<img src="images/logo.png" width="160" alt="ASCII-Cat logo">

# ASCII-Cat

Turn images and GIFs into colored ASCII art

[English](#english) | [Türkçe](#türkçe)

<a href="https://github.com/rokolix/ascii-cat/releases/latest/download/ASCII-Cat.exe"><img src="images/download.png" height="44" alt="Download for Windows"></a>

<img src="images/demo.gif" width="420" alt="ASCII-Cat turning an animated cat into ASCII art">

</div>

## English

A small Windows program that turns images and animated GIFs into colored ASCII art.

### Download

Download **[ASCII-Cat.exe](../../releases/latest/download/ASCII-Cat.exe)** and double-click it. No installation needed. Requires 64-bit Windows 10 or 11.

The program is not signed, so Windows may show a "Windows protected your PC" warning. Click "More info" → "Run anyway" to open it.

### How to use

1. Drag and drop an image onto the window, click the image area to choose one, or copy an image anywhere (a web page, for example) and press **Ctrl+V**.
2. Set the number of characters with **Detail**. You can also type the number into the box.
3. Click the **MORE SETTINGS** strip on the left for brightness, contrast, edge detection and more.
4. Click **Save**. GIFs are saved as animated GIFs, other images as PNG. To save plain text instead, choose **Text file** as the file type.
5. Press **Ctrl+C** to copy the result as an image, ready to paste into a chat or another program. Animated GIFs are copied as a GIF file and stay animated.
6. Click **Copy text** to copy the art as text:
   - **Discord / WhatsApp:** ready to paste into a message. The code block marks are added for you, and it is made smaller if needed to fit Discord's 2000 character limit.
   - **Plain text:** every character you see, at full size. Each one is written twice side by side, because letters are taller than they are wide and the picture would look stretched otherwise.

Ctrl+V and Ctrl+C work without clicking the window first: having the mouse over it is enough. While the mouse is there, other programs do not receive those two shortcuts. Browsers copy only one frame of an animated GIF, so to keep it moving, save the GIF and drag it in.

Ctrl+C copies whatever is on screen: the image in the Image view, the text in a text view.

<img src="images/settings.png" width="600" alt="The window with More settings open">

### Views and zoom

Use the **Image / Discord / Plain text** switch above the picture to see how the text will look before you copy it. It updates as you change the settings. In the Discord view, the line below the picture shows how many of the 2000 characters are used and turns red if the text had to be made smaller. On a phone or in a narrow window, Discord may still wrap long lines.

Turn the **mouse wheel** over the picture to zoom from 25% to 800%. Drag to move around, and click the wheel or the percentage in the bottom right corner to go back to 100%. You can also drag the zoom bar that appears above the percentage.

### Good to know

Text has no colors, and with GIFs you get the frame shown at that moment. Plain text lines up only where all letters have the same width, such as Notepad. If it looks like a negative on a dark background, set **ASCII gradient** to **Reversed**.

Opens PNG, JPG, GIF, BMP, WEBP and TIFF.

### Theme and language

<img src="images/themes.png" alt="The four themes: Original, Blue, White and Dark">

**Right-click the cat** in the top left corner of the window to open the menu:

- **Theme:** Original, Blue, White, Dark
- **Language:** English, Türkçe

The program remembers your choices the next time you open it. Left-click the cat and see what happens.

### Updates

When it starts, the program checks this GitHub page for a newer version and asks before updating. If you say yes, it downloads the new version and restarts. Your version number is in the bottom right corner of the cat menu, and **Check for update** next to it looks for a new version whenever you want. Automatic updates work from version 1.3 on; for older versions, download the file above.

### Running from source

Requires Windows and Python 3.

```
pip install pillow tkinterdnd2
python ascii_program.py
```

To build the exe:

```
pip install pyinstaller
pyinstaller --onefile --windowed --name "ASCII-Cat" --icon ikon.ico --collect-all tkinterdnd2 ascii_program.py
```

---

## Türkçe

Resimleri ve hareketli GIF'leri renkli ASCII sanatına çeviren küçük bir Windows programı.

### İndir

**[ASCII-Cat.exe](../../releases/latest/download/ASCII-Cat.exe)** dosyasını indirip çift tıkla. Kurulum gerekmez. 64-bit Windows 10 veya 11 ister.

Program imzasız olduğu için Windows "Bilgisayarınızı korudu" uyarısı gösterebilir. "Ek bilgi" → "Yine de çalıştır" ile açılır.

### Kullanım

1. Resmi pencereye sürükleyip bırak, resim alanına tıklayıp seç ya da herhangi bir yerde (örneğin internette) bir resmi kopyalayıp **Ctrl+V**'ye bas.
2. **Detay** ile harf sayısını ayarla. Sayıyı kutuya elle de yazabilirsin.
3. Parlaklık, kontrast, kenar algılama gibi ayarlar için soldaki **EK AYARLAR** şeridine tıkla.
4. **Kaydet**'e bas. GIF'ler hareketli GIF, diğer resimler PNG olarak kaydedilir. Düz yazı olarak kaydetmek için dosya türünü **Yazı dosyası** seç.
5. Sonucu resim olarak kopyalamak için **Ctrl+C**'ye bas, sonra sohbete ya da başka bir programa yapıştır. Hareketli GIF'ler GIF dosyası olarak kopyalanır ve hareketli kalır.
6. **Yazıyı kopyala** ile sonucu yazı olarak kopyala:
   - **Discord / WhatsApp:** Mesaja yapıştırmaya hazır. Kod bloğu işaretlerini kendisi ekler, gerekirse Discord'un 2000 karakter sınırına sığacak kadar küçültür.
   - **Düz yazı:** Ekrandaki bütün karakterler, tam boyutta. Harfler enlerinden uzun olduğu için resim uzamasın diye her biri yan yana iki kez yazılır.

Ctrl+V ve Ctrl+C için önce pencereye tıklaman gerekmez, farenin pencerenin üstünde olması yeter. Fare oradayken bu iki kısayol diğer programlara gitmez. Tarayıcılar hareketli GIF'in yalnızca bir karesini kopyalar, hareketli kalması için GIF'i kaydedip pencereye sürükle.

Ctrl+C ekranda ne varsa onu kopyalar: Resim görünümünde resmi, yazı görünümünde yazıyı.

<img src="images/settings.png" width="600" alt="Ek ayarlar açıkken program penceresi">

### Görünümler ve yakınlaştırma

Yazının nasıl görüneceğini kopyalamadan önce görmek için resmin üstündeki **Resim / Discord / Düz yazı** seçicisini kullan. Ayarları değiştirdikçe önizleme de değişir. Discord görünümünde alttaki satır 2000 karakterin kaçının kullanıldığını gösterir, yazı küçültüldüyse kırmızıya döner. Telefonda ya da dar pencerede Discord uzun satırları yine de alta kaydırabilir.

Yakınlaştırmak için resmin üstünde **fare tekerleğini** çevir (%25 - %800). Sürükleyerek gezin, %100'e dönmek için tekerleğe ya da sağ alttaki orana tıkla. Oranın üstünde beliren sütunu da sürükleyebilirsin.

### Bilmen gerekenler

Yazıda renk olmaz, GIF'lerde o an görünen kare alınır. Düz yazı yalnızca bütün harflerin eşit genişlikte olduğu yerlerde düzgün durur, örneğin Not Defteri. Koyu zeminde negatif gibi görünürse **ASCII gradyanı**nı **Ters** yap.

PNG, JPG, GIF, BMP, WEBP ve TIFF açar.

### Tema ve dil

<img src="images/themes.png" alt="Dört tema: Orijinal, Blue, White ve Dark">

Program İngilizce açılır. Menüyü açmak için pencerenin sol üstündeki **kediye sağ tıkla**:

- **Tema:** Orijinal, Blue, White, Dark
- **Dil:** English, Türkçe

Program seçimlerini bir sonraki açılışta hatırlar. Kediye sol tıklarsan ne olacağını kendin gör.

### Güncelleme

Program açılırken bu GitHub sayfasında yeni sürüm var mı diye bakar, varsa güncellemeden önce sorar. Evet dersen yeni sürümü indirip yeniden başlar. Sürüm numaran kedi menüsünün sağ alt köşesinde yazar, yanındaki **Güncelleme ara** ile istediğin zaman kendin de bakabilirsin. Otomatik güncelleme 1.3 sürümünden itibaren çalışır, daha eski sürümler için yukarıdaki dosyayı indir.

### Kaynak koddan çalıştırma

Windows ve Python 3 gerekir.

```
pip install pillow tkinterdnd2
python ascii_program.py
```

Exe oluşturmak için:

```
pip install pyinstaller
pyinstaller --onefile --windowed --name "ASCII-Cat" --icon ikon.ico --collect-all tkinterdnd2 ascii_program.py
```
