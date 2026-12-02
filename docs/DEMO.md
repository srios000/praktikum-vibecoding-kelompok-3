# Panduan Demo dan Keterbatasan

Panduan ini untuk presentasi 3 Des (15 menit). Angka diukur pada 45 artikel sintetis di `data/synthetic/news_synthetic_45.csv` setelah PR #20 digabung.

## Persiapan (lakukan sebelum tampil)

1. Pasang dependensi: `pip install -r requirements.txt`. Pemasangan memakai torch yang besar, jadi jangan dilakukan saat tampil.
2. Pastikan `web/dist` sudah dibangun dan masuk repo oleh integrator (`npm --prefix web run build`, lihat CONTRIBUTING).
3. Jalankan server: `uvicorn api.main:app`, lalu buka `http://127.0.0.1:8000`.
4. Pemanasan model: unggah `news_synthetic_45.csv` satu kali sebelum tampil dan tunggu sampai selesai. Permintaan pertama memuat model embedding. Pada cache hangat butuh sekitar 5 detik, pada awal dingin di container pengujian pernah 75 detik, dan bila model belum pernah diunduh ada unduhan sekitar 470 MB dari Hugging Face. Permintaan berikutnya sekitar 1 detik.

## Urutan demo

| No | Aksi | Yang harus terlihat |
|---|---|---|
| 1 | Unggah CSV 45 artikel, ringkasan 2 kalimat | 45 ringkasan, k=8, 8 klaster, silhouette 0,21, peta 2D, 0 kegagalan |
| 2 | Tunjukkan label dan isi klaster | Artikel ID dan EN pada cerita yang sama berada di klaster yang sama (15 dari 15 pasangan), purity 0,84 |
| 3 | Atur k manual ke 4 | 4 klaster dan 45 titik, silhouette turun ke 0,15 |
| 4 | Tambah satu URL yang mati (misalnya `https://example.invalid/x`) bersama CSV | Satu kegagalan `Download failed: URLError`, 45 artikel tetap diproses |
| 5 | Tempel hanya dua artikel (baris pertama judul, pemisah `---`) | Dua ringkasan, tanpa klaster dan titik, dengan penjelasan |
| 6 | Pilih mode LLM tanpa server LLM | Ringkasan tetap tampil dengan `method=extractive` dan `fell_back=true` |

## Jalur cadangan

- Unduhan URL hanya diuji dengan respons tiruan. Jangan mengandalkan URL berita asli saat tampil. Pakai CSV 45 artikel, dan tunjukkan kegagalan dengan `tests/fixtures/csv_baris_text_kosong.csv` dan `csv_kolom_text_hilang.csv`.
- Bila halaman web tidak tampil, pakai dokumentasi API di `http://127.0.0.1:8000/docs`.
- Bila model gagal dimuat, tunjukkan hasil `pytest` (131 tes lulus) dan tangkapan layar hasil CSV 45 yang disiapkan sebelumnya.

## Keterbatasan yang diketahui

- **Permintaan pertama lambat** karena model dimuat saat pertama dipakai (lihat persiapan).
- **Batch kecil kurang stabil.** Pada 15 artikel (3 per topik), sistem memilih k=7 dengan klaster terpecah dan purity 0,80. Penyaring kata umum hanya aktif mulai 20 artikel.
- **Ambang penyaring 10% hanya dibandingkan pada data sintetis yang sama dengan tes**, jadi belum tervalidasi pada berita nyata. Tanpa penyaring, purity 0,76.
- **Silhouette memilih k=8 untuk 5 topik**, dan satu label masih memuat kata khas korpus (`tirtamas`).
- **Panjang masukan embedding** adalah 128 token (bawaan model), sedangkan SPEC F3 menyebut 512 token. Pada data sintetis (maksimal 106 token) hasilnya identik, tetapi berita nyata yang lebih panjang akan terpotong.
- **Ringkasan ekstraktif memakai skor frekuensi kata**, bukan TextRank dengan PageRank seperti pada SPEC F2. Tes penerimaan lulus, tetapi perbandingan dengan TextRank belum dilakukan.
- **Perbandingan K-Means dan HDBSCAN belum dikerjakan** (SPEC F3 dan bagian 9 butir 2). Hanya agglomerative yang diukur, dan TF-IDF dengan K-Means hanya sebagai baseline (purity 0,56).
- **Mode LLM (F8) belum dibangun.** `run()` selalu kembali ke extractive dan menandai `fell_back=true`.
- **Teks tempel** harus memakai baris pertama sebagai judul (aturan SPEC). Tanpa baris judul, isinya dianggap kosong dan gagal.
