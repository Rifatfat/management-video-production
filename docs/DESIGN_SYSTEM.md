# Aturan desain v0.3

Revisi v0.3 menyamakan gaya seluruh prototype lokal dengan Beranda. Navigasi dan panel utama memakai kaca grafit. Input, sel kalender, dan bagian yang padat memakai permukaan yang lebih pekat. Indikator aktif bergerak seperti pada referensi video. Figma masih memakai versi sebelumnya. [PRD](PRD.md) mengatur perilaku produk dan [wireframe](WIREFRAME.md) mengatur struktur layar.

## Django — Liquid Glass hitam-perak

Referensi monokrom yang dipilih pengguna memakai wallpaper hitam dengan sapuan perak diagonal. Seluruh halaman web Django berbagi panel grafit tembus cahaya dengan tepian perak, navigasi aktif dan aksi utama putih-perak, serta teks putih. Input, kartu data padat, dan sel Kalender memakai permukaan lebih pekat agar terbaca. Warna status dan warna project di Kalender tetap memakai label teks. Wallpaper dipasang sebagai aset terpisah, dengan komposisi melebar di desktop dan potongan vertikal di HP.

Gunakan font sistem Apple pada perangkat yang mendukungnya, dengan Inter dan font sistem sebagai cadangan. Besaran dan posisi panel mengikuti lebar perangkat dan isi PostgreSQL. PDF memakai halaman putih agar siap dicetak. Aturan grafit berikut menjelaskan palet prototipe lokal.

## Warna dan material

| Token | Nilai | Pemakaian |
|---|---|---|
| `Latar` | `#252931` dengan gradasi `#3C4654` | Latar grafit di seluruh prototype lokal |
| `Permukaan` | `#303640` | Isian form, sel data, dan fallback panel |
| `Permukaan tinggi` | `#353D49` | Kontrol dan baris yang perlu dipisahkan |
| `Kaca navigasi` | `#282F3C` pada 64% di PC dan 86% di HP | Blur latar 16 px, saturasi 120%, pantulan biru keabu-abuan di tepi atas. |
| `Kaca panel` | `#282F3C` pada 55% | Panel utama, blur 16 px, saturasi 125%, tepian tipis, gradasi dan hover 200 ms. |
| `Teks` / `Teks sekunder` | `#F7F4EA` / `#D7DCE4` | Judul, nilai, label, dan informasi pendukung |
| `Aksen` / `Teks di atas aksen` | `#D3F879` / `#1B2313` | Indikator aktif dan aksi utama |
| `Garis` / `Batas kontrol` | `#4B5563` / `#919CAB` | Pemisah dekoratif / batas isian dan kontrol yang perlu terlihat |
| `Informasi` / `Sukses` | `#A9C9FF` / `#ADE0AA` | Berjalan / selesai atau sudah dibayar |
| `Perhatian` / `Bahaya` | `#F3CA84` / `#FFAAA3` | Ditunda atau belum dibayar / lewat deadline, error atau tindakan destruktif |

Gunakan warna status bersama label teks. **Belum mulai**, **Tanpa bayaran** dan **Arsip** memakai warna netral. Label pekerjaan dan pembayaran tampil terpisah. Penanda kalender memakai warna yang konsisten per project, dilengkapi nama dan label **Deadline** bila berlaku.

## Tipografi dan tata letak

- Pakai **Inter**. Judul halaman 32/40 px di PC dan 28/36 px di HP. Judul bagian 18/24 px semibold. Isi 16/24 px, label sekunder 14/20 px, label ringkas 12/16 px. Gunakan angka tabular untuk kolom fee saat implementasi.
- Gunakan jarak 4, 8, 12, 16, 24, 32 dan 40 px. Radius 12 px untuk kontrol, 16 px untuk kartu, 24 px untuk wadah navigasi, dan bentuk kapsul untuk indikator aktif serta label status.
- Review di 390 dan 1440 px. Periksa juga 320, 768, dan 1024 px saat prototype responsif tersedia. Konten HP memakai satu kolom dengan margin 16 px. PC memakai sidebar sekitar 224 px dan margin konten 32 px. Letakkan tabel menjadi kartu ketika lebar mulai mengganggu keterbacaan atau akses aksi.
- Admin PC memakai sidebar berlabel. Di HP, tampilkan Beranda, Project, Kalender, dan Lainnya. Pekerja memakai Beranda, Kalender, dan Riwayat. Menu aktif punya label yang terbaca, dan menu bawah menyediakan ruang aman agar aksi terakhir tetap terlihat.
- Gunakan ikon garis sederhana dengan label pada navigasi. Satu aksi utama per area tugas. Tampilkan aksi sekunder dengan tombol netral. Tetapkan format `Rp1.500.000`, `25 Nov 2026`, dan `09.00 WIB` sebagai contoh tampilan.

## Gerak dan aksesibilitas

Beranda admin memakai empat kartu **Total fee project**, **Sudah dibayar**, **Belum dibayar**, dan **Status pekerjaan**. Di PC kartu berjajar dengan tiga nominal sejajar. Di HP total dan sudah dibayar berdampingan. Tunggakan dan status masing-masing memakai satu baris penuh. Tiga kartu fee memakai cakupan yang sama termasuk arsip. Status pekerjaan menghitung project di luar arsip dan menampilkan lewat deadline sebagai indikator tambahan. Tautan rincian membuka daftar tunggakan, dan nominal di daftar ringkas membuka penugasan terkait. Beranda pekerja mendahulukan jadwal serta tugas aktif, lalu deadline dan fee pribadi.

