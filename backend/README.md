# Experimental model API

The API uses `lsb_model.json`, a logistic classifier trained from scratch on
Caltech-101 photographs and synthetic sequential red-channel LSB replacements.
Its score is not a calibrated probability or a forensic conclusion. Results
can be wrong, especially for short payloads or images outside the test domain.
The older EfficientNet checkpoint remains in the repository but is not used.

Install dependencies with `pip install -r backend/requirements.txt`. Set
`STEGO_MODEL_PATH` to the JSON model (or use its default) and `STEGO_ALLOWED_ORIGINS` to the
comma-separated web origins allowed to send requests, then run
`uvicorn backend.app:app --host 127.0.0.1 --port 8000` from the repository root.
POST a multipart image field named `image` to `/predict`.

The current static hosting cannot run Python. A separately hosted Python
service is required before the public site can call this API. Configure
`NEXT_PUBLIC_STEGO_API_URL` when building the website to enable the model button.
