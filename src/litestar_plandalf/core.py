"""Validation and presentation shared by the editor and public view."""

import re
from urllib.parse import urlsplit

NOTE = "For Test, add your site’s address in Plandalf under Settings > Advanced > Test domains and connect a Stripe test account. Without both the checkout is live even when you choose Test."
TIMER = "Deadline timers need your shop’s own host. Enter letters, numbers, underscores or hyphens."
OPEN = [
    ("modal", "Centred box"),
    ("slideout", "Panel from the side"),
    ("bottom", "Sheet from the bottom"),
    ("fullscreen", "Full screen"),
]
SHOW = [
    ("inline", "In the page"),
    ("bar", "Floating bar"),
    ("banner", "Strip at the top of the page"),
]
SIZE = [
    ("standard", "Standard"),
    ("compact", "Compact"),
    ("wide", "Wide"),
    ("fullscreen", "Full screen"),
]
ALIGN = [("left", "Left"), ("center", "Centre"), ("right", "Right")]
MODE = [("", "Site default"), ("live", "Live"), ("test", "Test")]
KINDS = [
    ("button", "Plandalf Buy button (open a Checkout)"),
    ("inline", "Plandalf inline Checkout (pay on this page)"),
    ("timer", "Plandalf Deadline timer (show time remaining)"),
]


def settings_for(config):
    config = {k: v for k, v in (config or {}).items() if v is not None}
    host = config.get("host", "admin.plandalf.dev")
    if (
        not isinstance(host, str)
        or len(host) > 253
        or not re.fullmatch(
            r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+plandalf\.dev",
            host,
            re.IGNORECASE | re.ASCII,
        )
    ):
        raise ValueError(
            "Invalid Plandalf host. Enter admin.plandalf.dev or your shop subdomain of plandalf.dev without a scheme or path."
        )
    mode = config.get("mode", "live")
    if mode not in ("live", "test"):
        raise ValueError("Invalid Plandalf Mode. Enter live or test.")
    if type(config.get("everywhere", False)) is not bool:
        raise ValueError("Invalid Load on every page. Enter True or False.")
    return host, mode


def slug(value, link=False):
    value = value.replace("&nbsp;", " ").strip() if isinstance(value, str) else ""
    if link and value.lower().startswith(("https://", "http://")):
        try:
            url = urlsplit(value)
            if (
                url.username is not None
                or not url.hostname
                or "\\" in value
                or re.search(r"/(?:\.|%2e){1,2}(?:/|$)", value, re.IGNORECASE)
                or url.port == 0
                or re.search(r"\s", value)
            ):
                return ""
            value = url.path.rstrip("/").split("/")[-1]
        except ValueError:
            return ""
    return value if re.fullmatch("[A-Za-z0-9_-]+", value) else ""


LINK = "Paste a Checkout link or enter its slug. Leave it empty to show nothing."
CSS = "The starter style is used until you enter your own class."
LABEL_ERROR = "Missing Button text. Enter Buy now or another label."
LINK_ERROR = "Invalid Checkout link. Paste a link or enter a slug like spring-sale."
TIMER_ERROR = "Invalid Timer slug. Enter a slug like spring-sale."
STARTER = "background:#12645e;color:#fff;font:inherit;font-weight:600;border:0;border-radius:4px;padding:.7em 1.2em"


def render(kind, data, config):
    from html import escape

    _, default = settings_for(config)
    if not isinstance(data, dict):
        return ""

    def text(key, fallback=""):
        v = data.get(key)
        return fallback if v is None else v.strip() if isinstance(v, str) else ""

    timer = slug(data.get("timer"))
    if kind == "timer":
        frame = text("frame", "inline")
        if not timer or frame not in dict(SHOW):
            return ""
        return (
            f'<div data-plandalf-promo="{timer}" data-plandalf-frame="{frame}"></div>'
        )
    link = slug(data.get("link"), True)
    mode = text("mode") or default
    if not link or mode not in ("test", "live"):
        return ""
    if kind == "inline":
        return f'<div data-plandalf-mount="{link}" data-plandalf-mode="{mode}" style="margin:1em 0;isolation:isolate;width:100%"></div>'
    label = text("label")
    css = text("css") or "plandalf-buy"
    frame = text("frame", "modal")
    align = text("align", "left")
    size = text("size", "standard")
    if (
        kind != "button"
        or not label
        or (data.get("timer") and not timer)
        or frame not in dict(OPEN)
        or align not in dict(ALIGN)
        or size not in dict(SIZE)
    ):
        return ""
    style = "float:none;width:auto" + (";" + STARTER if css == "plandalf-buy" else "")
    apply = f' data-plandalf-apply-promo="{timer}"' if timer else ""
    return (
        f'<div style="margin:1em 0;text-align:{align}"><button type="button" class="{escape(css)}" '
        f'style="{style}" data-plandalf-present="{link}" data-plandalf-mode="{mode}" '
        f'data-plandalf-frame="{frame}" data-plandalf-size="{size}"{apply}>{escape(label)}</button></div>'
    )


def script(config, nonce=None):
    from html import escape

    host, _ = settings_for(config)
    attr = f' nonce="{escape(str(nonce))}"' if nonce else ""
    return f'<script async{attr} src="https://{host}/js/plandalf-sdk.js"></script>'
