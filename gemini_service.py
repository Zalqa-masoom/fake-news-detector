import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple
from google import genai
from google.genai import types


DEFAULT_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]


def _get_api_key() -> str:
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Set it in your environment or .env before starting Uvicorn."
        )
    return api_key


def _extract_json(text: str) -> Dict[str, Any]:
    cleaned = (text or "").strip()
    if not cleaned:
        return {}

    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    match = re.search(r"\{[\s\S]*\}", cleaned)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

    return {}


def _format_sources(sources: Optional[List[Any]]) -> str:
    if not sources:
        return "No external source snippets were provided."

    if isinstance(sources, str):
        return sources

    lines = []
    for idx, src in enumerate(sources, start=1):
        if isinstance(src, dict):
            title = src.get("title") or src.get("source") or f"Source {idx}"
            url = src.get("url") or src.get("link") or ""
            snippet = src.get("snippet") or src.get("content") or src.get("text") or ""
            lines.append(f"[{idx}] {title} ({url}): {snippet}".strip())
        else:
            lines.append(f"[{idx}] {str(src)}")
    return "\n".join(lines)


def _generate_with_fallback(prompt: str, temperature: float = 0.2) -> Tuple[str, str]:
    api_key = _get_api_key()
    client = genai.Client(api_key=api_key)
    last_error: Optional[Exception] = None

    for model_name in DEFAULT_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature),
            )
            raw_text = (getattr(response, "text", None) or "").strip()
            if raw_text:
                return raw_text, model_name
        except Exception as exc:
            last_error = exc
            err_str = str(exc)
            if "401" in err_str or "UNAUTHENTICATED" in err_str or "API_KEY_INVALID" in err_str:
                raise RuntimeError(f"Gemini 401 authentication failed: {exc}") from exc
            continue

    raise RuntimeError(f"Gemini request failed across models: {last_error}")


def analyze_news_with_gemini(
    claim: str,
    sources: Optional[List[Any]] = None,
) -> Dict[str, Any]:
    formatted_sources = _format_sources(sources)

    prompt = f"""
You are a strict fact-checking and fake news verification assistant.
Analyze the following claim using general factual knowledge and any provided search results.

Claim:
{claim}

Search / Trace Context:
{formatted_sources}

Respond ONLY in valid JSON with these exact keys:
- "verdict": one of "REAL", "FAKE", "MISLEADING", or "UNVERIFIED"
- "confidence": integer from 0 to 100
- "explanation": clear, concise explanation of why the claim is real, fake, misleading, or unverified
- "key_points": list of up to 3 short bullet strings
"""

    raw_text, model_name = _generate_with_fallback(prompt=prompt, temperature=0.2)
    data = _extract_json(raw_text)

    verdict = str(data.get("verdict") or "").strip().upper()
    if verdict not in {"REAL", "FAKE", "MISLEADING", "UNVERIFIED"}:
        upper_raw = raw_text.upper()
        if "FAKE" in upper_raw:
            verdict = "FAKE"
        elif "MISLEADING" in upper_raw:
            verdict = "MISLEADING"
        elif "REAL" in upper_raw or "TRUE" in upper_raw:
            verdict = "REAL"
        else:
            verdict = "UNVERIFIED"

    confidence_raw = data.get("confidence", 75)
    try:
        confidence = max(0, min(100, int(float(confidence_raw))))
    except Exception:
        confidence = 75

    explanation = str(data.get("explanation") or "").strip()
    if not explanation:
        explanation = raw_text or "Verification completed."

    key_points_raw = data.get("key_points")
    key_points = (
        [str(item).strip() for item in key_points_raw if str(item).strip()][:3]
        if isinstance(key_points_raw, list)
        else []
    )

    return {
        "verdict": verdict,
        "confidence": confidence,
        "explanation": explanation,
        "key_points": key_points,
        "model": model_name,
    }


def ask_gemini_assistant(
    question: str,
    context: Optional[str] = None,
) -> str:
    context_block = f"\nContext:\n{context}\n" if context else ""
    prompt = f"""
You are a helpful AI assistant inside a Fake News Detector web application.
Answer the user's question clearly, accurately, and concisely.
{context_block}
User Question:
{question}
"""
    raw_text, _ = _generate_with_fallback(prompt=prompt, temperature=0.4)
    return raw_text
