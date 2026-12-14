# Fake News Detector PWA

A Progressive Web App (PWA) built with **FastAPI**, **Uvicorn**, and the **Google Gemini API** to verify news claims, view confidence scores and explanations, trace news sources, and ask follow-up questions with an AI assistant.

## Links
- **Local App URL:** `http://127.0.0.1:5500`
- **Mobile / Forwarded URL (VS Code Port `5500` - Public):** `https://<your-forwarded-url>.devtunnels.ms` *(replace with your actual forwarded URL when port 5500 is set to Public)*
- **GitHub Repository:** `https://github.com/<your-username>/<your-repo-name>`

## Project Structure
- `main.py` — FastAPI backend, CORS setup, `/check-news` and `/ask-gemini` endpoints, and static/PWA file serving
- `gemini_service.py` — Gemini claim analysis (`analyze_news_with_gemini`) and assistant (`ask_gemini_assistant`) with model fallback and structured response handling
- `search_service.py` — Live source tracing and reference lookup (`get_live_news_references`)
- `index.html` — Frontend UI and result/source trace view
- `manifest.json` & `service-worker.js` — PWA manifest and service worker support
- `requirements.txt` — Python dependencies

## Setup & Run Locally

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
