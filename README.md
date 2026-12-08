# Quantum-Khmer-Handwriting

Khmer handwriting recognition comparing a classical CNN against a hybrid quantum-classical model (PennyLane VQC), served through a FastAPI backend and a React frontend.

## Links

- **Website System:** https://quantum-khmer-handwriting.onrender.com
- **Video Demo:** https://drive.google.com/file/d/1H3Cka00pzXCDqxQFGSoAfeW9yd9VK0Lm/view?usp=sharing

## How to run (development)

### 1. Backend (FastAPI)

```bash
cd website/backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The API is now available at `http://127.0.0.1:8000` (docs at `/docs`).

### 2. Frontend (React + Vite)

In a separate terminal:

```bash
cd website/frontend
npm install
npm run dev
```

Open the URL Vite prints (default `http://localhost:5173`). It proxies `/api` requests to the backend on port 8000.

## How to run (production / deployment)

The backend serves the built frontend itself, so only one process needs to run:

```bash
cd website/frontend
npm install
npm run build

cd ../backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://<host>:8000` — the frontend, its static assets, and the `/api/*` endpoints are all served from this one address, so there's no CORS or proxy setup to worry about.

### Notes

- The backend needs trained models to serve predictions. It first looks for the self-contained bundle committed at `website/backend/app/models/`; if that's missing, it falls back to `models/classical/` and `models/quantum/` at the project root (only present if you've run the training notebooks locally).
- `notebooks/02_quantum/06_export_models.ipynb` regenerates `website/backend/app/models/` from the project root's trained models, in case you retrain and need to refresh the deployed bundle.
