# Optimasi lokal • 22 Desember 2026

Kode belum diunggah atau dideploy. Preview yang dipakai pengguna tetap versi sebelumnya.

## Perubahan dan pembuktian

- Wallpaper PNG 467.035 byte menjadi WebP lossless 221.358 byte, turun 52,6%. PIL ImageChops memastikan seluruh piksel RGB sama.
- Navigasi HP mulai langsung dan menyimpan posisi kapsul untuk animasi di halaman tujuan. Dua bentuk, filter SVG, durasi 500 ms, delay 55 ms serta kurva tetap dipakai. Waktu click ke timeOrigin dokumen baru di Chrome lokal 2–9 ms, sebelumnya staging 577–578 ms. Perbandingan hanya membuktikan hilangnya tunggu animasi, bukan kecepatan jaringan cloud. Dua shape ditemukan saat animasi dan nol sesudah selesai.
- Klik isi input date/month memanggil showPicker bawaan. Browser tanpa dukungan tetap memakai perilaku native. Klik kiri kotak tanggal diuji di Chrome dan popup kalender terlihat. Screenshot output/playwright/optimization/390-date.jpg.
- Kalender memadatkan whitespace, memakai cache render terbatas satu request, serta membangun preview default dengan menyalin agenda yang sudah dirender. Mode bulan eksplisit tetap memiliki template preview lengkap. Catatan dipasang dengan textContent. Tidak ada cache data antar pengguna atau request.
- HTML Kalender pada 24 project turun 121.718 menjadi 66.194 byte (45,6%), jumlah query tetap 5. Tidak ada agenda yang dipaginasi, dipotong atau dihapus.
- UI 390×844 dan 1366×768 tidak memiliki overflow horizontal di browser lokal dengan HTML yang dihasilkan Django. Bukti screenshot ada di output/playwright/optimization. Perangkat fisik dan pengujian cloud versi baru belum dilakukan.

## Pengujian backend dan beban

Suite regresi final lulus 49/49 dalam 74,885 detik pada PostgreSQL 17.12 Docker, termasuk izin pekerja, Rekap/PDF konsisten, integritas dan backup. Sintaks kedua JavaScript lulus node --check.

Perbandingan berikut menggunakan skenario benchmark lama, data 24 project dan sesi per role, masing-masing 12 permintaan per sesi. Putaran final tidak berjalan bersamaan dengan suite backend. Chrome lokal berjalan singkat selama bagian benchmark sehingga hasil waktu tetap indikatif dan belum merupakan benchmark lingkungan terkontrol. Laptop, tanggal, jaringan cloud serta kondisi runtime berbeda dari laporan awal.

| Sesi | P95 lama putaran 2 (ms) | P95 final (ms) |
|---:|---:|---:|
| 1 | 77 | 309 |
| 5 | 1197 | 559 |
| 10 | 2010 | 3004 |
| 20 | 7002 | 4276 |

432/432 respons HTTP 200 pada putaran final. Pada 20 sesi p95 Kalender 4341 ms, Beranda 2783 ms, Rekap 3014 ms dan Project 1313 ms. Hasil 1 dan 10 sesi belum membaik secara konsisten. Jangan menyatakan semua lag selesai berdasarkan sampel ini.

## Batas dan pekerjaan tersisa

Pagination Project/Rekap belum diterapkan agar tidak mengubah tampilan daftar yang disetujui. Daftar panjang tetap tumbuh seiring data. Waktu buka awal cloud, font eksternal, koneksi database dan View Transition lintas dokumen perlu diperiksa lagi di Preview versi baru. Pengujian ini tidak mengubah atau menghapus data user staging, tidak mereset password dan tidak deploy produksi.
