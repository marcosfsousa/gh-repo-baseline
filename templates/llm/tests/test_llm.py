import json
import sys
from pathlib import Path

import pytest

from project_name.llm import MODEL, LLMError, Request, Response, complete_json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from record_llm import CASES, recording  # noqa: E402

RECORDINGS = {
    path.stem: json.loads(path.read_text(encoding="utf-8"))
    for path in (ROOT / "tests" / "fixtures" / "llm").glob("*.json")
}
REQUEST = CASES["valid"]


def replay(**response):
    return lambda request: Response(**response)


def test_every_case_is_recorded():
    assert RECORDINGS.keys() == CASES.keys()


@pytest.mark.parametrize("name", CASES)
def test_the_recording_belongs_to_the_request_sent_today(name):
    # Fails after a change to the model, prompt or schema, until it is recorded again.
    assert RECORDINGS[name]["model"] == MODEL
    assert RECORDINGS[name]["request_sha256"] == CASES[name].sha256()


def test_a_recorded_answer_is_returned():
    response = RECORDINGS["valid"]["response"]
    assert complete_json(REQUEST, replay(**response)) == json.loads(response["text"])


@pytest.mark.parametrize(
    "response, cause",
    [
        ({"status": 500, "text": ""}, "http_500"),
        ({"status": 200, "text": ""}, "empty"),
        ({"status": 200, "text": '{"label": "x"}', "finish_reason": "length"}, "cut_off"),
        ({"status": 200, "text": "Sorry, no."}, "invalid_json"),
        ({"status": 200, "text": '{"other": 1}'}, "schema_violation"),
    ],
)
def test_an_unusable_answer_is_an_error(response, cause):
    with pytest.raises(LLMError, match=cause):
        complete_json(REQUEST, replay(**response))


def test_a_recording_that_contains_the_key_is_refused():
    leaked = Request([{"role": "user", "content": "secret-key"}], REQUEST.schema)
    with pytest.raises(SystemExit, match="API key"):
        recording(leaked, "secret-key", replay(status=200, text="{}"))
