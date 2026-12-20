# QA alur dan relasi database

19 Desember 2026 WIB · Versi lokal setelah perbaikan Rekap dan PDF · Django 5.2.19 dan PostgreSQL 17.12 di Docker terisolasi.

**Hasil perbaikan lokal.** Enam temuan aplikasi dan lima perlindungan database di bawah sudah ditangani. Suite terbaru lulus 44/44 dalam 54,723 detik pada PostgreSQL 17.12. Dua pemeriksaan tambahan migrasi dan perubahan parent juga lulus. Bagian temuan berikut menyimpan reproduksi kondisi sebelum perbaikan. Skala sasaran sesuai PRD adalah tiga admin dan kurang dari 20 pekerja.

## Implementasi dan batas verifikasi

- Beranda kedua peran, detail project dan pratinjau WhatsApp memakai transaksi baca REPEATABLE READ sampai template selesai dirender.
- Saat simpan jadwal, aplikasi mengunci akun kru dalam urutan ID dan memeriksa konflik terbaru. Token tinjauan bertanda tangan memuat data kegiatan dan konflik yang dikonfirmasi. Jika ada konflik baru, respons 409 meminta admin membuka ulang formulir dan meninjau. Konfirmasi konflik terbaru memungkinkan penyimpanan.
- Pengingat mengurutkan waktu mulai setelah konversi WIB. Form menolak tahun di luar 0002–9998 untuk kegiatan dan tanggal project.
- Migrasi 0004 menambahkan constraint warna dan trigger PostgreSQL untuk tanggal bayar, peran pekerja/pencatat, dan relasi audit-kegiatan. Perubahan role akun dan parent kegiatan juga diperiksa. Metadata pembayaran lama yang kosong tetap didukung.
- Tes migrasi membuktikan rollback ke 0003, penolakan warna salah pada data lama, lalu pemasangan kembali setelah koreksi fixture. Data lama yang tidak sesuai perlu diperiksa sebelum migrasi aktual. Semua eksekusi memakai database uji terisolasi. Migrasi pada database laptop pengguna dan Supabase serta pembaruan GitHub masih belum dilakukan.
- Sebelas tes regresi baru disimpan di projects/test_integrity_review.py. Dua pengujian migrasi tambahan dijalankan dengan harness sementara. Uji visual browser dan kapasitas produksi masih terbuka.

## Temuan aplikasi

### 1. Beranda admin dan pekerja bisa saling bertentangan dalam satu halaman · tinggi

Siapkan satu penugasan Rp450.000. Di Beranda admin, selesaikan pembayaran lewat sesi kedua setelah query total dan sebelum daftar tunggakan. Hasilnya masih Rp450.000 belum dibayar, tetapi daftar menampilkan “Tidak ada fee yang belum dibayar.” Pada percobaan terpisah di Beranda pekerja, catat pembayaran setelah rincian penugasan dibaca. Baris project tetap “Belum dibayar” sementara total sudah dibayar Rp450.000.

