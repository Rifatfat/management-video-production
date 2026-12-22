# Acceptance criteria dan skenario verifikasi

Status implementasi: **AC01–26 diverifikasi di PostgreSQL 17 dengan sesi terpisah**. AC21 memverifikasi tautan dan isi pesan sampai batas aplikasi. **AC27 diverifikasi di Chrome pada lebar HP/desktop dan AC28 lulus di PostgreSQL 17**. **AC29–31 disimulasikan secara lokal** dan masih memerlukan verifikasi di lingkungan produksi. Verifikasi WhatsApp aktual masih terbuka. Bukti tersedia di [Handoff](HANDOFF.md#hasil-review-dan-persiapan-rilis).

## Identitas dan akses

- AC01: Admin membuat pekerja; pekerja login email/password sementara dan wajib menggantinya. Password aktif tidak terlihat pada admin, API, log, atau audit.
- AC02: Reset menghasilkan akses sementara baru dan menonaktifkan kredensial/sesi lama. Pembaruan format hash hanya boleh disimpan jika hash yang diverifikasi masih berlaku. Akun nonaktif ditolak login dan akses data.
- AC03: Pekerja hanya melihat project yang ditugaskan kepadanya. Akses langsung ID project lain dan PDF admin ditolak server.
- AC04: Respons pekerja memuat fee/status/tanggal bayarnya sendiri, tanpa fee rekan atau total yang mengungkap fee rekan.

## Project dan penugasan

- AC05: Satu project berisi dua pekerja; pekerja pertama punya dua peran, tetap satu penugasan/satu fee. Menambah peran tidak mengubah fee.
- AC06: Sebelum pernah berjalan, salah pekerja dapat dikoreksi. Sesudah pernah berjalan, penggantian/penghapusan ditolak walaupun status dikembalikan atau project dipulihkan dari arsip.
- AC07: Admin dapat menambah pekerja ketika belum selesai; project selesai perlu dibuka kembali sebelum penambahan. Pekerja lama tetap ada.
- AC08: Nama project yang sama boleh ada; anggota project yang sama tidak boleh terduplikasi.
- AC09: Selesai lalu dibuka kembali tidak mengubah status bayar. Ditunda tidak menghapus atau menggeser jadwal otomatis.
- AC10: Tanggal masuk project lama bisa diisi tanpa memalsukan timestamp pembuatan sistem.

## Pembayaran dan perhitungan

- AC11: Fee positif awalnya belum dibayar. Tandai lunas menerima tanggal hari ini dalam WIB atau sebelumnya, mencatat metode dan admin, lalu terlihat pada pekerja terkait. Tanggal yang lebih lambat ditolak tanpa membuat perubahan pembayaran atau audit.
- AC12: Fee nol berlabel tanpa bayaran dan tidak menghasilkan pembayaran palsu/tunggakan. Fee negatif ditolak.
- AC13: Koreksi status/fee menyimpan nilai lama/baru, alasan yang diperlukan, waktu, dan admin. Koreksi lunas tidak diam-diam membuat cicilan atau selisih tagihan.
- AC14: Project 2 pekerja dengan fee Rp1.500.000 dan Rp500.000; setelah pekerja pertama lunas, total fee Rp2.000.000, sudah Rp1.500.000, belum Rp500.000. Banyak peran/kegiatan tidak menggandakan total.
- AC15: Dua request identik/retry dan klik ganda tidak membuat catatan ganda. Dua admin bersamaan menandai lunas menghasilkan satu keadaan pembayaran konsisten.
- AC16: Admin A membuka data, admin B mengedit, A menyimpan versi lama: ditolak dengan penjelasan dan jalur muat ulang, bukan menimpa B.

## Kalender dan komunikasi

- AC17: Project A berkegiatan tanggal 25 dan 27 memakai warna sama; B tanggal 27 memakai warna lain. Keduanya bisa ditemukan dan detail dibuka pada tanggal 27.
- AC18: Semua anggota otomatis ikut kegiatan project; anggota tambahan memperoleh akses jadwal project. Tidak ada selector peserta per kegiatan.
- AC19: Kegiatan tanpa jam/lokasi tetap valid; nama/tanggal wajib. Rentang akhir sebelum awal ditolak. Jam dan zona ditampilkan jelas saat tersedia.
- AC20: Deadline dibedakan dari kegiatan. Jadwal ditunda diberi label. Bentrok memberi peringatan tanpa memblokir; tanpa jam tidak mengklaim konflik waktu pasti.
- AC21: WhatsApp membuka nomor benar dengan template ter-encode dan tautan aplikasi; pengguna masih harus mengirim. Klik tidak menjadi bukti pesan terkirim. Data fee rekan tidak masuk template.

## Arsip dan rekap

- AC22: Arsip hilang dari daftar aktif default, tetap pada riwayat pekerja/rekap dan dapat dipulihkan. Status pekerjaan/bayar tidak berubah.
- AC23: Fee belum dibayar pada project arsip tetap masuk ringkasan kewajiban dan bisa ditindaklanjuti.
- AC24: Project masuk November dibayar Desember tetap di rekap November dengan tanggal/status terbaru. PDF memuat periode dan waktu cetak, bukan klaim snapshot akhir November.
- AC25: PDF cocok dengan filter dan total UI; satu project dihitung sekali. Filter pekerja hanya menjumlah fee pekerja terpilih dan label cakupan jelas.
- AC26: Akun nonaktif tidak menghilangkan project/fee dari rekap. Pekerja tidak punya akses ekspor admin.

## Kesiapan rilis

- Uji regresi review relasi: Beranda admin/pekerja, detail project dan WhatsApp konsisten ketika admin kedua menyimpan perubahan. Agenda berjam diurutkan setelah konversi ke WIB. Tahun di luar 0002–9998 ditolak.
- Bentrok baru sesudah tinjauan ditolak saat simpan dengan arahan tinjau ulang. Tinjauan terbaru memungkinkan penyimpanan yang dikonfirmasi. Request ulang mempertahankan satu kegiatan.
- Penulisan PostgreSQL langsung menolak tanggal bayar masa depan WIB, akun admin sebagai pekerja, akun pekerja sebagai pencatat, warna tidak valid, serta audit dengan kegiatan milik project lain. Perubahan parent dan peran yang merusak relasi juga ditolak.

- AC27: Alur utama berfungsi pada lebar HP dan desktop; tidak ada tombol kritis terpotong, status warna tanpa label, atau form tanpa pesan error.
- AC28: Tes akses, integritas, serta concurrency dijalankan pada backend/database yang benar, bukan hanya mock UI.
- AC29: HTTPS, konfigurasi secret, akun admin awal, backup dan satu uji pemulihan diverifikasi sebelum produksi.
- AC30: Smoke test setelah deploy mencakup login kedua peran, buat project, jadwal, catat pembayaran, arsip, dan PDF. Catat lingkungan, tanggal, hasil aktual, serta masalah tersisa.
- AC31: Beranda dan Kalender pada database produksi baru menunjukkan data kosong dan jumlah nol yang dihitung. Setelah admin menyimpan project, penugasan, jadwal, dan pembayaran, data muncul sesuai hak akses setelah refresh serta pada sesi admin lain. Tanggal operasional berasal dari zona yang berlaku. Tidak ada angka, persentase, kru, tanggal demo, atau agenda dari fixture pada produksi. Kegagalan membaca data tampil sebagai error.

- AC32: Hanya admin aktif dengan password yang benar dapat mengunduh backup terenkripsi. Tolak frasa sandi yang sama dengan password akun, kurang dari 16 karakter atau tidak cocok. Jangan sertakan sesi.
- AC33: Uji pemulihan seluruh tabel bisnis ke database kosong termasuk riwayat, login, nominal dan ID baru. Tolak file rusak, frasa salah atau tujuan berisi data. Kegagalan harus membatalkan seluruh impor.
AC34: Klik isi input tanggal/bulan membuka pemilih bawaan pada browser yang mendukung showPicker. Keyboard dan fallback browser tetap berfungsi. Navigasi Gooey tidak menunda permintaan hingga animasi selesai.
AC35: Daftar lebih dari 50 item memiliki navigasi halaman. Filter dipertahankan, angka ringkasan mencakup seluruh hasil dan PDF tidak terpotong mengikuti halaman UI.
