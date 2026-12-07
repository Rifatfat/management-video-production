# QA dan security audit — 15 November 2026

## Keputusan sementara

**Belum siap rilis.** QA fungsional lokal dan PDF selesai. Audit keamanan belum mempunyai verifikasi independen lengkap. AC29–31 lingkungan tujuan belum dibuktikan. Hasil lulus lokal tidak mengubah kebutuhan verifikasi deployment.

Dokumen ini diperbarui dari output nyata. Semua data uji memakai identitas example.test. Perubahan sesi ini terbatas pada perangkat uji terpisah dan dokumentasi.

## Sumber dan batas audit

- Target `D:\RIFAT\PROJECT\Management_Video_Production`. Tidak ditemukan direktori .git. Commit, perubahan worktree, remote dan riwayat tidak dapat ditentukan.
- Snapshot ditandai manifest SHA256. Manifest awal `aa65ad95d5e4bd308786c58bafad6dffc5b693d8b163013392712f099be30d6c` merupakan hash berkas manifest, bukan commit.
- AGENTS, PRD, ACCEPTANCE dan HANDOFF dibaca, termasuk Hasil Review dan Persiapan Rilis serta Liquid Glass Hitam-Perak. Hasil sebelumnya diperlakukan sebagai bukti historis.
- Skill resmi Cloudflare dipasang di `C:/Users/RIFAT/.codex/skills/security-audit`, ref `c1c8a8c1471069fb0e188eeaff69b8e8db6564a8`, lisensi MIT. Instalasi berada di direktori pengguna dan tidak menambah dependensi aplikasi.
- Direktori audit terpisah `C:/Users/RIFAT/security-audit-skill/Management_Video_Production/run-1/`. Memuat metadata, arsitektur, manifest, coverage ledger, inventaris OSV dan log pengujian.
- Empat subagen reconnaissance dan tiga hunter melakukan pembacaan sumber. Dua panggilan coverage critic terhenti oleh filter keamanan produk. Candidate validation dan final record verification belum lengkap. Proses skill diberi status incomplete sampai gap ini diselesaikan.
- Validator coverage berhasil memvalidasi 15 unit melalui Node Linux Docker. Validator Windows menolak karena API no-follow/nonblocking yang diperlukan tidak tersedia. Kelulusan format ledger tidak menyatakan cakupan keamanan lengkap.

## Lingkungan nyata dan isolasi

Pengujian pertama memakai image lokal nexus-api dan pgvector, Python 3.12.13, Django 5.2.19, Psycopg 3.3.9 mode Python dan PostgreSQL 17.8. Dua puluh tujuh tes lulus dalam 50,890 detik. Tes PDF gabungan dikeluarkan dari run pertama karena renderer belum tersedia. Run ini tidak membuktikan kesetaraan patch dan backend binary dengan aplikasi lokal.

Run berikut memakai PostgreSQL resmi 17.12-bookworm, image `mvp-local-qa-pdf:run1`, Django 5.2.19, Psycopg binary 3.3.9, WeasyPrint 70.0 dan pypdf 7.1.0. Image perangkat uji dibangun di luar workspace. Proses uji memakai environment allowlist kosong, akun non-root, filesystem root dan source read-only, scratch tmpfs, limit CPU/memori/PID/file serta timeout. Database berada pada network none dan client bergabung ke namespace loopback yang sama. Tidak ada port container yang dipublikasikan.

Python image pengujian 3.12.13 berbeda dari Python portable host 3.12.16. Hasil ini membuktikan run pada lingkungan yang disebutkan. Instalasi browser dan native PDF dilakukan saat persiapan perangkat uji, terpisah dari proses aplikasi yang diputus akses jaringan eksternalnya.

## Hasil backend

`python /target/manage.py test accounts projects --verbosity 2` lulus **28 dari 28 tes**, 77,230 detik, PostgreSQL 17.12. Database test_postgres dibuat dan dihapus otomatis. System check tanpa masalah.

