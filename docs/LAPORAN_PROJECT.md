# Laporan Proyek Visualisasi Data: Dashboard Analitik Layanan Kesehatan

**Mata Kuliah:** Visualisasi Data  
**Sumber Dataset:** Kaggle — *Healthcare Dataset* (`prasad22/healthcare-dataset`)  
**Teknologi:** Python, Streamlit, Plotly, Pandas, NumPy, SciPy, Kaleido  

---

## BAB 1: Pendahuluan

### 1.1 Latar Belakang
Pengelolaan data operasional rumah sakit melibatkan ribuan catatan admisi pasien yang mencakup diagnosis medis, profil demografis, jenis kegawatdaruratan, durasi rawat inap (*length of stay*), serta beban tagihan pengobatan (*billing amount*). Tanpa sistem visualisasi yang terstruktur, pemangku kepentingan rumah sakit akan kesulitan memantau fluktuasi kasus penyakit, mengidentifikasi kesenjangan tarif antar penyedia asuransi, maupun menilai kualitas pencatatan administratif.

Proyek ini membangun sebuah *dashboard* analitik interaktif berbasis web menggunakan Python, Streamlit, dan Plotly untuk mengeksplorasi *Healthcare Dataset* secara menyeluruh. Seluruh rancangan antarmuka mengacu pada standar desain klinis *Operate Mode* (*Impeccable*) dan prinsip persepsi visual Tufte/Few agar setiap grafik terbaca cepat, bebas *chartjunk*, dan akurat secara kuantitatif.

### 1.2 Rumusan Masalah
1. Bagaimana pola tren temporal admisi pasien serta komposisi jenis admisi dan hasil tes medis pada enam kondisi medis utama?
2. Bagaimana distribusi dan variasi biaya pengobatan (*billing amount*) antar kondisi medis, penyedia asuransi, jenis admisi, serta hubungannya dengan lama rawat inap?
3. Bagaimana profil demografis pasien (kelompok usia, gender, golongan darah) dan pola peresepan obat pada dataset ini?
4. Bagaimana tingkat kualitas data mentah (duplikasi, *missing value*, anomali nilai negatif, dan *outlier*) serta implikasi sifat *synthetic dataset* terhadap interpretasi statistik?

### 1.3 Tujuan Visualisasi
- Menyediakan *pipeline* pembersihan data yang dapat diaudit secara otomatis dan transparan.
- Menghadirkan *dashboard* multi-tab interaktif dengan *cross-filtering* global, indikator KPI dinamis, serta ekspor CSV terfilter.
- Menghasilkan temuan kuantitatif berbasis uji statistik inferensial yang jujur terhadap karakteristik data sintetis.

---

## BAB 2: Metodologi

### 2.1 Deskripsi Dataset
Dataset yang digunakan adalah *Healthcare Dataset* dari Kaggle (`prasad22/healthcare-dataset`), sebuah *synthetic dataset* yang dibangkitkan menggunakan pustaka Python `Faker` untuk tujuan pembelajaran analitik kesehatan. Data mentah terdiri atas **55,500 baris** dan **15 kolom** atribut pasien, diagnosis, admisi, asuransi, dan penagihan dalam rentang tanggal **2019-05-08** hingga **2024-05-07**.

### 2.2 Tahapan Pembersihan Data & *Feature Engineering*
Seluruh tahapan dijalankan secara otomatis melalui `src/data_loader.py` dan dicatat ke `outputs/cleaning_report.json`:

