# PRD — Management Video Production

Versi: 1.0 | Tanggal: 14 November 2026 | Bahasa: Indonesia

Status: baseline kebutuhan hasil wawancara. Pengguna menyatakan konfirmasi klien selesai, mengarahkan pekerjaan ke desain, dan kemudian menyetujui stack implementasi yang tercatat di [rencana implementasi](IMPLEMENTATION_PLAN.md).

## 1. Tujuan dan konteks

Aplikasi internal satu usaha video production untuk 3 admin dengan hak setara dan kurang dari 20 pekerja. Admin membagi project, mengatur jadwal, serta mengingat siapa yang sudah/belum dibayar. Pekerja melihat penugasan, jadwal, riwayat, dan fee pribadi.

Ukuran keberhasilan: admin bisa membuat project dan penugasan tanpa spreadsheet tambahan untuk alur inti; pekerja menemukan tugas serta status bayarannya; rekap konsisten; tidak ada kebocoran fee antarpekerja atau catatan ganda akibat request berulang.

## 2. Batas versi pertama

Termasuk: akun internal, project, penugasan multiperan, kalender, pengingat dashboard, catatan pembayaran, arsip, rekap admin PDF, riwayat pekerja, koreksi dengan riwayat.

Tidak termasuk: CRM/leads, batch terpisah, subtask/status per video, pergantian pekerja setelah project pernah berjalan, pembatalan project, cicilan, gaji bulanan, payment gateway/transfer otomatis, persetujuan ACC/hold terpisah, portal klien, pendaftaran publik, ekspor pekerja/Excel, email otomatis, sinkronisasi Google Calendar, WhatsApp otomatis, aplikasi native, multi-tenant, upload/hosting video, workflow approval tambahan.

Nama usaha/aplikasi, logo, domain, hosting, dan plugin GitHub belum ditentukan. Gunakan nama placeholder yang jelas.

## 3. Peran dan akses

| Kemampuan | Admin (3 akun setara) | Pekerja |
|---|---|---|
| Membuat/mengedit project dan jadwal | Ya | Tidak |
| Mengelola penugasan, peran, fee | Ya, sesuai aturan | Tidak |
| Melihat project | Semua | Hanya project tempat dirinya ditugaskan |
| Melihat rekan, peran, klien, brief, Drive, jadwal | Ya | Ya, dalam project sendiri |
| Melihat fee/status/tanggal bayar | Semua pekerja | Hanya dirinya |
| Mencatat/koreksi pembayaran | Ya | Tidak |
| Arsip/pulihkan project | Ya | Tidak; tetap melihat riwayat sendiri |
| Rekap seluruh usaha dan PDF | Ya | Tidak |
| Filter riwayat pribadi | Ya | Ya |
| Membuat/reset/nonaktifkan akun pekerja | Ya | Tidak |

Pekerja bersifat read-only untuk data bisnis; mengganti password login adalah pengecualian akun. Fee orang lain, total fee project yang mengungkap bayaran rekan, catatan internal, dan PDF admin tidak boleh ada dalam respons pekerja.

## 4. Akun

- Login email dan password; akun pekerja dibuat admin, tanpa registrasi publik.
- Admin mendapat password sementara saat membuat/reset akun, lalu pekerja wajib menggantinya saat login. Password aktif tidak dapat dilihat admin.
- Password disimpan sebagai hash; password sementara tidak disimpan sebagai teks di log/riwayat.
- Akun pekerja dapat dinonaktifkan, tanpa menghapus riwayat dan fee belum dibayar. Akses/sesi dihentikan dan penugasan baru ditolak.
- Beri peringatan bila pekerja yang dinonaktifkan masih memiliki project berjalan.
- Nomor WhatsApp disimpan untuk tombol chat. Nomor kosong/tidak valid menghasilkan penjelasan, bukan tautan rusak.

## 5. Project

Data: ID otomatis, nama, klien, deskripsi/brief, tanggal project masuk, tanggal mulai, deadline, link folder Google Drive, warna kalender, penugasan, waktu dibuat/diperbarui. Catatan internal admin didukung terpisah dan tidak ditampilkan ke pekerja.

Tanggal project masuk default hari ini dan dapat diatur untuk input project lama. Ini berbeda dari timestamp pencatatan sistem dan menjadi dasar periode rekap.

