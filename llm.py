"""Thin wrapper around the Anthropic SDK that counts tokens and cost per call.

Every request yields one row in the table `usage` of data/lotse.db (D-24):
    {"ts", "purpose", "model", "input_tokens", "output_tokens", "cost_eur"}
The row is written through the core (core.record_usage or the Lotse that owns this
client); this module writes no file. The table is the source for "tokens and EUR per
letter" and the weekly budget alert.
"""
import json
import time
from dataclasses import dataclass, field

from config import CONFIG

FALLBACK_BETA = "server-side-fallback-2026-07-01"


@dataclass
class Reply:
    text: str
    data: dict | None = None            # parsed JSON when a schema was given
    usage: dict = field(default_factory=dict)


def cost_eur(model, input_tokens, output_tokens, cache_write=0, cache_read=0):
    prices = CONFIG["prices_usd_per_mtok"].get(model)
    if not prices:
        return 0.0
    p_in, p_out = prices
    usd = (input_tokens * p_in + cache_write * p_in * 1.25 + cache_read * p_in * 0.1
           + output_tokens * p_out) / 1_000_000
    return round(usd * CONFIG["eur_per_usd"], 6)


def usage_record(model, usage, purpose):
    """The cost record of one request; nothing is stored here."""
    cache_write = getattr(usage, "cache_creation_input_tokens", 0) or 0
    cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
    record = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "purpose": purpose,
        "model": model,
        "input_tokens": usage.input_tokens + cache_write + cache_read,
        "output_tokens": usage.output_tokens,
        "cost_eur": cost_eur(model, usage.input_tokens, usage.output_tokens, cache_write, cache_read),
    }
    return record


def store_usage(record):
    """Default sink: the core writes the row into data/lotse.db."""
    import core  # late: core imports pipeline, which imports this module
    core.record_usage(record)


class LLM:
    """Call with keyword arguments; returns a Reply.

    schema    -> structured output (output_config.format); Reply.data holds the dict
    effort    -> output_config.effort (low | medium | high | xhigh | max)
    fallbacks -> server-side refusal fallback (used for the Sonnet reflection call)
    """

    def __init__(self, client=None, on_usage=None):
        self._client = client
        self.on_usage = on_usage  # core.Lotse binds its own writer; None -> store_usage

    @property
    def client(self):
        if self._client is None:
            import anthropic
            self._client = anthropic.Anthropic()  # ANTHROPIC_API_KEY or `ant auth login`
        return self._client

    def __call__(self, *, model, messages, system=None, max_tokens=2000, effort=None,
                 schema=None, fallbacks=False, purpose=""):
        kwargs = {"model": model, "max_tokens": max_tokens, "messages": messages}
        if system:
            kwargs["system"] = system
        output_config = {}
        if effort:
            output_config["effort"] = effort
        if schema:
            output_config["format"] = {"type": "json_schema", "schema": schema}
        if output_config:
            kwargs["output_config"] = output_config

        if fallbacks:
            resp = self.client.beta.messages.create(
                betas=[FALLBACK_BETA], fallbacks="default", **kwargs)
        else:
            resp = self.client.messages.create(**kwargs)

        usage = usage_record(resp.model, resp.usage, purpose)
        (self.on_usage or store_usage)(usage)  # also for refused or cut-off replies
        if resp.stop_reason == "refusal":
            raise RuntimeError(f"{purpose}: model declined the request ({resp.stop_details})")
        if resp.stop_reason == "max_tokens":
            raise RuntimeError(f"{purpose}: reply cut off at max_tokens={max_tokens}")

        text = "".join(b.text for b in resp.content if b.type == "text").strip()
        return Reply(text=text, data=json.loads(text) if schema else None, usage=usage)

    def count_tokens(self, *, model, messages, system=None):
        kwargs = {"model": model, "messages": messages}
        if system:
            kwargs["system"] = system
        return self.client.messages.count_tokens(**kwargs).input_tokens
