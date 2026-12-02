# Skenario Uji: Peringkas dan Pengelompok Berita

Kelompok 3 · Topik 4 · Pemilik: Reviewer dan Tester (Jia) · Dibuat 1 Des 2026

Dokumen ini berisi dua bagian: **tes otomatis** (dijalankan dengan `pytest`) dan **uji manual** (dicoba langsung di aplikasi sebelum demo). Semua skenario diturunkan dari `SPEC.md`, terutama F1 sampai F8 dan bagian 8 (Acceptance criteria).

## 1. Kontrak fungsi (untuk pemilik modul)

Tes otomatis memanggil fungsi di bawah ini. **Mohon pakai nama dan bentuk yang sama** saat menulis modul. Kalau tim memilih nama lain, cukup ubah satu tempat: kamus `CONTRACT` di `tests/conftest.py`.

| Modul | Fungsi | Masukan → Keluaran |
|---|---|---|
| `core/models.py` | `Article`, `Failure`, `Summary`, `Cluster`, `Point`, `RunResult` | Dataclass persis seperti SPEC 5.1 |
| `core/ingest` | `parse_texts(raw)` | teks kotak "Paste" (artikel dipisah baris `---`) → `(list[Article], list[Failure])` |
| `core/ingest` | `parse_csv(data)` | isi file CSV dalam `bytes` → `(list[Article], list[Failure])` |
| `core/ingest` | `fetch_urls(urls, download=...)` | daftar URL → `(list[Article], list[Failure])` |
| `core/summarize` | `split_sentences(text)` | teks → `list[str]` |
| `core/summarize` | `summarize(article, n_sentences)` | `Article`, 1–3 → `Summary` (extractive) |
| `core/cluster` | `cluster_articles(articles, k=None)` | → `(list[Cluster], list[Point], k, silhouette)` |
| `core/pipeline` | `run(urls=[], texts=[], csv_bytes=None, summary_sentences=3, summary_method="extractive", k=None, download=None)` | → `RunResult` |

Catatan penting untuk `fetch_urls`: download halaman dibuat sebagai fungsi terpisah `download(url, timeout) -> (status_code, html)` yang bisa diganti saat tes. Kalau waktu habis, fungsi itu melempar `TimeoutError` bawaan Python. Dengan begitu tes tidak pernah mengakses internet (aturan CONTRIBUTING bagian Tests).

Aturan hitung kata untuk batas 25%: kata = potongan teks yang dipisah spasi (`len(text.split())`).

## 2. Tes otomatis

### Cara menjalankan

```
pip install -r requirements-dev.txt
pytest                 # semua tes
pytest -m "not slow"   # tanpa tes yang butuh model embedding (lebih cepat)
pytest -rs             # tampilkan alasan tes yang di-skip
```

Selama sebuah modul belum ada, tesnya otomatis **SKIPPED** dengan pesan `belum ada: ...`, bukan gagal. Begitu modulnya di-merge, tesnya ikut berjalan.

### Daftar tes dan hubungannya dengan SPEC

| File | Yang diuji | SPEC |
|---|---|---|
| `tests/ingest/test_text.py` | Pemisah `---`, judul dari baris pertama, teks < 40 kata gagal dengan "Text too short to summarize", nomor "Pasted article N", deteksi bahasa | F1, F7 |
| `tests/ingest/test_csv.py` | 45 artikel sintetis terbaca, fixture CSV rusak menghasilkan pesan yang tepat, kolom tambahan diabaikan, CSV dari Excel (BOM), file kosong tidak crash | F1, F7, 5.3 |
| `tests/ingest/test_url.py` | 403, 404, bukan artikel, timeout masing-masing dapat pesan baku; URL valid tetap selesai; URL ganda diunduh sekali; timeout 10 detik; satu download crash tidak menghentikan batch | F1, F7 |
| `tests/summarize/test_splitter.py` | Singkatan `dr.`, `Dr.`, `Prof.`, `Ir.`, `No.`, `Rp.`, `Mr.`, `Mrs.`, `U.S.`, `a.m.` dan angka desimal `2,5`, `3.14`, `10.30` tidak memotong kalimat; tidak ada teks yang hilang | F2 |
| `tests/summarize/test_length.py` | Semua ringkasan ≤ N kalimat dan ≤ 25% kata (minimal 1 kalimat) untuk ke-45 artikel, N = 1, 2, 3; kalimat diambil dari artikel dan urutannya tetap; hasil sama tiap kali | F2, bagian 8 |
| `tests/cluster/test_cluster.py` | k otomatis 3–8; tiap artikel di tepat satu cluster; tiap cluster didominasi satu topik; purity ≥ 80%; ≥ 80% pasangan ID/EN di cluster yang sama; k manual dipatuhi; label 3 kata kunci bukan stopword dan tidak kembar; satu titik 2D per artikel; hasil sama tiap kali | F3, F4, F6, bagian 8 |
| `tests/test_pipeline.py` | 45 artikel dalam satu run; waktu < 2 menit; aturan panjang; input gabungan dengan satu artikel gagal; URL 404 tidak menghentikan batch; < 3 artikel hanya ringkasan; hasil sama tiap kali; tanpa server LLM tetap jalan (fallback) | bagian 3, 8, F8 |
| `tests/test_api.py` | `/api/health` punya `llm`; `POST /api/process` dengan JSON dan dengan CSV; > 100 artikel ditolak; pengaturan di luar rentang ditolak (422); kegagalan per artikel ada di respons 200 | 5.2, 5.4 |

