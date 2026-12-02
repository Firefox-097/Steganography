# Experimental model API

The API uses the saved EfficientNet checkpoint in this public repository.
Its historical evaluation is not sufficient to claim reliable detection.
The response is an uncalibrated score rather than a definitive verdict.

Install dependencies with `pip install -r backend/requirements.txt`. Set
`STEGO_MODEL_PATH` to the checkpoint and `STEGO_ALLOWED_ORIGINS` to the
comma-separated web origins allowed to send requests, then run
`uvicorn backend.app:app --host 127.0.0.1 --port 8000` from the repository root.
POST a multipart image field named `image` to `/predict`.

The current static hosting cannot run Python. A separately hosted Python
service is required before the public site can call this API. Configure
`NEXT_PUBLIC_STEGO_API_URL` when building the website to enable the model button.
