import os
from datetime import datetime
from jinja2 import Environment, FileSystemLoader


def generate(results: list, output_path: str, template_dir: str = None) -> str:
    if template_dir is None:
        template_dir = os.path.join(os.path.dirname(__file__), "templates")

    env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
    template = env.get_template("dashboard.html")

    total_items = sum(len(s.get("articles", [])) for s in results)
    total_errors = sum(1 for s in results if s.get("error"))

    html = template.render(
        sources=results,
        generated_at=datetime.now().strftime("%d/%m/%Y à %H:%M"),
        total_sources=len(results),
        total_items=total_items,
        total_errors=total_errors,
    )

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return output_path
