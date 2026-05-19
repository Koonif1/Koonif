import httpx
from datetime import datetime


def fetch(source: dict, max_items: int = 10) -> dict:
    kind = source.get("type")
    if kind == "hackernews":
        return _hackernews(source, max_items)
    if kind == "github_trending":
        return _github_trending(source, max_items)
    return {"name": source.get("name"), "type": "api", "articles": [], "error": f"Type inconnu: {kind}"}


def _hackernews(source: dict, max_items: int) -> dict:
    result = {"name": source["name"], "url": "https://news.ycombinator.com", "type": "api", "articles": [], "error": None}
    try:
        ids = httpx.get("https://hacker-news.firebaseio.com/v0/topstories.json", timeout=10).json()
        for story_id in ids[:max_items]:
            story = httpx.get(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json", timeout=10).json()
            if not story or story.get("type") != "story":
                continue
            ts = story.get("time")
            published = datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M") if ts else None
            result["articles"].append({
                "title": story.get("title", ""),
                "link": story.get("url") or f"https://news.ycombinator.com/item?id={story_id}",
                "summary": f"{story.get('score', 0)} points · {story.get('descendants', 0)} commentaires",
                "published": published,
            })
    except Exception as e:
        result["error"] = str(e)
    return result


def _github_trending(source: dict, max_items: int) -> dict:
    lang = source.get("language", "")
    name = source["name"]
    url = f"https://github.com/trending/{lang}?since=daily"
    result = {"name": name, "url": url, "type": "api", "articles": [], "error": None}
    try:
        from bs4 import BeautifulSoup
        headers = {"User-Agent": "Mozilla/5.0 (compatible; VeilleBot/1.0)"}
        response = httpx.get(url, headers=headers, timeout=15, follow_redirects=True)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for repo in soup.select("article.Box-row")[:max_items]:
            h2 = repo.select_one("h2 a")
            if not h2:
                continue
            repo_path = h2.get("href", "").lstrip("/")
            description_el = repo.select_one("p")
            description = description_el.get_text(strip=True) if description_el else ""
            stars_el = repo.select_one("a[href$='/stargazers']")
            stars = stars_el.get_text(strip=True) if stars_el else ""
            result["articles"].append({
                "title": repo_path,
                "link": f"https://github.com/{repo_path}",
                "summary": f"{description}  ·  ★ {stars}".strip(" · "),
                "published": None,
            })
    except Exception as e:
        result["error"] = str(e)
    return result
