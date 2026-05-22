# Logbook Proyek: NLP + Big Data Chatbot (NeuroBot)
**Periode Pengembangan: Hari 1 - Hari 14**

Dokumen ini berisi catatan harian (logbook) pengembangan proyek **NeuroBot**, sebuah sistem chatbot full-stack yang mengintegrasikan pemrosesan bahasa alami (NLP) dengan infrastruktur data besar (Big Data).

---

## 📅 HARI 1: Inisialisasi Proyek & Konfigurasi Virtual Environment

### Deskripsi Aktivitas
Pada hari pertama, fokus utama adalah menyiapkan lingkungan pengembangan lokal (*local development environment*). Langkah-langkah yang dilakukan meliputi:
1. **Membuat Struktur Folder Proyek**: Menyiapkan struktur dasar repositori untuk memisahkan komponen `pipeline`, `models`, `backend`, `frontend`, `data`, `docs`, dan `tests`.
2. **Setup Virtual Environment**: Menginisialisasi virtual environment Python (`.venv`) untuk memastikan isolasi dependensi paket agar tidak terjadi konflik dengan lingkungan sistem global.
3. **Instalasi PyTorch dengan Dukungan CUDA 12.6**: Karena sistem menggunakan GPU NVIDIA GeForce RTX 5060, kami menginstal PyTorch khusus berkemampuan CUDA agar klasifikasi intent DistilBERT dapat memanfaatkan akselerasi perangkat keras (*hardware acceleration*).
4. **Instalasi Paket Dasar**: Menginstal dependensi awal melalui `requirements.txt` dan mengunduh model bahasa Inggris spaCy (`en_core_web_sm`) untuk pemrosesan ekstraksi entitas (NER) dan pra-pemrosesan teks.
5. **Verifikasi CUDA & GPU**: Menjalankan skrip Python singkat untuk memverifikasi bahwa PyTorch berhasil mendeteksi kartu grafis RTX 5060 dan mengaktifkan CUDA secara penuh.

### Bukti Dokumentasi (Screenshot Setup Terminal)
Berikut adalah tangkapan layar terminal yang menunjukkan aktivasi *virtual environment*, hasil verifikasi ketersediaan CUDA GPU (NVIDIA GeForce RTX 5060), serta berjalannya infrastruktur dasar:

