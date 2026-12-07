# Navigasi dan wireframe v0.1

Usulan desain berdasarkan [PRD v1.0](PRD.md) dan [brief desain](DESIGN_BRIEF.md). Semua contoh memakai data fiktif. Struktur layar, label menu, dan penempatan aksi masih untuk review. Nama tampilan sementara adalah **Management Video Production**.

## Navigasi

| Peran | PC | HP | Titik masuk detail |
|---|---|---|---|
| Admin | Sidebar **Beranda · Project · Kalender · Pekerja · Rekap**. Akun di bagian bawah sidebar. | Menu bawah **Beranda · Project · Kalender · Lainnya**. Lainnya berisi Pekerja, Rekap, dan Akun. | Pembayaran di detail project. Arsip di tab daftar Project. Tunggakan di Beranda membuka daftar terfilter termasuk arsip. |
| Pekerja | Sidebar **Beranda · Kalender · Riwayat**. Akun di bagian bawah sidebar. | Menu bawah **Beranda · Kalender · Riwayat**. Tombol Akun di header. | Project aktif di Beranda. Kalender dan Riwayat juga dapat membuka detail project sendiri. |

Login memakai email dan password. Login dengan password sementara menuju layar **Ganti password sementara** sebelum masuk ke Beranda. Bantuan akses mengarah ke admin. Tombol kembali dari detail memulihkan filter dan posisi daftar asal. Di HP, beri jarak di bawah konten agar menu tetap tidak menutupi tombol terakhir.

## Admin di PC

```text
┌──────────┬────────────────────────────────────────────────────────────────┐
│ Beranda  │ Beranda                                      [+ Buat project] │
│ Project  │ Belum mulai 1 · Berjalan 2 · Ditunda 1 · Selesai 3               │
│ Kalender │                                                                │
│ Pekerja  │ Fee Rp2.000.000     Sudah Rp1.500.000     Belum Rp500.000 [>]    │
│ Rekap    │ Semua project · termasuk arsip                                 │
│          ├──────────────────────────────┬─────────────────────────────────┤
│          │ Perlu perhatian              │ Jadwal terdekat                 │
│          │ Video Produk · Lewat deadline│ 25 Nov · Shooting · 09.00 WIB  │
│          │ [Buka project]               │ 27 Nov · Deadline · Profil Usaha│
│          │                              │ [Buka kalender]                 │
│          ├──────────────────────────────┴─────────────────────────────────┤
│ Akun     │ Beban project aktif · Budi 2 · Citra 1       [Lihat pekerja]    │
└──────────┴────────────────────────────────────────────────────────────────┘
```

Detail project menempatkan status pekerjaan dan aksi **Ubah status** di header. Area utama memuat **Ringkasan · Tim & pembayaran · Jadwal · Riwayat perubahan**. Pada Tim & pembayaran, satu baris mewakili satu pekerja. Daftar peran, nominal fee, status bayar, tanggal bayar, dan aksi pencatatan ada di baris tersebut. Brief, Drive, dan catatan internal ada di Ringkasan.

## Admin di HP

```text
┌──────────────────────────────┐
│ Beranda                      │
│ [+ Buat project]             │
│                              │
│ Perlu perhatian              │
│ Video Produk · Lewat deadline│
│                              │
│ Jadwal terdekat              │
│ 25 Nov · Shooting · 09.00 WIB│
│ 27 Nov · Deadline            │
│                              │
│ Pembayaran · Termasuk arsip  │
│ Total fee        Rp2.000.000 │
│ Sudah dibayar    Rp1.500.000 │
│ Belum dibayar      Rp500.000 │
│ [Lihat belum dibayar]        │
│ ↓ Status project dan beban   │
├──────────────────────────────┤
└──────────────────────────────┘
[Beranda] [Project] [Kalender] [Lainnya]
```

Pada detail project, bagian Ringkasan, Tim & pembayaran, Jadwal, dan Riwayat perubahan tersusun ke bawah dengan tautan lompat. Kartu pekerja menampilkan nama, peran, nominal, status bayar, tanggal bayar jika ada, dan aksi yang berlaku. Catat pembayaran dan koreksi memakai layar form berjudul dengan tombol Kembali.

