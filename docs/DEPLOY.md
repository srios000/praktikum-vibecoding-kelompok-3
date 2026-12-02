# Deploy ke Google Cloud Run

Aplikasi di-deploy sebagai satu container di Cloud Run dengan request-based billing dan minimum instance nol. Artinya instance mati saat tidak ada permintaan, sehingga permintaan pertama setelah idle kena cold start. Image berisi torch versi CPU dan model embedding yang sudah diunduh saat build, jadi cold start tidak perlu mengunduh model lagi dari Hugging Face.

Untuk pemakaian demo selama tiga minggu, compute masuk free tier Cloud Run (180.000 vCPU-second dan 360.000 GiB-second per bulan). Biaya yang tersisa hanya penyimpanan image di Artifact Registry di atas free tier 0,5 GiB. Image-nya sekitar 0,9 GB, jadi biayanya hanya beberapa sen. Kalau free tier habis, satu jam waktu tertagih dengan 2 vCPU dan 2 GiB sekitar 0,19 dolar pada harga Tier 1, dan sedikit lebih mahal di Singapura yang termasuk Tier 2.

## Persiapan

Yang dibutuhkan hanya Google Cloud SDK dan project dengan billing account aktif. Free tier tetap mewajibkan billing account, dan akun baru mendapat kredit percobaan 300 dolar selama 90 hari. Docker lokal tidak diperlukan karena image dibangun di Cloud Build. Ganti PROJECT_ID dengan ID project kamu.

```
gcloud auth login
gcloud config set project PROJECT_ID
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
```

## Deploy

Jalankan dari root repo. Perintah ini meng-upload api, core, web/dist, Dockerfile, dan requirements.txt (diatur oleh .gcloudignore), membangun image di Cloud Build, lalu men-deploy-nya. Pada deploy pertama gcloud akan bertanya apakah boleh membuat repository Artifact Registry bernama cloud-run-source-deploy, jawab Y. Build dan deploy butuh sekitar 5 menit.

```
gcloud run deploy peringkas-berita --source . --region asia-southeast1 --allow-unauthenticated --cpu 2 --memory 2Gi --min-instances 0 --max-instances 2 --concurrency 4 --cpu-throttling --cpu-boost --timeout 300
```

Region asia-southeast1 (Singapura) dipilih karena dekat dengan Indonesia dan termasuk region yang mendukung domain mapping Cloud Run. Region Tier 1 terdekat seperti Bangkok dan Kuala Lumpur lebih murah setelah free tier habis, tetapi tidak mendukung domain mapping. Memori 2 GiB dipilih karena satu run 45 artikel di laptop mencapai puncak sekitar 1,2 GB. Opsi cpu-throttling adalah request-based billing, sehingga CPU dan memori hanya ditagih saat instance start, saat ada permintaan yang diproses, dan saat shutdown. Opsi cpu-boost menambah CPU selama startup supaya cold start lebih cepat, max-instances 2 membatasi biaya kalau ada lonjakan, dan timeout 300 detik memberi ruang untuk unduhan URL yang lambat.

Setelah selesai, gcloud menampilkan URL service. Deploy ulang setelah ada perubahan memakai perintah yang sama.

## Domain

Aplikasi juga bisa diakses di https://ai5101-kelompok3.srios000.my.id lewat domain mapping Cloud Run. Domain induknya harus sudah diverifikasi di Google Search Console oleh akun yang men-deploy, dan DNS-nya punya record CNAME ai5101-kelompok3 yang mengarah ke ghs.googlehosted.com. Sertifikat HTTPS diterbitkan otomatis oleh Google, biasanya dalam 15 menit dan paling lama 24 jam. Mapping dibuat sekali dengan perintah berikut dan tetap berlaku saat service di-deploy ulang.

```
gcloud beta run domain-mappings create --service peringkas-berita --domain ai5101-kelompok3.srios000.my.id --region asia-southeast1
```

Domain mapping masih berstatus preview di Cloud Run. Kalau domain bermasalah saat demo, URL run.app dari gcloud tetap bisa dipakai.

LLM tidak ikut di-deploy. Tanpa LLM_BASE_URL, ringkasan memakai metode ekstraktif dan label klaster memakai kata kunci. Kalau ada server LLM yang bisa diakses dari internet, isi lewat opsi set-env-vars pada perintah deploy, dan jangan pernah menaruh key di repo.

## Sebelum demo

Halaman langsung tampil walaupun instance baru saja start, tetapi pemrosesan pertama menunggu model selesai dimuat. Pada uji coba, pemrosesan CSV 45 artikel setelah cold start butuh sekitar 50 detik, sedangkan pemrosesan berikutnya sekitar 3 detik. Buka URL dan proses data/synthetic/news_synthetic_45.csv satu kali beberapa menit sebelum tampil. Instance yang idle dimatikan Cloud Run setelah beberapa saat, jadi lakukan pemanasan ini dekat dengan waktu demo.

## Mengendalikan biaya

Pasang budget alert di Billing, Budgets & alerts, misalnya 5 dolar. Budget hanya mengirim peringatan dan tidak menghentikan tagihan.

Setiap deploy ulang menyimpan image baru, dan tiap image sekitar 0,9 GB. Hapus image lama supaya penyimpanan tidak menumpuk. Perintah pertama menampilkan daftar image beserta digest-nya, perintah kedua menghapus satu image berdasarkan digest.

```
gcloud artifacts docker images list asia-southeast1-docker.pkg.dev/PROJECT_ID/cloud-run-source-deploy --include-tags
gcloud artifacts docker images delete asia-southeast1-docker.pkg.dev/PROJECT_ID/cloud-run-source-deploy/peringkas-berita@sha256:DIGEST --delete-tags
```

## Mematikan setelah selesai

Hapus domain mapping, service, dan repository image supaya tidak ada tagihan lagi.

```
gcloud beta run domain-mappings delete --domain ai5101-kelompok3.srios000.my.id --region asia-southeast1
gcloud run services delete peringkas-berita --region asia-southeast1
gcloud artifacts repositories delete cloud-run-source-deploy --location asia-southeast1
```
