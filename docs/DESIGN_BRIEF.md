# Brief desain versi pertama

Baca PRD terlebih dahulu. Dokumen ini menerjemahkan kebutuhan ke pekerjaan desain, bukan menambah scope.

## Arah

Web responsif untuk admin usaha video production dan kurang dari 20 pekerja. Fokus: menemukan project, jadwal, serta status pembayaran dengan cepat. Bahasa Indonesia, istilah konsisten dengan PRD. Kaca grafit dipakai pada navigasi serta panel utama, dengan input dan bagian data padat yang lebih pekat. [Aturan desain](DESIGN_SYSTEM.md). Gunakan nama placeholder `Management Video Production`.

Desain ringan dan mudah dipakai di HP maupun PC. Jangan membuat dashboard padat grafik dekoratif. Utamakan angka yang dapat ditelusuri, daftar pekerjaan, jadwal, dan aksi yang jelas. Format uang rupiah; tanggal tidak ambigu; status pekerjaan dan pembayaran selalu terpisah.

## Layar yang dibutuhkan

| Layar | Isi/aksi utama |
|---|---|
| Login dan ganti password sementara | Email/password, error jelas, bantuan melalui admin |
| Dashboard admin | Project aktif/terlambat, jadwal, ringkasan pembayaran, akses cepat |
| Daftar project | Cari/filter, tambah project, akses arsip |
| Form project | Data project, tanggal masuk, penugasan/peran/fee, ringkasan sebelum simpan |
| Detail project admin | Overview, pekerja/peran, fee/status bayar, kegiatan, Drive, riwayat relevan |
| Kalender | Tampilan bulanan dan agenda untuk HP, penanda project dan deadline, detail kegiatan |
| Pekerja | Daftar/profil, project yang ditangani, buat/reset/nonaktifkan akun |
| Pembayaran | Dialog tandai lunas dan koreksi; dapat berada di detail project, tidak harus modul terpisah |
| Rekap admin | Filter bulan/tahun/pekerja/status, total, preview/download PDF |
| Arsip | Daftar/filter, detail, pulihkan; dapat memakai filter daftar project |
| Dashboard pekerja | Tugas aktif, jadwal, ringkasan fee sendiri |
| Detail project pekerja | Brief, rekan/peran, jadwal, Drive, fee pribadi; read-only |
| Riwayat pekerja | Filter project/status/periode dan bayaran sendiri; tanpa ekspor |

Gabungkan layar bila mengurangi navigasi tanpa mengaburkan tugas. Daftar di atas bukan kewajiban membuat 13 halaman/menu terpisah.

## Flow yang harus diprototipekan

1. Admin membuat project, menambah Budi (editor + videografer, Rp1.500.000) dan Citra (talent, Rp500.000), membuat jadwal.
2. Budi login dengan password sementara, menggantinya, melihat project dan fee sendiri tanpa fee Citra.
3. Admin mengubah berjalan menjadi selesai; pembayaran tetap belum dibayar sampai dicatat.
4. Admin menandai Budi lunas, memilih tanggal; Citra tetap belum dibayar.
5. Admin mengarsipkan project; kewajiban Citra tetap ada dan dapat dicatat kemudian.
6. Admin memfilter rekap bulan masuk dan mengekspor PDF yang cocok dengan angka di layar.
7. Admin mengubah jadwal, membuka template WhatsApp pekerja, lalu mengirim manual di WhatsApp.

## State dan aksesibilitas

- Empty, loading, error, sukses, validasi form, tidak punya akses, sesi habis, akun nonaktif, data telah diubah admin lain.
- Label teks pada warna/status, fokus keyboard terlihat, kontras terbaca, tombol mudah disentuh di HP.
- Data tabel besar disederhanakan menjadi kartu/detail atau scroll terkontrol di layar kecil; jangan sembunyikan fee pribadi atau aksi utama.
- Project selesai tapi belum dibayar, project ditunda, project arsip masih punya kewajiban, fee nol, banyak peran, nama panjang, jadwal bertumpuk.
- Setelah menyimpan tampilkan hasil aktual; jangan membuat status pembayaran sukses sebelum server mengonfirmasi.
- Konfirmasi untuk koreksi penting/reset/arsip; jangan tambahkan dialog konfirmasi pada setiap klik biasa.
- Penanda kalender memiliki nama project dan detail, bukan warna saja. Contoh perjalanan menampilkan jam dan zona.
- Nomor WhatsApp/link Drive belum ada: tampilkan keadaan kosong yang jelas.

## Urutan kerja sesi desain

1. Baca AGENTS, PRD, HANDOFF dan brief ini. Periksa artifact yang sudah ada.
2. Buat struktur navigasi serta wireframe admin/pekerja dan flow utama.
3. Pilih arah visual sederhana, jelaskan pilihan dan minta masukan pada hasil konkret.
4. Buat prototype responsif dengan data dummy; jangan gunakan data pekerja nyata.
5. Review flow dan acceptance criteria, termasuk data sensitif yang tidak muncul untuk pekerja.
6. Catat hasil serta keputusan visual di HANDOFF sebelum masuk implementasi.

Gunakan skill UI/UX yang tersedia saat mendesain. Draft layar dibuat di [Figma](https://www.figma.com/design/MJOrhU30kvVHWbteoKCUJo?node-id=2-34). Prototype tahap desain memakai data fiktif.
