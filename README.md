# Haber Video Uretici

Bu uygulama PyQt5 ile hazirlanmis masaustu bir aracidir. RSS kaynaklarindan haberleri ceker, yerel kurallarla haber metni uretir, Pillow ile 1080x1920 tasarim olusturur ve moviepy ile 5 saniyelik dikey video yazar.

## Ozellikler

- PyQt5 tabanli koyu tema arayuz
- 12 farkli Turk haber RSS kaynagi
- Son 48 saatin haberlerini listeleme
- Gemini gerektirmeyen yerel AI benzeri metin uretimi
- Pillow ile Shorts formati tasarimi
- ImageMagick gerektirmeyen kayan watermark
- `settings.json` ile kanal ve tema ayarlarini saklama
- FFmpeg kontrolu ve output klasorunu acma

## Kurulum

1. Sanal ortam olusturun:

```powershell
python -m venv .venv
```

2. Ortami acin:

```powershell
.\.venv\Scripts\Activate.ps1
```

3. Paketleri kurun:

```powershell
pip install -r requirements.txt
```

4. FFmpeg kurun veya `ffmpeg.exe` dosyasini proje klasorune koyun.

5. Uygulamayi baslatin:

```powershell
.\.venv\Scripts\python main.py
```

## Kullanım

1. Kanal adi ve handle girin.
2. Haber kaynagini secin.
3. `HABERLERI CEK` butonuna basin.
4. Listeden haberleri isaretleyin.
5. Tema secin.
6. `VIDEO URET` butonuna basin.

Uygulama tamamen yerel modda calisir. API key girmeniz gerekmez.

## Fontlar

Uygulama `fonts/bold.ttf` ve `fonts/regular.ttf` dosyalarini bulamazsa once otomatik indirmeyi dener. Bu basarisiz olursa sistem fontlarindan birini kopyalamaya calisir.

Font yine hazirlanamazsa su hata gorunur:

```text
fonts/bold.ttf bulunamadi. Lutfen fonts klasorune font ekleyin.
```

## FFmpeg

FFmpeg bulunamazsa uygulama uyari verir. Program acilir ama video uretimi basarisiz olabilir.

## EXE Paketleme

Uygulama sorunsuz calisiyorsa:

```powershell
pyinstaller --noconfirm --onefile --windowed --name HaberVideoUretici main.py
```

Olusan dosya:

```text
dist/HaberVideoUretici.exe
```

Ozel font kullaniyorsaniz `fonts/` klasorunu da yanina tasiyin.