Latar Beranda memakai grafit `#252931` dengan gradasi ke abu kebiruan `#3C4654`. Keempat kartu ringkasan memakai kaca gelap bernuansa grafit, blur 16 px, tepian tipis, dan gradasi warna halus. Saat hover dengan mouse atau fokus masuk ke tautan, gradasi abu, hijau, amber, atau biru menguat selama 200 ms. Pengurangan gerak menerapkan warna seketika. Nominal tetap menjadi fokus kartu fee. Proporsi terbayar memakai teks persentase serta bilah yang mengikuti perhitungan. Kartu status memakai grid jumlah dengan label untuk setiap status.

Agenda Kalender dan pratinjau di Beranda admin memakai baris yang sama. Tanggal ada di kiri. Judul, jenis penanda, project, jam/zona, lokasi bila ada, dan nama kru dapat membungkus di HP. Deadline dan kegiatan punya label yang berbeda, dan project ditunda tetap terbaca.

Panel Beranda kedua peran, Project, Pembayaran, Arsip, Rekap, Agenda, Login, Pekerja, Akun, Riwayat, dan indeks review memakai material bersama. Baris agenda dan tombol di dalam panel Beranda memakai permukaan lebih pekat. Kalender Bulan memakai warna grafit dengan garis pemisah antarhari. PDF memakai halaman putih agar siap dicetak.

Di Kalender Bulan, penanda dalam sel memuat ringkasan kegiatan. Setelah hover selama satu detik, panel kaca selebar maksimal 300 px menampilkan tanggal lengkap, kegiatan, deadline, dan catatan bila tersedia. Fokus keyboard langsung membuka panel. Panel memakai blur 22 px, tepian terang, serta animasi geser dan fade 360 ms yang dihilangkan saat preferensi pengurangan gerak aktif. Panah bawah dari tanggal masuk ke tautan agenda, Escape menutup panel, dan aktivasi tanggal membuka rincian harian. Di HP, ketuk tanggal untuk membuka rincian harian.

| Interaksi | Default prototype |
|---|---|
| Pindah menu | Satu kapsul lime tetap terang selama bergerak, vertikal di PC dan horizontal di HP. Ujung depan mencapai tujuan sekitar 180 ms, ujung belakang menyusul hingga total 280 ms. Label berubah gelap pada area yang dilalui kapsul. |
| Ganti halaman | Konten lama memudar dan blur sampai 5 px dalam 110 ms. Konten baru beserta judul tersingkap dari pojok kiri atas oleh gelombang bertepi lembut selama 750 ms setelah jeda 70 ms. Konten naik 7 px dan membesar dari skala 98,5%. Pada Login, gelombang mengikuti batas kartu. Navigasi tetap tajam. Efek berlaku dalam dokumen dan antarhalaman lokal di browser yang mendukung View Transitions. |
| Angka ringkasan | Nominal fee dan jumlah per status di Beranda serta nominal kartu ringkasan Project dan Rekap naik dari nol ke hasil perhitungan dalam 750 ms setelah jeda 110 ms saat layar dibuka. Nilai nol langsung terlihat. Cadangkan ruang sesuai nilai akhir dan sediakan nilai akhir untuk pembaca layar. |
| Respons kontrol | Hover, tekan, dan fokus memakai perubahan warna atau garis yang terlihat. Target sentuh minimal 44 × 44 px. |
| Pengurangan gerak | Pindahkan indikator langsung ke posisi akhir. Tampilkan konten langsung saat preferensi pengurangan gerak aktif. |

Targetkan kontras teks minimal 4,5:1 dan batas kontrol penting minimal 3:1 terhadap permukaan sekitarnya. Uji teks di atas kaca pada area latar paling terang. Fokus keyboard memakai garis aksen 2 px dengan jarak 2 px dan terlihat di luar kontrol. Error form tampil dekat field, dengan alasan dan tindakan berikutnya.

## Penerapan dan perubahan

- Pakai variabel warna, style teks, dan komponen lokal Figma yang sama di layar admin dan pekerja. Buat perubahan di sumber komponen dan terapkan ke instance terkait.
- UI pekerja hanya menampilkan fee, status bayar, dan tanggal bayar miliknya. Data fiktif mengikuti [brief desain](DESIGN_BRIEF.md).
- Saat nilai atau pola diubah, perbarui dokumen ini dan sumber di Figma dalam sesi yang sama. Catat alasan serta layar yang terdampak di [handoff](HANDOFF.md). Perubahan aturan bisnis mengikuti PRD dan acceptance criteria.
- Nama/logo, nilai palet, tipografi, dan durasi masih bisa ditinjau dari draft konkret. Pada review, cek keterbacaan di HP dan PC, hierarki aksi, label status, fokus, dan pengurangan gerak.

Referensi kerja mencakup video Instagram `@_code_and_chill_`, serta panduan Glassmorphism, Reduced Motion, dan Focus States dari UI/UX Pro Max.
