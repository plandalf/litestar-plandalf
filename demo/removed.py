import json
import sqlite3
from contextlib import closing

from litestar import Litestar, get
from litestar.plugins.jinja import JinjaTemplateEngine
from litestar.response import Template
from litestar.template.config import TemplateConfig


@get("/{slug:str}", sync_to_thread=True)
def show(slug: str) -> Template:
    with closing(sqlite3.connect("school.sqlite")) as db:
        db.row_factory = sqlite3.Row
        page = dict(db.execute("SELECT * FROM pages WHERE slug=?", (slug,)).fetchone())
    for key in ("button", "inline", "timer"):
        if page[key]:
            page[key] = json.loads(page[key])
    return Template(template_name="page.html", context=page)


app = Litestar(
    [show],
    template_config=TemplateConfig(engine=JinjaTemplateEngine, directory="templates"),
)
