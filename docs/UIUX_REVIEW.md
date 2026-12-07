# Review tugas dan aksesibilitas

Review tahap 7 terhadap [PRD v1.0](PRD.md), [brief](DESIGN_BRIEF.md), [aturan desain](DESIGN_SYSTEM.md), dan [acceptance criteria](ACCEPTANCE.md). Skenario lokal dijalankan di Chrome melalui Playwright pada HP 390 × 844 px dan PC 1440 × 900 px dengan data fiktif. Hasil ini menilai desain dan interaksi browser. AC implementasi masih berstatus belum diuji.

## Tujuh tugas utama

| Tugas dan peran | Langkah dan hasil yang diharapkan | Hasil HP dan PC |
|---|---|---|
| 1. Buat project dan tim · Admin | Buat project → Tim & fee → Jadwal → Tinjau → Detail. Dua peran Budi tetap satu fee Rp1.500.000. Citra punya fee Rp500.000. | **Bukti tahap sebelumnya.** Struktur koneksi dan tangkapan layar kedua ukuran sebelumnya menunjukkan jalur simpan dan variasi satu pekerja serta tanpa pekerja. Batas MCP Starter masih menolak pembacaan frame. Jalur klik Figma belum diuji ulang di browser. Input bebas dan penguncian penugasan masih perlu state desain yang dapat direview. |
| 2. Masuk dengan password sementara · Budi | Isi akun Budi → Masuk → Ganti password → Buka Profil Usaha → Riwayat. Tampilkan fee Budi dan pertahankan filter saat kembali dari detail. | **Berhasil di Chrome.** Workspace tertutup sampai password diganti. Detail menampilkan Rp1.500.000. Fee Citra dan total tim tidak tampil. Pencarian nama tetap terisi setelah kembali. |
| 3. Selesaikan pekerjaan · Admin | Profil Usaha → Ubah status pekerjaan → Selesai. Kedua fee tetap belum dibayar. | **Berhasil di Chrome.** Aksi catat pembayaran tetap tersedia untuk kedua pekerja setelah status menjadi Selesai. |
| 4. Catat pembayaran · Admin | Bayar Budi 5 Desember dengan transfer. Validasi tanggal wajib dan pertahankan isian saat kembali dari tinjau. | **Berhasil di Chrome.** Total Rp2.000.000, dibayar Rp1.500.000, belum dibayar Rp500.000. Setelah pengubah peran dipakai di halaman yang sama, Budi melihat nominal dan tanggal bayarnya sendiri. |
| 5. Arsip dengan tunggakan · Admin | Arsipkan Profil Usaha → kembali ke daftar → Lihat belum dibayar. Project keluar dari Aktif dan tetap dapat dibuka dari tunggakan. | **Berhasil di Chrome.** Detail mempertahankan label Selesai dan Arsip. Sisa Rp500.000 tetap masuk kewajiban. Pembayaran dari arsip dan pemulihan juga telah diuji pada tahap sebelumnya. |
| 6. Rekap November dan PDF · Admin | Rekap November → pilih Budi → Preview PDF. Satu project, fee Rp1.500.000, sisa Rp0, dan tanggal bayar 5 Desember. | **Berhasil sampai pratinjau di Chrome.** Akses HP lewat Lainnya. Konten pratinjau menampilkan tanggal bayar lintas bulan. Pemanggilan cetak dan pemisahan isi laporan diperiksa dengan media print. Dialog sistem dan file PDF hasil simpan masih perlu diuji. |
| 7. Ubah jadwal dan siapkan WhatsApp · Admin | Ubah Shooting dari 25 ke 27 November. Validasi rentang, perlihatkan bentrok Citra, tinjau lalu simpan. Buka pesan Budi. | **Berhasil sampai pratinjau di Chrome.** Bentrok muncul dan jadwal bisa disimpan. Pesan berisi jadwal lama serta baru tanpa fee. Nomor kosong Citra punya penjelasan. Tampilan Budi melihat jadwal baru dan tidak punya aksi ubah. Buka chat dan kirim aktual masih perlu diuji dengan data yang sah. |

