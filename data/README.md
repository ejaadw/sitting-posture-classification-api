# Data

Folder ini hanya berisi penjelasan data. **Foto tidak disertakan di repositori** karena sebagian besar adalah foto pribadi peserta.

## Tugas

Klasifikasi biner postur duduk dari foto **tampak samping**:

| Label | Arti |
|---|---|
| `Baik` | Postur duduk baik |
| `Buruk` | Postur duduk buruk |

## Sumber data (total 380 foto)

| Sumber | Jumlah | Keterangan |
|---|---|---|
| Foto pribadi | 300 | 15 peserta (P01 sampai P15), masing-masing 20 foto |
| Roboflow (publik) | 40 | Hanya dipakai pada data latih |
| Kaggle (publik) | 40 | Hanya dipakai pada data latih |

## Pembagian data

Pembagian dilakukan **per peserta** supaya foto orang yang sama tidak muncul di dua bagian sekaligus.

| Bagian | Jumlah foto | Isi |
|---|---|---|
| Latih | 280 | Foto pribadi peserta selain P01, P02, P05, P10, P15, ditambah 80 foto publik |
| Validasi | 40 | Peserta P01 dan P02 |
| Uji | 60 | Peserta P05, P10, dan P15 |

## Preprocessing

Setiap foto diproses dengan MediaPipe Pose (deteksi titik tubuh), dipotong (crop) di sekitar tubuh, dan dibalik (flip) bila menghadap kiri sehingga semua foto menghadap ke arah yang sama. Langkah lengkapnya ada di bab 2 notebook (`notebook/deep_learning_tugas_2.ipynb`).

## Catatan

Untuk menjalankan ulang notebook, siapkan foto sendiri dengan struktur dan penamaan yang sama seperti pada bab 2 notebook.