Status: **belum mulai**, **berjalan**, **ditunda**, **selesai**. Tidak ada dibatalkan. Admin mengubah status. Project selesai bisa dibuka kembali menjadi berjalan untuk revisi. Perubahan status tidak otomatis mengubah pembayaran.

Simpan indikator permanen bahwa project pernah berjalan. Mengembalikan status, mengarsipkan, atau memulihkan tidak mereset indikator tersebut. Guard implementasi: menandai selesai juga tidak boleh menjadi jalan memintas penguncian penugasan.

Project tidak dihapus permanen lewat alur normal. Arsip adalah atribut terpisah dari status: sembunyikan dari daftar aktif, tetap ada di riwayat/rekap, bisa dipulihkan. Beri peringatan saat mengarsipkan pekerjaan yang belum beres. Fee belum dibayar tetap dapat ditindaklanjuti dalam arsip.

## 6. Penugasan dan fee

- Satu project memiliki banyak pekerja. Satu pekerja memiliki satu penugasan per project, dengan satu atau beberapa peran.
- Satu total fee per penugasan, bukan fee per peran. Penambahan peran tidak mengubah fee dan tidak menciptakan tagihan baru.
- Fee wajib diisi, tidak negatif. Rp0 berlabel **tanpa bayaran**, bukan belum dibayar atau transaksi lunas fiktif.
- Pekerja melihat fee sejak ditugaskan.
- Koreksi pekerja hanya sebelum project pernah berjalan dan ketika status masih belum mulai. Sesudah itu pekerja tidak dihapus/diganti.
- Admin boleh menambah pekerja selama project belum selesai, tanpa mengganti/menghapus pekerja lama.
- Admin boleh menambah peran; fitur menghapus/memindah peran setelah mulai tidak diizinkan secara tersirat.
- Koreksi fee salah input diperbolehkan dengan riwayat. Untuk fee sudah dibayar, wajib lewat koreksi khusus dan alasan; jangan menimpa fakta pembayaran diam-diam.
- Bukan mekanisme tambahan pekerjaan/fee baru. Nominal tetap saat peran bertambah.

## 7. Pembayaran sebagai catatan manual

Pembayaran dilakukan di luar aplikasi. Admin mencatat apakah seorang pekerja pada suatu project sudah dibayar. Aplikasi tidak memverifikasi transfer dan tidak mencegah transfer ganda di bank.

- Status untuk fee positif: **belum dibayar** atau **sudah dibayar**. Tidak ada cicilan/partial, approval, ACC/hold terpisah.
- Tandai sudah dibayar: tanggal bayar wajib dan tidak boleh setelah tanggal operasional hari ini (WIB). Metode pembayaran dicatat dan keterangan opsional. Nilai lunas mengikuti fee penugasan yang dikonfirmasi.
- Simpan admin pelaku dan waktu pencatatan, terpisah dari tanggal bayar aktual.
- Pekerja melihat status dan tanggal bayar sendiri; tidak perlu mengonfirmasi penerimaan.
- Salah status bisa dikoreksi dengan alasan. Catatan lama tetap ada dalam riwayat admin.
- Lunas saat project berjalan valid; selesai tapi belum dibayar juga valid.
- Fee Rp0 tidak memerlukan tanggal bayar dan tidak menambah total sudah/belum dibayar.

Default rancangan untuk koreksi sesudah lunas (bukan fitur accounting): tampilkan nilai lama/baru dan alasan; admin mengonfirmasi apakah status lunas tetap benar. Jika tidak, koreksi status secara eksplisit. Perubahan fee, status, serta riwayat disimpan atomik. Jangan membuat cicilan atau saldo tambahan secara otomatis. Validasi contoh ini saat review prototype pembayaran.

## 8. Kalender dan pengingat

