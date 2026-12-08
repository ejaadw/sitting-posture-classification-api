# app/preprocess.py : foto mentah -> foto crop 224x224 (disalin dari notebook bagian 2.9-2.14)
from io import BytesIO
from pathlib import Path

import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from PIL import Image, ImageOps

POSE_PATH = Path(__file__).resolve().parent.parent / "weights" / "pose_landmarker_heavy.task"

# detektor pose dimuat satu kali (sama dengan sel 2.9)
detektor = vision.PoseLandmarker.create_from_options(
    vision.PoseLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(POSE_PATH)),
        running_mode=vision.RunningMode.IMAGE,
        min_pose_detection_confidence=0.5))

# parameter crop (sama dengan sel 2.10)
NAMA = {"hidung": 0, "bahu_kiri": 11, "bahu_kanan": 12, "pinggul_kiri": 23, "pinggul_kanan": 24,
        "lutut_kiri": 25, "lutut_kanan": 26, "pergelangan_kiri": 27, "pergelangan_kanan": 28}
FALLBACK_Y = 0.5
MARGIN = 0.2
KEPALA_ATAS = 0.10
SISI_MIN = 0.5
KAKI_BAWAH = 0.6
BAGIAN_ATAS = ("hidung", "bahu", "siku", "pinggul", "lutut")


def landmark_tubuh(img):
    """{nama_titik: (x, y)} dalam piksel foto, hanya titik yang terlihat. Kosong bila pose gagal."""
    kecil = img.copy()
    kecil.thumbnail((1024, 1024))                      # perkecil supaya cepat
    arr = np.ascontiguousarray(np.array(kecil))
    hasil = detektor.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=arr))
    if not hasil.pose_landmarks:
        return {}
    lm = hasil.pose_landmarks[0]
    titik = {}
    for nama, i in NAMA.items():
        if lm[i].visibility is not None and lm[i].visibility > 0.5:
            titik[nama] = (lm[i].x * img.width, lm[i].y * img.height)
    return titik


def arah_hadap(titik):
    """'kanan' / 'kiri' / None (sel 2.14.1)."""
    lutut = [p[0] for n, p in titik.items() if n.startswith("lutut")]
    pinggul = [p[0] for n, p in titik.items() if n.startswith("pinggul")]
    if lutut and pinggul:
        selisih = sum(lutut) / len(lutut) - sum(pinggul) / len(pinggul)
        lebar = max(p[0] for p in titik.values()) - min(p[0] for p in titik.values())
        if abs(selisih) > 0.03 * max(1, lebar):
            return "kanan" if selisih > 0 else "kiri"
    if "hidung" in titik:
        badan = [p[0] for n, p in titik.items() if n.startswith(("bahu", "pinggul"))]
        if badan:
            return "kanan" if titik["hidung"][0] > sum(badan) / len(badan) else "kiri"
    return None


def kotak_crop(img, titik):
    """Kotak persegi (kiri, atas, kanan, bawah) di sekitar badan (sel 2.11)."""
    w, h = img.size
    sisi_maks = min(w, h)
    atas_tubuh = {n: p for n, p in titik.items() if n.startswith(BAGIAN_ATAS)}
    lengkap = ("hidung" in atas_tubuh
               and any(n.startswith("bahu") for n in atas_tubuh)
               and any(n.startswith("pinggul") for n in atas_tubuh)
               and any(n.startswith("lutut") for n in atas_tubuh))
    if lengkap:
        xs = [p[0] for p in atas_tubuh.values()]
        y_lutut = max(p[1] for n, p in atas_tubuh.items() if n.startswith("lutut"))
        y_kaki = max(p[1] for p in titik.values())
        y_bawah = y_lutut + KAKI_BAWAH * (y_kaki - y_lutut)
        y_hidung = min(p[1] for p in atas_tubuh.values())
        y_atas = y_hidung - KEPALA_ATAS * (y_bawah - y_hidung)
        x0, x1 = min(xs), max(xs)
        sisi = max(x1 - x0, y_bawah - y_atas) * (1 + 2 * MARGIN)
        sisi = min(max(sisi, SISI_MIN * sisi_maks), sisi_maks)
        cx = (x0 + x1) / 2
        cy = (y_atas - MARGIN * sisi) + sisi / 2
    else:
        sisi = sisi_maks
        if len(titik) >= 3:
            xs = [p[0] for p in titik.values()]
            ys = [p[1] for p in titik.values()]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2 - 0.05 * sisi
        else:
            cx, cy = w / 2, h * FALLBACK_Y
    kiri = int(round(min(max(cx - sisi / 2, 0), w - sisi)))
    atas = int(round(min(max(cy - sisi / 2, 0), h - sisi)))
    return (kiri, atas, kiri + int(round(sisi)), atas + int(round(sisi)))


def siapkan_foto(foto):
    """Foto mentah -> (foto crop 224x224, info)."""
    img = ImageOps.exif_transpose(foto).convert("RGB")   # luruskan rotasi, pastikan 3 kanal
    titik = landmark_tubuh(img)
    arah = arah_hadap(titik)
    balik = (arah == "kiri")                              # model dilatih dengan foto menghadap kanan
    if balik:
        img = ImageOps.mirror(img)
        titik = {n: (img.width - x, y) for n, (x, y) in titik.items()}
    hasil = img.crop(kotak_crop(img, titik)).resize((224, 224), Image.LANCZOS)
    buf = BytesIO()                                       # simpan JPEG kualitas 95 seperti saat membuat dataset
    hasil.save(buf, "JPEG", quality=95)
    hasil = Image.open(BytesIO(buf.getvalue())).convert("RGB")
    info = {"pose_terdeteksi": len(titik) > 0,
            "arah_hadap": arah or "tidak diketahui",
            "dibalik": balik}
    return hasil, info