# QA performa staging • 20 Desember 2026

**Rekomendasi — tunda produksi.** Prioritaskan jeda navigasi HP, Kalender padat, dan waktu buka pertama. Tidak ada perubahan kode aplikasi atau deploy selama pemeriksaan.

## Pengukuran langsung

Preview Vercel b2os1kqfm, branch staging aplikasi 7cd8039, Supabase Singapura. Data simulasi berisi 24 project aktif, 24 pekerja-project (satu pekerja yang sama), 24 kegiatan terkonsentrasi di lima hari dan 24 deadline. Dua akun sementara. Playwright mengendalikan Chrome headless di Windows. Lebar 1366×768 dan 390×844 untuk admin, 360×800 untuk pekerja, tanpa simulasi CPU atau jaringan seluler. Ini emulasi viewport, belum mewakili perangkat fisik, Safari atau semua pengguna. Proteksi Vercel aktif dengan akses otomatis selama tes.

Waktu dalam milidetik sejak awal navigasi sampai load. Satu observasi per sel pada putaran visual. Load mencakup aset, bukan waktu sampai seluruh animasi selesai. Angka ini tidak mencakup waktu tunggu sebelum navigasi.

| Halaman | Laptop | HP admin | HP pekerja |
|---|---:|---:|---:|
| Login, cache browser kosong | 7256 | 9696 | 7785 |
| Beranda | 2502 | 3467 | 664 |
| Project | 927 | 551 | — |
| Kalender | 1226 | 1022 | 981 |
| Rekap | 1130 | 1353 | — |
| Buat project | 1224 | 1376 | — |
| Detail | 865 | 1487 | 2263 |
| Pekerja | 1000 | 1880 | — |
| Backup | 4277 | 3574 | — |
| Riwayat | — | — | 323 |

Median 20 navigasi setelah masuk adalah 1225 ms dengan median waktu ke byte pertama 358 ms. Rentang waktu ke byte pertama saat memuat halaman login 1346–4471 ms pada putaran visual. Pengukuran tambahan mencatat durasi permintaan HTML login 6209 ms dan wallpaper 2541 ms. Aset bisa dimuat paralel. Wallpaper 467.335 byte mendominasi transfer awal sekitar 463 KiB. Kompres WebP/AVIF dan ukur ulang dengan waterfall dan log server untuk memisahkan jaringan, proteksi Preview, waktu mulai fungsi dan respons aplikasi. Halaman login bisa terlihat sebelum load selesai. Sampel belum cukup untuk menilai p95 cloud.

## Temuan yang bisa direproduksi

1. **Jeda HP sebelum permintaan.** Ketuk Project, Kalender, lalu Beranda di Chrome 390 px. Dari event click sampai timeOrigin halaman baru terukur 577, 578, 577 ms. Dengan prefers-reduced-motion masing-masing 1 ms. accounts/static/accounts/studio.js baris 119–153 menunggu dua animasi 500 ms dengan jeda hingga 55 ms. Chrome melaporkan ViewTransition opt-in disabled pada ketiga perpindahan normal dan tidak pada ketiga perpindahan reduced motion. Enam pesan serupa juga muncul pada putaran visual. Tujuan tetap terbuka. Usulan untuk ditinjau pengguna adalah memulai navigasi tanpa menunggu animasi, mempertahankan tampilan Gooey. Belum diubah.
2. **Kalender.** Pada 24 project, HTML sebelum kompresi 121.718 byte dibanding Project 17.671 byte. Pada 240 project di Docker mencapai 1.083.458 byte. Jumlah kueri Kalender tetap 5 pada profil admin. Template default memuat agenda, grid bulan serta isi pratinjau secara bersamaan. Dengan data uji tinggi halaman 7.718 px di HP admin dan 8.315 px di HP pekerja. Pisahkan pemuatan tampilan, batasi baris per hari dan ukur kembali. Belum ada profil CPU yang mengisolasi biaya setiap komponen.
3. **Keterbacaan.** Tidak ada overflow horizontal halaman pada 23 pengamatan. Menu Lainnya bisa dibuka dan ditutup. Tautan kembali di Backup lebih pendek dari 33 px. Angka uang sementara pada Beranda bisa berbeda dari total ketika animasi masih berjalan. Setelah selesai total benar Rp28.800.000 untuk 24 project. Pertimbangkan menampilkan nominal final langsung. Tidak ada bukti nilai tersimpan berubah.
4. **Pertumbuhan daftar.** HTML Project bertambah dari 17.671 ke 104.773 byte dan Rekap dari 35.317 ke 270.813 byte. Pertimbangkan pagination daftar dengan agregat tetap mengikuti seluruh filter.

## Simulasi serentak terisolasi

[Vercel membatasi load test pada Enterprise dengan izin sebelumnya](https://vercel.com/docs/production-checklist). Pengujian berikut memakai Docker, PostgreSQL 17.12, Django Client multithread, kode staging dan jalur pengaturan Vercel, tanpa lalu lintas uji beban ke cloud. Dua akun dengan sesi berbeda per klien, bergantian admin dan pekerja. Setiap sesi mengakses Beranda, Project, Kalender, Rekap (pekerja kembali ke Beranda), diulang tiga kali. Barrier sebelum setiap putaran, tanpa jeda berpikir. Beban baca serentak dalam satu proses Python, tidak mencakup login, penulisan, jaringan publik atau autoscaling Vercel. Profil 240 project terpisah dari uji serentak. P95 memakai peringkat terdekat ke atas.

| Sesi | Request per putaran uji | Median putaran 1 / 2 (ms) | P95 putaran 1 / 2 (ms) |
|---:|---:|---:|---:|
| 1 | 12 | 35 / 40 | 64 / 77 |
| 5 | 60 | 408 / 265 | 1379 / 1197 |
| 10 | 120 | 472 / 513 | 2334 / 2010 |
| 20 | 240 | 1208 / 1636 | 7109 / 7002 |

864/864 respons HTTP 200. Pada 20 sesi putaran kedua, p95 per halaman Kalender 7129 ms, Beranda 3067 ms, Rekap 2092 ms, Project 1501 ms. Angka ini menunjukkan prioritas optimasi lokal. Kapasitas serentak aktual Vercel belum diukur.

## Bukti dan penutupan

Bukti lokal di output/playwright/staging-perf mencakup run.log, timing.log, screenshot dan skrip pengujian. Seluruh data simulasi staging dibersihkan. Akhir pengujian tersisa satu akun dan nol project seperti awal. Akses otomatis Vercel telah dicabut dan proteksi tetap aktif. Header akses sementara digunakan pada konteks browser yang juga meminta CSS Google Fonts, sehingga ada kemungkinan header terkirim ke layanan font. Untuk uji berikutnya batasi header hanya ke origin Preview. Tidak ada kredensial dalam laporan.
