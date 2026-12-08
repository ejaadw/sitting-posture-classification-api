# app/main.py : server API postur duduk (/health dan /predict dengan crop otomatis)
from io import BytesIO

from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from pillow_heif import register_heif_opener

from app.model import prediksi
from app.preprocess import siapkan_foto

register_heif_opener()                               # agar foto .HEIC (iPhone) bisa dibuka
MAKS_BYTE = 15 * 1024 * 1024                         # batas ukuran unggahan: 15 MB

app = FastAPI(title="API Klasifikasi Postur Duduk")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
async def predict(file: UploadFile = File(...)):     # menerima satu foto mentah
    isi = await file.read()
    if len(isi) > MAKS_BYTE:
        raise HTTPException(status_code=413, detail="File terlalu besar (maksimum 15 MB).")
    try:
        foto = Image.open(BytesIO(isi))
        foto.load()                                  # paksa terbaca penuh (deteksi file rusak)
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="File bukan gambar yang valid.")

    foto_crop, info = siapkan_foto(foto)             # crop otomatis (MediaPipe)
    hasil = prediksi(foto_crop)                      # prediksi model
    respons = {"filename": file.filename, **hasil, **info}
    if not info["pose_terdeteksi"]:
        respons["peringatan"] = "Tubuh tidak terdeteksi, hasil kurang dapat dipercaya."
    return respons