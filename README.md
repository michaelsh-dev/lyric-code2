# Lyrics-as-Code · "Miss You" (VS Code 3D kinetic typography)

Video vertikal 9:16 (1080x1920, 30fps) – lirik diubah jadi kode TypeScript yang diketik di editor VS Code 3D.

## Struktur
```
render.py              <- skrip utama (semua pengaturan visual ada di blok "PENGATURAN" paling atas)
lyrics.json            <- lirik jadi kode + waktu ketik tiap huruf  (INI yang paling sering diedit)
tools/make_lyrics.py   <- pembuat lyrics.json (onset tiap suku kata hasil analisis vokal ada di sini)
tools/separate_vocals.py <- memisahkan vokal dari musik (opsional, untuk menganalisis timing lagu lain)
audio/                 <- lagu (mp3)
fonts/                 <- JetBrains Mono (OFL)
output/                <- hasil render (sudah ada miss_you_vscode_kinetic.mp4)
```

## Cara menjalankan ulang (langkah demi langkah)
1. Install **Python 3.9+** dan **ffmpeg** (cek: `python --version` dan `ffmpeg -version`).
   - Windows: `winget install Gyan.FFmpeg` | Mac: `brew install ffmpeg` | Linux: `sudo apt install ffmpeg`
2. Buka terminal di folder proyek ini (yang ada `render.py`), lalu:
   ```bash
   pip install -r requirements.txt
   ```
3. (Opsional, kalau habis edit timing/kode di `tools/make_lyrics.py`)
   ```bash
   python tools/make_lyrics.py        # menimpa lyrics.json
   ```
4. Cek cepat dulu tanpa render penuh (hasil PNG ada di folder output/):
   ```bash
   python render.py --png 4 9.5 14 31 36 41
   ```
5. Render penuh + audio (sekitar 5-8 menit):
   ```bash
   python render.py
   ```
   Hasil: `output/miss_you_vscode_kinetic.mp4`
   (Windows kalau `python` tidak dikenali, pakai `py render.py`.)

Render sebagian: `python render.py --frames 0 300 --out output/part1.mp4 --no-audio`

## Geser timing tanpa ribet
- Semua ketikan terasa **terlalu cepat / terlalu awal** dibanding vokal? Di `render.py` ubah
  `TYPE_OFFSET` (mis. `0.15` = semua ketikan telat 0.15 detik, `-0.15` = lebih awal). Tidak perlu generate ulang.
- Satu baris saja yang meleset? Ubah onset baris itu di `tools/make_lyrics.py`
  (`spread(awal, akhir, jumlah_suku_kata)`), jalankan langkah 3, lalu render.
- Ketikan terasa kurang mengalir / terlalu mengalir? `SYL_FILL` (0.5 = lebih cepat, 0.95 = lebih pelan)
  dan `HOLD` (lama nada terakhir ditahan) di `tools/make_lyrics.py`.

## Cara edit
1. **Ganti/benerin timing** -> buka `tools/make_lyrics.py`, ubah angka onset suku kata di `LYRICS`
   (mis. `spread(3.29, 5.47, 5)` = 5 suku kata dari detik 3.29 sampai 5.47), lalu:
   `python tools/make_lyrics.py` (menimpa lyrics.json) dan render ulang.
   Atau edit langsung `times` (detik muncul tiap huruf) di `lyrics.json`.
2. **Ganti kode untuk satu lirik** -> ubah token di `LYRICS`: `K("teks", "warna", suku_awal, suku_akhir)`.
   Warna: comment, keyword, func, var, green, amber, punct.
   Token tanpa suku kata (mis. `K("(", "amber")`) = tanda baca, otomatis diketik cepat setelah token sebelumnya.
   Opsi: `sug=[...]` popup autocomplete, `squig=True` garis merah bergelombang.
3. **Tampilan** -> blok PENGATURAN di `render.py`:
   `FS/LH` ukuran font, `COLORS` warna syntax, `CHAR_FADE` kehalusan ketikan,
   `CAM_FOLLOW` kelembutan gerak kamera, `T_TERM`/`CAM_FINAL` waktu terminal & kamera mundur,
   `FLASH_AT` hentakan besar. Gerak kamera (yaw/pitch/roll/zoom) ada di fungsi `camera()`.
4. **Lagu lain** -> ganti file di `audio/`, ubah `AUDIO`, `DUR`, `BPM`, `PH` di render.py, lalu buat timing baru.

## Catatan timing
Tempo lagu 105 BPM. Timing diambil dari **stem vokal** (vokal dipisahkan dari musik dengan MDX-Net, lalu
dianalisis: pitch tracking + envelope energi). Tiap suku kata dipetakan ke awal nadanya, dan huruf-huruf
token kode diketik saat suku kata itu dinyanyikan. Nada yang ditahan = huruf mengalir pelan.
Ini bukan forced-alignment otomatis per kata (model bicara gagal pada suara menyanyi), jadi beberapa onset
suku kata di baris panjang masih estimasi. Kalau ada yang meleset, geser angka onset-nya di
`tools/make_lyrics.py` (daftar `[detik, detik, ...]` per baris) lalu render ulang.
