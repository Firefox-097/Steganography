"""Experimental inference API for the saved EfficientNet steganalysis model."""
from contextlib import asynccontextmanager
from io import BytesIO
import os
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from tensorflow import keras

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 20_000_000
model = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model
    model_path = Path(os.environ.get('STEGO_MODEL_PATH', 'backend/best_stego_model.keras'))
    if not model_path.is_file():
        raise RuntimeError(f'Model file not found: {model_path}')
    model = keras.models.load_model(model_path, compile=False, safe_mode=True)
    if tuple(model.input_shape[1:]) != (224, 224, 3) or tuple(model.output_shape[1:]) != (1,):
        raise RuntimeError('Unexpected model shape; expected 224x224 RGB input and one output')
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
            # EfficientNet notebook uses raw 0–255 pixels and nearest-neighbour resize.
            rgb = source.convert('RGB').resize((224, 224), Image.Resampling.NEAREST)
            batch = np.asarray(rgb, dtype=np.float32)[None, ...]
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(400, 'Invalid or unsupported image')
    score = float(model(batch, training=False).numpy().reshape(-1)[0])
    if not np.isfinite(score):
        raise HTTPException(500, 'Model returned an invalid score')
    return {'stego_score': score, 'experimental': True,
            'notice': 'Experimental model score; not a reliable forensic conclusion.'}
