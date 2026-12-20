# Backup lokal untuk admin

## Unduh

1. Masuk sebagai admin dan buka Akun → Backup lokal.
2. Masukkan password akun. Buat frasa sandi unik minimal 16 karakter lalu ulangi. Simpan frasa di pengelola sandi terpisah dari file. Jika hilang, unduh ulang selagi database asal masih tersedia.
3. Pilih **Unduh backup terenkripsi**. Pastikan file .mvpbak tersimpan di laptop. Simpan salinan kedua di tempat aman dan uji pemulihannya sebelum beralih database.

Backup manual mengambil satu snapshot PostgreSQL. Perubahan yang masuk setelah snapshot dimulai perlu diunduh lagi. Data mencakup akun termasuk hash password, riwayat akun, project aktif dan arsip, penugasan beserta pembayaran, peran, kegiatan dan audit project. Lindungi file karena memuat data pribadi dan fee.

Sesi login, konfigurasi server, secret aplikasi, skema PostgreSQL dan isi Google Drive tidak ikut. File menggunakan kompresi zlib, scrypt dan AES-256-GCM. Batas aplikasi 32 MB JSON dan 4 MB file terenkripsi. Jika melebihi batas atau memakai grup atau izin Django khusus, gunakan backup PostgreSQL lengkap. Tetap siapkan cadangan berkala di penyedia database.

## Uji dan pulihkan

Gunakan kode aplikasi versi yang sama dan dependensi requirements.txt. Jalankan dari direktori manage.py di lingkungan terkonfigurasi. Gunakan hanya file dari sumber tepercaya. Frasa diminta melalui terminal dan tidak dimasukkan dalam argumen.

~~~powershell
python manage.py restore_backup "D:\Cadangan\produksi.mvpbak" --check
~~~

Pemeriksaan ini memvalidasi autentikasi file, format dan nama kolom. Uji relasi memerlukan pemulihan nyata.

1. Siapkan PostgreSQL baru tanpa koneksi aplikasi lain. Arahkan PGHOST, PGPORT, PGDATABASE, PGUSER dan PGPASSWORD ke tujuan baru di terminal terpisah. Periksa kembali tujuan. Jangan membuat akun awal.
2. Jalankan perintah berikut memakai nama file hasil unduhan.

~~~powershell
python manage.py migrate
python manage.py restore_backup "D:\Cadangan\produksi.mvpbak"
~~~

3. Impor menolak tabel bisnis berisi data. Bila terjadi masalah relasi, seluruh penulisan baris dibatalkan. Jangan kosongkan database aktif untuk mengatasi penolakan.
4. Uji login admin dan pekerja, cek arsip, jadwal, riwayat, jumlah project serta total fee dan pembayaran di Rekap terhadap sumber. Untuk perpindahan final, hentikan penulisan ke sumber sebelum unduhan terakhir, pulihkan ulang ke tujuan baru dan verifikasi sebelum mengalihkan koneksi. Pertahankan sumber hingga hasil terkonfirmasi.
