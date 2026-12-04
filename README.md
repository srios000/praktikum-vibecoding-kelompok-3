# AKAITO (赤い糸): Peringkas dan Pengelompok Berita

Kelompok 3, Topik 4, Praktikum Vibe Coding dan Prompt Engineering.

Aplikasi ini menerima sekumpulan artikel berita, meringkas tiap artikel, lalu mengelompokkannya berdasarkan topik, sehingga pembaca bisa melihat isu utama hari itu sekaligus. Artikel boleh berbahasa Indonesia atau Inggris, dan satu batch boleh bercampur. Artikel dengan topik yang sama masuk ke klaster yang sama apa pun bahasanya.

Spesifikasi lengkap ada di [SPEC.md](SPEC.md), aturan kerja tim di [CONTRIBUTING.md](CONTRIBUTING.md), catatan prompt di [PROMPT_LOG.md](PROMPT_LOG.md), dan panduan demo di [docs/DEMO.md](docs/DEMO.md).

## Fitur

| Kode | Fitur | Status |
|---|---|---|
| F1 | Tiga cara input: URL, teks tempel, file CSV | Selesai |
| F2 | Ringkasan per artikel, 1 sampai 3 kalimat dan paling banyak 25% kata artikel | Selesai (ekstraktif) |
| F3 | Representasi teks dan pengelompokan, jumlah klaster otomatis atau manual | Selesai |
| F4 | Label otomatis per klaster dari tiga kata kunci | Selesai |
| F5 | Tampilan hasil per klaster | Selesai |
| F6 | Peta 2D artikel berwarna menurut klaster | Selesai |
| F7 | Daftar input yang gagal beserta alasannya | Selesai |
| F8 | Ringkasan dan nama klaster dari LLM, dengan cadangan ke metode ekstraktif | Selesai, diukur dengan Ollama qwen3.5:4b di lokal dan Gemini (gemini-3.8-flash) di versi daring. Aplikasi tetap berjalan penuh tanpa LLM |
| F9 | Unduh hasil sebagai CSV, satu baris per artikel | Selesai |
| F10 | Ringkasan gabungan per klaster | Selesai, dari teks artikel anggota klaster yang berbahasa mayoritas |
| F11 | Evaluasi ringkasan dengan ROUGE terhadap IndoSum | Selesai, lewat skrip terpisah, bukan di aplikasi |

## Cara menjalankan

Kebutuhan: Python 3.12.

```
pip install -r requirements.txt
uvicorn api.main:app
```

Lalu buka `http://127.0.0.1:8000`. FastAPI menyajikan halaman web dari `web/dist`, dan dokumentasi API ada di `http://127.0.0.1:8000/docs`.

Versi daring dijalankan di Cloud Run oleh Rio pada https://ai5101-kelompok3.srios000.my.id, dengan langkah deploy di [docs/DEPLOY.md](docs/DEPLOY.md). Versi daring memakai Gemini lewat endpoint yang kompatibel dengan OpenAI, jadi metode ekstraktif dan LLM sama-sama tersedia di sana (/api/health mengembalikan llm: true).

Catatan penting:

