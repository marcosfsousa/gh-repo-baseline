"""The only module that talks to the model. Tests replace `send` with a recording."""

import hashlib
import json
import os
from collections.abc import Callable
from dataclasses import dataclass

import jsonschema

MODEL = "REPLACE-WITH-PINNED-MODEL-ID"
PROMPT_VERSION = "1"  # raise it with every prompt change; docs/eval-baseline.md records it


@dataclass(frozen=True)
class Request:
    messages: list[dict]
    schema: dict

    def body(self) -> dict:
        return {"model": MODEL, "temperature": 0, "messages": self.messages, "schema": self.schema}

    def sha256(self) -> str:
        return hashlib.sha256(json.dumps(self.body(), sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Response:
    status: int
    text: str
    finish_reason: str | None = None


class LLMError(Exception):
    """No usable answer. The message is a cause, never the response text."""


Send = Callable[[Request], Response]


def api_key() -> str:
    key = os.environ.get("LLM_API_KEY", "").strip()
    if not key:
        raise LLMError("LLM_API_KEY is not set")
    return key


def send(request: Request) -> Response:
    """One call to the provider, without retries. Translate its reply into a Response."""
    raise NotImplementedError("write the provider call here")


def complete_json(request: Request, send: Send = send) -> dict:
    """The model's answer as an object that fits the schema, or an LLMError."""
    response = send(request)
    if response.status != 200:
        raise LLMError(f"http_{response.status}")
    # A cut-off answer can still be valid JSON, so check this before parsing.
    if response.finish_reason == "length":
        raise LLMError("cut_off")
    if not response.text:
        raise LLMError("empty")
    try:
        answer = json.loads(response.text)
        jsonschema.validate(answer, request.schema)
    except json.JSONDecodeError:
        raise LLMError("invalid_json") from None
    except jsonschema.ValidationError as error:
        raise LLMError(f"schema_violation: {error.validator}") from None
    return answer