| Tahap Pembersihan | Kondisi Sebelum (*Before*) | Kondisi Sesudah (*After*) |
| :--- | :--- | :--- |
| 1. Validasi Skema & Missing Value | 55,500 baris, 0 missing value | 15 kolom tervalidasi, 0 missing value |
| 2. Penghapusan Baris Duplikat | 55,500 baris (534 duplikat eksak) | 54,966 baris unik |
| 3. Normalisasi Teks & Kapitalisasi | Kapitalisasi acak pada Name (mis. Bobby JacksOn) & spasi berlebih | Seluruh teks di-trim & distandarisasi (Name -> Title Case) |
| 4. Validasi Tanggal & Durasi Rawat | Kolom tanggal bertipe string/object | datetime64[ns], rentang 2019-05-08 s.d. 2024-05-07, 0 tanggal invalid |
| 5. Penanganan Billing Negatif & Outlier IQR | 108 baris Billing < 0 pada data mentah | 106 baris Billing < 0 ditandai (excluded default), 0 outlier IQR |
| 6. Feature Engineering & Anonimisasi | 15 kolom dasar tanpa fitur turunan | Ditambahkan Length of Stay, Billing per Day, Year/Month/Quarter, Age Group, Patient ID |

Ringkasan metrik audit kualitas data:
- **Baris mentah:** 55,500 baris → **Baris bersih unik:** 54,966 baris (534 *exact duplicate* dihapus).
- **Kelengkapan data:** 0 *missing value* sebelum dan 0 sesudah pembersihan.
- **Validasi tanggal & usia:** 0 baris tanggal tidak valid (`Discharge Date < Date of Admission`), dengan *length of stay* berada pada rentang 1–30 hari (rata-rata 15.50 hari), serta 0 baris usia di luar rentang 0–120 tahun (rentang aktual 13–89 tahun).
- **Anomali biaya negatif & *outlier* IQR:** Ditemukan **106 baris** (0.19%) dengan `Billing Amount < $0` pada data terdeduplikasi. Baris ini diberi penanda `is_negative_billing` dan **dikecualikan secara default** dari kalkulasi KPI serta grafik biaya utama (namun dapat diaktifkan lewat *toggle* di *sidebar*). Evaluasi *Interquartile Range* (IQR) pada biaya non-negatif menghasilkan Q1 = $13,299.75, Median = $25,593.87, Q3 = $37,847.07, serta batas atas = $74,668.04, dengan **0 *outlier* statistik** karena sebaran nilai mendekati distribusi seragam.

### 2.3 Pemilihan Jenis Grafik, Prinsip Persepsi & Etika Data
- **Pemilihan grafik:** *Multi-line chart* untuk deret waktu bulanan; *horizontal bar chart* untuk peringkat kondisi medis dan asuransi agar label kategori terbaca tanpa rotasi; *box plot* untuk meringkas median dan IQR distribusi biaya; *heatmap* dengan skala sekuensial *teal* untuk matriks dua dimensi (*Condition × Admission Type* dan *Condition × Age Group*); serta *population pyramid* untuk membandingkan struktur usia *Male* vs *Female*.
- **Prinsip persepsi (Tufte & Few):** Seluruh *bar chart* memulai sumbu nilai dari **baseline 0**, menghindari efek 3D maupun *pie chart* lebih dari 3 kategori, menggunakan palet warna ramah buta warna (*colorblind-safe* terinspirasi Okabe-Ito), serta menyertakan *Action Title*, satuan jelas, dan format angka tabular (*tabular numerals*).
- **Etika data & privasi:** Seluruh grafik hanya menampilkan data agregat. Kolom `Name` dinormalisasi saat deduplikasi namun **dilarang** tampil pada grafik dan disembunyikan secara *default* pada tabel eksplorasi menggunakan `Patient ID` anonim (`PT-00001` dst.), disertai pengungkapan eksplisit bahwa data bersifat sintetis.

### 2.4 Perangkat & Teknologi
Pengolahan dan visualisasi dibangun menggunakan **Python 3.13**, **Pandas** & **NumPy** untuk manipulasi tabular, **SciPy** untuk uji korelasi Pearson, *Chi-Square*, dan *ANOVA*, **Plotly** & **Kaleido** untuk grafik interaktif serta ekspor gambar 300 DPI, dan **Streamlit** untuk antarmuka *dashboard*.