- Pemasangan membawa torch, jadi ukurannya besar dan butuh waktu.
- Permintaan pertama memuat model embedding `paraphrase-multilingual-MiniLM-L12-v2`. Bila model belum ada di komputer, ada unduhan sekitar 470 MB dari Hugging Face, dan sesudahnya permintaan berjalan sekitar 1 detik untuk 45 artikel. Pemanasan model berjalan otomatis di latar belakang saat server start (siap sekitar 8 detik bila model sudah ada di cache), jadi tidak perlu permintaan pemanasan manual.
- LLM tidak wajib. Bila `LLM_BASE_URL` kosong, ringkasan memakai metode ekstraktif dan label klaster memakai kata kunci. Salin `.env.example` menjadi `.env` bila ingin mengisinya. Jangan pernah memasukkan `.env` ke repo.
- Untuk mengaktifkan LLM lokal lewat Ollama, jalankan `ollama pull qwen3.5:4b`, lalu isi `.env` dengan `LLM_BASE_URL=http://localhost:11434/v1` dan `LLM_MODEL=qwen3.5:4b`. Pilih metode LLM pada halaman web atau kirim `summary_method` bernilai `llm`. Tiap panggilan dibatasi 60 detik, dan artikel yang gagal atau melanggar aturan panjang kembali ke ringkasan ekstraktif dengan `fell_back=true`. Nama klaster dari LLM menggantikan label kata kunci, dan kata kuncinya tetap tersimpan.
- Server lain yang kompatibel dengan OpenAI juga bisa dipakai, misalnya Gemini. Isi LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai, LLM_MODEL=gemini-3.8-flash, LLM_API_KEY dengan API key Gemini, LLM_REASONING_EFFORT=low, dan LLM_EXTRA_TOKENS=2048. Gemini tidak bisa mematikan thinking, jadi token thinking ikut memakai jatah max_tokens dan perlu ditambah lewat LLM_EXTRA_TOKENS. Field seed ditolak oleh Gemini, jadi field itu dibuang otomatis lalu permintaan dikirim ulang. LLM_CONCURRENCY mengatur jumlah panggilan LLM yang berjalan bersamaan, dengan bawaan 1. Versi daring memakai 6.

### Untuk pengembangan

```
pip install -r requirements-dev.txt
pytest
ruff check .
cd web && npm install && npm run dev      # http://localhost:4321, /api diteruskan ke :8000
```

Tes klaster dan pipeline ikut mengunduh model embedding pada pemakaian pertama. Seluruh suite berisi 165 tes dan semuanya lulus. Tes LLM memakai server HTTP tiruan, jadi tidak butuh Ollama.

## Cara memakai

1. Masukkan artikel lewat salah satu atau gabungan dari tiga cara: tempel URL (satu per baris), tempel teks, atau unggah CSV dengan kolom `title` dan `text` (kolom `url`, `source`, `published_at` opsional).
2. Teks tempel memakai baris pertama sebagai judul, dan beberapa artikel dipisah dengan baris `---`.
3. Atur panjang ringkasan (1 sampai 3 kalimat) dan jumlah klaster (otomatis atau manual), lalu proses. Satu batch maksimal 100 artikel dan artikel di bawah 40 kata dicatat sebagai kegagalan.
4. Hasil berupa klaster berlabel beserta ringkasan tiap artikel, peta 2D, dan daftar kegagalan. Satu artikel atau URL yang gagal tidak menghentikan artikel lainnya.
5. Setiap klaster juga punya ringkasan gabungan di atas ringkasan artikelnya, dan tombol Download CSV menyimpan hasil sebagai satu baris per artikel beserta klaster dan ringkasannya.

## Tangkapan layar

Hasil untuk 45 artikel sintetis dari data/synthetic/news_synthetic_45.csv dengan ringkasan 2 kalimat, ditambah satu URL yang sengaja dibuat mati. Gambar pertama menampilkan ringkasan run dan peta 2D, gambar kedua menampilkan satu klaster beserta ringkasan tiap artikelnya, dan gambar ketiga menampilkan daftar input yang gagal.

![Ringkasan run dan peta 2D artikel](docs/screenshots/1-ringkasan-dan-peta.jpg)

![Satu klaster beserta ringkasan tiap artikel](docs/screenshots/2-klaster.jpg)

![Daftar input yang gagal](docs/screenshots/3-daftar-gagal.jpg)

## Cara kerja

Alur ada di `core/pipeline.py`: baca masukan, ringkas, kelompokkan, beri label, lalu proyeksikan ke 2D.

