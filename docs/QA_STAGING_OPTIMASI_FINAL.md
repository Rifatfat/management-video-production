# Hasil staging optimasi • 22 Desember 2026

Staging aplikasi commit 733fbef (branch staging). Preview Vercel 8c98uh28g berstatus READY. Main tetap 00bd073. Tidak ada rilis produksi. Tautan uji baru berlaku tujuh hari, diverifikasi membuka login aplikasi tanpa akun Vercel. URL polos tetap HTTP 302 ke Vercel. Rahasia tautan hanya disimpan terenkripsi di laptop dan dibagikan kepada pemilik melalui chat.

## Perubahan

- Gooey tetap dua lapis dengan kurva, durasi dan bentuk yang sama. Navigasi dimulai segera, animasi dilanjutkan di tujuan.
- Daftar Project dan Rekap maksimal 50 item per halaman. Tombol tambahan hanya muncul saat jumlah melebihi batas. Filter dipertahankan. Total uang dan PDF mencakup seluruh hasil.
- Inter disajikan dari CDN website, dengan font yang sama dalam format WOFF2 dan lisensi OFL disertakan. Tidak ada permintaan Google Fonts pada putaran akhir.
- WebP wallpaper tetap identik secara piksel. Kalender memakai ulang agenda untuk preview serta mengurangi whitespace.
- Koneksi Django WSGI ke pooler dapat digunakan ulang selama 30 detik dengan pemeriksaan kesehatan. Tidak memakai cache data lintas pengguna.
- Opt-in View Transition dipasang inline di head agar tersedia sebelum halaman ditampilkan, sesuai [panduan Chrome](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/consistent-cross-document-transitions).
- Klik isi input date/month membuka pemilih native pada browser yang mendukung.

## Bukti browser staging

Chrome headless Windows, HP 390×844 dan laptop 1366×768. Versi lama dan baru memakai database staging yang sama dan satu akun QA sementara terpisah. Pengujian HTTP biasa secara berurutan, tanpa load test ke Vercel. Tidak ada form bisnis yang disimpan. Project user yang sedang diuji tetap utuh. Akun QA dan audit bootstrap-nya dibersihkan sesudah logout.

| Pengamatan | Sebelum | Sesudah final |
|---|---:|---:|
| Ketuk ke mulai navigasi Project | 573 ms | 2 ms |
| Ketuk ke mulai navigasi Kalender | 580 ms | 1 ms |
| Ketuk ke mulai navigasi Beranda | 581 ms | 1 ms |
| Transfer awal login | 463 KiB | 305 KiB |
| Permintaan font eksternal | Ada | Tidak |
| Error transisi pada tiga perpindahan | Ada | Tidak teramati |
| Klik kotak tanggal memanggil picker | 0 | 1 |
| Overflow horizontal HP/laptop | 0 | 0 |

Login awal versi lama selesai load 2842 ms, versi final 3736 ms. Sampel tunggal ini tidak membuktikan seluruh halaman cloud lebih cepat. Time to first byte login berbeda 1149 vs 1408 ms. Beranda setelah login 845 vs 1100 ms. Kalender setelah klik 280 vs 523 ms, ditambah jeda sebelum request masing-masing 580 vs 1 ms. Tiga perpindahan final membuka halaman dengan respons 200. Rekap, Backup dan Pekerja juga 200. Unduhan PDF 200 dengan header application/pdf dan awalan %PDF-. Kalender desktop 187 vs 197 ms. Keterlambatan jaringan, fungsi yang baru aktif dan kondisi Preview tetap memengaruhi waktu. Jangan membandingkan hasil ini sebagai kapasitas cloud.

Bukti di output/playwright/optimization/cloud-compare.log dan cloud-final.log serta staging-*.jpg. Putaran perantara yang tautannya masuk ke halaman Vercel dibuang dari perbandingan.

## Simulasi serentak lokal

Dua versi dijalankan berurutan pada laptop yang sama, masing-masing PostgreSQL 17.12 Docker terpisah dan 24 project sintetis. Masing-masing 432 request, 864 total, seluruhnya HTTP 200. Django Client multithread tidak mengukur jaringan maupun autoscaling Vercel.

| Sesi | P95 sebelum (ms) | P95 sesudah (ms) |
|---:|---:|---:|
| 1 | 137 | 74 |
| 5 | 770 | 838 |
| 10 | 2151 | 1248 |
| 20 | 5553 | 2612 |

Pada 20 sesi p95 Kalender turun 5822 menjadi 2665 ms. Median keseluruhan naik 873 ke 937 ms. Pada 5 sesi p95 belum membaik. Laptop tidak sepenuhnya bebas proses lain sehingga angka indikatif, bukan SLA atau jaminan kapasitas produksi.

## Pertumbuhan data lokal, 240 project

| HTML sebelum kompresi | Sebelum | Sesudah |
|---|---:|---:|
| Project | 105003 byte | 28423 byte |
| Rekap | 271043 byte | 63929 byte |
| Kalender | 954202 byte | 463897 byte |

PDF sama-sama 85536 byte. Backend Rekap masih menghitung seluruh hasil untuk total dan ekspor, meskipun HTML dibatasi 50 baris. Kalender padat tetap bertumbuh dengan data. Ini batas yang perlu dipantau pada pemakaian nyata.

## Pengujian regresi

51/51 lulus dalam 57,980 detik. Dua tes baru menguji 51 item, halaman pertama 50 dan kedua 1, total fee Rp51.000 pada kedua halaman serta PDF berisi item awal dan akhir sekaligus. Filter URL diuji tetap tersimpan. Perubahan terakhir sesudah suite hanya memindahkan opt-in CSS ke head, kemudian diuji di Preview akhir tanpa error transisi yang sebelumnya muncul.

Belum diuji pada Safari atau HP fisik dan belum dilakukan load test cloud. Tidak ada alasan untuk menjanjikan nol lag. User dapat melanjutkan uji penerimaan di staging baru dengan akun yang sama.