---

## BAB 3: Hasil Visualisasi

*Dashboard* dibangun dengan tata letak 4 tab terintegrasi, 5 kartu KPI ringkas di bagian atas, serta *sidebar* filter global (rentang tanggal, kondisi medis, gender, kelompok usia, jenis admisi, penyedia asuransi, *toggle* tagihan negatif, dan tombol *Reset Semua Filter*).

### 3.1 Tren Penyakit & Distribusi Kondisi Medis

![Tren Bulanan Kasus per Kondisi Medis](../outputs/figures/01_tren_penyakit_bulanan.png)
*Gambar 3.1 — Tren bulanan admisi pasien untuk enam kondisi medis (2019–2024).*

**Gambar 3.1** memperlihatkan stabilitas volume admisi bulanan antar enam kondisi medis sepanjang 2019–2024 (penurunan tajam pada ujung `2019-05` dan `2024-05` disebabkan bulan pencatatan parsial, masing-masing dimulai tanggal 8 Mei 2019 dan berakhir 7 Mei 2024).

![Distribusi Total Kasus per Kondisi Medis](../outputs/figures/02_distribusi_kondisi_medis.png)
*Gambar 3.2 — Peringkat jumlah dan proporsi kasus per kondisi medis dengan baseline sumbu X = 0.*

**Gambar 3.2** menyajikan perbandingan volume total tiap diagnosis secara horizontal sehingga label dan persentase kontribusi terbaca langsung tanpa pemotongan sumbu.

### 3.2 Analisis Biaya Pengobatan (*Billing Amount*)

![Sebaran Biaya Pengobatan per Kondisi Medis](../outputs/figures/03_distribusi_biaya_per_kondisi.png)
*Gambar 3.3 — Box plot distribusi Billing Amount (USD) per kondisi medis.*

**Gambar 3.3** membandingkan median, rentang antar-kuartil (IQR), serta sebaran biaya non-negatif antar diagnosis. Rentang kuartil yang hampir simetris dari sekitar \$13.300 hingga \$37.847 mengonfirmasi sebaran biaya yang lebar dan seragam.

![Heatmap Rata-rata Biaya Kondisi vs Jenis Admisi](../outputs/figures/04_heatmap_biaya_kondisi_admisi.png)
*Gambar 3.4 — Matriks rata-rata biaya pengobatan berdasarkan Kondisi Medis × Jenis Admisi.*

**Gambar 3.4** merangkum rata-rata tagihan USD pada irisan enam penyakit dan tiga jenis admisi (*Emergency*, *Urgent*, *Elective*) menggunakan skala warna *teal* bergradasi dan anotasi angka langsung di dalam sel.

### 3.3 Perbandingan Demografis Pasien

![Piramida Demografis Usia dan Gender](../outputs/figures/05_demografi_usia_gender.png)
*Gambar 3.5 — Piramida demografis pasien berdasarkan Kelompok Usia × Gender.*

**Gambar 3.5** memperlihatkan keseimbangan distribusi pasien *Male* dan *Female* di lima kelompok usia dari sumbu nol sentral, menegaskan dominasi kelompok usia produktif hingga pra-lansia (18–64 tahun) karena lebar rentang usia pada tiap kategori.

![Heatmap Kondisi Medis dan Kelompok Usia](../outputs/figures/06_heatmap_kondisi_kelompok_usia.png)
*Gambar 3.6 — Prevalensi kondisi medis pada setiap kelompok usia pasien.*

**Gambar 3.6** memetakan jumlah kasus setiap diagnosis lintas kelompok usia untuk mendeteksi potensi konsentrasi penyakit pada segmen umur tertentu.

---

## BAB 4: Insight / Temuan

Analisis kuantitatif berikut dihitung dari **54,860 baris** kohort utama (tagihan non-negatif; mengecualikan 106 baris `Billing Amount < $0` untuk metrik biaya) dari total **54,966 baris bersih**.

