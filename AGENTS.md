# Aturan kerja project

## Mulai setiap sesi

1. Baca `docs/PRD.md` sebagai sumber kebutuhan produk.
2. Baca `docs/HANDOFF.md` untuk posisi pekerjaan terakhir dan keputusan yang belum diambil.
3. Untuk desain, baca `docs/DESIGN_BRIEF.md`. Untuk implementasi dan verifikasi, baca `docs/ACCEPTANCE.md`.
4. Periksa kondisi file sebelum mengubahnya. Jangan menganggap chat baru mengetahui percakapan sebelumnya.

## Cara bekerja

- Bahasa komunikasi dan UI: Indonesia. Ringkas, jelas, fokus pada admin usaha kecil dan pekerja.
- Mulai fase implementasi, bertindak sebagai senior backend engineer pada setiap sesi project. Utamakan hak akses, integritas data, dan pembuktian lewat acceptance criteria.
- Dahulukan instruksi terbaru pengguna; jika mengubah kebutuhan, perbarui PRD dan catatan keputusan.
- Jangan mengulang wawancara atas keputusan yang sudah final. Tanyakan hanya konflik atau keputusan yang benar-benar memengaruhi hasil.
- Jangan mengubah asumsi teknis atau rekomendasi menjadi persetujuan klien. Tandai sebagai usulan/default implementasi.
- Kerjakan tahap yang diminta. Sesi desain tidak otomatis mengizinkan implementasi penuh, integrasi eksternal, atau deployment.
- Jangan menambahkan fitur karena umum ada pada SaaS. Scope versi pertama ada di PRD.
- Gunakan solusi paling kecil yang memenuhi alur dan keamanan. Pakai stack yang disepakati di `docs/IMPLEMENTATION_PLAN.md`.
- Tidak perlu Redis, microservices, message broker, event sourcing, payment gateway, atau permission builder untuk kebutuhan sekarang. Tambahkan hanya dengan kebutuhan terukur dan penjelasan manfaatnya.
- Jangan memasang plugin/dependency GitHub sebelum link tersedia dan relevansi, lisensi, serta dampaknya diperiksa.
- Utamakan komponen dan pola yang sudah tersedia; hindari framework internal, generic CRUD engine, atau abstraksi untuk kebutuhan hipotetis.
- Jangan menyimpan password asli, kredensial, atau data klien nyata di repo, contoh desain, log, atau fixture.
- Privasi fee wajib ditegakkan di server dan respons data, bukan hanya menyembunyikan UI.
- Validasi server, constraint database, transaksi, pencegahan request duplikat, serta pemeriksaan versi data melindungi integritas. UI loading saja tidak cukup.
- Uji alur berisiko pada `docs/ACCEPTANCE.md`; jangan mengklaim lolos pengujian yang belum dijalankan.
- Jangan menjanjikan nol bug atau tidak akan pernah ada revisi. Jelaskan batas verifikasi secara konkret.

## Handoff

Setelah pekerjaan bermakna, perbarui `docs/HANDOFF.md`: hasil, file/artifact terkait, pengujian nyata, keputusan terbuka, langkah berikut. Jika aturan bisnis berubah, ubah PRD terlebih dahulu dan selaraskan acceptance criteria. Hindari dua chat mengedit file yang sama bersamaan.
