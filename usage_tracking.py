"""Per-request usage for short, standard text requests. No prompt or key logging."""

from contextlib import contextmanager
from contextvars import ContextVar
from decimal import Decimal

from pydantic import BaseModel

_active = ContextVar("qualification_usage", default=None)


class Usage(BaseModel):
    model: str
    input_tokens: int
    cached_tokens: int
    cache_write_tokens: int
    output_tokens: int
    estimated_usd: str | None


@contextmanager
def capture_usage():
    records = []
    token = _active.set(records)
    try:
        yield records
    finally:
        _active.reset(token)


def record_usage(response):
    records = _active.get()
    usage = getattr(response, "usage", None)
    if records is None or usage is None:
        return
    details = getattr(usage, "input_tokens_details", None)
    counts = (
        getattr(usage, "input_tokens", None),
        getattr(details, "cached_tokens", None),
        getattr(details, "cache_write_tokens", None),
        getattr(usage, "output_tokens", None),
    )
    if any(type(n) is not int or n < 0 for n in counts):
        return
    inputs, cached, writes, outputs = counts
    plain = inputs - cached - writes
    model = getattr(response, "model", None)
    if plain < 0 or not isinstance(model, str):
        return
    cost = None
    # Standard USD per million, checked 2026-12-23.
    # https://developers.openai.com/api/docs/models/gpt-6-luna
    if (
        (model == "gpt-6-luna" or model.startswith("gpt-6-luna-"))
        and inputs <= 272000
        and getattr(response, "service_tier", None) in (None, "default", "auto")
    ):
        cost = (
            plain * Decimal("0.10")
            + cached * Decimal("0.01")
            + writes * Decimal("0.125")
            + outputs * Decimal("0.50")
        ) / 1_000_000
    records.append(
        Usage(
            model=model,
            input_tokens=inputs,
            cached_tokens=cached,
            cache_write_tokens=writes,
            output_tokens=outputs,
            estimated_usd=None if cost is None else format(cost, ".9f"),
        )
    )