### 4.1 Ringkasan KPI Global
- **Total Admisi Bersih:** 54,966 admisi (2019-05-08 s.d. 2024-05-07).
- **Rata-rata & Median Biaya Pengobatan:** Rata-rata **$25,594.63**, median **$25,593.87**, dengan akumulasi total **$1,404,121,601**.
- **Rata-rata Lama Rawat Inap & Usia:** **15.50 hari** rawat inap dan rata-rata usia **51.54 tahun**.

### 4.2 Temuan Tren Penyakit & Operasional Admisi

| Kondisi Medis | Jumlah Kasus | Proporsi | Rata-rata Biaya | Median Biaya | Rata-rata Rawat |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Arthritis | 9,218 | 16.77% | $25,542.90 | $25,628.30 | 15.50 hari |
| Diabetes | 9,216 | 16.77% | $25,714.33 | $25,681.01 | 15.43 hari |
| Hypertension | 9,151 | 16.65% | $25,559.84 | $25,337.54 | 15.44 hari |
| Obesity | 9,146 | 16.64% | $25,859.22 | $26,200.51 | 15.45 hari |
| Cancer | 9,140 | 16.63% | $25,205.92 | $24,990.11 | 15.50 hari |
| Asthma | 9,095 | 16.55% | $25,685.39 | $25,684.41 | 15.68 hari |

- Diagnosis terbanyak adalah **Arthritis** (9,218 kasus; 16.77%) dan paling sedikit adalah **Asthma** (9,095 kasus; 16.55%), dengan selisih antar kondisi sangat tipis (~123 kasus).
- Puncak admisi bulanan terjadi pada **2020-08** (1,003 kasus) di antara 61 bulan observasi.
- Distribusi jenis admisi terbagi merata: Emergency (32.93%), Urgent (33.46%), dan Elective (33.61%). Sementara hasil tes medis *Abnormal* tercatat sebanyak **18,437 kasus (33.54%)**.

### 4.3 Temuan Analisis Biaya Pengobatan

| Penyedia Asuransi | Admisi (Non-Negatif) | Rata-rata Biaya | Biaya per Hari | Total Akumulasi |
| :--- | :---: | :---: | :---: | :---: |
| Medicare | 11,018 | $25,678.09 | $3,428.24 | $282,921,172 |
| Blue Cross | 10,937 | $25,639.27 | $3,350.31 | $280,416,694 |
| Aetna | 10,795 | $25,615.26 | $3,463.52 | $276,516,742 |
| Cigna | 11,115 | $25,582.23 | $3,406.52 | $284,346,461 |
| UnitedHealthcare | 10,995 | $25,458.89 | $3,347.85 | $279,920,532 |

- Rata-rata biaya tertinggi berdasarkan penyakit berada pada **Obesity** ($25,859.22) dan terendah pada **Cancer** ($25,205.92), hanya berselisih **$653.30**.
- Pada level kombinasi *Condition × Admission Type*, sel dengan rata-rata tertinggi adalah **Diabetes × Elective** ($26,066.73) dan terendah adalah **Cancer × Emergency** ($24,909.35).
- Uji *ANOVA* satu arah menunjukkan perbedaan marginal secara statistik ($F = 2.2488$, *p-value* $= 0.0468 < 0,05$) yang dipicu oleh besarnya ukuran sampel ($N = 54,860$), meskipun selisih praktis antar kondisi sangat kecil, sedangkan antar penyedia asuransi tidak terdapat perbedaan signifikan ($F = 0.3824$, *p-value* $= 0.8214$).
- Korelasi Pearson antara *Length of Stay* dan `Billing Amount` bernilai **$r = -0.0048$** (*p-value* $= 0.2608$), membuktikan bahwa pada dataset ini total biaya tagihan tidak berkorelasi linear dengan lamanya rawat inap.