Tes yang ditandai `slow` butuh model embedding. Model diunduh sekali saat pertama dijalankan, setelah itu dari cache.

### Catatan reviewer untuk tim

1. `tests/test_health.py` lama mengecek `{"status": "ok"}` persis, padahal SPEC 5.4 menambah `llm`. Sudah diubah agar hanya mengecek `status`, supaya tidak gagal saat `/api/health` diperbarui.
2. Pesan "Missing text" dan nomor baris CSV mulai dari 1 (header tidak dihitung) sudah tercantum di SPEC F1 dan F7. Catatan "perlu dikonfirmasi" di failure_manifest.json sudah tidak berlaku.
3. Ambang purity 80% dan pasangan ID/EN 80% adalah usulan reviewer. Saat diuji coba dengan TF-IDF biasa, tes purity **gagal** (artikel bahasa Inggris dan Indonesia tercampur). Ini bukti pentingnya embedding multilingual dan bahan perbandingan untuk laporan.

## 3. Uji manual (sebelum demo)

Jalankan aplikasi seperti di README, lalu coba satu per satu. Isi kolom **Hasil** dengan `lulus` / `gagal` / `sebagian`. Kalau gagal, buat GitHub Issue berlabel `bug` (format di bagian 5) dan tulis nomornya di kolom Catatan.

### 3.1 Input (F1, F7)

| ID | Skenario | Langkah | Hasil yang diharapkan | Hasil | Catatan |
|---|---|---|---|---|---|
| M01 | Upload CSV sintetis | Tab CSV → pilih `data/synthetic/news_synthetic_45.csv` → klik *Summarize and cluster* | 45 artikel diproses, 0 gagal | lulus | 45 artikel, 0 gagal, k=8, silhouette 0,21 |
| M02 | CSV kolom `text` hilang | Upload `tests/fixtures/csv_kolom_text_hilang.csv` | Semua baris masuk daftar gagal, "CSV row 1: Missing text" dst., aplikasi tidak crash | lulus | CSV row 1 dan 2: Missing text, tidak crash |
| M03 | CSV baris bermasalah | Upload `tests/fixtures/csv_baris_text_kosong.csv` | 2 berhasil; row 2 Missing text, row 3 Text too short, row 4 Missing title | lulus | 2 berhasil; row 2 Missing text, row 3 Text too short to summarize, row 4 Missing title (sesuai harapan) |
| M04 | Paste teks | Tempel 3 artikel dipisah `---` | 3 artikel diproses, judul = baris pertama | lulus | 3 artikel diproses, judul = baris pertama, sumber "pasted" |
| M05 | Paste artikel pendek | Tempel 1 artikel normal + 1 artikel 1 kalimat | Yang pendek gagal "Text too short to summarize", yang lain jalan | lulus | 2 berhasil; "Pasted article 2: Text too short to summarize", artikel lain tetap diringkas |
| M06 | URL berita asli | Tempel URL dari bagian 4 (minimal 3 situs berbeda) | Judul dan isi terambil, ringkasan masuk akal | lulus | 4 situs (Kompas, BBC, CNN Indonesia, Detik): semua terambil, diringkas, dan masuk cluster |
| M07 | URL paywall/diblokir | Tempel 1 URL berbayar atau situs yang memblokir | Pesan "Page returned 403 (site blocks scraping)" atau "No article text found" | sebagian | Bug teks kredit "Penulis: Editor: Penyelaras Bahasa:" diperbaiki di PR #32 (Issue #29), diuji ulang 2 Des 20:04: ringkasan bersih. Sisa: artikel berbayar tetap diproses dari bagian yang terbuka, tidak ditolak (keterbatasan, lihat docs/DEMO.md) |
| M08 | URL tidak ada | Tempel URL yang salah ketik / sudah dihapus | "Page returned 404" | lulus | "Page returned 404" |
| M09 | URL bukan artikel | Tempel halaman beranda situs berita | "No article text found" | lulus | "No article text found" |
| M10 | Campuran ketiga input | URL + paste + CSV sekaligus dalam satu run | Semua sumber diproses bersama, kegagalan tercatat terpisah | | |
| M11 | Lebih dari 100 artikel | Paste atau CSV berisi > 100 artikel | Ditolak sebelum diproses dengan pesan jelas | | |
| M12 | URL ganda | Tempel URL yang sama 2 kali | Diproses sekali | lulus | Link yang sama ditempel 2 kali hanya menghasilkan 1 artikel |