| Tahap | Metode |
|---|---|
| Ingest | Unduh dan ekstraksi URL dengan BeautifulSoup, pemisahan teks tempel pada `---`, CSV dengan pelaporan nomor baris, deteksi bahasa Indonesia dan Inggris |
| Ringkasan | Pemecah kalimat berbasis aturan yang benar pada singkatan dan desimal, skor kalimat dari frekuensi kata tanpa kata henti, pemilihan dengan anggaran 25% kata dan urutan asli. Dengan metode LLM, `core/llm.py` meminta ringkasan berbahasa sama dengan artikel dan memeriksa jawabannya terhadap aturan panjang |
| Representasi | Embedding multibahasa `paraphrase-multilingual-MiniLM-L12-v2` dari judul dan isi, setelah kata yang muncul di lebih dari 10% artikel (pada batch minimal 20) dibuang |
| Klaster | Agglomerative clustering (cosine, average linkage), k otomatis dari 3 sampai min(8, n-1) dengan skor silhouette, atau k manual |
| Label | Tiga kata kunci teratas dengan c-TF-IDF, tanpa kata henti, angka, dan kata kembar antar klaster. Dengan LLM aktif, nama 2 sampai 4 kata dibuat dari kata kunci dan judul |
| Peta 2D | PCA ke dua dimensi. Setiap klaster diberi emoji topik dari daftar kata Indonesia dan Inggris yang tetap di web/src/lib/topics.ts, dicocokkan dengan label dan kata kuncinya. Klaster yang tidak cocok dengan topik mana pun hanya memakai warna |
| Ringkasan gabungan | Teks artikel anggota klaster yang berbahasa mayoritas digabung menjadi satu teks, lalu diringkas dengan metode dan aturan panjang yang sama dengan run (ekstraktif, atau LLM dengan cadangan ekstraktif). LLM hanya menerima artikel utuh sampai 2.000 kata agar muat di konteks model lokal. Dikerjakan di api/combined.py setelah pipeline selesai |
| Unduh CSV | Dibuat di browser dari hasil yang sedang tampil, UTF-8 dengan BOM agar terbaca Excel |

Semua proses acak memakai seed tetap, jadi input yang sama menghasilkan klaster yang sama.

## Struktur repo

```
api/        FastAPI: rute dan skema permintaan dan respons
core/       Python murni: models, ingest, summarize, cluster, llm, pipeline, config
web/        Astro, React, Tailwind: halaman dan komponen (Atomic Design)
tests/      Tes penerimaan dari Giani dan tes tambahan per modul
data/       Data sintetis dan catatan sumbernya (data/README.md)
prompts/    Prompt panjang dan keluaran baseline untuk perbandingan
scripts/    Skrip ukur LLM (baseline dan prompt terstruktur) dan evaluasi ROUGE
docs/       Panduan demo, keterbatasan, dan deploy Cloud Run
```

## Hasil terukur

Diukur pada 45 artikel sintetis (25 Indonesia, 20 Inggris, 5 topik, 15 pasangan ID dan EN).

| Ukuran | Hasil | Syarat |
|---|---|---|
| Jumlah klaster otomatis | 8 | 3 sampai 8 |
| Purity klaster terhadap topik | 0,84 | minimal 0,80 |
| Pasangan artikel ID dan EN yang sekelompok | 15 dari 15 | minimal 80% |
| Silhouette | 0,21 | tidak ada syarat |
| Ringkasan sesuai aturan panjang | 45 dari 45 untuk n = 1 sampai 3 | paling banyak n kalimat dan 25% kata |
| Waktu proses 45 artikel | sekitar 1 detik setelah model dimuat | tidak ada syarat |
| Hasil sama pada tiap proses | ya | ya |

### LLM lokal (Ollama, `qwen3.5:4b`)

Diukur dengan `python scripts/measure_llm.py` pada 8 artikel (1 Indonesia dan 1 Inggris dari 4 topik) dan 5 klaster dari data sintetis yang sama. Ukuran ini hanya 13 panggilan.

| Ukuran | Prompt mentah | Prompt terstruktur |
|---|---|---|
| Ringkasan dalam batas 25% kata | 0 dari 8 | 8 dari 8 |
| Ringkasan berbahasa sama dengan artikel | 4 dari 8 | 8 dari 8 |
| Nama klaster 2 sampai 4 kata | 0 dari 5 | 5 dari 5 |
| Panggilan lewat 60 detik | 9 dari 13 | 0 dari 13 |
| Waktu rata-rata | 13 sampai 160 detik | 1,4 detik per ringkasan, 0,5 detik per nama |

