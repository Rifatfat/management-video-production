# QA database menjelang deployment

19 Desember 2026 WIB. Pengujian dilakukan pada baseline ACC. Sebanyak 111 file aplikasi dan dependensi cocok byte per byte dengan checkpoint ACC. Lingkungan uji memakai Django 5.2.19 dan PostgreSQL 17.12 dalam Docker, tanpa akses jaringan eksternal, dengan database serta akun fiktif terpisah.

**Hasil uji ulang lokal.** Bug Rekap dan PDF sudah diperbaiki. Kedua tes dua admin gagal pada versi awal dan lulus setelah perbaikan. Suite lengkap lulus 33/33 dalam 46,795 detik dengan dua proses paralel. AC29–31 perlu dibuktikan di staging dengan konfigurasi Vercel dan Supabase.

## Reproduksi sebelum perbaikan

**Prioritas tinggi untuk rilis — Rekap aktif dan PDF bisa menghitung project yang sudah diarsipkan.** Admin A membaca Rekap dengan filter **Project aktif**. Setelah query project berlangsung, Admin B mengarsipkan project lalu mencatat pembayaran dari alur aplikasi. Query penugasan di request Admin A membaca status lunas terbaru, sedangkan daftar project berasal dari sebelum arsip. Hasil uji untuk project berfee Rp450.000:

| Momen | Total | Sudah dibayar | Belum dibayar |
| --- | ---: | ---: | ---: |
| Sebelum arsip dan bayar | Rp450.000 | Rp0 | Rp450.000 |
| Respons saat perubahan terjadi | Rp450.000 | Rp450.000 | Rp0 |
| Sesudah perubahan selesai | Rp0 | Rp0 | Rp0 |

Uji kedua meminta PDF dan menemukan project tersebut tercetak sebagai **Sudah dibayar** di bawah filter aktif. Kedua aksi admin berhasil dan audit keduanya tersimpan. Dampak yang diamati ada pada hasil baca dan dokumen yang sudah diunduh.

## Perbaikan dan verifikasi

[Rekap](../projects/reports.py#L79) membaca filter, project, penugasan, pekerja, dan peran dalam satu transaksi PostgreSQL `REPEATABLE READ, READ ONLY`. PDF dirender setelah transaksi selesai. Setiap permintaan baru membaca snapshot baru.

[Tes dua sesi](../projects/test_payments.py#L225) memakai filter pekerja dengan fee Rp1.500.000. Setelah query project, admin kedua mengarsipkan project lalu mencatat pembayaran. Rekap dan PDF yang sedang dibuat menyatakan Rp0 dibayar dan Rp1.500.000 belum dibayar. Saat dimuat ulang, daftar aktif kosong dan arsip menunjukkan Rp1.500.000 lunas.

## Backup dan restore

| Pemeriksaan | Hasil |
| --- | --- |
| Suite Django untuk akun dan project | 31 dari 31 lulus dalam 157,3 detik. Termasuk hak akses pekerja, constraint unik, retry, rollback saat audit gagal, dan perubahan dua admin. |
| Backup logis | `pg_dump --format=custom --no-owner --no-acl` menghasilkan arsip 54.571 byte dalam 636 ms, termasuk waktu pemanggilan Docker. |
| Restore ke database baru | `pg_restore --single-transaction --exit-on-error --no-owner --no-acl` selesai dalam 458 ms, termasuk waktu pemanggilan Docker. Status migrasi valid dan SHA-256 hasil serialisasi data yang dipetakan oleh model Django sama sebelum dan sesudah restore. |
| Cek aplikasi setelah restore | Login kedua peran, pembatasan project dan PDF bagi pekerja, Kalender, penomoran ID baru, serta PDF satu halaman lulus. Total Rekap Rp2.000.000, terdiri dari Rp1.500.000 dibayar dan Rp500.000 belum dibayar. |
| Simulasi konflik restore | Tabel yang sudah ada memicu kegagalan. Restore dibatalkan dalam satu transaksi. Tabel dan nilai uji awal tetap ada, tanpa tabel hasil restore parsial. |
| Pemeriksaan Django produksi | `check --deploy --fail-level WARNING` memberi W005/W021 saat pengaturan HSTS subdomain dan preload kosong. Simulasi dengan keduanya aktif lulus. Pengaturan domain aktual harus mengikuti cakupan HTTPS dan belum diuji. |

Backup uji memakai akun fiktif, 2 project, 3 penugasan, 3 peran penugasan, 1 kegiatan, dan 10 entri audit. Durasi dengan fixture kecil hanya untuk catatan lab. Waktu pemulihan layanan perlu diukur di staging dengan data representatif. Opsi tanpa owner dan ACL berarti hak akses role harus dipasang ulang dan diuji saat restore ke lingkungan baru.

## Syarat sebelum traffic produksi

1. Pastikan versi yang akan dirilis memuat perbaikan Rekap dan dua tes regresinya.
2. Di staging, buat database Supabase terpisah. Gunakan role runtime dengan izin minimum, pisahkan role migrasi, verifikasi koneksi TLS dan pooler, serta nonaktifkan Data API jika Django tetap memakai koneksi PostgreSQL saja. Uji kembali isolasi fee antarpekerja, login, pembayaran, dan PDF dengan dependensi native WeasyPrint pada runtime Vercel.
3. Jadwalkan backup otomatis dengan penyimpanan terenkripsi di lokasi terpisah, tentukan batas kehilangan data (RPO) dan waktu pemulihan (RTO), lalu latihan restore ke database baru. Verifikasi data, izin role, login, Rekap, dan catat waktu sampai aplikasi siap. Gunakan [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) bagian CP-4, CP-9, dan CP-10 sebagai acuan praktik.

## Paket hosting

- Vercel Hobby gratis untuk penggunaan pribadi nonkomersial. Untuk aplikasi operasional usaha, anggarkan Vercel Pro jika memilih Vercel. [Ketentuan Vercel Hobby](https://vercel.com/docs/plans/hobby)
- Supabase Free menyediakan 500 MB per database dan dapat menjeda proyek yang kurang aktif selama tujuh hari. Backup otomatis harian ada mulai Pro. Paket Free bisa dipakai untuk staging dengan dump sendiri dan latihan pemulihan. [Harga Supabase](https://supabase.com/pricing) · [Dokumentasi backup](https://supabase.com/docs/guides/platform/backups)
- Django didukung Vercel. PDF masih perlu diuji pada Vercel Functions karena WeasyPrint memerlukan Pango dan respons fungsi memiliki batas 4,5 MB. [Django di Vercel](https://vercel.com/changelog/zero-configuration-django-support) · [Dependensi WeasyPrint](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) · [Batas Vercel Functions](https://vercel.com/docs/functions/limitations)

Lingkup laporan ini mencakup integritas, akses data, pemulihan, dan persiapan konfigurasi cloud. Kesiapan konfigurasi cloud dan kesesuaian menyeluruh terhadap standar masih memerlukan bukti operasional.
