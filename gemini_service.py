import json
from google import genai

GEMINI_API_KEY = "AQ.Ab8RN6KO_ImdFhCFFS0-6k0p1F4IrC5QD6gd1NXcQ-F4YGb9Bw"
MODEL_NAME = "gemini-3.5-flash-lite"


def _get_client():
    if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_GEMINI_API_KEY":
        return None
    return genai.Client(api_key=GEMINI_API_KEY)


def analyze_news_with_gemini(user_news: str, search_data: dict) -> dict:
    client = _get_client()
    references = search_data.get("references", [])
    trace_logs = search_data.get("trace_logs", [])
    has_matches = search_data.get("has_matches", False)

    trace_summary = "\n".join(
        [f"- {t['source']}: {t['status']}" for t in trace_logs]
    ) or "No outlet trace data available."

    sources_text = "\n".join(
        [f"- [{r['domain']}] {r['title']}: {r['content']}" for r in references]
    ) or "No matching live articles found on Geo, BBC, or tracked sources."

    if not client:
        missing_outlets = [t["source"] for t in trace_logs if t["status"] != "FOUND"]
        outlet_note = ", ".join(missing_outlets[:4]) if missing_outlets else "Geo, BBC"
        return {
            "verdict": "FAKE" if not has_matches else "UNVERIFIED",
            "confidence": 25 if not has_matches else 50,
            "reason": (
                f"No such news found here across {outlet_note} or live search results. "
                "Add a Gemini API key in gemini_service.py for full AI cross-verification."
            )
        }

    try:
        prompt = f"""
You are a strict fact-checking AI analyzer.
Evaluate the claim below using both factual knowledge and the outlet trace / search results.

Claim to Verify:
"{user_news}"

Outlet Trace Results (Geo, BBC, Dawn, Reuters, ARY, etc.):
{trace_summary}

Live Search Evidence:
{sources_text}

Rules:
1. If the claim is an established true fact (such as "Islamabad is the capital of Pakistan"), mark it as REAL even if live search results are empty, and mention whether Geo/BBC/live news had matching coverage.
2. If the claim is false (such as "Karachi is the capital of Pakistan"), mark it as FAKE and explain why.
3. If a news claim has no matching report on Geo, BBC, or search results and cannot be confirmed, state clearly that no such news was found there and mark as UNVERIFIED or FAKE.
4. Respond ONLY in valid JSON:
{{
  "verdict": "REAL",
  "confidence": 90,
  "reason": "Clear 2-3 sentence explanation in English."
}}
"""

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        cleaned = response.text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
        cleaned = cleaned.replace("```json", "").replace("```", "").strip()

        parsed = json.loads(cleaned)
        verdict = str(parsed.get("verdict", "UNVERIFIED")).upper()
        if verdict not in {"REAL", "FAKE", "UNVERIFIED"}:
            verdict = "UNVERIFIED"

        confidence = parsed.get("confidence", 0)
        try:
            confidence = max(0, min(100, int(confidence)))
        except (TypeError, ValueError):
            confidence = 0

        reason = str(parsed.get("reason", "Verification completed.")).strip()

        return {
            "verdict": verdict,
            "confidence": confidence,
            "reason": reason
        }

    except Exception as e:
        return {
            "verdict": "UNVERIFIED",
            "confidence": 0,
            "reason": f"Trace completed, but Gemini verification encountered an error: {str(e)[:90]}"
        }


def ask_gemini_assistant(question: str) -> str:
    client = _get_client()
    if not client:
        return "Gemini API key is not configured yet. Please add your key in gemini_service.py."
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=f"You are a helpful assistant inside a Fake News Detector App. Answer clearly and concisely:\n\n{question}"
        )
        return response.text.strip()
    except Exception as e:
        return f"Unable to process your question right now: {str(e)[:90]}"