import ipaddress
import socket
from urllib.parse import urlparse
import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS
from .config import MAX_SEARCH_RESULTS

def _validate_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Only valid http:// and https:// URLs are allowed.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not allowed.")
    host = parsed.hostname.lower()
    if host == "localhost" or host.endswith(".localhost"):
        raise ValueError("Localhost URLs are not allowed.")
    try:
        addresses = {ipaddress.ip_address(host)}
    except ValueError:
        addresses = {ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host, None)}
    if not addresses or any(not ip.is_global for ip in addresses):
        raise ValueError("Private, local, and non-public network addresses are blocked.")

def web_search(query: str) -> str:
    """Search the public web for a query and return result titles, URLs, and snippets."""
    try:
        results = list(DDGS().text(query, max_results=MAX_SEARCH_RESULTS))
    except Exception as exc:
        return f"Web search failed: {type(exc).__name__}: {exc}"
    if not results:
        return "No web results found."
    return "\\n\\n".join(f"Title: {r.get('title','')}\\nURL: {r.get('href','')}\\nSnippet: {r.get('body','')}" for r in results)

def fetch_webpage(url: str) -> str:
    """Fetch and extract readable text from a public HTTP or HTTPS webpage."""
    try:
        current = url
        with httpx.Client(timeout=15, follow_redirects=False, headers={"User-Agent": "MyLocalLLM/0.1"}) as client:
            for _ in range(6):
                _validate_public_url(current)
                response = client.get(current)
                if response.is_redirect:
                    location = response.headers.get("location")
                    if not location:
                        return "Redirect response did not include a location."
                    current = str(response.url.join(location))
                    continue
                response.raise_for_status()
                content_type = response.headers.get("content-type", "")
                if "text/html" not in content_type:
                    return f"URL did not return HTML (content-type: {content_type})."
                soup = BeautifulSoup(response.text[:2_000_000], "html.parser")
                for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
                    tag.decompose()
                return soup.get_text(" ", strip=True)[:12000] or "No readable page text found."
            return "Too many redirects."
    except Exception as exc:
        return f"Page fetch failed: {type(exc).__name__}: {exc}"
