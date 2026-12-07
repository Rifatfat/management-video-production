# Timeline dan workflow UI/UX

**Estimasi usulan: 8 hari kerja desain dan hingga 2 hari cadangan revisi.** Hari 1 dihitung saat sesi desain lanjutan dimulai. Waktu menunggu masukan di luar sesi review dihitung terpisah. Acuannya adalah [PRD v1.0](PRD.md), [wireframe](WIREFRAME.md), [aturan desain](DESIGN_SYSTEM.md), dan [draft Figma](https://www.figma.com/design/MJOrhU30kvVHWbteoKCUJo?node-id=2-34). Empat frame Beranda sudah tersedia dan menjadi titik masuk prototype.

## Timeline

Tahap Kalender, Pembayaran/arsip/rekap, dan Akun/riwayat/navigasi tersedia untuk review lewat [Kalender lokal](../design/prototype-kalender.html), [Pembayaran lokal](../design/prototype-pembayaran.html), dan [Akun lokal](../design/prototype-akun.html). Kelanjutan lokal disepakati setelah batas MCP Figma tercapai pada tahap Kalender. Hasil verifikasi browser dan batas prototype tercatat di [handoff](HANDOFF.md). Nomor hari menunjukkan urutan estimasi.

| Hari kerja | Pekerjaan dan hasil | Siap lanjut saat |
|---|---|---|
| **1–2 · Project dan penugasan** | Buat daftar, form, dan detail project di Figma untuk HP dan PC. Hubungkan Beranda admin → Buat project → Tim & fee → Jadwal → Detail. Buat detail project versi pekerja dari data fiktif yang sama. | Budi punya dua peran dan satu fee. Detail pekerja memperlihatkan fee pribadi. Review field wajib, simpan sebelum ada pekerja, dan kondisi penugasan terkunci setelah project pernah berjalan. |
| **3 · Kalender dan perubahan jadwal** | Buat kalender bulanan PC, agenda HP, detail kegiatan, form ubah jadwal, dan pratinjau template WhatsApp. | Deadline terbaca sebagai deadline, jadwal ditunda tetap terlihat, dan jadwal bertumpuk bisa dibuka satu per satu. Review jangkauan pengingat, contoh zona Papua, dan pesan yang memuat jadwal lama serta baru. |
| **4–5 · Pembayaran, arsip, dan rekap** | Hubungkan detail project → tandai sudah dibayar → arsip → tunggakan → rekap dan preview PDF. Sertakan koreksi pembayaran, fee Rp0, dan status selesai yang masih belum dibayar. | Setelah Budi dibayar, contoh rekap menunjukkan Rp2.000.000 total, Rp1.500.000 dibayar, dan Rp500.000 belum dibayar termasuk dari arsip. Review koreksi fee lunas dan format PDF. |
| **6 · Akun, riwayat, dan navigasi prototype** | Rancang login, ganti password sementara, daftar/profil pekerja serta aksi buat/reset/nonaktifkan akun. Hubungkan Riwayat pekerja dan buat demo perpindahan indikator aktif di PC/HP. | Pekerja bisa masuk dan menemukan tugas, jadwal serta fee sendiri. Perpindahan menu punya posisi akhir yang jelas dan versi pengurangan gerak terdokumentasi. |
| **7 · Review tugas dan aksesibilitas** | Jalankan skenario dari brief di Figma dan prototype lokal pada 390 dan 1440 px. Cek menu bawah, target sentuh, kontras, label, kembali ke daftar, nama panjang, dan state bermasalah. | Catatan review mencantumkan peran, ukuran layar, langkah, hasil yang diharapkan, hasil yang terlihat, dan prioritas perbaikan. |
| **8 · Revisi dan handoff** | Perbaiki temuan yang menghambat tugas utama. Cek ulang jalur yang terdampak dan rapikan tautan Figma, komponen, serta catatan keputusan. | Paket desain mencantumkan alur HP/PC, state, aturan komponen, hasil review, dan verifikasi yang perlu dilanjutkan saat implementasi. |
| **9–10 · Cadangan bila diperlukan** | Tangani revisi material dari hasil review, lalu ulangi pengecekan pada alur terkait. | Tugas inti yang terdampak dapat dijalankan kembali di prototype. |

## Workflow setiap alur

1. Mulai dari satu tugas pengguna, tentukan titik masuk, hasil yang diharapkan, dan AC yang relevan. Pakai contoh Budi dan Citra yang sama lintas layar agar fee, jadwal, status, dan rekap bisa ditelusuri.
2. Buat keadaan normal, kondisi kosong, memuat, gagal, dan sukses sesuai kebutuhan layar. Untuk kasus penting, gambarkan aksi pemulihan seperti **Muat ulang** ketika data sudah diubah admin lain dan kembali ke login saat sesi habis.
3. Susun versi HP dan PC dari komponen Figma bersama. Hubungkan jalur klik dan jalan kembali. Uji layar HP dengan konten panjang serta menu bawah terlihat. Jika muncul kebutuhan visual berulang, perbarui komponen sumber dan [aturan desain](DESIGN_SYSTEM.md).
4. Review berdasarkan tugas konkret. Pada akhir hari 2, telusuri pembuatan project dan detail kedua peran. Pada akhir hari 5, telusuri perubahan jadwal, pembayaran, arsip, dan rekap. Pada hari 7, jalankan skenario lengkap dengan kedua peran. Bahas keputusan terbuka pada layar terkait dan catat hasilnya di [handoff](HANDOFF.md).
5. Perbaiki dulu temuan yang membuat tugas gagal, memicu salah pencatatan, atau menampilkan data yang keliru. Cek ulang alur yang terdampak sebelum merapikan visual.

## Kriteria selesai fase desain

- Prototype HP dan PC mencakup tujuh skenario [brief desain](DESIGN_BRIEF.md), dengan frame awal yang jelas untuk admin dan pekerja.
- Review desain mencakup akun dan privasi tampilan (AC01–04), penugasan (AC05–10), pembayaran dan pesan konflik data (AC11–16), jadwal serta template WhatsApp (AC17–21), arsip dan tampilan PDF (AC22–26), serta keterbacaan HP/PC (AC27). Catat bukti per skenario sebagai hasil review prototype.
- Paket handoff berisi link Figma, aturan desain, keputusan/default yang masih terbuka, dan hasil review. Validasi akses server, perhitungan data nyata, retry/concurrency, ekspor PDF aktual, dan verifikasi rilis tercatat sebagai pekerjaan implementasi sesuai [acceptance criteria](ACCEPTANCE.md).

Revisi hari 8 tersedia dalam [paket handoff desain](UIUX_HANDOFF.md) beserta [indeks prototype](../design/index.html). Matriks [review tujuh tugas](UIUX_REVIEW.md) mencatat hasil tahap 7. Penyelarasan prototype lokal ke Figma masih tertunda. Langkah berikutnya adalah review pemilik project dan keputusan yang diperlukan sebelum implementasi.
