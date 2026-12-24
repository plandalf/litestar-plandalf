"""Loopback-only example with a single edit screen."""

from __future__ import annotations

import json
import secrets
import sqlite3
from base64 import b64encode
from contextlib import closing
from pathlib import Path

from litestar import Litestar, Request, get, route
from litestar.config.csrf import CSRFConfig
from litestar.exceptions import HTTPException
from litestar.plugins.jinja import JinjaTemplateEngine
from litestar.response import Redirect, Template
from litestar.template.config import TemplateConfig
from pydantic import ValidationError

from litestar_plandalf import (
    BuyButton,
    DeadlineTimer,
    InlineCheckout,
    PlandalfPlugin,
    Settings,
    core,
)

password = Path("../admin.private")
if not password.exists():
    password.touch(mode=0o600, exist_ok=False)
    password.write_text(secrets.token_urlsafe(18))


groups = [
    (
        "button",
        "Buy button",
        BuyButton,
        [
            ("link", "Checkout link", None, core.LINK),
            ("label", "Button text", None, ""),
            ("frame", "Opens as", core.OPEN, ""),
            ("size", "Checkout size", core.SIZE, ""),
            ("timer", "Timer slug", None, core.TIMER),
            ("align", "Alignment", core.ALIGN, ""),
            ("css", "CSS class", None, core.CSS),
            ("mode", "Mode", core.MODE, core.NOTE),
        ],
    ),
    (
        "inline",
        "Inline Checkout",
        InlineCheckout,
        [
            ("link", "Checkout link", None, core.LINK),
            ("mode", "Mode", core.MODE, core.NOTE),
        ],
    ),
    (
        "timer",
        "Deadline timer",
        DeadlineTimer,
        [
            ("timer", "Timer slug", None, core.TIMER),
            ("frame", "Shows as", core.SHOW, ""),
        ],
    ),
]
slugs = ["buy", "inline", "timer", "plain", "comment"]
dbfile = "school.sqlite"
with closing(sqlite3.connect(dbfile)) as db, db:
    db.execute(
        "CREATE TABLE IF NOT EXISTS pages(slug TEXT PRIMARY KEY,title TEXT,button TEXT,inline TEXT,timer TEXT)"
    )
    db.execute("CREATE TABLE IF NOT EXISTS shop(id INTEGER PRIMARY KEY, data TEXT)")
    db.execute(
        "INSERT OR IGNORE INTO shop VALUES (1,?)",
        (
            json.dumps(
                {
                    "host": "webflow-review-studio.plandalf.dev",
                    "mode": "test",
                    "everywhere": False,
                }
            ),
        ),
    )
    link = "photography-course-bundle-ZJqYbR5lP36"
    for slug in slugs:
        db.execute(
            "INSERT OR IGNORE INTO pages VALUES (?,?,?,?,?)",
            (
                slug,
                "Aperture School",
                json.dumps({"link": link, "label": "Join now"})
                if slug == "buy"
                else None,
                json.dumps({"link": link}) if slug == "inline" else None,
                json.dumps({"timer": "spring"}) if slug == "timer" else None,
            ),
        )


def read(slug):
    with closing(sqlite3.connect(dbfile)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM pages WHERE slug=?", (slug,)).fetchone()
        if not row:
            raise HTTPException(status_code=404)
        page = dict(row)
        for key, _, _, _ in groups:
            if page[key]:
                page[key] = json.loads(page[key])
        return page, json.loads(
            db.execute("SELECT data FROM shop WHERE id=1").fetchone()[0]
        )


@route(["/editor", "/edit/{slug:str}"], http_method=["GET", "POST"], status_code=200)
async def edit(request: Request, slug: str = "buy") -> Template | Redirect:
    if not secrets.compare_digest(
        request.headers.get("authorization", "").encode(),
        b"Basic " + b64encode(b"editor:" + password.read_bytes()),
    ):
        raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Basic"})
    page, config = read(slug)
    values = {"title": page["title"], **config}
    for key, _, model, fields in groups:
        defaults = model.model_construct().model_dump()
        for field, *_ in fields:
            values[key + "_" + field] = (page[key] or {}).get(
                field, defaults.get(field, "Buy now" if field == "label" else "")
            )
    errors = {}
    if request.method == "POST":
        if request.headers.get("origin") != str(request.base_url).rstrip("/"):
            raise HTTPException(status_code=403)
        form = await request.form()
        values = {k: str(form.get(k, "")) for k in values}
        values["everywhere"] = "everywhere" in form

        def check(prefix, model, data):
            try:
                return model.model_validate(data).model_dump_json()
            except ValidationError as exc:
                for err in exc.errors():
                    errors[prefix + err["loc"][0]] = err["msg"].removeprefix(
                        "Value error, "
                    )

        shop = check(
            "", Settings, {k: values[k] for k in ("host", "mode", "everywhere")}
        )
        saved = []
        for key, _, model, fields in groups:
            data = {field: values[key + "_" + field] for field, *_ in fields}
            saved.append(
                check(key + "_", model, data) if data[fields[0][0]].strip() else None
            )
        if not errors:
            with closing(sqlite3.connect(dbfile)) as db, db:
                db.execute(
                    "UPDATE pages SET title=?,button=?,inline=?,timer=? WHERE slug=?",
                    (values["title"], *saved, slug),
                )
                db.execute("UPDATE shop SET data=? WHERE id=1", (shop,))
            return Redirect("/edit/" + slug, status_code=303)
    return Template(
        template_name="edit.html",
        context={
            "slugs": slugs,
            "slug": slug,
            "values": values,
            "groups": groups,
            "errors": errors,
            "core": core,
        },
        status_code=422 if errors else 200,
        headers={"Cache-Control": "no-store"},
    )


@get("/{slug:str}", sync_to_thread=True)
def show(slug: str) -> Template:
    page, _ = read(slug)
    return Template(
        template_name="page.html", context=page, headers={"Cache-Control": "no-store"}
    )


app = Litestar(
    [edit, show],
    plugins=[PlandalfPlugin(lambda: Settings(**read("plain")[1]))],
    template_config=TemplateConfig(engine=JinjaTemplateEngine, directory="templates"),
    csrf_config=CSRFConfig(secret=secrets.token_hex(24)),
    allowed_hosts=["127.0.0.1:19171", "localhost:19171"],
    openapi_config=None,
)