- Satu project dapat memiliki beberapa kegiatan pada tanggal tidak berurutan; semua pekerja project otomatis ikut semua kegiatan, tanpa pemilihan peserta.
- Nama kegiatan dan tanggal wajib. Jam, lokasi, serta keterangan opsional; tanpa jam dianggap kegiatan sepanjang hari.
- Dukung tanggal/rentang kegiatan; validasi akhir tidak sebelum awal. Detail UI rentang boleh disederhanakan saat desain tanpa menghilangkan tanggal terpisah per project.
- Warna konsisten per project; beberapa project pada satu tanggal menampilkan beberapa penanda. Nama/label tetap tersedia agar warna bukan satu-satunya petunjuk.
- Klik penanda membuka rincian kegiatan/project. Deadline tampil sebagai penanda berbeda, bukan otomatis kegiatan shooting.
- Admin melihat semua kalender; pekerja hanya project sendiri. Riwayat tidak boleh membocorkan project yang tidak ditugaskan.
- Jadwal project ditunda tetap terlihat dengan label ditunda; admin dapat menjadwalkan ulang. Jadwal tidak digeser otomatis.
- Bentrok menghasilkan peringatan, bukan larangan. Tanpa jam, hanya informasikan ada kegiatan lain pada hari tersebut.
- Zona waktu tampil jelas. Default operasional sementara Asia/Jakarta; jangan mengubah jam diam-diam mengikuti perangkat. Pemilihan zona kegiatan lintas wilayah dapat diselesaikan saat desain, tanpa integrasi perjalanan.
- Pengingat versi pertama ada di dashboard: kegiatan terdekat, deadline, serta pekerjaan lewat deadline. Bukan push/email/background delivery.
- WhatsApp manual: buka chat nomor pekerja dengan template berisi project, tanggal/jam/zona, kegiatan, dan tautan aplikasi; admin tetap menekan Kirim. Jangan menandai sudah terkirim/terbaca berdasarkan klik tautan.
- Template perubahan jadwal memuat jadwal lama dan baru. Kalender aplikasi adalah acuan terkini. Jangan menyertakan fee rekan dalam pesan.

## 9. Dashboard dan rekap

Beranda dan Kalender produksi membaca data yang sudah tersimpan pada database aplikasi sesuai akses akun. Database baru menampilkan keadaan kosong dan nilai nol yang berasal dari hasil perhitungan. Jika pemuatan gagal, tampilkan pesan gagal memuat. Contoh fiktif hanya dipakai pada prototype, pengembangan, dan pengujian terpisah dari produksi.

Admin: ringkasan status project, project lewat deadline, jadwal/deadline terdekat, beban project tiap pekerja, total fee, total sudah dibayar, total belum dibayar; akses cepat ke project, kalender, pekerja, rekap, arsip.

Pekerja: project aktif miliknya, jadwal/deadline, riwayat, fee serta status bayar sendiri. Tidak ada tombol mengubah progres/upload hasil.

Pencarian/filter: nama project, periode masuk (bulan/tahun), status, arsip; admin dapat memilih pekerja dan status pembayaran. Ringkasan harus menjelaskan cakupan filter. Daftar aktif default mengecualikan arsip, tetapi ringkasan kewajiban belum dibayar tetap mencakup arsip dan menyediakan akses ke rinciannya.

Rekap admin/PDF memuat nama project, klien, tanggal masuk, status, pekerja, peran, fee masing-masing, status/tanggal pembayaran, dan total. PDF mengikuti filter, menyebut periode serta waktu cetak. Arsip tetap diperhitungkan kecuali sengaja difilter dan cakupannya diberi label.

Contoh: project masuk November, fee Rp1 juta dibayar 5 Desember. Rekap November yang dicetak 6 Desember menampilkan sudah dibayar tanggal 5 Desember. PDF November yang sebelumnya diunduh tidak berubah. Tidak ada snapshot tutup buku bulanan.

Perhitungan: jumlah project berdasarkan ID project unik; fee dihitung sekali per penugasan, bukan sekali per peran/kegiatan. Total fee positif = total sudah dibayar + total belum dibayar pada cakupan yang sama. Filter pekerja membatasi total fee ke pekerja terpilih; label jumlah project menjelaskan project yang melibatkan pekerja itu.

## 10. Integritas dan keamanan