Setelah refresh, tanggal, pelaku, satu entri audit, Riwayat, Beranda dan Rekap sesuai. Risiko utama adalah admin mengambil keputusan transfer berdasarkan informasi yang bertentangan. Baca seluruh hasil [home_data](../projects/selectors.py#L48) dalam satu snapshot dan uji kedua peran.

### 2. Detail admin mencampur status aktif dan pembayaran setelah arsip · tinggi

Sesudah admin A membaca project, admin B mengarsipkan lalu membayar penugasan melalui aplikasi. Respons A berisi project dengan archived_at kosong, pembayaran lunas dan riwayat arsip serta pembayaran. Setelah refresh, status arsip tampil. Halaman lama masih menawarkan aksi yang salah untuk project tersebut. Pemeriksaan versi saat menulis tetap diperlukan.

Gunakan satu snapshot untuk [detail admin](../projects/views.py#L141), termasuk tim, peran, kegiatan dan riwayat. Evaluasi query riwayat sebelum transaksi baca selesai karena saat ini template yang memicu eksekusinya.

### 3. Pratinjau WhatsApp menampilkan jadwal lama sebagai jadwal baru · tinggi

Admin A membuka pratinjau. Setelah pembacaan kegiatan, admin B mengubah judul “Acara Awal” menjadi “Acara Baru” melalui formulir. Pratinjau pertama menyebut “Acara Awal” di kedua bagian. Refresh menghasilkan pasangan yang benar. Pesan yang disalin dari tampilan pertama bisa menyesatkan kru. Pengujian berhenti di pratinjau.

Baca kegiatan, penerima dan riwayat terakhir dalam satu snapshot di [activity_whatsapp](../projects/calendar_views.py#L175). Uji juga perubahan jam, lokasi dan zona saat pratinjau dibuka.

### 4. Dua jadwal bentrok tersimpan tanpa peringatan · sedang

Dua admin meninjau project berbeda dengan pekerja yang sama, tanggal sama dan jam 09.00–10.00 WIB. Keduanya meninjau sebelum penyimpanan pertama. Kedua tinjauan kosong, kedua penyimpanan sukses, dua kegiatan tercatat. Versi tiap project tidak mendeteksi perubahan pada project lain.

Di [alur tinjau dan simpan](../projects/calendar_views.py#L118), periksa ulang konflik saat menyimpan. Serialisasi pemeriksaan untuk kru terkait dengan urutan kunci konsisten. Bila ada bentrok baru, tampilkan ulang peringatan dan izinkan admin mengonfirmasi sesuai AC20. Simpan identitas bentrok yang telah ditinjau agar admin tidak terjebak dalam konfirmasi berulang.

### 5. Pengingat terdekat bisa melewatkan agenda paling awal · sedang

Untuk hari berikutnya, masukkan kegiatan pukul 08.00 dan 09.00 WIB serta 09.00 dan 10.00 WIT. Kegiatan 09.00 WIT setara 07.00 WIB. Beranda pekerja memilih 08.00 dan 09.00 WIB, sehingga agenda 07.00 WIB hilang dari dua pengingat. Beranda admin juga mengurutkan 09.00 WIT setelah 09.00 WIB.

[Pengurutan](../projects/schedule.py#L82) memakai jam lokal setelah konversi tanggal. Urutkan kegiatan berjam berdasarkan waktu mulai lengkap dalam WIB sebelum membatasi jumlah hasil. Pertahankan label zona asli dan aturan kegiatan sepanjang hari.

### 6. Form kegiatan dan Kalender punya rentang tahun berbeda · rendah

Tinjau dan simpan kegiatan bertanggal 0001-01-01 atau 9999-12-31. Tinjauan menghasilkan HTTP 200, simpan 302 dan Kalender bulan bersangkutan 400. Salah ketik tahun bisa membuat jadwal sulit ditemukan. Samakan batas validasi [form kegiatan](../projects/forms.py#L39) dan [Kalender](../projects/calendar_views.py#L35) serta periksa deadline project.

## Peta relasi dan pemeriksaan integritas

| Relasi | Hasil pemeriksaan | Batas perlindungan |
| --- | --- | --- |
| Akun → audit akun | Dua foreign key untuk pelaku dan target. Email unik tanpa membedakan kapital. Reset dan nonaktif memutus sesi lama pada tes. | Verifikasi peran dilakukan aplikasi. |
| Project ↔ pekerja melalui penugasan | Pasangan project dan pekerja unik. Satu fee per penugasan. Fee negatif ditolak PostgreSQL. | Penulisan langsung dapat memilih akun admin sebagai pekerja. Form aplikasi menyaring pekerja aktif. |
| Penugasan → peran | Indeks unik gabungan penugasan dan nama peran tanpa membedakan kapital. Dua peran tetap dihitung satu fee. | Aplikasi membuat peran pertama bersama penugasan dalam transaksi. |
| Penugasan → pembayaran → admin | Tanggal bayar adalah penanda lunas. Fee nol tidak bisa dilunasi. Koreksi mencatat alasan dan kondisi sebelum serta sesudah. | Penulisan langsung menerima tanggal besok atau pekerja sebagai pencatat. Form menolak tanggal mendatang. Data lama sebelum migrasi metadata perlu diperhitungkan. |
| Project → kegiatan → kru | Kegiatan terhubung ke project. Kru diambil dari penugasan saat dibaca. Constraint rentang tanggal, jam dan zona tervalidasi. | Peringatan lintas project bisa kedaluwarsa. Warna project di luar pilihan diterima lewat penulisan langsung. |
| Project → audit project → kegiatan | Foreign key pelaku, project dan kegiatan serta identitas permintaan unik per pelaku tersedia. | Penulisan langsung menerima referensi kegiatan milik project lain di baris audit. Jalur ubah aplikasi mencari kegiatan melalui project terkait. |
| Arsip → Riwayat → Rekap dan PDF | Arsip mempertahankan penugasan, fee dan histori. Filter pekerja membatasi nilai. Dua tes snapshot Rekap dan PDF lulus. | Setiap permintaan baru membaca kondisi terbaru. |

Pemeriksaan katalog PostgreSQL menemukan 10 foreign key pada tabel bisnis akun dan project, di luar tabel bawaan grup dan izin. Semua constraint yang diperiksa berstatus valid. Lima kombinasi data di luar aturan diterima saat uji penulisan langsung dan dibatalkan lewat rollback. Ini risiko untuk impor, skrip pemeliharaan dan pindah database. Uji ini tidak membuktikan bahwa pengguna web dapat melakukan penulisan tersebut. Validasi data saat impor dan lakukan rekonsiliasi setelah restore. Tambahkan constraint sederhana jika kompatibel dengan data lama.

## Bukti dan cakupan

- Suite bawaan melalui `python manage.py test accounts projects --parallel 2` lulus 33/33 dalam 42,317 detik. Mencakup login, penggantian password, akun nonaktif, akses pekerja, project, penugasan, perubahan status, arsip dan pemulihan, fee, pembayaran, rollback, retry, konflik versi, Kalender, WhatsApp, Rekap dan PDF.
- Sebelas pemeriksaan diagnostik tambahan dijalankan di salinan sementara. Untuk kasus bersamaan, pembacaan dijeda setelah query terkait agar sesi kedua dapat menyelesaikan perubahan. Angka 33 hanya menghitung suite bawaan.
- Matriks 2 cakupan arsip × 3 pilihan pekerja × 4 pilihan pembayaran menghasilkan 24 kecocokan antara daftar Project atau Arsip dan Rekap untuk ID project, jumlah project dan total fee. Data meliputi nama project sama, empat status, dua peran, tanpa penugasan, fee nol, lunas dan tertunggak. PDF diverifikasi oleh suite pada skenario terpilih.
- Pemeriksaan migrasi kering menemukan model accounts dan projects selaras dengan migrasi. Database yang diperiksa dibangun dari migrasi bersih. Isi database laptop pengguna dan Supabase belum diperiksa. Uji menggunakan Django Client, tanpa pengiriman WhatsApp, pengujian visual browser atau pengujian kapasitas produksi.
