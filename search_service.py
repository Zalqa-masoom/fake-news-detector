from urllib.parse import urlparse
from tavily import TavilyClient

TAVILY_API_KEY = "YOUR_TAVILY_API_KEY"

TRACKED_OUTLETS = ["Geo", "BBC", "Dawn", "Reuters", "ARY", "Express", "The News"]


def get_live_news_references(query: str) -> dict:
    trace_logs = []
    references = []

    if not TAVILY_API_KEY or TAVILY_API_KEY == "YOUR_TAVILY_API_KEY":
        for outlet in TRACKED_OUTLETS:
            trace_logs.append({
                "source": outlet,
                "status": "No such news found here"
            })
        return {
            "references": [],
            "trace_logs": trace_logs,
            "has_matches": False
        }

    try:
        tavily = TavilyClient(api_key=TAVILY_API_KEY)
        response = tavily.search(query=query, search_depth="basic", max_results=5)
        results = response.get("results", [])

        for item in results:
            url = item.get("url", "#")
            domain = urlparse(url).netloc.replace("www.", "")
            references.append({
                "title": item.get("title", "News Source"),
                "url": url,
                "domain": domain or "web",
                "content": item.get("content", "")[:240]
            })

        joined_domains = " ".join([r["domain"].lower() for r in references])
        joined_titles = " ".join([r["title"].lower() for r in references])
        joined_snippets = " ".join([r["content"].lower() for r in references])
        corpus = f"{joined_domains} {joined_titles} {joined_snippets}"

        for outlet in TRACKED_OUTLETS:
            key = outlet.lower()
            found = key in corpus
            trace_logs.append({
                "source": outlet,
                "status": "FOUND" if found else "No such news found here"
            })

        return {
            "references": references,
            "trace_logs": trace_logs,
            "has_matches": len(references) > 0
        }

    except Exception:
        for outlet in TRACKED_OUTLETS:
            trace_logs.append({
                "source": outlet,
                "status": "No such news found here"
            })
        return {
            "references": [],
            "trace_logs": trace_logs,
            "has_matches": False
        }