| Kelompok | Hasil aktual |
|---|---|
| AC01–02 | Buat akun, wajib ganti password, reset dan nonaktif mencabut sesi biasa, rollback audit, retry, versi basi dan reset serentak lulus |
| CSRF akun | Request tanpa CSRF yang sah ditolak |
| AC03–04 | Detail dan rute pekerja, fee sendiri serta larangan ekspor lulus |
| AC05–10 | Penugasan multiperan, satu fee, keunikan, penguncian tim permanen, reopen, penundaan dan tanggal masuk lama lulus |
| AC11–16 | Fee nol/negatif, bayar/koreksi, total, audit, request ulang, dua koneksi pembayaran, rollback serta konflik versi lulus |
| AC17–21 | Kalender, kegiatan terpisah, kru, validasi rentang/jam, zona, bentrok, pengingat dan isi tautan WhatsApp lulus |
| AC22–26 | Arsip/pulih, tunggakan arsip, filter dan PDF aktual termasuk pekerja nonaktif lulus |
| Keadaan kosong dan gagal | Beranda kosong dan injeksi error query bisnis lulus. Kegagalan total sesi/database belum diuji ulang |

Log `suite-pg17.12-output.txt`. Run 27 tes terdahulu tersimpan di `suite-output.txt`.

## Verifikasi PDF tambahan

Fixture PostgreSQL terpisah qapdf berisi satu project arsip yang masuk November 2025, fee pekerja Rp1.500.000 lunas 5 Desember, dan fee rekan Rp846.219.

- HTML rekap mengikuti periode masuk, pekerja dan arsip, serta mengeluarkan fee rekan.
- Unduhan attachment dan pratinjau inline mengembalikan HTTP 200 application/pdf, satu halaman A4 lanskap, dan private/no-store.
- Pekerja mendapat 403 untuk kedua rute.
- Teks berisi nama project, klien, peran, periode, tanggal bayar, nominal serta waktu cetak WIB. Catatan internal dan fee/nama rekan absen.
- Poppler pdftoppm berhasil merender halaman. Render satu halaman dari kedua run browser telah dilihat. Teks, tabel, total dan footer terbaca tanpa clipping pada halaman yang diperiksa.

Log `pdf-output.txt`. PDF bukan snapshot tutup buku sesuai PRD.

## QA Playwright

Chromium 156.0.8078.79 dikendalikan Playwright Python 1.64.1 di Docker `mvp-local-qa-debian:run1`. Viewport 390×900 memakai emulasi sentuh pekerja. Viewport 1440×900 memakai interaksi desktop. Setiap run memiliki browser context admin/pekerja terpisah dan database PostgreSQL 17.12 baru.

| Kelompok skenario | 390 px | 1440 px |
|---|---|---|
| Login admin, fokus keyboard, Beranda nol, Kalender kosong | Lulus | Lulus |
| Buat akun UI, password sekali tampil, gate ganti password, Akun pekerja | Lulus | Lulus |
| Buat Project dan dua penugasan melalui UI | Lulus | Lulus |
| Jam akhir tidak valid, tinjau/simpan jadwal, akses Kalender pekerja | Lulus | Lulus |
| Ketuk tanggal HP atau hover/fokus/ArrowDown/Escape desktop | Lulus | Lulus |
| Tanggal bayar wajib, simpan bayar, fee sendiri, catatan privat absen | Lulus | Lulus |
| Project asing 404, semua rekap/PDF/pratinjau/daftar pekerja 403 | Lulus | Lulus |
| Arsip hilang dari daftar aktif, masuk Arsip dan Riwayat | Lulus | Lulus |
| Rekap dan PDF sesuai filter, A4 lanskap, teks dan render | Lulus | Lulus |
| Error query bisnis Beranda/Kalender 503 kedua peran, jalur normal pulih | Lulus | Lulus |
| Reset/nonaktif mencabut sesi dan password sementara baru dapat diganti | Lulus | Lulus |
| Tidak ada overflow halaman atau JavaScript page error pada kunjungan yang diperiksa | Lulus | Lulus |

