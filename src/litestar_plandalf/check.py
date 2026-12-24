"""Check fixed page data before deployment."""

import json
import sys
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from . import BuyButton, DeadlineTimer, InlineCheckout, Settings


class Page(BaseModel):
    model_config = ConfigDict(extra="forbid")
    settings: Settings = Settings()
    buy: BuyButton = None
    inline: InlineCheckout = None
    timer: DeadlineTimer = None


def main():
    if not sys.argv[1:]:
        sys.exit("Pass a JSON file to check-plandalf.")
    for file in sys.argv[1:]:
        try:
            Page.model_validate(json.loads(Path(file).read_text(encoding="utf8")))
        except ValidationError as exc:
            err = exc.errors()[0]
            field = err["loc"][-1]
            label = {
                "link": "Checkout link",
                "timer": "Timer slug",
                "label": "Button text",
            }.get(field, field)
            sys.exit(f"{file}: {label}: {err['msg']}")
        except (ValueError, OSError) as exc:
            sys.exit(f"{file}: {exc}")