### 4.4 Temuan Demografis & Evaluasi Kritis Sifat Data Sintetis
- Komposisi gender hampir seimbang sempurna antara **Female** (27,470 pasien; 49.98%) dan **Male** (27,496 pasien; 50.02%).
- Kelompok usia terbanyak adalah **65+ (Lansia)** (16,923 pasien; 30.79%) karena rentang usia lansia mencakup 25 tahun (65–89 tahun), sedangkan kelompok terkecil adalah **<18 (Anak/Remaja)** (116 pasien; 0.21%).
- Golongan darah terbanyak adalah **A-** (6,898 pasien) dan obat terbanyak yang diresepkan adalah **Lipitor** (11,038 resep).
- **Uji Independensi *Chi-Square* (Pembuktian Objektif Sifat Sintetis):**
  - *Medical Condition × Gender*: $\chi^2 = 1.0721$, *p-value* $= 0.9565$, Cramér's $V = 0.0044$
  - *Medical Condition × Age Group*: $\chi^2 = 21.8190$, *p-value* $= 0.3504$, Cramér's $V = 0.0100$
  - *Medical Condition × Admission Type*: $\chi^2 = 17.8903$, *p-value* $= 0.0568$, Cramér's $V = 0.0128$
  - *Medical Condition × Test Results*: $\chi^2 = 13.2716$, *p-value* $= 0.2089$, Cramér's $V = 0.0110$

  Seluruh nilai Cramér's $V < 0,02$ dan *p-value* di atas $\alpha = 0,05$ menunjukkan bahwa variabel klinis, biaya, dan demografis pada dataset ini bersifat **independen secara statistik**. Temuan ini selaras dengan fakta bahwa dataset dihasilkan oleh generator acak `Faker` (probabilitas hampir seragam), sehingga analisis yang jujur tidak boleh mengklaim adanya pola epidemiologis nyata yang sebenarnya tidak didukung oleh data.

---

## BAB 5: Kesimpulan & Rekomendasi

### 5.1 Kesimpulan
1. *Pipeline* pembersihan data berhasil memverifikasi seluruh 15 kolom pada 55,500 baris mentah, menghapus 534 baris duplikat eksak menjadi 54,966 baris unik, menormalkan kapitalisasi nama dan kategori, serta mengisolasi 106 baris tagihan negatif (`< $0`) secara transparan.
2. *Dashboard* Streamlit + Plotly yang dibangun memenuhi standar visualisasi klinis (*Operate Mode*), menyediakan 4 tab analitik terintegrasi, 5 kartu KPI dinamis, filter global dengan tombol reset, serta fitur ekspor data teranonimisasi.
3. Secara statistik, seluruh enam kondisi medis, tiga jenis admisi, lima penyedia asuransi, dan dua gender terdistribusi hampir seragam dengan rata-rata tagihan sekitar $25,594.63 dan korelasi lama rawat terhadap biaya mendekati nol ($r = -0.0048$), yang mencerminkan karakteristik asli *synthetic dataset*.

### 5.2 Rekomendasi
1. **Validasi Domain pada Sistem Pencatatan:** Rumah sakit nyata perlu menerapkan aturan validasi *input* agar tagihan bernilai negatif (`Billing Amount < 0`) dipisahkan ke modul *refund* atau penyesuaian akuntansi terpisah.
2. **Integrasi Data Rumah Sakit Riil dengan Standar Privasi:** Untuk penerapan produksi, *dashboard* ini siap dihubungkan ke *data warehouse* rumah sakit nyata menggunakan mekanisme anonimisasi *de-identification* (HIPAA / UU PDP) tanpa menampilkan identitas pasien pada lapisan analitik.
3. **Pengembangan Model Prediktif:** Pada dataset klinis riil di mana durasi rawat inap, komorbiditas, dan jenis tindakan berkorelasi dengan biaya, tab Analisis Biaya dapat diperluas dengan model regresi prediktif estimasi tagihan dan deteksi *claim outlier*.