Skrip merangkum **10 kelompok lulus, 0 gagal per viewport**. Baris tabel memecah beberapa asersi di dalam kelompok. Fokus yang diuji meliputi login dan pop-up Kalender, belum mencakup audit pembaca layar lengkap. Ukuran tombol kritis yang dicakup harness diperiksa minimal 40 px. Bukti sebelumnya untuk 44 px tidak diuji ulang menyeluruh.

HTML pekerja diperiksa dengan penanda berbeda untuk fee rekan, catatan internal dan keterangan pembayaran. Brief dan keterangan kegiatan berisi tag b inert tetap tampil sebagai teks escaped. Tidak ada tag b aktif dari nilai itu.

Keadaan gagal memakai pembungkus pengujian di luar source yang menyuntikkan DatabaseError pada query bisnis. Ini membuktikan error state setelah sesi tersedia. Putus total PostgreSQL sebelum autentikasi belum diuji sebagai skenario produk.

Log final `browser-390-output.txt` dan `browser-1440-output.txt` berada di direktori run. Artefak PNG dan PDF tersimpan dalam `agents/runtime-qa/artifacts/`. Parent mengambil hanya sepuluh file allowlist, dengan no-follow, pemeriksaan file regular/link tunggal, ukuran terbatas dan pembuatan tujuan eksklusif. Tangkapan Rekap kedua viewport, detail pekerja HP, Kalender desktop dan render PDF telah dilihat langsung.

### Koreksi perangkat uji pada run awal

Run pertama terhenti oleh query ORM dari loop async Playwright. Query fixture dipindah ke thread terpisah. Run berikutnya terkena batas 180 PID saat Chromium dan peladen Django bersamaan. Limit uji dinaikkan menjadi 512 PID dan RAM 1,5 GiB, tetap dibatasi, serta renderer dikurangi. Asersi yang mengharuskan role alert pada Beranda diperbaiki untuk memeriksa heading error yang memang dipakai template.

Batas otomatis 20 menit database sempat menghentikan run desktop. Database dibuat ulang dengan batas 30 menit. Kedua hasil final di atas berasal dari database bersih setelah perbaikan perangkat uji. Log attempt1–3 dipertahankan untuk membedakan kendala harness dari hasil aplikasi.

### QA01 — Teks periode pada HP terpotong

- Klasifikasi temuan QA visual, risiko rendah.
- Lokasi `projects/static/projects/report.css:35–39` dan `projects/templates/projects/report.html:14–20`.
- Reproduksi memakai Chromium Linux, lebar 390 px, buka Rekap dengan month=2026-11.
- Bukti `agents/runtime-qa/artifacts/browser-390-admin-report.png` memperlihatkan teks bulan/tahun di input month terpotong dekat ikon kalender. Ringkasan di bawahnya tetap memuat November 2026 dan hasil filter/PDF benar.
- Dampak berupa keterbacaan nilai periode pada kontrol yang sempit. Tidak ada kesalahan perhitungan yang diamati.
- Usulan perbaikan adalah memberi field periode satu baris penuh pada lebar sempit atau menyediakan representasi tanggal yang tetap terbaca. Perlu uji ulang Chromium, Safari dan perangkat fisik sebelum mengubah CSS.
- Kode belum diubah selama audit.

## Pemeriksaan keamanan dari sumber

Query pekerja membatasi project berdasarkan membership sebelum filter. Detail memproyeksikan fee/status/tanggal pribadi dan nama/peran kru. Keterangan Activity.notes memang dibagikan ke anggota project. Catatan Project.internal_notes dan Assignment.payment_note mempunyai batas berbeda.