### Detail dan pembayaran admin

```text
PC · Project / Profil Usaha · Selesai                         [Ubah status]
[Ringkasan] [Tim & pembayaran] [Jadwal] [Riwayat perubahan]        [Arsipkan]
Pekerja  Peran                  Fee          Pembayaran        Aksi
Budi     Editor, Videografer    Rp1.500.000  Belum dibayar     [Tandai sudah dibayar]
Citra    Talent                 Rp500.000    Belum dibayar     [Tandai sudah dibayar]

HP · Tim & pembayaran          HP · Catat pembayaran
┌──────────────────────────┐    ┌──────────────────────────┐
│ ‹ Profil Usaha           │    │ ‹ Tim & pembayaran       │
│ Budi                     │    │ Budi · Profil Usaha      │
│ Editor · Videografer     │    │ Rp1.500.000              │
│ Rp1.500.000              │    │ Tanggal bayar [        ] │
│ Belum dibayar            │    │ Metode       [        ] │
│ [Tandai sudah dibayar]   │    │ Keterangan  [Opsional] │
│ ↓ Citra                  │    │ [Simpan pembayaran]      │
└──────────────────────────┘    └──────────────────────────┘
```

## Pekerja di PC

```text
┌──────────┬────────────────────────────────────────────────────────────────┐
│ Beranda  │ Beranda · Budi                                                 │
│ Kalender ├─────────────────────────────────┬──────────────────────────────┤
│ Riwayat  │ Project aktif saya              │ Jadwal saya                   │
│          │ Profil Usaha                    │ 25 Nov · Shooting · 09.00 WIB │
│          │ Berjalan                        │ 27 Nov · Deadline             │
│          │ Editor · Videografer             │ [Buka kalender]               │
│          │ [Buka project]                  │                               │
│          ├─────────────────────────────────┴──────────────────────────────┤
│ Akun     │ Fee saya · Rp1.500.000 · Belum dibayar        [Buka riwayat]    │
└──────────┴────────────────────────────────────────────────────────────────┘
```

Detail project menampilkan brief, klien, status pekerjaan, Drive, jadwal, dan daftar rekan beserta perannya. Panel **Fee saya** menampilkan nominal, status dan tanggal bayar Budi jika tersedia. Jika project diarsipkan, label **Arsip** tampil bersama status pekerjaan saat dibuka dari Riwayat.

## Pekerja di HP

```text
┌──────────────────────────────┐
│ Beranda · Budi        [Akun] │
│                              │
│ Jadwal saya                  │
│ 25 Nov · Shooting · 09.00 WIB│
│ 27 Nov · Deadline            │
│                              │
│ Project aktif saya           │
│ Profil Usaha · Berjalan      │
│ Editor · Videografer         │
│ Fee saya · Rp1.500.000       │
│ Belum dibayar                │
│ [Buka project]               │
│                              │
│ [Lihat riwayat]              │
├──────────────────────────────┤
│ Beranda   Kalender   Riwayat │
└──────────────────────────────┘
```

Detail HP menampilkan nama dan status project, Fee saya, jadwal, brief dan Drive, lalu rekan dan peran. Riwayat memakai kartu project dengan status pekerjaan dan status pembayaran pribadi yang diberi label berbeda. Detail kegiatan membuka jadwal dan tautan ke project terkait.

### Detail project pekerja

```text
PC · ‹ Riwayat / Profil Usaha              Selesai · Arsip
┌────────────────────────────────┬───────────────────────────┐
│ Brief · Klien Demo             │ Fee saya · Rp1.500.000     │
│ [Buka folder Drive]            │ Sudah dibayar · 5 Des 2026│
│ Jadwal · 25 Nov · Shooting     │ Tim project               │
│ Deadline · 27 Nov              │ Budi · Editor, Videografer│
│                                │ Citra · Talent            │
└────────────────────────────────┴───────────────────────────┘

HP · ‹ Riwayat
┌──────────────────────────────┐
│ Profil Usaha                 │
│ Selesai · Arsip              │
│ Fee saya · Rp1.500.000       │
│ Sudah dibayar · 5 Des 2026   │
│ Jadwal · 25 Nov · Shooting   │
│ Deadline · 27 Nov            │
│ Brief · Klien Demo           │
│ [Buka folder Drive]          │
│ Tim project                 │
│ Budi · Editor, Videografer   │
│ Citra · Talent               │
└──────────────────────────────┘
```

