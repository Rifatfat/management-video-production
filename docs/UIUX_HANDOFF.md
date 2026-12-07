# Paket desain untuk review dan implementasi

Baseline [PRD v1.0](PRD.md). Arah visual memakai navigasi kaca, indikator aktif lime, dan konten solid sesuai [aturan desain](DESIGN_SYSTEM.md). Gunakan [indeks prototype](../design/index.html) melalui `http://127.0.0.1:8766/`. Jika server berhenti, jalankan `py -3 -m http.server 8766 --bind 127.0.0.1 --directory design` dari folder project.

Beranda revisi tersedia untuk [admin](http://127.0.0.1:8766/prototype-pembayaran.html?screen=Beranda) dan [Budi](http://127.0.0.1:8766/prototype-pembayaran.html?role=worker&screen=Beranda), juga setelah login contoh. Admin melihat empat kartu ringkasan seperti referensi pengguna, diikuti tiga baris agenda yang mencakup deadline terdekat bila tersedia. Klik baris membuka detail di [Kalender](http://127.0.0.1:8766/prototype-kalender.html?mode=agenda). Tanggal 24 November 2026 adalah titik waktu fiktif untuk review. Data produksi dan AC31 merujuk ke [rencana implementasi](IMPLEMENTATION_PLAN.md).

| Tugas | Titik mulai | Perilaku dan batas demo |
|---|---|---|
| Buat project, tim, dan jadwal | [Admin HP Figma](https://www.figma.com/proto/MJOrhU30kvVHWbteoKCUJo?node-id=8-308&starting-point-node-id=8%3A308), [Admin PC Figma](https://www.figma.com/proto/MJOrhU30kvVHWbteoKCUJo?node-id=8-185&starting-point-node-id=8%3A185) | Beranda → daftar → Data project → Tim & fee → Jadwal → Tinjau → detail. Form Figma memakai contoh yang sudah diisi. Verifikasi frame terbaru masih tertunda karena batas MCP Starter. |
| Kelola penugasan | [Project lokal](../design/prototype-pembayaran.html) → Profil Usaha | Tambah peran Budi dan pastikan fee tetap. Selesaikan project, buka kembali ke Berjalan, lalu tambah Dina. Ubah ke Belum mulai untuk melihat bahwa koreksi pekerja lama tetap terkunci. Di Kampanye November, contoh belum pernah berjalan dapat dikoreksi setelah statusnya Belum mulai. |
| Login dan akses pekerja | [Akun lokal](../design/prototype-akun.html) → Budi → Masuk → ganti password → Profil Usaha | Pekerja melihat klien, fee pribadi, brief, status folder Drive, jadwal dan tim. Riwayat mempertahankan filter saat kembali. Dari admin, buka Pekerja untuk mencoba buat/reset/nonaktifkan akun. |
| Status, pembayaran, arsip, rekap | [Beranda lokal](../design/prototype-pembayaran.html?screen=Beranda) → Project → Profil Usaha | Ubah ke Selesai, catat bayar Budi 5 Desember, arsipkan. Tunggakan Citra tetap Rp500.000. Buka Rekap November dan filter Budi untuk melihat fee Rp1.500.000, sudah dibayar Rp1.500.000, belum dibayar Rp0 dan 1 project. |
| Kalender dan kabar perubahan | [Kalender lokal](../design/prototype-kalender.html) → Shooting → Ubah jadwal | Ubah tanggal 25 ke 27 November. Tinjau peringatan bentrok, simpan, lalu buka pratinjau pesan lama dan baru. Pengiriman WhatsApp aktual perlu diverifikasi saat integrasi. |

Prototype lokal berbagi jadwal dan brief awal. Perubahan akun, pembayaran, penugasan, serta jadwal berlaku dalam halaman tempat perubahan dibuat. Saat berpindah dokumen, pilihan peran dapat diteruskan pada tautan Kalender dan Pembayaran. Data mutasi lintas halaman dan hak akses server masih bagian implementasi. Untuk mendemokan pembayaran yang baru dicatat dari sisi Budi, gunakan pengubah peran di halaman Pembayaran yang sama.

## Aturan penugasan pada detail admin

| Kondisi | Tampilan dan tindakan |
|---|---|
| Belum mulai dan belum pernah berjalan | Tampilkan **Koreksi pekerja** pada penugasan yang memenuhi syarat. Pekerja yang sudah ada dikeluarkan dari pilihan. Koreksi dengan riwayat pembayaran mengikuti urutan PRD §11. Prototype menahan aksi koreksi selama ada riwayat pembayaran. |
| Berjalan atau pernah berjalan | Tampilkan penjelasan bahwa penugasan lama tetap tercatat. Penguncian bertahan ketika status dikembalikan atau setelah arsip dipulihkan. |
| Selesai | **Tambah pekerja** tersedia kembali setelah project dibuka ke status **Berjalan**. Status bayar tiap penugasan tetap tercatat. |
| Tambah pekerja atau peran | Pekerja baru punya satu penugasan, peran, dan total fee. Rp0 berlabel **Tanpa bayaran**. Dialog tambah peran menunjukkan total fee yang tetap dan memberi pesan jika peran sudah ada. |

## State untuk implementasi

| State | Tampilan dan pemulihan | Bukti atau cakupan |
|---|---|---|
| Daftar kosong | Judul tetap terlihat. Jelaskan penyebab dan arahkan ke ubah filter atau pilih periode lain. | Riwayat, Kalender, Rekap lokal. |
| Memuat | Pertahankan judul dan filter. Tampilkan status **Memuat…**. Saat mutasi, kunci aksi yang sedang diproses dan tunggu hasil server sebelum memberi status berhasil. | Spesifikasi desain. Uji retry dan klik ganda di backend menurut AC15. |
| Gagal memuat | Tampilkan **Data belum bisa dimuat** dan **Coba lagi**. Pertahankan filter terakhir. | Spesifikasi desain. |
| Field salah | Pesan di dekat field, fokus ke isian yang perlu dibetulkan, pertahankan field lain. | Tanggal bayar, rentang jadwal, peran ganda, email dan password pada demo lokal. |
| Sesi habis atau akun nonaktif | Sesi habis kembali ke login dengan penjelasan. Akun nonaktif diarahkan untuk menghubungi admin. | Demo akun. Penolakan sesi lintas perangkat perlu diuji. |
| Akses ditolak | Tampilkan **Project ini tidak tersedia untuk akun Anda** dan aksi **Kembali ke Beranda**. Respons pekerja hanya berisi project dan pembayaran miliknya sesuai PRD. | Spesifikasi desain. Uji respons server, URL langsung dan PDF admin menurut AC03–04. |
| Data berubah saat form dibuka | Tampilkan **Data sudah diubah** dan **Muat ulang detail**. Minta admin membaca nilai terbaru sebelum mencoba menyimpan lagi. | Pesan versi data dicontohkan di Pembayaran. Uji transaksi dan dua admin menurut AC15–16. |
| Tindakan berhasil | Perlihatkan perubahan, pertahankan konteks, dan tampilkan pelaku/waktu untuk tindakan yang memerlukan audit. | Pembayaran, penugasan, jadwal, arsip, dan akun lokal. |

## Bukti dan keputusan tersisa

- [Review tujuh tugas](UIUX_REVIEW.md) mencatat pemeriksaan tahap 7. Revisi tahap 8 diuji ulang di Chrome pada 390 dan 1440 px untuk detail pekerja, penugasan, dan alur lokal yang terdampak. Grid Bulan 320 px diuji khusus untuk target tanggal 44 × 44 px dan overflow.
- [PDF contoh November untuk Budi](../output/playwright/rekap-november-budi.pdf) dicetak dengan Chromium menggunakan media print dan diverifikasi dari isi serta render. Isinya satu halaman A4 landscape, mencakup arsip, 1 project, tanggal bayar 5 Desember, dan angka yang sama dengan UI. Dialog simpan PDF pada sistem operasi tetap perlu dicek.
- Default desain yang belum ditetapkan klien mencakup field wajib tambahan, simpan tanpa pekerja, tampilan awal Agenda HP, cakupan pengingat, zona kegiatan lintas wilayah, dan tampilan PDF. Nama serta logo masih placeholder. Lihat [handoff project](HANDOFF.md).
- Stack lokal sudah disepakati di [rencana implementasi](IMPLEMENTATION_PLAN.md). Putuskan rincian akses awal tiga admin produksi sebelum rilis. Verifikasi produksi mengikuti [acceptance criteria](ACCEPTANCE.md), termasuk server, transaksi, keamanan fee, pengiriman manual WhatsApp, dan hasil ekspor aktual.
