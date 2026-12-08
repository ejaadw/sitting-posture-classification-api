# API Klasifikasi Postur Duduk (Baik / Buruk)

Tugas 2 mata kuliah Deep Learning, Program Studi Teknologi Informasi, Universitas Udayana.
Dosen pengampu: Wayan Oger Vihikan, S.T.I, M.I.T.

Kelompok: Nadhira Salsabila, Awan Ganter, Reza Kurniawan.

Proyek ini mengklasifikasikan postur duduk (Baik atau Buruk) dari foto tampak samping, lalu menyediakan model terbaik sebagai API (FastAPI).

## Isi repositori

```
app/main.py          server FastAPI (/health dan /predict)
app/model.py         memuat model ONNX dan menghitung prediksi
app/preprocess.py    preprocessing otomatis (MediaPipe Pose, crop, ukuran 224x224)
weights/             model ONNX: M3_kombinasi_B_s123.onnx dan M3_kombinasi_B_s123.onnx.data
notebook/            notebook pelatihan dan evaluasi (Google Colab)
requirements.txt     daftar dependensi API
```

Berkas `.onnx` dan `.onnx.data` harus selalu berada di folder yang sama.

## Hasil singkat

Dibandingkan pada data uji (60 foto dari 3 peserta). Nilai adalah F1 makro, rata-rata dan simpangan baku dari tiga seed (baseline satu kali).

| Model | F1 makro uji |
|---|---|
| B: baseline aturan sudut tubuh (MediaPipe Pose) | 0,916 |
| M1: CNN sederhana dari nol | 0,871 ± 0,077 |
| M2: MobileNetV2, fine-tuning | 0,972 ± 0,010 |
| M3: EfficientNet-B0, fine-tuning | 0,978 ± 0,039 |

API memakai **M3 kombinasi B, seed 123**. Konfigurasi dan seed dipilih dari data validasi saja. Penjelasan lengkap, analisis kesalahan, dan keterbatasan ada di notebook (bagian 8 sampai 12).

## Cara kerja API

1. Menerima satu foto (JPG, PNG, atau HEIC) lewat `POST /predict`.
2. Rotasi foto diluruskan, titik tubuh dicari dengan MediaPipe Pose, foto dicerminkan bila menghadap kiri, lalu dipotong persegi di sekitar badan dan diubah menjadi 224x224.
3. Foto dinormalisasi (ImageNet) dan diprediksi oleh EfficientNet-B0 dalam format ONNX (ONNX Runtime, CPU).
4. API mengembalikan label (`Baik` atau `Buruk`) dan peluang `Buruk` (ambang 0,5).

## Menjalankan (Windows)

Disarankan Python 3.12.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Unduh model pose MediaPipe ke folder `weights` (berkas ini tidak disimpan di repositori):

```
curl -L -o weights\pose_landmarker_heavy.task https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task
```

Jalankan server:

```
uvicorn app.main:app --reload
```

Dokumentasi interaktif (bisa dipakai untuk menguji): http://127.0.0.1:8000/docs

Halaman `/docs` memuat tampilannya dari internet, jadi komputer perlu terhubung ke internet agar halaman itu tampil. Server dan model sendiri berjalan lokal.

## Contoh pemanggilan

```
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/predict -F "file=@foto.jpg"
```

Contoh respons:

```
{"filename":"foto.jpg","label":"Buruk","prob_buruk":0.9096,
 "pose_terdeteksi":true,"arah_hadap":"kanan","dibalik":false}
```

| Kolom | Arti |
|---|---|
| `label` | Hasil klasifikasi: `Baik` atau `Buruk` |
| `prob_buruk` | Peluang postur Buruk (0 sampai 1) |
| `pose_terdeteksi` | Apakah MediaPipe menemukan tubuh pada foto |
| `arah_hadap` | Arah hadap pada foto asli (`kanan` atau `kiri`) |
| `dibalik` | Apakah foto dicerminkan oleh API |
| `peringatan` | Muncul bila tubuh tidak terdeteksi; hasil kurang dapat dipercaya |

Kode status: 200 berhasil, 400 berkas bukan gambar yang valid, 413 berkas lebih dari 15 MB, 422 kolom `file` kosong.

## Catatan

- `mediapipe==0.10.18` dan `numpy==1.26.4` sengaja dikunci (diuji dari instalasi bersih, Python 3.12, Windows). Versi MediaPipe yang jauh lebih baru memuat `libmediapipe.dll`, yang dapat diblokir oleh Smart App Control di sebagian komputer Windows.
- Model dijalankan dengan ONNX Runtime, bukan PyTorch, karena PyTorch (`torch_python.dll`) juga dapat diblokir oleh Smart App Control. Hasil ONNX dan PyTorch selisih maksimum sekitar 7 x 10^-6.
- Model dilatih pada foto tampak samping. Foto dari sudut lain tidak dapat diandalkan.
- Foto yang diunggah hanya diproses di memori dan tidak disimpan.
- Foto dataset tidak disertakan di repositori.