### 3.2 Ringkasan (F2, F8)

| ID | Skenario | Langkah | Hasil yang diharapkan | Hasil | Catatan |
|---|---|---|---|---|---|
| M13 | Slider 1 kalimat | Set slider = 1, run M01 | Semua ringkasan 1 kalimat | lulus | Semua ringkasan 1 kalimat (ID dan EN) |
| M14 | Slider 3 kalimat | Set slider = 3, run artikel panjang (URL asli) | Maks 3 kalimat dan ≤ 25% panjang artikel | | |
| M15 | Kualitas ringkasan | Baca 5 ringkasan acak (ID dan EN) | Kalimat utuh, tidak terpotong di "Dr." atau "Rp.", isinya inti berita | lulus | 5 ringkasan acak: kalimat utuh, berisi inti berita |
| M16 | Tanpa LLM | Kosongkan `LLM_BASE_URL` di `.env`, jalankan ulang server | Pilihan LLM nonaktif dengan catatan, fitur lain tetap jalan | lulus | Tombol LLM nonaktif dengan catatan "No LLM server is configured, so summaries are extractive"; fitur lain jalan |
| M17 | Dengan LLM (jika siap) | Isi `LLM_BASE_URL`, pilih metode LLM | Ringkasan natural, tetap ≤ 3 kalimat; yang gagal ditandai "fallback" | tidak diuji | Mode LLM (F8) belum dibangun, lihat docs/DEMO.md |
| M18 | LLM mati saat jalan | Pilih LLM lalu matikan server LLM, run | Semua artikel jatuh ke extractive dengan catatan, tidak error | tidak diuji | Mode LLM (F8) belum dibangun |

### 3.3 Cluster, label, peta (F3 sampai F6)

| ID | Skenario | Langkah | Hasil yang diharapkan | Hasil | Catatan |
|---|---|---|---|---|---|
| M19 | Jumlah cluster otomatis | Run M01 dengan k = Auto | Minimal 3 cluster, tiap cluster jelas satu topik | sebagian | 8 cluster untuk 5 topik; cluster "final, fitur, league" mencampur olahraga dan teknologi. Issue #30, ditutup wontfix: k=5 menurunkan purity ke 0,76 |
| M20 | Lintas bahasa | Lihat cluster olahraga/ekonomi di hasil M19 | Artikel ID dan EN dengan topik sama ada di cluster yang sama | lulus | Pasangan ID/EN (mis. "Pemkot Tirtamas Salurkan Kredit..." dan "Tirtamas City Disburses...") di cluster yang sama |
| M21 | k manual | Set k = 5 lalu k = 3 | Jumlah cluster sesuai pilihan | lulus | k=5 menghasilkan 5 cluster, k=3 menghasilkan 3 |
| M22 | Label cluster | Baca semua label | 3 kata kunci bermakna (bukan "yang", "the"), tidak kembar antar cluster | lulus | 8 label, masing-masing 3 kata kunci, tidak ada stopword, tidak kembar. Catatan: "tirtamas" (nama kota fiktif) muncul di label |
| M23 | Urutan cluster | Lihat daftar cluster | Diurutkan dari jumlah artikel terbanyak | lulus | Cluster diurutkan dari jumlah artikel terbanyak |
| M24 | Peta 2D | Lihat scatter plot | Satu titik per artikel, warna sama dengan warna cluster di daftar | lulus | Warna titik di peta sama dengan warna cluster di daftar |
| M25 | Hover titik | Arahkan kursor ke titik | Muncul judul artikel dan label cluster | lulus | Hover menampilkan judul dan label |
| M26 | Klik titik (P1) | Klik satu titik | Halaman menggulir ke artikel itu | lulus | Klik titik menggulir ke artikel |
| M27 | Kurang dari 3 artikel | Paste 2 artikel saja | Hanya ringkasan, ada pesan kenapa tidak dikelompokkan | lulus | 2 ringkasan, tanpa cluster dan peta, pesan "Clustering needs at least 3 articles..." |

