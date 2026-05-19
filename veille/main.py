#!/usr/bin/env python3
"""Point d'entrée principal de la veille."""

import os
import sys
import yaml
import concurrent.futures
from datetime import datetime

from fetchers import rss, web, api
from storage import save
from dashboard import generate


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_all(config: dict) -> list:
    settings = config.get("settings", {})
    max_items = settings.get("max_items_per_source", 10)
    tasks = []

    for source in config.get("rss", []):
        tasks.append(("rss", source, max_items))
    for source in config.get("web", []):
        tasks.append(("web", source, max_items))
    for source in config.get("apis", []):
        tasks.append(("api", source, max_items))

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(_fetch_one, t): t for t in tasks}
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    # Conserver l'ordre de config
    order = {t[1].get("name", ""): i for i, t in enumerate(tasks)}
    results.sort(key=lambda r: order.get(r.get("name", ""), 999))
    return results


def _fetch_one(task: tuple) -> dict:
    kind, source, max_items = task
    name = source.get("name", "?")
    print(f"  → {name}", flush=True)
    if kind == "rss":
        return rss.fetch(name, source["url"], max_items)
    if kind == "web":
        return web.fetch(name, source["url"], source.get("selector", "a"), max_items)
    if kind == "api":
        return api.fetch(source, max_items)
    return {"name": name, "type": kind, "articles": [], "error": "Type inconnu"}


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(base_dir, "config.yaml")

    if not os.path.exists(config_path):
        print(f"[ERREUR] config.yaml introuvable : {config_path}")
        sys.exit(1)

    config = load_config(config_path)
    settings = config.get("settings", {})
    data_dir = os.path.join(base_dir, settings.get("data_dir", "data"))
    dashboard_output = os.path.join(base_dir, settings.get("dashboard_output", "data/dashboard.html"))

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Démarrage de la veille...")
    results = run_all(config)

    json_path = save(results, data_dir)
    print(f"[OK] Données sauvegardées : {json_path}")

    html_path = generate(results, dashboard_output, template_dir=os.path.join(base_dir, "templates"))
    print(f"[OK] Dashboard généré   : {html_path}")

    errors = [r for r in results if r.get("error")]
    if errors:
        print(f"\n[!] {len(errors)} source(s) en erreur :")
        for r in errors:
            print(f"    - {r['name']}: {r['error']}")

    print(f"\nOuvrez le dashboard : file://{os.path.abspath(html_path)}")


if __name__ == "__main__":
    main()
