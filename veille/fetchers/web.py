import httpx
from bs4 import BeautifulSoup


def fetch(name: str, url: str, selector: str, max_items: int = 10) -> dict:
    result = {"name": name, "url": url, "type": "web", "articles": [], "error": None}
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; VeilleBot/1.0)"}
        response = httpx.get(url, headers=headers, timeout=15, follow_redirects=True)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        seen = set()
        for el in soup.select(selector)[:max_items]:
            title = el.get_text(strip=True)
            link = el.get("href", "")
            if not title or title in seen:
                continue
            seen.add(title)
            if link and not link.startswith("http"):
                from urllib.parse import urljoin
                link = urljoin(url, link)
            result["articles"].append({"title": title, "link": link, "summary": "", "published": None})
    except Exception as e:
        result["error"] = str(e)
    return result