### 3.4 Alur dan non-fungsional

| ID | Skenario | Langkah | Hasil yang diharapkan | Hasil | Catatan |
|---|---|---|---|---|---|
| M28 | Hasil sama tiap run | Run M01 dua kali dengan pengaturan sama | Cluster, label, dan ringkasan identik | lulus | Dua run berturut-turut: 8 cluster, label identik |
| M29 | Ubah pengaturan tanpa input ulang | Setelah hasil keluar, ganti slider lalu run lagi | Input tidak perlu dimasukkan ulang | lulus | Ganti slider dan k lalu run ulang tanpa memasukkan CSV lagi |
| M30 | Waktu proses | Catat waktu di ringkasan run untuk M01 | Tulis angkanya (target < 2 menit tanpa LLM) | lulus | 1,2 detik untuk 45 artikel (setelah model termuat) |
| M31 | Status loading | Klik tombol proses | Tombol nonaktif dan ada pesan progres selama berjalan | lulus | Tombol nonaktif dan ada status loading selama proses |
| M32 | Ringkasan run | Lihat bagian atas hasil | Ada jumlah diproses, gagal, cluster, dan waktu | lulus | Jumlah diproses, gagal, cluster, dan waktu tampil |
| M33 | Tanpa secret di repo | Cari "key", "token" di repo; cek `.env` tidak ter-commit | Tidak ada API key | lulus | Tidak ada .env ter-commit; pencarian key/token/password hanya menemukan kode biasa (monkeypatch) |
| M34 | Jalan dari nol | Clone repo bersih → `pip install -r requirements.txt` → `uvicorn api.main:app` | Halaman terbuka tanpa `npm` (web/dist ikut ter-commit) | | |

## 4. URL untuk uji manual dan demo

Isi sebelum uji manual. Ambil minimal 3 topik berbeda dari minimal 3 situs.

| No | Situs | Topik | URL | Diharapkan |
|---|---|---|---|---|
| 1 | Detik | olahraga | | berhasil |
| 2 | Kompas | ekonomi | | berhasil (cek artikel multi-halaman) |
| 3 | CNN Indonesia | teknologi | | berhasil |
| 4 | Antara | kesehatan | | berhasil |
| 5 | BBC | (EN) olahraga | | berhasil |
| 6 | BBC | (EN) ekonomi | | berhasil |
| 7 | (situs berbayar) | | | 403 / No article text found |
| 8 | (URL salah ketik) | | | Page returned 404 |
| 9 | (halaman beranda) | | | No article text found |

## 5. Format laporan bug (GitHub Issue)

Judul: `[bug] <ringkas masalahnya>` · Label: `bug` + `area: ...`

```
Skenario: M08
Langkah:
1. Buka aplikasi, tab URL
2. Tempel https://...
3. Klik Summarize and cluster
Hasil yang diharapkan: muncul di daftar gagal "Page returned 404"
Hasil sebenarnya: seluruh proses berhenti dengan error 500
Input / file: (lampirkan)
Screenshot: (lampirkan)
```

## 6. Rekap hasil (diisi 2 Des, untuk slide)

| | Jumlah |
|---|---|
| Tes otomatis lulus / total | 131 / 131 (Windows, Python 3.12.10) |
| Uji manual lulus / total | 26 lulus, 2 sebagian, 0 gagal dari 28 yang diuji (34 skenario; M17 dan M18 tidak diuji karena LLM belum dibangun; M10, M11, M14, M34 belum diuji) |
| Bug ditemukan / diperbaiki | 2 ditemukan / 1 diperbaiki: #29 teks kredit di ringkasan (diperbaiki PR #32, diuji ulang), #30 cluster campuran (wontfix, dicatat sebagai keterbatasan) |
| Waktu proses 45 artikel | 1,2 detik (setelah model termuat) |
| Acceptance criteria SPEC bagian 8 terpenuhi | 7/7 (butir "≥3 cluster yang masuk akal" terpenuhi secara otomatis, purity 0,84, tetapi uji manual menemukan satu cluster campuran, lihat M19) |
