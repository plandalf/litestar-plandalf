import json
from pathlib import Path

import pytest
from litestar import Litestar
from litestar.plugins.jinja import JinjaTemplateEngine
from litestar.template.config import TemplateConfig
from pydantic import ValidationError

from litestar_plandalf import (
    BuyButton,
    DeadlineTimer,
    InlineCheckout,
    PlandalfPlugin,
    Settings,
)
from litestar_plandalf.check import main
from litestar_plandalf.csp import sources


def engine(settings=None):
    return Litestar(
        plugins=[PlandalfPlugin(settings)],
        template_config=TemplateConfig(engine=JinjaTemplateEngine, directory="."),
    ).template_engine


def test_helpers():
    e = engine(Settings(host="shop.plandalf.dev", mode="test"))
    html = e.render_string(
        """{{ buy_button(link=' &nbsp;https://example.com/o/course/?a=1 ',label='<img>',timer='spring',align='center',css='" onclick="') }}{{ inline_checkout(link='course',mode='live') }}{{ deadline_timer(timer='spring',frame='bar') }}{{ plandalf_scripts(nonce='"') }}{{ plandalf_scripts() }}""",
        {},
    )
    for item in [
        'present="course"',
        'apply-promo="spring"',
        'mount="course"',
        'promo="spring"',
        'mode="live"',
        'mode="test"',
        'frame="bar"',
        "text-align:center",
        "&lt;img&gt;",
        'nonce="&quot;"',
    ]:
        assert item in html
    assert "background" not in html and ' onclick="' not in html
    assert html.count("https://shop.plandalf.dev/js/plandalf-sdk.js") == 1
    assert not e.render_string("{{ buy_button(none) }}{{ plandalf_scripts() }}", {})
    assert "admin.plandalf.dev" in engine(Settings(everywhere=True)).render_string(
        "{{ plandalf_scripts() }}", {}
    )
    assert not engine(lambda: Settings.model_construct(host="evil")).render_string(
        '{{ inline_checkout(link="ok") }}', {}
    )


@pytest.mark.parametrize(
    "bad",
    [
        '"',
        "bad link",
        "https://x/",
        "https://x/../a",
        "&nbsp;",
        "javascript:alert(1)",
        None,
    ],
)
def test_validation(bad):
    for model, options in [
        (BuyButton, {"link": "x", "label": " "}),
        (InlineCheckout, {"link": bad}),
        (DeadlineTimer, {"timer": bad}),
        (Settings, {"host": bad or "plandalf.dev"}),
    ]:
        with pytest.raises(ValidationError):
            model(**options)
    assert Settings(host=None).host == "admin.plandalf.dev"


def test_policy():
    actual = sources("shop.plandalf.dev")
    for k, v in json.loads(Path(__file__).with_name("policy.json").read_text()).items():
        assert actual[k] == v


@pytest.mark.parametrize("data", [{}, {"link": "bad link"}])
def test_preflight(data, tmp_path, monkeypatch):
    path = tmp_path / "page.json"
    path.write_text(json.dumps({"inline": data}))
    monkeypatch.setattr("sys.argv", ["check-plandalf", str(path)])
    with pytest.raises(SystemExit, match="page.json: Checkout link"):
        main()
