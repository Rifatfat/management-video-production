# Rencana implementasi MVP

Stack inti disetujui pengguna pada 14 November 2026. [PRD v1.0](PRD.md) menjadi baseline, [paket desain](UIUX_HANDOFF.md) menjadi acuan layar, dan [acceptance criteria](ACCEPTANCE.md) menjadi acuan verifikasi.

| Bagian | Keputusan dan default implementasi |
|---|---|
| Aplikasi | Satu aplikasi Django 5.2 LTS dengan Django Templates, CSS, dan JavaScript. Gunakan Python 3.12 dengan patch yang didukung untuk development awal karena seri ini tersedia di mesin. Tetapkan patch dependensi saat setup. [Versi Django](https://www.djangoproject.com/download/), [kompatibilitas Python](https://docs.djangoproject.com/en/5.2/faq/install/#what-python-version-can-i-use-with-django). |
| Database | PostgreSQL 17 dengan Psycopg 3. Gunakan major yang sama untuk development, pengujian, dan produksi. Siapkan database lokal terpisah dengan data fiktif. Tes transaksi dan dua admin memakai PostgreSQL agar perilaku kunci baris ikut diuji. [Dukungan Django](https://docs.djangoproject.com/en/5.2/ref/databases/#postgresql-notes) · [Siklus dukungan PostgreSQL](https://www.postgresql.org/support/versioning/) |
| Login | Email unik, hashing, dan sesi Django. Siapkan tiga admin setara melalui perintah bootstrap interaktif sebelum rilis. Tampilkan password sementara sekali saat buat/reset pekerja. Wajib ganti sebelum membuka data bisnis. Reset dan nonaktif menghentikan akses sesi lama. [Auth Django](https://docs.djangoproject.com/en/5.2/topics/auth/default/). |
| Form project | Nama wajib. Tanggal masuk terisi hari ini dalam WIB dan bisa diedit. Brief, Drive, serta tanggal mulai/deadline dapat dilengkapi kemudian. Project tanpa tim berlabel **Belum ditugaskan**. Fee wajib pada tiap penugasan. |
| Kalender | Agenda sebagai tampilan awal HP dan Bulan di PC. Kegiatan memakai WIB sebagai default dan bisa memilih WITA/WIT. Beranda menunjukkan jadwal dan deadline terdekat serta pekerjaan aktif yang lewat deadline. |
| Rekap | Layout mengikuti sampel desain. Rekap layar dan PDF mengambil baris dan total dari perhitungan server yang sama. WeasyPrint adalah kandidat ekspor langsung setelah dibuktikan di lingkungan tujuan. Di Windows pustakanya membutuhkan Pango. [Prasyarat WeasyPrint](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#installation). |

Default form dan kalender di atas diambil dari prototype untuk review. Nama/logo, domain, vendor hosting, anggaran, dan identitas admin produksi tetap terbuka hingga diperlukan.

## Urutan build

| Tahap | Hasil yang bisa dicoba | Verifikasi |
|---|---|---|
| 1. Fondasi dan akun | Aplikasi lokal dengan migrasi PostgreSQL, login email, admin demo, buat/reset/nonaktifkan pekerja, ganti password sementara, dan Beranda per peran. | AC01–02. Cek password lama setelah reset, akses URL sebelum ganti password, sesi lama setelah reset/nonaktif, dan audit tanpa password. |
| 2. Project dan akses pekerja | Buat project, tambah tim, simpan fee, dan buka detail dari akun pekerja. | AC03–10. Cek akses langsung, isi respons, penugasan ganda, dan penguncian setelah status berubah. |
| 3. Pembayaran, arsip, dan rekap | Catat/koreksi fee, arsip/pulihkan, buka tunggakan, dan unduh rekap sesuai filter. | AC11–16 dan AC22–26. Cek arsip, tanggal bayar lintas bulan, retry, dua admin bersamaan, versi data basi, dan isi PDF. |
| 4. Kalender dan pengingat | Bulan/agenda, deadline, bentrok, dan tautan WhatsApp berisi template lama/baru. | AC17–21. Cek kegiatan di hari yang sama, rentang, zona, sepanjang hari, nomor kosong, dan isi pesan. |
| 5. Review aplikasi dan persiapan rilis | Telusuri alur admin dan pekerja pada HP/PC. Siapkan lingkungan rilis setelah vendor, anggaran, dan akun awal tersedia. | AC27–30. Tes backend di PostgreSQL, verifikasi backup dan pemulihan, lalu smoke test setelah deploy. |

## Kontrak data dan akses

Rincian berikut adalah usulan teknis untuk menjalankan PRD. Buat model saat tahap yang membutuhkannya.

| Data | Penyimpanan dan sumber bacaan |
|---|---|
| Akun | Definisikan model user Django dengan email sebagai identitas sebelum migrasi pertama. Normalisasikan email secara konsisten saat buat akun dan login. Tegakkan keunikan di database. Pisahkan peran bisnis admin/pekerja dari akses superuser. [Model user Django](https://docs.djangoproject.com/en/5.2/topics/auth/customizing/#using-a-custom-user-model-when-starting-a-project) |
| Project dan penugasan | Project menyimpan ID, status, penanda pernah berjalan, dan arsip secara terpisah. Constraint unik pada pasangan project–pekerja. Fee dalam rupiah utuh tersimpan sekali pada penugasan dengan constraint nonnegatif. Peran adalah data terkait penugasan. Pertahankan ID akun dan histori saat akun dinonaktifkan. |
| Pembayaran | Simpan keadaan pembayaran aktif per penugasan beserta tanggal bayar dan metode bila lunas. Audit koreksi menyimpan nilai lama/baru, alasan, admin, dan waktu. Catatan lama tetap tersedia saat fee dikoreksi menjadi nol. |
| Kalender | Kegiatan merujuk ke project dan kru dibaca dari penugasan. Tanggal/rentang sepanjang hari memakai tanggal lokal. Kegiatan berjam memakai zona kegiatan yang eksplisit. Tanggal masuk project dan tanggal bayar disimpan terpisah dari waktu pencatatan audit. |
| Beranda, Riwayat, Rekap dan PDF | Perhitungan berasal dari baris penugasan yang sudah difilter oleh server. Hitung ID project unik dan satu fee per penugasan, termasuk arsip sesuai cakupan. UI dan PDF memakai aturan filter serta perhitungan yang sama. Ekspor menghitung ulang kondisi terkini ketika diminta. |

Alur tulis: periksa sesi, peran, akses objek, dan CSRF → validasi input → buka transaksi → periksa ulang keadaan dan versi → simpan mutasi dan audit → kirim hasil setelah commit. Alur baca: batasi query berdasarkan akun → ambil field yang diizinkan → hitung ringkasan → render layar atau PDF. Untuk pekerja, data rekan terbatas pada nama dan peran. Fee rekan, catatan internal, dan total yang mengungkap fee rekan dikeluarkan dari respons server, termasuk HTML dan data yang ditanam di halaman.

## Perlindungan dari regresi

| Risiko | Usulan perlindungan dan bukti yang diminta |
|---|---|
| Data terbuka lewat URL langsung atau sesi lama | Terapkan batas peran dan akses objek pada setiap rute terkait. Sesi dengan password sementara hanya boleh masuk ke penggantian password dan keluar. Reset serta nonaktif mencabut akses sesi lama, termasuk setelah akun diaktifkan kembali jika kelak tersedia. Uji dua browser, URL project/ekspor admin, serta isi respons pekerja. Password sementara hanya ditampilkan sekali saat operasi berhasil. Uji agar password absen dari audit, log, dan payload retry. AC01–04, AC26. |
| Double-click, retry, dan perubahan bersamaan | Gunakan ID aksi unik per admin dan operasi. Pengulangan dengan data yang sama menghasilkan satu mutasi dan satu audit. Tolak pemakaian ulang ID aksi dengan data berbeda. Simpan ID aksi dan hasil nonrahasia dalam transaksi yang sama. Kunci induk project pada perubahan tim/status dan penugasan terkait pada perubahan pembayaran, dengan urutan kunci konsisten bila keduanya dibutuhkan. Baca ulang kondisi dan versi setelah mengambil kunci. Tolak versi lama dengan jalur **Muat ulang detail**. Uji transaksi PostgreSQL dengan koneksi terpisah dan paksa kegagalan audit untuk membuktikan rollback. AC06–08, AC15–16, AC28. [Transaksi Django](https://docs.djangoproject.com/en/5.2/topics/db/transactions/) · [Pengujian kunci baris](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update) |
| Status pekerjaan atau arsip mengubah kewajiban | Pertahankan penanda pernah berjalan saat status dikembalikan atau arsip dipulihkan. Bayaran tetap mengikuti catatan per penugasan. Uji project selesai yang masih menunggak, arsip yang tetap bisa dibayar, dan koreksi lunas dengan riwayat utuh. AC06–07, AC09, AC11–13, AC22–23. |
| Nominal dan tanggal berbeda antarlayar | Uji pekerja dengan dua peran serta lebih dari satu kegiatan, pembayaran lintas bulan, filter pekerja, dan isi PDF hasil ekspor. Uji jadwal sepanjang hari, rentang antarhari, dan zona lintas wilayah. Dari database kosong, simpan data lalu baca kembali setelah refresh dan dari sesi lain. Saat query gagal, tampilkan error sehingga kegagalan dapat dibedakan dari saldo nol. AC14, AC17–20, AC24–25, AC31. |

Tahap akun dianggap selesai setelah AC01–02 dibuktikan di PostgreSQL dengan sesi terpisah. Tahap berikutnya menambah tes akses objek dan fee pribadi di AC03–04. Jalankan verifikasi tiap tahap saat fiturnya siap. Persiapan rilis mengikuti AC27–31, termasuk pemulihan backup dan smoke test. Keputusan domain, hosting, dan akun produksi diperlukan saat persiapan rilis. Kandidat ekspor PDF diuji saat membangun Rekap.

## Keputusan untuk memulai

Mulai tahap Fondasi dan Akun dengan stack yang disepakati. Sebelum migrasi, pastikan runtime yang didukung dan database lokal berfungsi. Target demo pertama adalah login admin, pembuatan pekerja, penggantian password sementara, dan Beranda masing-masing peran dengan data dari PostgreSQL. Setelah tes pencabutan sesi lulus, lanjutkan ke project dan penugasan yang bisa dibaca dari sesi pekerja terpisah. Default bisnis yang masih tercatat di PRD §11 dibahas saat modul terkait dibangun.

## Kesiapan lokal

Sumber data produksi untuk Beranda dan Kalender mengikuti PRD §9 dan AC31. Tiga kartu fee membaca satu cakupan penugasan yang sama termasuk arsip. **Total fee** menjumlah fee satu kali per penugasan, **Sudah dibayar** menjumlah catatan berstatus dibayar, dan **Belum dibayar** menjumlah fee positif berstatus belum dibayar. Persentase terbayar dihitung dari total cakupan yang sama dan disembunyikan saat total nol. Status pekerjaan menghitung project di luar arsip. **Lewat deadline** merupakan hitungan tambahan dari project belum selesai, dengan tanggal operasional dari server. Agenda membaca kegiatan, deadline, zona waktu, lokasi bila ada, dan kru dari penugasan project. Query server dibatasi sesuai akses akun. Jalankan pengujian simpan dan baca kembali pada sesi berbeda, termasuk kondisi database kosong dan gagal memuat. Fixture demo berada di luar data produksi.

- Python 3.12.0 terdeteksi. Usulan menggunakan patch seri 3.12 yang didukung saat setup dan mengunci versi dependensi setelah verifikasi.
- Docker CLI terpasang, tetapi perintah `docker info` belum dapat terhubung ke engine Docker Desktop. `psql` tidak ditemukan di PATH dan layanan PostgreSQL belum terdeteksi. Setup awal menyiapkan database lokal sebelum migrasi dan tes akun.
- Indeks prototype merespons di [localhost:8766](http://127.0.0.1:8766/). Aplikasi dan tes backend belum dibuat.
