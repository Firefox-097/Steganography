"""Experimental inference API for a sequential red-channel LSB detector."""
from contextlib import asynccontextmanager
from io import BytesIO
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from backend.lsb_features import features

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 20_000_000
model = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model
    model_path = Path(os.environ.get('STEGO_MODEL_PATH', 'backend/lsb_model.json'))
    if not model_path.is_file():
        raise RuntimeError(f'Model file not found: {model_path}')
    data = json.loads(model_path.read_text(encoding='utf-8'))
    mean, std, weights = (np.asarray(data[k], dtype=np.float64) for k in ('mean', 'std', 'weights'))
    if mean.shape != (228,) or std.shape != mean.shape or weights.shape != (229,) or not np.all(std > 0):
        raise RuntimeError('Invalid detector model parameters')
    model = (mean, std, weights, float(data['threshold']))
    yield
    model = None


app = FastAPI(title='Experimental steganalysis API', lifespan=lifespan)
origins = [x.strip() for x in os.environ.get('STEGO_ALLOWED_ORIGINS', 'http://localhost:3000').split(',') if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=['POST', 'GET'], allow_headers=['Content-Type'])


@app.get('/health')
def health():
    return {'model_loaded': model is not None}


@app.post('/predict')
async def predict(image: UploadFile = File(...)):
    payload = await image.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise HTTPException(413, 'Image exceeds 10 MB')
    try:
        with Image.open(BytesIO(payload)) as source:
            if source.width * source.height > MAX_PIXELS:
                raise HTTPException(413, 'Image dimensions are too large')
            if source.width * source.height < 4096:
                raise HTTPException(400, 'Image must have at least 4096 pixels')
            # Preserve pixel values: resizing after embedding destroys LSB data.
            rgb = np.asarray(source.convert('RGB'), dtype=np.uint8)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(400, 'Invalid or unsupported image')
    mean, std, weights, threshold = model
    values = np.clip((features(rgb) - mean) / std, -8, 8)
    logit = np.clip(values @ weights[:-1] + weights[-1], -30, 30)
    score = float(1 / (1 + np.exp(-logit)))
    if not np.isfinite(score):
        raise HTTPException(500, 'Model returned an invalid score')
    return {'stego_score': score, 'threshold': threshold,
            'result': 'suspicious' if score >= threshold else 'no_clear_evidence',
            'experimental': True,
            'notice': 'Limited to sequential red-channel LSB replacement; a negative result does not rule out hidden data.'}
