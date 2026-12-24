from __future__ import annotations

import logging
from typing import Callable, Literal

from litestar.config.app import AppConfig
from litestar.plugins import InitPlugin
from litestar.plugins.jinja import JinjaTemplateEngine
from markupsafe import Markup
from pydantic import BaseModel, ConfigDict, StrictBool, ValidationError, field_validator

from . import core

__all__ = ["BuyButton", "DeadlineTimer", "InlineCheckout", "PlandalfPlugin", "Settings"]


class Options(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True,
        revalidate_instances="always",
    )

    @field_validator("*", mode="before")
    @classmethod
    def defaults(cls, value, info):
        field = cls.model_fields[info.field_name]
        if value is None and not field.is_required():
            return field.default
        return value


class Settings(Options):
    host: str = "admin.plandalf.dev"
    mode: Literal["live", "test"] = "live"
    everywhere: StrictBool = False

    @field_validator("host")
    @classmethod
    def host_name(cls, value: str) -> str:
        return core.settings_for({"host": value})[0]


class InlineCheckout(Options):
    link: str
    mode: Literal["", "test", "live"] = ""

    @field_validator("link", mode="before")
    @classmethod
    def checkout_link(cls, value) -> str:
        link = core.slug(value, True)
        if not link:
            raise ValueError(core.LINK_ERROR)
        return link


class BuyButton(InlineCheckout):
    label: str
    frame: Literal["modal", "slideout", "bottom", "fullscreen"] = "modal"
    size: Literal["standard", "compact", "wide", "fullscreen"] = "standard"
    timer: str = ""
    align: Literal["left", "center", "right"] = "left"
    css: str = "plandalf-buy"

    @field_validator("label", mode="before")
    @classmethod
    def button_text(cls, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(core.LABEL_ERROR)
        return value

    @field_validator("timer")
    @classmethod
    def optional_timer(cls, value):
        if value and not core.slug(value):
            raise ValueError(core.TIMER_ERROR)
        return value


class DeadlineTimer(Options):
    timer: str
    frame: Literal["inline", "bar", "banner"] = "inline"

    @field_validator("timer", mode="before")
    @classmethod
    def timer_slug(cls, value):
        timer = core.slug(value)
        if not timer:
            raise ValueError(core.TIMER_ERROR)
        return timer


class PlandalfPlugin(InitPlugin):
    """Install four template callables on the configured Jinja engine."""

    def __init__(
        self, settings: Settings | Callable[[], Settings] | None = None
    ) -> None:
        self.settings = settings

    def on_app_init(self, app_config: AppConfig) -> AppConfig:
        config = app_config.template_config
        if config is None or not isinstance(
            config.engine_instance, JinjaTemplateEngine
        ):
            raise ValueError(
                "Set template_config with JinjaTemplateEngine for Plandalf."
            )
        engine = config.engine_instance

        def register(name, kind, model):
            def draw(ctx, value=None, **options):
                request = ctx.get("request")
                scope = request.scope if request is not None else ctx.vars
                state = scope.setdefault("litestar_plandalf", {})
                try:
                    raw = self.settings() if callable(self.settings) else self.settings
                    shop = Settings.model_validate(
                        raw if raw is not None else {}
                    ).model_dump()
                    if not model:
                        if state.get("sent") or not (
                            state.get("used") or shop["everywhere"]
                        ):
                            return Markup()
                        state["sent"] = True
                        return Markup(core.script(shop, options.get("nonce", value)))
                    if value is None and not options:
                        return Markup()
                    data = model.model_validate(value if value is not None else options)
                    html = core.render(kind, data.model_dump(), shop)
                    if html:
                        state["used"] = True
                    return Markup(html)
                except ValidationError as exc:
                    logging.getLogger(__name__).warning(
                        "Invalid Plandalf field %s: %s",
                        exc.errors()[0]["loc"],
                        exc.errors()[0]["msg"],
                    )
                    return Markup()

            engine.register_template_callable(name, draw)

        register("buy_button", "button", BuyButton)
        register("inline_checkout", "inline", InlineCheckout)
        register("deadline_timer", "timer", DeadlineTimer)
        register("plandalf_scripts", None, None)
        return app_config