### ROUGE pada IndoSum

Diukur dengan python scripts/evaluate_rouge.py pada 100 artikel pertama dari fold test.01 IndoSum, yaitu salinan JSON Lines di Hugging Face joshuasiagian/indosum dengan lisensi Apache 2.0. Rata-rata artikel 330 kata dan rata-rata ringkasan referensi 60 kata. Skornya F1 dari ROUGE-1, ROUGE-2, dan ROUGE-L pada token kata huruf kecil tanpa stemming, dirata-rata per artikel. Lead adalah n kalimat pertama artikel, baseline yang umum dipakai untuk ringkasan berita.

| n kalimat | Metode | ROUGE-1 | ROUGE-2 | ROUGE-L | Rata-rata kata |
|---|---|---|---|---|---|
| 1 | lead | 0,391 | 0,345 | 0,381 | 24 |
| 1 | ekstraktif | 0,221 | 0,141 | 0,196 | 16 |
| 2 | lead | 0,545 | 0,477 | 0,521 | 47 |
| 2 | ekstraktif | 0,330 | 0,211 | 0,282 | 31 |
| 3 | lead | 0,605 | 0,530 | 0,572 | 67 |
| 3 | ekstraktif | 0,381 | 0,248 | 0,318 | 45 |

Ringkasan ekstraktif kami masih di bawah lead pada semua n. Skor lead yang tinggi menunjukkan ringkasan referensi IndoSum banyak memakai isi kalimat awal artikel, sedangkan metode kami memilih kalimat dari frekuensi kata dan hanya memberi bonus kecil untuk kalimat pertama. Ringkasan kami juga lebih pendek karena batas 25% kata, misalnya 45 kata dibanding 67 kata pada n = 3, sehingga recall-nya lebih rendah. Mode LLM belum diukur di sini karena butuh server LLM, tetapi skripnya sudah menerima pilihan --methods llm. IndoSum tidak disimpan di repo, jadi berkasnya perlu diunduh dulu sebelum skrip dijalankan.

### Gemini di Cloud Run

Diukur pada versi daring dengan 45 artikel sintetis, ringkasan 2 kalimat, gemini-3.8-flash, dan LLM_CONCURRENCY=6. Satu run butuh 95 detik dari sisi klien dan 87 detik di server, jauh di bawah timeout Cloud Run 300 detik. Ke-45 ringkasan artikel dan ke-8 ringkasan gabungan klaster berasal dari LLM tanpa fallback, dan log Cloud Run tidak mencatat panggilan LLM yang gagal. Sebelum panggilan dibuat paralel, 5 artikel saja butuh sekitar 44 detik, sehingga 45 artikel diperkirakan mendekati batas 300 detik.

## Prompt engineering

Seluruh kode `core/` dan data uji dibuat lewat prompt ke LLM, dan setiap prompt dicatat di [PROMPT_LOG.md](PROMPT_LOG.md) (22 entri). Pola kerjanya sama di tiap modul: prompt mentah dijalankan lebih dulu sebagai baseline, hasilnya diukur terhadap tes Giani dan SPEC, lalu prompt terstruktur ditulis dari temuan itu dan diukur dengan cara yang sama. Prompt panjang ada di folder `prompts/`, dan keluaran baseline disimpan di `prompts/*_output.txt`.

Teknik yang dipakai: context setting (SPEC dan tipe data ditempel ke prompt), role prompting (peran pengembang atau penguji), constraint prompting (batasan numerik dan aturan yang bisa diuji), output formatting (satu blok kode per file), few-shot (satu contoh perilaku), chain of thought dan self review.

### Sebelum dan sesudah