## Layar pendukung

| Layar | PC | HP |
|---|---|---|
| Daftar Project admin | Tab **Aktif / Arsip**, pencarian nama, filter bulan/tahun masuk, status pekerjaan, pekerja, dan pembayaran. Tabel menaut ke detail. | Tab dan pencarian di atas kartu. Tombol **Filter** membuka pilihan dengan ringkasan filter aktif. **Buat project** ada di header daftar. |
| Form project admin | Data project → Tim & fee → Jadwal → Ringkasan sebelum simpan. Satu entri tim berisi pekerja, peran, dan satu fee. | Urutan sama dalam satu kolom. Tiap jadwal tampil sebagai kartu terpisah. Error tampil di dekat isian. |
| Kalender kedua peran | Bulan sebagai tampilan awal, dengan agenda dan rincian tanggal terpilih. Nama project tampil pada penanda; **Deadline** diberi label. | Agenda sebagai tampilan awal, pilihan Bulan untuk lompat tanggal. Penanda tanggal membuka daftar lengkap kegiatan dan deadline hari itu. |
| Pekerja admin | Daftar dan profil pekerja, project yang ditangani, aksi buat/reset/nonaktifkan. | Kartu pekerja menuju profil. Aksi akun tersedia di profil. |
| Rekap admin | Filter bulan/tahun masuk, status pekerjaan, pekerja, pembayaran, dan cakupan arsip. Total dan cakupan di atas tabel. Aksi **Lihat PDF** dan **Unduh PDF**. | Filter ringkas, total, kartu dikelompokkan per project, lalu detail penugasan. Aksi PDF tetap tersedia. |
| Riwayat pekerja | Daftar project sendiri, termasuk arsip. Pencarian nama, periode masuk, dan status pekerjaan. | Filter di atas kartu, status bayar pribadi tersedia pada setiap kartu. |
| Login dan ganti password sementara | Form satu kolom dengan label email/password dan bantuan akses melalui admin. | Form satu kolom, error di dekat isian, tombol masuk/simpan dapat dijangkau saat keyboard terbuka. |

## Skenario untuk review

