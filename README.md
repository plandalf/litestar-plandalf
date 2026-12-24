# Plandalf for Litestar

Add a Buy button, an inline Checkout or a Deadline timer with Jinja functions in Litestar. Sellers need a [Plandalf account](https://plandalf.com). Free for your first $2k in sales.

[Source](https://github.com/plandalf/litestar-plandalf) · MIT · Tested with Litestar 2.25.0 on Python 3.9.6, 3.11.15, 3.12.13 and 3.13.12. HTTP demo on 3.13.12 with Jinja 3.1.6.

## Loading and settings

The browser loads https://HOST/js/plandalf-sdk.js asynchronously once on pages with an element. Load on every page also loads it on plain pages. There is no server request to Plandalf and no API key. The default host is admin.plandalf.dev. Use your shop’s own subdomain of plandalf.dev for Deadline timers. [Content security policy](https://plandalf.com/docs/help/troubleshooting#csp).

Mode defaults to Live. For Test, add your site’s address in Plandalf under Settings > Advanced > Test domains and connect a Stripe test account. Without both the checkout is live even when you choose Test.

Use a Checkout link or its final slug for link. Use a Timer slug for timer. For a Buy button set label (Button text), frame (modal, slideout, bottom or fullscreen), size (standard, compact, wide or fullscreen), align (left, center or right), optional timer and css (CSS class). The starter style is used until you enter your own class. For a Deadline timer choose frame inline, bar or banner. Omit mode to use the site default, or choose live or test for a Checkout.

Setup guide with screenshots: https://plandalf.com/docs/frameworks/litestar

## Start a new application

```sh
mkdir school && cd school
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'litestar>=2.25,<3' uvicorn https://github.com/plandalf/litestar-plandalf/releases/download/v1.0.0/litestar_plandalf-1.0.0-py3-none-any.whl
mkdir templates
```

Create page.json with the settings and elements you need.

```json
{"settings":{"host":"YOUR-ORG.plandalf.dev","mode":"test","everywhere":false},"buy":{"link":"course","label":"Buy now"},"inline":{"link":"course"},"timer":{"timer":"spring"}}
```

Create app.py.

```python
import json
from pathlib import Path
from litestar import Litestar, get
from litestar.plugins.jinja import JinjaTemplateEngine
from litestar.response import Template
from litestar.template.config import TemplateConfig
from litestar_plandalf import PlandalfPlugin, Settings

page = json.loads(Path("page.json").read_text())
shop = Settings(**page.pop("settings"))

@get("/", sync_to_thread=False)
def home() -> Template:
    return Template(template_name="home.html", context=page)

app = Litestar([home], plugins=[PlandalfPlugin(shop)],
               template_config=TemplateConfig(engine=JinjaTemplateEngine, directory="templates"))
```

Create templates/home.html. Put the script function at the end of each public layout.

```jinja
{% if buy_button is defined %}
{{ buy_button(buy) }}
{{ inline_checkout(inline) }}
{{ deadline_timer(timer) }}
{{ plandalf_scripts() }}
{% endif %}
```

Run `check-plandalf page.json && python -m uvicorn app:app` and open http://127.0.0.1:8000. Run the check before deployment. Pass named options directly, such as `{{ buy_button(link='course', label='Join') }}`, or use BuyButton, InlineCheckout and DeadlineTimer models. For dynamic settings pass a function returning Settings to PlandalfPlugin. Merge litestar_plandalf.csp.sources(shop.host) with your policy if needed. The script function accepts nonce.

To remove, drop the plugin, its imports and shop assignment in app.py, run python -m pip uninstall litestar-plandalf, restart and clear cached HTML. The guarded template can stay.

In a source checkout install with `python -m pip install '.[test]'` and run `python -m pytest -q tests/test_plugin.py`.
