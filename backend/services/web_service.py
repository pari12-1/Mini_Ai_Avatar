"""
web_service.py

Handles live web search using Tavily.
"""

from tavily import TavilyClient

from settings import TAVILY_API_KEY

client = TavilyClient(api_key=TAVILY_API_KEY) if TAVILY_API_KEY else None


def search_web(query: str) -> str:
    if client is None:
        raise ValueError("Tavily is not configured.")

    response = client.search(

        query=query,

        search_depth="advanced",

        max_results=5,

        include_answer=True,
        timeout=15,
    )

    answer = response.get("answer", "")

    results = response.get("results", [])

    text = ""

    if answer:

        text += f"Summary:\n{answer}\n\n"

    for item in results:

        text += f"Title: {item['title']}\n"

        text += f"Content: {item['content']}\n"

        text += f"URL: {item['url']}\n\n"

    return text
