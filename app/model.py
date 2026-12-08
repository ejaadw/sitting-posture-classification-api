# app/model.py : memuat model ONNX dan memprediksi satu foto yang sudah di-crop
from pathlib import Path
import numpy as np
import onnxruntime as ort
from PIL import Image

# alamat file model (relatif terhadap folder proyek)
MODEL_PATH = Path(__file__).resolve().parent.parent / "weights" / "M3_kombinasi_B_s123.onnx"

# rata-rata dan simpangan baku ImageNet, sama dengan saat pelatihan
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

# dimuat satu kali saat modul diimpor
sesi = ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])


def siapkan(foto: Image.Image) -> np.ndarray:
    """Foto PIL -> array (1, 3, 224, 224) float32 yang sudah dinormalisasi."""
    foto = foto.convert("RGB").resize((224, 224), Image.LANCZOS)
    x = np.asarray(foto, dtype=np.float32) / 255.0      # skala 0-1
    x = (x - MEAN) / STD                                 # normalisasi ImageNet
    return x.transpose(2, 0, 1)[None].astype(np.float32)  # HWC -> CHW + batch


def prediksi(foto: Image.Image) -> dict:
    """Mengembalikan label ("Baik"/"Buruk") dan probabilitas Buruk."""
    logit = float(sesi.run(None, {"input": siapkan(foto)})[0][0, 0])
    prob_buruk = 1.0 / (1.0 + np.exp(-logit))            # sigmoid
    label = "Buruk" if prob_buruk >= 0.5 else "Baik"     # ambang 0,5 seperti notebook
    return {"label": label, "prob_buruk": round(float(prob_buruk), 4)}