Semua varian rekap memakai guard admin yang sama. Mutasi project mengikat child ke project dan menggunakan transaksi, lock, versi serta UUID/aktor/digest. Preview kalender mengkloning template dan memakai textContent untuk label. PDF dirender dari template escaped dengan fetcher yang menolak aset eksternal.

Ini merupakan kontrol yang terlihat dan hasil suite terbatas. Belum ada kerentanan baru yang dikonfirmasi melalui seluruh tahap independen skill.

## Lead yang memerlukan validasi

Semua entri berikut **belum dikonfirmasi** dan belum diberi tingkat risiko. Dampaknya masih bersyarat. Lokasi mengacu snapshot sumber yang direview.

### NV01 — Login dengan hash lawas bertabrakan dengan reset

- Lokasi `accounts/models.py:18,44`, `accounts/views.py:161–196`, Django dependency `contrib/auth/backends.py:65` dan `base_user.py:100–112`.
- Dampak yang perlu dibuktikan adalah password lama kembali valid setelah reset karena setter rehash menyimpan password dari instance lama.
- Kondisi pemicu memerlukan password lama yang benar dan hash didukung dengan work factor yang perlu diperbarui.
- Skenario lokal menggunakan dua koneksi, barrier setelah verifikasi hash lama, reset normal oleh admin, lalu login baru dengan kredensial sebelum/sesudah reset. Hasil runtime independen masih tertunda.
- Usulan jika terbukti adalah penulisan hash dengan pemeriksaan hash/versi lama atau penguncian autentikasi yang konsisten dan regresi untuk akun sebelum upgrade.

### NV02 — Multipart pada login dan batas penerimaan body

- Lokasi `config/urls.py:20`, `accounts/forms.py:10`, `config/settings.py:24`, parser dan upload handler Django.
- Pengisian form POST oleh CSRF dapat memproses file yang tidak dipakai form sebelum autentikasi. Dampak disk/worker bergantung batas ingress, waktu, paralelisme dan kuota temp.
- Validasi aman dibatasi satu file dummy sekitar 2,6 MiB pada scratch dengan pengamatan handler. Tidak ada uji saturasi.
- Batas origin/edge aktual dan sink runtime belum diperiksa. Usulan bersyarat adalah membatasi body/media type di jalur login serta kuota dan waktu proses.

### NV03 — Tanggal kegiatan ekstrem dan konversi zona

- Lokasi `projects/forms.py:38–55`, `projects/calendar_views.py:135`, `projects/views.py:363`, `projects/schedule.py:53–66`, `accounts/views.py:35–40`.
- Rentang berjam mulai tahun 1 di WIT sampai periode sekarang berpotensi melampaui batas datetime saat pengingat diubah ke WIB.
- Ini adalah lead QA dengan input admin. Hasil POST dan respons Beranda admin/pekerja terkait belum dibuktikan.
- Skenario dummy harus membandingkan pekerja terkait dan tidak terkait, lalu memperbaiki kegiatan fixture.
- Usulan jika terbukti adalah memvalidasi representasi kedua ujung di zona operasional dan menangani kegagalan satu entri agar Beranda tetap dapat dipakai.

### NV04 — Revokasi setelah snapshot saat pemulihan

- Lokasi `README.md:49`, `accounts/views.py:184–196`, `config/settings.py:13`.
- Dump penuh mencakup akun dan sesi. Promosi snapshot lama berpotensi mengembalikan password atau status akun sebelum reset/nonaktif.
- Perlu fixture snapshot → reset/nonaktif → restore, serta prosedur rekonsiliasi operator sebelum membuka akses hasil restore.
- Usulan untuk prosedur tujuan adalah memastikan revokasi terbaru dan invalidasi sesi diterapkan sesuai kebijakan pemulihan.

### NV05–07 — Batas transport dan cache deployment

