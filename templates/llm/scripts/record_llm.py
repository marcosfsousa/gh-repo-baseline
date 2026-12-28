"""Record real model responses for the tests to replay.

uv run --env-file .env python scripts/record_llm.py

Run it again after changing the model or a request. Read each file before
committing it: no key, and nothing in the prompt or answer that must stay private.
"""

import json
from datetime import UTC, datetime
from pathlib import Path

from project_name.llm import MODEL, Request, api_key, send

OUT = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "llm"

SCHEMA = {
    "type": "object",
    "properties": {"label": {"type": "string"}},
    "required": ["label"],
    "additionalProperties": False,
}
CASES = {
    "valid": Request([{"role": "user", "content": "Label this text: hello"}], SCHEMA),
}


def recording(request: Request, key: str, send=send) -> str:
    response = send(request)
    record = {
        "synthetic": False,
        "model": MODEL,
        "recorded_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "request": request.body(),
        "request_sha256": request.sha256(),
        "response": vars(response),
    }
    text = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    if key in text:
        raise SystemExit("not saved: the recording contains the API key")
    return text


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, request in CASES.items():
        text = recording(request, api_key())
        (OUT / f"{name}.json").write_text(text, encoding="utf-8", newline="\n")
        print(f"recorded {name}")
