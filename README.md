# Management Video Production

Aplikasi internal untuk penugasan project video, kalender kegiatan, catatan pembayaran pekerja, dan rekap admin. Prototype desain tersedia untuk review. [Buka indeks prototype](http://127.0.0.1:8766/).

## Dokumen project

- [Backup lokal dan pemulihan ke PostgreSQL kosong](docs/BACKUP_LOKAL.md)

- [PRD v1.0](docs/PRD.md): kebutuhan, scope, aturan bisnis, dan keputusan tersisa.
- [Aturan kerja](AGENTS.md): panduan sesi desain/development agar tetap konsisten dan sederhana.
- [Brief desain](docs/DESIGN_BRIEF.md): layar dan flow yang perlu dibuat.
- [Acceptance criteria](docs/ACCEPTANCE.md): skenario verifikasi sebelum rilis.
- [Handoff](docs/HANDOFF.md): status terakhir dan prompt untuk chat baru.
- [Paket desain](docs/UIUX_HANDOFF.md): titik masuk prototype dan state untuk implementasi.
- [Rencana implementasi](docs/IMPLEMENTATION_PLAN.md): stack yang disepakati, urutan build, dan verifikasi per tahap.

Mulai sesi berikutnya dari [AGENTS.md](AGENTS.md) dan [handoff](docs/HANDOFF.md). Merek, hosting, dan domain masih terbuka.

## Jalankan aplikasi lokal

Gunakan Python 3.12 dan PostgreSQL 17. Buat database `video_production` dengan role aplikasi sebagai pemilik. Untuk menjalankan tes, role lokal juga memerlukan izin membuat database uji. Setel `PGHOST`, `PGPORT`, `PGDATABASE`, dan `PGUSER` sesuai instalasi. Default lokal memakai `127.0.0.1:55432`, database `video_production`, dan role `video_app`. Setel `PGPASSWORD` dan `DJANGO_SECRET_KEY` melalui lingkungan proses.

Di workspace Windows ini, PostgreSQL portabel, `.venv`, dan kredensial pengembangan sudah disiapkan. Jika PostgreSQL berhenti, jalankan `pg_ctl` berikut. Setel konfigurasi di terminal PowerShell yang sama dengan perintah Django.

```powershell
$base = Join-Path $env:LOCALAPPDATA 'MVP-Video'
& "$base/pgsql/bin/pg_ctl.exe" -D "$base/pgdata" -l "$base/postgres.log" -o '-h 127.0.0.1 -p 55432' -w start
$env:PGPASSWORD = [IO.File]::ReadAllText("$base/app-db-password")
$env:DJANGO_SECRET_KEY = [IO.File]::ReadAllText("$base/django-secret")
$env:DJANGO_LOCAL = '1'
$env:WEASYPRINT_DLL_DIRECTORIES = "$base/weasyprint-70/onedir/weasyprint/_internal"
.venv/Scripts/python.exe manage.py migrate
.venv/Scripts/python.exe manage.py runserver 127.0.0.1:8767 --insecure
```

Buka [login lokal](http://127.0.0.1:8767/masuk/). Admin demo menggunakan email `admin.demo@example.test`. Password lokal ada di `$base/demo-admin-password`. Untuk membuat akun admin lain, gunakan `.venv/Scripts/python.exe manage.py bootstrap_admin` dan isi prompt. Pada instalasi baru, buat virtual environment dari Python 3.12 lalu pasang `requirements.txt` sebelum menjalankan migrasi.

Dari Beranda admin, buka **Buat project**. Simpan data project, lalu buka **Tambah pekerja** pada detail. Buat akun pekerja lewat menu **Pekerja** bila daftar pilihan masih kosong. Masuk melalui sesi terpisah dengan akun pekerja untuk membuka project yang ditugaskan.

Gunakan **Catat bayar** pada penugasan berfee positif. Untuk melihat tunggakan di project aktif maupun arsip, buka **Rincian termasuk arsip** dari Beranda. Menu **Rekap** menyediakan filter, pratinjau, dan unduhan PDF. Pada Windows lain, pasang pustaka native WeasyPrint sesuai [panduan instalasi](https://doc.courtbouillon.org/weasyprint/latest/first_steps.html#windows) dan arahkan `WEASYPRINT_DLL_DIRECTORIES` ke folder DLL terkait. Mesin ini memakai DLL dari [rilis resmi WeasyPrint 70.0](https://github.com/Kozea/WeasyPrint/releases/tag/v70.0) yang tersedia di luar workspace.

Buka **Kalender → Jadwalkan kegiatan** atau jadwalkan dari detail project. Setelah menyimpan, buka detail kegiatan untuk menyiapkan pesan WhatsApp per pekerja. Tautan aplikasi di pesan memakai alamat server yang sedang dibuka. Untuk penerima di perangkat lain, gunakan alamat aplikasi yang dapat diakses perangkat tersebut.

Untuk verifikasi, pasang `requirements-test.txt`, lalu jalankan `.venv/Scripts/python.exe manage.py test projects accounts --verbosity 2` dari terminal dengan konfigurasi database dan WeasyPrint yang sama. Django membuat database uji PostgreSQL terpisah dan menghapusnya setelah selesai.

## Persiapan rilis

1. Siapkan PostgreSQL 17 dan pustaka native WeasyPrint. Siapkan variabel `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`, serta `DJANGO_SECRET_KEY` khusus untuk lingkungan ini. Gunakan penyimpanan secret penyedia. Role aplikasi memiliki hak yang diperlukan pada database aplikasinya. Hak membuat database dipakai oleh role tes atau pemulihan.
2. Setel `DJANGO_ALLOWED_HOSTS` ke nama host aplikasi dan `DJANGO_STATIC_ROOT` ke direktori statis. Pastikan `DJANGO_LOCAL` bernilai `0`. Jalankan `manage.py migrate --noinput` dan `manage.py collectstatic --noinput` menggunakan Python dari virtual environment. Layani `/static/` dari hasil pengumpulan file oleh server web. Jalankan `config.wsgi:application` menggunakan server WSGI produksi.
3. Pasang TLS. Aktifkan `DJANGO_TRUST_HTTPS_PROXY=1` hanya bila aplikasi berada di belakang proxy tepercaya yang membuang header `X-Forwarded-Proto` dari klien dan menetapkannya sendiri. Setel `DJANGO_HSTS_SECONDS` setelah HTTPS lulus. Gunakan `DJANGO_HSTS_SUBDOMAINS` dan `DJANGO_HSTS_PRELOAD` sesuai cakupan HTTPS dan keputusan pengelola domain. Jalankan `manage.py check --deploy` pada konfigurasi tujuan dan telaah peringatannya. [Panduan deployment Django](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).
4. Buat tiga admin bisnis lewat prompt `manage.py bootstrap_admin`. Simpan cadangan secara rutin di penyimpanan dengan akses terbatas. Jalankan `pg_dump --format=custom --no-owner --no-acl --file=backup.dump` dengan `PGDATABASE` menunjuk database sumber. Untuk latihan pemulihan, buat database kosong terpisah dan jalankan `pg_restore --exit-on-error --single-transaction --no-owner --no-acl --dbname=nama_database_pemulihan backup.dump`. Hubungkan aplikasi uji ke hasil pemulihan, periksa migrasi, login, jadwal, data bayar, dan PDF. [Panduan pemulihan PostgreSQL](https://www.postgresql.org/docs/17/app-pgrestore.html).
5. Pada lingkungan tujuan, cek HTTPS dan cookie sesi, lalu jalankan smoke test login kedua peran, project, kegiatan, pembayaran, arsip, dan ekspor PDF. Gunakan [acceptance criteria](docs/ACCEPTANCE.md) untuk mencatat hasil, lingkungan, tanggal, dan masalah tersisa.