1. **Buat project dan jadwal.** Admin membuat Profil Usaha, menambahkan Budi sebagai editor dan videografer dengan satu fee Rp1.500.000 dan Citra sebagai talent dengan fee Rp500.000. Tambahkan kegiatan 25 dan 27 November, lalu tinjau sebelum simpan. Semua anggota otomatis mengikuti keduanya. Tambahkan peran pada Budi dan periksa nominal tetap. Tampilkan deadline sebagai penanda tersendiri. Contoh jadwal tanpa jam berlabel **Sepanjang hari**.
2. **Masuk sebagai pekerja.** Admin membuat akun dan melihat password sementara saat pembuatan atau reset. Budi menggantinya pada login pertama. Di detail Profil Usaha, Budi melihat Citra sebagai talent dan hanya melihat fee, status, serta tanggal bayar miliknya sendiri. Drive yang kosong berlabel **Folder Drive belum tersedia**.
3. **Selesaikan project dan catat pembayaran.** Setelah status pekerjaan menjadi **Selesai**, dua fee tetap **Belum dibayar**. Dari kartu Budi, **Tandai sudah dibayar** menampilkan pekerja, project dan nominal, lalu meminta tanggal bayar, metode, serta keterangan opsional. Setelah simpan berhasil, status dan tanggal bayar Budi tampil. Citra tetap **Belum dibayar**. Untuk Rp0, kartu menampilkan **Tanpa bayaran**. Koreksi menampilkan nilai lama/baru dan alasan sesuai jenis koreksi. Usulan koreksi fee lunas mengikuti PRD §7, termasuk konfirmasi apakah status lunas masih benar.
4. **Arsip dan kewajiban.** Dialog arsip memperingatkan jika project masih memiliki pekerjaan atau pembayaran yang perlu ditindaklanjuti. Setelah diarsipkan, buka **Belum dibayar** dari Beranda dan catat pembayaran Citra melalui detail arsip. Budi masih dapat membuka project dari Riwayat. Admin dapat memulihkan project; status pekerjaan, pembayaran, dan riwayat penguncian penugasan tetap mengikuti PRD.
5. **Rekap periode masuk.** Filter November 2026 menampilkan project yang masuk November, termasuk pembayaran Budi pada 5 Desember jika laporan dilihat setelah pembayaran. Sebelum pembayaran Citra, contoh totalnya Rp2.000.000 fee, Rp1.500.000 sudah dibayar, dan Rp500.000 belum dibayar. PDF mengikuti filter, menunjukkan periode dan waktu cetak, serta memuat nama project, klien, tanggal masuk, status pekerjaan, pekerja, peran, fee, status dan tanggal bayar. Saat memilih Budi, label jumlah project menjadi **Project yang melibatkan Budi** dan total fee mengikuti Budi.
6. **Ubah jadwal dan buka WhatsApp.** Buka kegiatan, tampilkan jadwal lama dan baru, simpan perubahan, lalu buka **Chat WhatsApp** dari pekerja tujuan. Template memuat project, kegiatan, tanggal, jam/zona, dan tautan aplikasi. Admin menekan **Kirim** di WhatsApp. Nomor kosong/tidak valid menampilkan alasan. Project ditunda tetap berlabel **Ditunda** di jadwal. Jika ada bentrok waktu, beri peringatan dan tetap sediakan Simpan; kegiatan tanpa jam hanya diberi informasi tentang jadwal lain di tanggal yang sama.

## Keadaan yang perlu terlihat saat review

- Daftar kosong, hasil filter kosong, memuat, gagal memuat dengan **Coba lagi**, dan konfirmasi berhasil setelah simpan. Aksi tambah hanya tersedia untuk admin.
- Form menandai field salah di tempatnya, termasuk fee negatif, tanggal bayar kosong, dan rentang kegiatan terbalik. Jika data diubah admin lain, tampilkan **Data sudah diubah. Muat ulang untuk melihat versi terbaru.**
- Akses ditolak, sesi habis dengan jalan kembali ke login, dan akun nonaktif dengan bantuan melalui admin.
- Sebelum project pernah berjalan dan saat **Belum mulai**, tampilkan koreksi pekerja sesuai aturan. Setelah terkunci, kartu tetap menunjukkan pekerja dan perannya. **Tambah pekerja** mengikuti status pekerjaan; jika selesai, admin membuka kembali project dahulu. Jika penugasan sudah memiliki catatan bayar, koreksi pekerja mengikuti urutan koreksi pembayaran di PRD §11.
- Tombol berlabel jelas dengan target sentuh minimal 44 × 44 piksel sebagai target desain, fokus keyboard terlihat, dan label status terbaca tanpa mengandalkan warna. Uji nama panjang, tanggal dengan beberapa project, serta tombol terakhir pada layar HP.

## Terbuka untuk review desain

- Penempatan menu **Lainnya**, urutan konten Beranda, dan agenda sebagai tampilan awal HP adalah usulan desain.
- Field wajib selain nama project dan fee penugasan, penyimpanan project tanpa pekerja, jangkauan pengingat, dan pilihan zona kegiatan lintas wilayah mengikuti daftar keputusan terbuka PRD §11. Contoh jam pada wireframe memakai WIB; review berikutnya mencakup contoh kegiatan di Papua.
- Palet, tipografi, logo, dan format visual PDF menunggu referensi visual. Review wireframe ini mencakup struktur dan alur; pengujian interaksi, tampilan browser, server, dan database dilakukan pada tahap terkait.