## Aksesibilitas dan keterbacaan

| Pemeriksaan | Temuan dan status |
|---|---|
| Fokus keyboard di detail pembayaran HP | **P1, diperbaiki.** Tab ke tombol **Tandai sudah dibayar** dan **Koreksi fee** semula menempatkan tombol di bawah navigasi tetap. Tambahan ruang scroll dan ruang bawah konten membuat fokus terlihat. Pengujian ulang Tab pada daftar pekerja, detail pembayaran, dan Kalender tidak menemukan pusat kontrol yang tertutup pada urutan yang diuji. |
| Ukuran target | **P2, diperbaiki pada 390/1440 px.** Pengubah peran 38 px, tombol Bulan/Agenda 36 px, serta tanggal Kalender PC 28 × 28 px dinaikkan ke target 44 px. Kartu kegiatan PC juga memakai tinggi minimum 44 px. Pada grid Bulan 320 px, tujuh kolom menghasilkan tanggal sekitar 36 × 44 px. Agenda tetap tersedia sebagai tampilan awal HP. |
| Label, kontras, dan gerak | Kontrol sampel memiliki label teks. Status pekerjaan dan pembayaran ditampilkan terpisah. Pengujian Tab menemukan outline solid pada kontrol yang diperiksa. Pasangan warna solid memakai hasil ukur [aturan desain](DESIGN_SYSTEM.md). Kontras seluruh kombinasi kaca dan penggunaan pembaca layar masih perlu review. Pengurangan gerak telah diuji pada tahap Akun. |
| Nama panjang dan ruang layar | Nama pekerja panjang dan email panjang bisa dibuat dan tampil tanpa overflow pada daftar 390 dan 1440 px. Detail pembayaran dan Kalender Bulan juga tanpa overflow pada kedua lebar. Kalender Bulan diperiksa tambahan pada 320, 768 dan 1024 px. |
| Kembali dan keadaan gagal | Riwayat mempertahankan filter setelah kembali. Kembali dari tinjau pembayaran menjaga tanggal. Tanggal bayar kosong dan rentang terbalik ditolak. Hasil filter kosong, akun nonaktif, sesi habis, dan nomor kosong punya tampilan dalam prototype. Loading, gagal memuat, akses ditolak, dan pemulihan data basi perlu dicantumkan dalam paket state handoff. |

## Prioritas untuk revisi akhir

| Prioritas | Temuan | Kriteria siap handoff |
|---|---|---|
| P1 | Pembuatan project baru tersedia di Figma dan data contoh tersebar di tiga prototype lokal. Berpindah halaman dapat mengembalikan data demo ke awal. | Beri satu indeks review dengan titik mulai per peran dan penjelasan cakupan tiap demo. Sertakan alur serta state penugasan yang sudah terkunci, termasuk kapan **Tambah pekerja** dan **Tambah peran** tersedia. |
| P1 | Detail pekerja lokal menampilkan fee dan tim. Brief, Drive, dan jadwal lengkap masih tersebar di rancangan. | Tunjukkan satu detail pekerja yang memuat konteks tugas, fee pribadi, jadwal, tim, dan state Drive kosong sesuai brief. |
| P2 | Peran dan ringkasan Beranda belum konsisten saat pengguna berpindah antarprototype. Sebagian menu Beranda menuju daftar project. | Dokumentasikan atau rapikan jalur kembali ke Beranda admin/pekerja, Lainnya, dan cakupan ringkasan agar mudah ditelusuri. |
| P2 | Hasil PDF yang disimpan, chat WhatsApp, dan target sempit pada grid Bulan 320 px masih terbuka. | Periksa satu PDF keluaran dengan filter yang sama, telusuri pengiriman manual pada tahap integrasi, dan tentukan perlakuan mode Bulan di layar sangat sempit. |

Keputusan yang masih terbuka mengikuti [handoff](HANDOFF.md). Alur ini memakai status, fee, dan batas akses PRD sebagai baseline. Simulasi UI tidak menguji sesi server, respons data pekerja, transaksi, atau konkurensi.