![Tangkapan Layar Setup Lingkungan Hari 1](file:///C:/Users/PC/.gemini/antigravity-ide/brain/21a25894-bc2d-4f1f-b26a-06bf5af544b9/day1_terminal_setup_1779347256865.png)

---

## 📅 HARI 2: Konfigurasi Infrastruktur Docker Compose

### Deskripsi Aktivitas
Mengonfigurasi berkas `docker-compose.yml` untuk meluncurkan seluruh layanan infrastruktur Big Data dan database yang diperlukan oleh chatbot:
1. **Apache Kafka & Zookeeper**: Berfungsi sebagai *distributed message broker* untuk mengalirkan data percakapan secara real-time.
2. **Kafka UI**: Dasbor berbasis web untuk memantau topik, pesan, konsumen, dan produsen Kafka pada port `9090`.
3. **MongoDB**: Database NoSQL berorientasi dokumen untuk menyimpan riwayat sesi percakapan chatbot dan hasil analisis streaming.
4. **Apache Spark**: Spark Master dan Spark Worker untuk mengompilasi agregasi data streaming secara terdistribusi.
5. **MLflow**: Server pelacakan eksperimen machine learning untuk mencatat metrik pelatihan model NLP.

---

## 📅 HARI 3: Implementasi Modul Pra-pemrosesan spaCy (`preprocessing.py`)

### Deskripsi Aktivitas
Membangun pipeline pra-pemrosesan teks terstruktur menggunakan spaCy pada `pipeline/preprocessing.py`:
1. **Cleaning Teks**: Pembersihan tag HTML/XML secara dinamis, penghapusan tautan URL menggunakan ekspresi reguler (Regex), dan normalisasi spasi.
2. **Tokenisasi & Penyaringan**: Mengurai teks menjadi token individual, menyaring kata henti (*stopwords*), tanda baca, spasi kosong, serta kata-kata pendek (< 2 karakter).
3. **Lematisasi**: Mengubah setiap kata ke bentuk dasarnya (lemma) untuk menstandarkan korpus input.
4. **Part-of-Speech (POS) Tagging**: Mengekstrak tag tata bahasa kata untuk analisis struktur linguistik yang lebih mendalam.

---

## 📅 HARI 4: Pembuatan Kafka Producer (`kafka_producer.py`)

### Deskripsi Aktivitas
Mengembangkan produser pesan di `pipeline/kafka_producer.py` untuk mensimulasikan aliran data obrolan dalam volume besar:
1. **Integrasi ConvoKit**: Menghubungkan skrip untuk mengunduh dataset dialog film terkenal *Cornell Movie Dialogs Corpus*.
2. **Kafka Streamer**: Mengirimkan data ucapan (*utterances*) dari korpus film ke topik Kafka `raw-conversations` dalam format JSON.
3. **Mode Pengujian**: Menambahkan parameter CLI (`--test` dan `--count`) agar produser dapat diuji secara cepat dengan jumlah pesan terbatas (misal: 100 baris) sebelum dialirkan dalam skala penuh (~400.000 percakapan).

---

## 📅 HARI 5: Pembuatan Spark ETL Consumer (`spark_consumer.py`)

### Deskripsi Aktivitas
Membangun mesin pemrosesan data terdistribusi menggunakan PySpark di `pipeline/spark_consumer.py` untuk mengonsumsi data dari Kafka, membersihkannya, dan menyimpannya ke database:
1. **Kafka Integration**: Membaca aliran data mentah dari topik Kafka `raw-conversations` secara real-time.
2. **Spark NLP Transformation**: Menerapkan fungsi pra-pemrosesan spaCy secara paralel pada cluster Spark menggunakan PySpark User Defined Functions (UDF).
3. **MongoDB Storage**: Menuliskan dokumen percakapan yang bersih (termasuk token, lemma, dan POS tags) ke dalam koleksi `clean_conversations` di MongoDB secara efisien.

---

## 📅 HARI 6: Pengujian Unit Test Pipeline (`test_pipeline.py`)

### Deskripsi Aktivitas
Membuat dan menjalankan pengujian otomatis (*automated testing*) untuk memvalidasi performa dan integritas fungsional pipeline data:
1. **Pengujian Pipeline**: Merancang 11 kasus uji di `tests/test_pipeline.py` menggunakan framework `pytest` untuk memverifikasi pembersihan teks, penanganan kata henti (*stopwords*), lematisasi, serta deteksi kesalahan pada input kosong.
2. **Penyusunan Dokumentasi**: Mengisi dasbor README awal dengan instruksi instalasi virtual environment, perintah penyiapan CUDA, pengaktifan kontainer Docker, dan skrip verifikasi ETL.

---

## 📅 HARI 7: Struktur Taksonomi Intent & Model Baseline TF-IDF

### Deskripsi Aktivitas
Memulai Phase 2 (Pelatihan Model NLP) dengan membangun pondasi klasifikasi maksud (*intent classification*):
1. **Taksonomi Maksud**: Membuat `models/intent_labels.py` untuk memetakan 150 kelas intent dari dataset akademik `clinc_oos` menjadi 6 kategori besar (greeting, farewell, question, command, statement, out_of_scope).
2. **Model Baseline**: Mengembangkan model klasifikasi ringan `models/tfidf_baseline.py` menggunakan kombinasi `TfidfVectorizer` dan pengklasifikasi `LinearSVC` dari Scikit-Learn sebagai pembanding dasar (baseline) performa model deep learning.

---

## 📅 HARI 8: Fine-Tuning Model Deep Learning DistilBERT (`distilbert_classifier.py`)

### Deskripsi Aktivitas
Melatih model pemrosesan bahasa alami berbasis Transformer yang canggih untuk mengklasifikasikan maksud teks:
1. **Arsitektur Model**: Menggunakan model pra-terlatih `distilbert-base-uncased` dari HuggingFace.
2. **Siklus Pelatihan**: Membuat skrip fine-tuning di `models/distilbert_classifier.py` menggunakan PyTorch dan HuggingFace Trainer API dengan optimalisasi CUDA FP16 untuk meminimalkan beban memori GPU RTX 5060.
3. **Pelacakan Eksperimen**: Mengintegrasikan MLflow secara otomatis untuk memantau nilai *loss*, akurasi, dan skor F1 selama epoch pelatihan, serta menyimpan checkpoint model terbaik ke direktori `./saved_models/distilbert-intent`.

---

## 📅 HARI 9: Modul Ekstraksi NER & Analisis Sentimen Obrolan

### Deskripsi Aktivitas
Memperkaya kemampuan pemahaman bahasa chatbot dengan menambahkan modul analisis linguistik tingkat lanjut:
1. **Named Entity Recognition (NER)**: Membangun `models/ner_extractor.py` berbasis spaCy untuk mendeteksi entitas penting seperti nama orang (PERSON), organisasi (ORG), lokasi geografis (GPE), dan fasilitas fisik (LOC).
2. **Sentiment Analysis**: Membuat `models/sentiment_analyzer.py` menggunakan pipeline siap pakai HuggingFace `distilbert-base-uncased-finetuned-sst-2-english` untuk mengevaluasi label emosi teks (POSITIVE/NEGATIVE) dan skor keyakinan sentimen obrolan.

---

## 📅 HARI 10: Spark Structured Streaming Analytics (`analytics_stream.py`)

### Deskripsi Aktivitas
Mengembangkan program Spark Structured Streaming di `backend/spark_streaming/analytics_stream.py` untuk menghitung metrik analisis obrolan secara dinamis:
1. **Skema Kejadian**: Mendefinisikan skema kejadian obrolan (chat-events) yang memuat user_id, pesan, kelas intent, sentimen, skor sentimen, dan timestamp.
2. **Agregasi Windowing**: Menghitung jumlah pesan harian/menitan dan rata-rata skor sentimen obrolan dalam jendela waktu bergerak 1 menit (*1-minute tumbling windows*) dengan mekanisme toleransi keterlambatan data (*watermark* 5 menit).
3. **Hasil Aggregasi MongoDB**: Menuliskan hasil kalkulasi statistik agregat tersebut ke koleksi `chatbot_db.analytics` menggunakan fungsi `foreachBatch` untuk divisualisasikan kemudian.

---

## 📅 HARI 11: Inisialisasi Backend FastAPI & Manajemen Sesi MongoDB

### Deskripsi Aktivitas
Mulai merancang backend web modern yang asinkron menggunakan framework FastAPI (Phase 3):
1. **Konfigurasi Global**: Menulis `backend/config.py` yang mendefinisikan setelan database MongoDB, broker Kafka, nama topik chat, serta lokasi direktori model DistilBERT.
2. **Manajer Sesi MongoDB**: Membangun `backend/services/session_manager.py` untuk mengelola data sesi chat pengguna. Fitur penting yang diimplementasikan adalah *TTL Index* di MongoDB yang secara otomatis menghapus sesi chat tidak aktif setelah 24 jam untuk efisiensi penyimpanan.

---

## 📅 HARI 12: Integrasi Pipeline NLP FastAPI & Rute API-WebSocket

### Deskripsi Aktivitas
Menggabungkan kecerdasan ML dengan fungsionalitas server backend:
1. **Modul NLP Terpadu**: Mengintegrasikan model intent classifier DistilBERT, spaCy NER, dan sentiment analyzer menjadi kelas tunggal berdesain singleton (`NLPPipeline`) di `backend/services/nlp_pipeline.py`.
2. **API & Websocket Routing**:
   - Rute HTTP POST di `backend/routes/chat.py` untuk melayani chat klasik.
   - Koneksi bidirectional WebSocket `/api/chat/ws/{user_id}` untuk interaksi obrolan asinkron ultra-cepat.
   - Dasbor analitik di `backend/routes/analytics.py` untuk mengirim data statistik obrolan ke klien.
3. **Kafka Logger**: Mengaktifkan penerbitan kejadian obrolan secara *fire-and-forget* ke topik Kafka guna menghindari latensi pada antarmuka chat pengguna.

---

## 📅 HARI 13: Pembuatan Kerangka Frontend React & Styling CSS/Tailwind

### Deskripsi Aktivitas
Memulai Phase 4 (Frontend UI) dengan membuat aplikasi web interaktif premium:
1. **Scaffolding Proyek**: Menginisialisasi proyek React menggunakan bundler Vite yang super cepat dan mengonfigurasi utility styling Tailwind CSS.
2. **Sistem Desain Premium**: Menambahkan visual bertema futuristik gelap (*neon dark mode theme*) di `frontend/src/index.css` dan `tailwind.config.js` dengan menyematkan efek *glassmorphism* (panel kaca transparan), gradasi warna modern (Electric Blue ke Violet), serta micro-animation halus.
3. **Pustaka Ikon**: Mengintegrasikan Lucide React sebagai penyedia simbol UI yang minimalis dan responsif.

---

## 📅 HARI 14: Implementasi Chat Page & Live Dashboard Analytics

### Deskripsi Aktivitas
Tahap penyelesaian aplikasi dengan membangun halaman visual utama frontend:
1. **Halaman Obrolan (`ChatPage.jsx`)**: Halaman percakapan real-time dengan bot obrolan cerdas yang terhubung melalui WebSocket. Diperkaya dengan fitur rendering label NER berwarna serta lencana deteksi maksud obrolan (*intent tag*) dan persentase emosi.
2. **Halaman Dasbor (`DashboardPage.jsx`)**: Memvisualisasikan throughput aktivitas obrolan, rata-rata latensi respons, tren sentimen pengguna (LineChart), volume pesan per menit (BarChart), dan distribusi niat obrolan (PieChart) secara dinamis menggunakan pustaka Recharts.
3. **Sinkronisasi Otomatis**: Menambahkan mekanisme penarikan data berkala (*interval polling*) setiap 5 detik agar grafik dasbor selalu menampilkan metrik terhangat dari backend.