- Semua akses diperiksa server; ID/tautan langsung tidak boleh menembus hak akses.
- Constraint unik project–pekerja dan identitas akun; nama project boleh sama.
- Request mutasi berulang memakai identitas aksi agar retry/double-click tidak membuat duplikat; transaksi memastikan perubahan dan audit konsisten.
- Cek versi data untuk tiga admin bersamaan. Tolak penyimpanan data basi dengan pesan muat ulang, jangan last-write-wins diam-diam.
- Pembayaran bersamaan hanya menghasilkan satu perubahan status aktif; tidak menghapus riwayat koreksi yang sah.
- Riwayat penting minimal: fee, pembayaran, status, penugasan, jadwal, arsip, dan tindakan akun; siapa, kapan, apa yang berubah. Jangan log password/token.
- Akses Google Drive mengikuti izin Drive; aplikasi hanya menyimpan link, tidak otomatis memberi izin file.
- Deployment perlu HTTPS, secret di konfigurasi aman, backup database dan verifikasi pemulihan. Pilihan vendor belum ditentukan.

## 11. Default dan keputusan tersisa

Keputusan bisnis di atas adalah baseline. Rincian berikut bukan alasan mengulang wawancara penuh, tetapi harus dicatat saat diselesaikan:

- Nama/logo/palet/font dan format visual PDF: tahap desain.
- Field project mana yang wajib selain nama dan fee penugasan; usulan mulai sederhana dan izinkan brief/link belum tersedia. Jangan menganggap semua field wajib tanpa review desain.
- Apakah project boleh disimpan sebelum ada pekerja: usulan boleh, tampilkan belum ditugaskan; review pada form project.
- Zona waktu kegiatan dan jangkauan pengingat dashboard: default sederhana, review contoh Papua.
- Koreksi penugasan yang sudah memiliki catatan pembayaran meski belum mulai: jangan hapus catatan; perlu menyelesaikan koreksi pembayaran dahulu. Uji pada tahap implementasi.
- Stack, autentikasi, dan database disepakati di [rencana implementasi](IMPLEMENTATION_PLAN.md). Hosting, domain, anggaran operasional, dan akun awal tiga admin produksi diputuskan sebelum rilis.
- Plugin GitHub: menunggu link pengguna; tidak wajib untuk mulai desain.

## 12. Perubahan scope

19 Desember 2026. Pengguna menyetujui perbaikan enam temuan alur dan lima perlindungan database. Pembacaan Beranda, detail project dan pratinjau WhatsApp memakai snapshot konsisten. Bentrok baru saat simpan membutuhkan tinjauan ulang dan tetap bisa dikonfirmasi. Tahun input jadwal dan tanggal project dibatasi 0002–9998 sesuai Kalender. Database menjaga warna, tanggal bayar WIB, peran penugasan/pencatat, dan kesesuaian project kegiatan dalam audit.

Kebutuhan baru ditulis dengan alasan, dampak pada alur/data/desain, serta keputusan pengguna. Jangan memasukkan ide baru ke MVP secara diam-diam. Perbarui PRD, acceptance criteria, dan handoff bersama-sama bila keputusan berubah.

Riwayat: 2026-11-14 — v1.0 disusun dari wawancara dan arahan pengguna lanjut ke desain; default implementasi yang belum direview diberi label terpisah.

30 November 2026. Pengguna menyetujui aturan bahwa tanggal pembayaran aktual tidak boleh melewati hari operasional WIB.

Klarifikasi pengguna pada revisi Beranda dan Kalender: angka, jadwal, dan kru pada aplikasi produksi harus berasal dari data tersimpan yang sebenarnya. Screenshot menjadi acuan tata letak.

## 13. Backup lokal
Pengguna meminta admin bisa mengunduh data usaha ke laptop untuk pemulihan dan perpindahan database. Pekerja tidak mendapat akses. Default implementasi untuk ditinjau adalah file terenkripsi dari menu Akun, verifikasi ulang password admin, serta pemulihan lewat perintah Django ke PostgreSQL kosong dengan skema yang sama. Tautan Drive ikut tersimpan, isi folder tidak.
Pengguna meminta optimasi tanpa mengganti tampilan dan Gooey serta klik seluruh kotak tanggal membuka pemilih tanggal bawaan. Tidak ada persetujuan deploy produksi.
22 Desember 2026. Optimasi lanjutan memakai halaman daftar maksimal 50 item, dengan total seluruh filter dan ekspor PDF lengkap. Layout kartu dan Gooey dipertahankan.