- Lokasi `config/settings.py:42–49,64–70`, `README.md:46–49`, `projects/reports.py:77–109`.
- Trust X-Forwarded-Proto memerlukan bukti header klien dibuang dan origin dibatasi. Perlu DNS/proxy, IPv4/IPv6, firewall, sertifikat dan TLS edge–origin efektif.
- Cache privat memerlukan bukti Cache Rules/Workers menghormati no-store dan identitas. Semua varian rekap, login, respons password sementara dan halaman dinamis perlu tercakup.
- PostgreSQL lintas jaringan memerlukan bukti sslmode/CA/hostname dan kebijakan provider yang efektif. Setting lokal loopback tidak membuktikan topologi tujuan.
- Pemeriksaan berikut memakai konfigurasi baca-saja serta fixture lokal yang mewakili konfigurasi tujuan. Tidak ada probe ke produksi.

## Dependensi, GitHub dan Cloudflare

Inventaris 21 paket dari METADATA lingkungan host ditanyakan ke OSV dengan versi persis. Respons saat pengecekan tidak mengembalikan advisory untuk versi tersebut. Ini tidak memverifikasi semua komponen native atau image tambahan dan tidak menjamin ketiadaan celah. Kueri awal dengan versi terpotong keliru dibuang, kemudian diulang dengan METADATA.

Django 5.2.19 dan WeasyPrint 70.0 sesuai rilis keamanan yang ditinjau pada sumber resmi. PostgreSQL target run adalah 17.12. Pemeriksaan rilis/native deployment perlu dilakukan pada artifact tujuan.

Riwayat secret, Actions aktif, izin GITHUB_TOKEN, serta proteksi branch tertunda karena metadata dan alamat repo proyek tidak tersedia. Scan pola source first-party tidak menemukan token/key privat yang cocok. Inventaris artefak lokal tetap perlu ditinjau sebelum pertama kali dimasukkan Git karena output dan snapshot browser belum diabaikan .gitignore.

Konfigurasi Cloudflare project belum tersedia. DNS, mode TLS, sertifikat origin, bypass origin serta cache efektif tertunda. Tidak ada konfigurasi GitHub/Cloudflare yang diubah.

## Bukti dan pekerjaan tersisa

- QA browser 390/1440 dan pemeriksaan visual PDF selesai. QA01 keterbacaan input periode HP masih terbuka.
- Tuntaskan validasi independen kandidat serta coverage critic. Status audit keamanan tetap incomplete akibat filter produk pada reviewer.
- Verifikasi TLS/proxy, secret dan tiga admin awal, backup/pemulihan serta smoke test pada deployment tujuan sesuai AC29–31.
- Safari, HP fisik serta pengiriman WhatsApp aktual belum diuji dalam sesi ini.
- Kode aplikasi belum diperbaiki selama audit. Usulan perbaikan memerlukan persetujuan pengguna sebelum implementasi.

## Sumber eksternal

- [Skill resmi dan lisensi](https://github.com/cloudflare/security-audit-skill).
- [Rilis keamanan Django 5.2.19](https://www.djangoproject.com/weblog/2026/nov/03/security-releases/).
- [Changelog WeasyPrint](https://doc.courtbouillon.org/weasyprint/stable/changelog.html).
- [Rilis PostgreSQL 17.12](https://www.postgresql.org/docs/release/17.12/).
- [Panduan Docker Playwright](https://playwright.dev/python/docs/docker).



## Penutupan QA lokal

Kedua container browser dan suite sudah selesai. Container PostgreSQL uji dihentikan setelah bukti dikumpulkan. Tidak ada container audit aktif pada pemeriksaan akhir. Database fiktif tmpfs hilang saat container dihapus. Image perangkat uji tetap tersimpan lokal untuk pengulangan.

Kondisi rilis tetap belum siap karena audit independen dan AC29–31 lingkungan tujuan belum lengkap. QA fungsional dan PDF yang diminta pada sesi lanjutan sudah selesai. Pemeriksaan GitHub/Cloudflare, kandidat tambahan dan browser/perangkat lain masih tertunda seperti rincian di atas.

