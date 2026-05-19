import httpx
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "content": "http://purl.org/rss/1.0/modules/content/",
    "dc": "http://purl.org/dc/elements/1.1/",
}


def fetch(name: str, url: str, max_items: int = 10) -> dict:
    result = {"name": name, "url": url, "type": "rss", "articles": [], "error": None}
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; VeilleBot/1.0)"}
        resp = httpx.get(url, headers=headers, timeout=15, follow_redirects=True)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        entries = _parse_entries(root, max_items)
        result["articles"] = entries
    except Exception as e:
        result["error"] = str(e)
    return result


def _parse_entries(root: ET.Element, max_items: int) -> list:
    # RSS 2.0
    items = root.findall(".//channel/item")
    if items:
        return [_parse_rss_item(item) for item in items[:max_items]]
    # Atom
    items = root.findall(f"{{{NS['atom']}}}entry") or root.findall("entry")
    if items:
        return [_parse_atom_entry(item) for item in items[:max_items]]
    return []


def _parse_rss_item(item: ET.Element) -> dict:
    title = _text(item, "title")
    link = _text(item, "link") or _text(item, "guid")
    pub = _text(item, "pubDate")
    summary = _text(item, f"{{{NS['content']}}}encoded") or _text(item, "description") or ""
    return {
        "title": title or "Sans titre",
        "link": link or "",
        "summary": _clean(summary),
        "published": _fmt_rfc822(pub),
    }


def _parse_atom_entry(entry: ET.Element) -> dict:
    ns = NS["atom"]
    title_el = entry.find(f"{{{ns}}}title") or entry.find("title")
    link_el = entry.find(f"{{{ns}}}link[@rel='alternate']") or entry.find(f"{{{ns}}}link") or entry.find("link")
    pub_el = entry.find(f"{{{ns}}}published") or entry.find(f"{{{ns}}}updated") or entry.find("published") or entry.find("updated")
    summary_el = entry.find(f"{{{ns}}}summary") or entry.find(f"{{{ns}}}content") or entry.find("summary")
    link = (link_el.get("href") if link_el is not None else None) or _text_el(link_el) or ""
    return {
        "title": _text_el(title_el) or "Sans titre",
        "link": link,
        "summary": _clean(_text_el(summary_el) or ""),
        "published": _fmt_iso(_text_el(pub_el)),
    }


def _text(parent: ET.Element, tag: str) -> str | None:
    el = parent.find(tag)
    return el.text.strip() if el is not None and el.text else None


def _text_el(el: ET.Element | None) -> str | None:
    return el.text.strip() if el is not None and el.text else None


def _clean(html: str) -> str:
    return BeautifulSoup(html, "html.parser").get_text()[:300].strip()


def _fmt_rfc822(s: str | None) -> str | None:
    if not s:
        return None
    try:
        return parsedate_to_datetime(s).strftime("%d/%m/%Y %H:%M")
    except Exception:
        return s[:16]


def _fmt_iso(s: str | None) -> str | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).strftime("%d/%m/%Y %H:%M")
    except Exception:
        return s[:16]