| Modul | Prompt mentah (baseline) | Prompt terstruktur |
|---|---|---|
| Data sintetis (No 2 dan 3) | 6 artikel Indonesia saja, tanpa skema, entitas nyata | 45 artikel, dua bahasa, 5 topik, 15 pasangan, tanpa entitas nyata, 9 tes lulus |
| Data kegagalan (No 4 dan 5) | Tanpa artikel valid dan tanpa pesan yang diharapkan | Manifest 6 URL, 4 HTML tiruan, 2 CSV, 7 tes lulus |
| Struktur data (No 7 dan 8) | 5 dari 29 field SPEC cocok | 29 dari 29 field cocok, 10 tes lulus |
| Ingest (No 9 dan 10) | 0 dari 3 fungsi sesuai kontrak, URL benar 2 dari 6, 3 crash | 22 tes ingest lulus, deteksi bahasa 45 dari 45 |
| Ringkasan (No 13 dan 14) | 0 dari 2 fungsi sesuai kontrak, pemecah kalimat benar 4 dari 11, batas 25% dilanggar 45 dari 45 | 35 tes lulus |
| Klaster (No 15 dan 16) | 0 dari 1 fungsi sesuai kontrak, purity 0,56, pasangan ID dan EN 7 dari 15, 1 dari 5 label berisi kata henti | purity 0,84, 15 dari 15 pasangan, 18 tes klaster dan pipeline lulus |
| LLM lokal (No 20 sampai 22) | Batas 25% dilanggar 8 dari 8, nama klaster salah panjang 5 dari 5, 9 dari 13 panggilan lewat 60 detik | Batas 25% dipenuhi 8 dari 8, nama klaster sesuai 5 dari 5, tidak ada panggilan lewat 60 detik, 14 tes lulus |

### Prompt yang gagal atau perlu diperbaiki

- **No 16, percobaan pertama:** kode klaster dari prompt terstruktur hanya lulus 16 dari 18 tes, dengan purity 0,76 dari syarat 0,80. Penyebabnya nama kota fiktif yang muncul di banyak topik sehingga menarik artikel lintas topik pada ruang embedding. Perbaikan dilakukan manual dengan membuang kata yang muncul di lebih dari 10% artikel. Ambang itu dipilih pada data sintetis yang sama dengan tes, jadi belum tervalidasi pada berita nyata.
- **No 22:** pengukuran pertama menandai 2 ringkasan Indonesia sebagai salah bahasa. Penyebabnya pemeriksa bahasa yang mengembalikan `other` untuk kalimat pendek penuh nama, bukan model. Pemeriksa diperbaiki secara manual setelah hasil terlihat, jadi angka 8 dari 8 diperoleh dengan pemeriksa yang sudah diperbaiki.
- **No 21:** tiga tes pertama gagal karena artikel uji terlalu pendek untuk anggaran 25%. Yang diperbaiki data uji, bukan kode.
- **No 20:** prompt mentah menghasilkan kode yang jalan tetapi menyalin artikel, mengabaikan bahasa, dan lambat karena mode berpikir bawaan.
- **No 8:** kriteria awal issue (tes di `conftest` tidak lagi dilewati setelah models) ternyata tidak bisa dicapai karena tes itu butuh fungsi lain, lalu diganti tes khusus models.
- **No 5:** hasil prompt melanggar aturan lint pada berkas tes, dan diperbaiki manual dengan ruff format dan `zip(..., strict=True)`.
- **No 4, 7, 9, 13, 15:** prompt mentah menghasilkan kode yang jalan tetapi tidak sesuai kontrak tes, dan kegagalannya menjadi dasar prompt berikutnya.

## Data

Semua berkas data tercatat di [data/README.md](data/README.md) dengan jenis, sumber, dan lisensinya. Data di repo hanya data sintetis buatan sendiri. IndoSum untuk evaluasi ROUGE (F11) diunduh terpisah dan tidak disimpan di repo. `data/synthetic/news_synthetic_45.csv` sekaligus menjadi CSV cadangan untuk demo.

## Keterbatasan

Daftar lengkap ada di [docs/DEMO.md](docs/DEMO.md). Yang paling penting:

