# IPTV Indonesia — Playlist FTA Publik

Playlist M3U saluran TV Indonesia yang **free-to-air / publik resmi**, digabung dari
sumber publik, didedup, dikelompokkan (Nasional, Berita, Olahraga, Religi & Edukasi,
TVRI Daerah, Daerah & Lokal), dan divalidasi stream HLS-nya sebelum diterbitkan.

**102 channel hidup** pada validasi terakhir (22 Desember 2026). Detail di [REPORT.md](REPORT.md).

## URL playlist (raw)

```text
https://raw.githubusercontent.com/adhais23/iptv-indonesia/main/playlist.m3u
```

Salin URL di atas ke aplikasi IPTV player pilihanmu.

## Cara pakai

### VLC (PC / Android / iOS)
1. Buka VLC → menu **Media → Open Network Stream** (atau ikon jaringan di Android).
2. Tempel URL playlist di atas → **Play**.
3. Daftar channel muncul di panel playlist (ikon daftar).

### TiviMate (Android TV / Fire TV)
1. **Add playlist → M3U playlist → Enter URL**.
2. Tempel URL playlist → **Next** → beri nama, misalnya `Indonesia FTA`.
3. Channel tampil berkelompok sesuai kategori.

### Televizo (Android / Android TV)
1. **Create playlist → Add M3U URL** (ikon + di layar utama).
2. Tempel URL playlist → simpan.
3. Channel tampil berkelompok; aktifkan auto-update playlist bila tersedia.

Player lain yang mendukung M3U URL (OTT Navigator, IPTV Smarters, Kodi PVR IPTV
Simple Client) juga bisa memakai URL yang sama.

## Isi & batasan

- Termasuk: TVRI Nasional/World/Sport + TVRI daerah, Trans TV & Trans7 (stream publik
  domain resmi Transmedia), Metro TV, CNN Indonesia, CNBC Indonesia, BTV, Nusantara TV,
  Magna Channel, DAAI TV, dan puluhan TV daerah/lokal serta religi.
- **Tidak termasuk**: RCTI, MNCTV, GTV, iNews, SCTV, Indosiar, Moji, ANTV, MDTV, dan
  saluran komersial terkunci lain. Stream resmi mereka hanya ada di aplikasi
  berbayar/login (RCTI+, Vidio, dll); playlist ini tidak memuat restream tidak resmi,
  tidak membypass DRM/paywall/login/geo-block, dan tidak mengekstrak ClearKey/token.
- Ketersediaan stream bergantung server resmi masing-masing stasiun dan bisa berubah.

## Sumber & atribusi

- [nonton2020dirumah-gif/indoiptv](https://github.com/nonton2020dirumah-gif/indoiptv) — kurasi FTA publik Indonesia.
- [iptv-org/iptv](https://github.com/iptv-org/iptv) — playlist publik per negara (`countries/id.m3u`).
- Metode validasi diadaptasi dari
  [aditamaput/aptron-iptv-engine](https://github.com/aditamaput/aptron-iptv-engine)
  (reachability + cek manifest HLS); pengelompokan kategori terinspirasi struktur
  [dhasap/dhanytv](https://github.com/dhasap/dhanytv) (tanpa varian DASH/DRM-nya).

Repo ini hanya berisi tautan ke stream publik milik penyiar masing-masing; tidak ada
video yang di-host di sini. Hak siar tetap milik stasiun TV terkait. Gunakan hanya
stream yang memang berhak kamu akses.

## Regenerasi

```bash
python3 generate.py   # ambil sumber, filter domain resmi, dedup, validasi HLS
```

Hasil ditulis ke `~/workspace/your_files/iptv-indonesia-lengkap.m3u` dan laporan ke
`REPORT.md`. Salin hasilnya ke `playlist.m3u` untuk diterbitkan.
