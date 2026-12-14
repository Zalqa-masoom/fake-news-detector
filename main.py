from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from search_service import get_live_news_references
from gemini_service import analyze_news_with_gemini, ask_gemini_assistant

app = FastAPI(title="Fake News Detector API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class NewsRequest(BaseModel):
    text: str


class AskRequest(BaseModel):
    question: str


@app.get("/")
def serve_index():
    return FileResponse("index.html")


@app.post("/check-news")
def check_news(request: NewsRequest):
    search_data = get_live_news_references(request.text)
    ai_result = analyze_news_with_gemini(request.text, search_data)

    return {
        "verdict": ai_result["verdict"],
        "confidence": ai_result["confidence"],
        "reason": ai_result["reason"],
        "trace_logs": search_data["trace_logs"],
        "references": search_data["references"],
    }


@app.post("/ask-gemini")
def ask_gemini(request: AskRequest):
    reply = ask_gemini_assistant(request.question)
    return {"reply": reply}


app.mount("/", StaticFiles(directory="."), name="static")