- Batch kecil kurang stabil. Pada 15 artikel, sistem memilih 7 klaster yang terpecah dengan purity 0,80, dan penyaring kata umum baru aktif mulai 20 artikel.
- Ambang penyaring 10% hanya dibandingkan pada data sintetis, belum pada berita nyata.
- Ringkasan ekstraktif memakai skor frekuensi kata, sedangkan SPEC F2 menyebut TextRank. Tes penerimaan lulus, tetapi perbandingan dengan TextRank belum dilakukan.
- Embedding memakai batas 128 token bawaan model, sedangkan SPEC F3 menyebut 512 token. Pada data sintetis hasilnya identik, tetapi berita nyata yang lebih panjang akan terpotong.
- Perbandingan K-Means dan HDBSCAN belum dikerjakan.
- Ringkasan gabungan ikut aturan 25% kata, jadi klaster kecil berisi artikel pendek tetap mendapat satu kalimat. Pada 45 artikel sintetis dengan n = 3, empat dari delapan klaster mendapat tiga kalimat dan empat lainnya satu kalimat. Artikel berbahasa minoritas di klaster campuran tidak ikut diringkas.
- ROUGE baru diukur pada 100 artikel IndoSum dan hanya untuk metode ekstraktif dan lead. Hasil ekstraktif masih di bawah lead, dan ROUGE ringkasan gabungan per klaster tidak bisa diukur karena tidak ada ringkasan referensi per klaster.
- Ukuran LLM hanya 13 panggilan pada artikel sintetis 43 sampai 60 kata. Pada artikel sependek itu anggaran 25% hanya 10 sampai 15 kata, jadi ringkasan LLM selalu satu kalimat walau diminta dua atau tiga. Jalur multi kalimat dan artikel panjang belum diukur pada model sungguhan.
- Tidak ada cek otomatis bahwa ringkasan LLM hanya memuat fakta dari artikel, dan teks artikel masuk langsung ke prompt sehingga rentan prompt injection. Panjang jawaban tetap divalidasi dan jawaban yang melanggar kembali ke ringkasan ekstraktif, tetapi isinya tidak diperiksa (catatan review Giani pada PR #37).
- Jalur LLM belum diuji manual oleh Giani (M17 dan M18) karena tidak ada Ollama di laptopnya. Pengukuran ada pada skrip `scripts/measure_llm.py` dan tes otomatis dengan server tiruan.
- Aturan nama klaster hanya memeriksa panjang 2 sampai 4 kata, jadi mutu nama masih subjektif. Contohnya `Bintang Garuda` memakai nama tim, dan `Banjir Tirtamas` memakai nama kota fiktif.
- Waktu proses penuh 45 artikel dengan LLM baru diukur pada Gemini (sekitar 95 detik), belum pada Ollama lokal. Ringkasan gabungan dari LLM untuk klaster besar bisa memadatkan banyak fakta ke dalam dua kalimat panjang, karena anggaran 25% kata dari gabungan teks klaster cukup besar.
- Unduhan URL diuji otomatis dengan respons tiruan, dan secara manual oleh Giani pada empat situs (Kompas, BBC, CNN Indonesia, Detik). Artikel berbayar hanya diringkas dari bagian yang terbuka, karena paywall tidak dideteksi dan baris kredit (Penulis, Editor, Penyelaras Bahasa, Baca juga) dibuang saat ekstraksi.
- Pada 45 artikel sintetis, satu klaster ("final, fitur, league") mencampur dua artikel olahraga dan satu artikel teknologi (issue #30 dari uji manual). Mengganti k ke 5 tidak membantu: purity turun dari 0,84 menjadi 0,76 pada data yang sama.

## Tim

| Nama | NIM | Akun GitHub | Peran |
|---|---|---|---|
| Sintario Satya | 28426005 | srios000 | Product owner dan integrator (api, web, slide) |
| Muhammad Taufiq Al Fikri | 28426010 | taufiq-afk | Prompt engineer (prompt utama, PROMPT_LOG, modul `core/`) |
| Nyoman Giani Putri Widhianti | 28426009 | IamGiani | Reviewer dan tester |

## Lisensi

MIT, lihat [LICENSE](LICENSE).
