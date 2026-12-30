from types import SimpleNamespace

import pytest

from app.llm.base import AssistantText, LLMError, ToolResult, ToolSpec, UserText
from app.llm.gemini import GeminiModel

TOOL = ToolSpec("find_product", "Topadi", {"type": "object", "properties": {}})
USAGE = SimpleNamespace(total_input_tokens=100, total_output_tokens=20, total_thought_tokens=5)


class FakeClient:
    def __init__(self, result):
        self.result = result
        self.calls = []
        self.interactions = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def interaction(*steps, text=None, status="completed", usage=USAGE):
    return SimpleNamespace(steps=list(steps), output_text=text, status=status, usage=usage)


GREETING = (UserText("salom"),)


def generate(result, messages=GREETING):
    client = FakeClient(result)
    model = GeminiModel(api_key="x", model="test-model", client=client)
    return model.generate(system="qoida", messages=messages, tools=[TOOL]), client.calls[0]


def test_tool_call_and_steps_are_echoed_unchanged():
    thought = SimpleNamespace(type="thought", signature="imzo")
    call = SimpleNamespace(type="function_call", id="c1", name="find_product", arguments={"a": 1})
    reply, request = generate(interaction(thought, call, status="requires_action"))

    assert [(c.id, c.name, c.arguments) for c in reply.tool_calls] == [
        ("c1", "find_product", {"a": 1})
    ]
    assert (reply.input_tokens, reply.output_tokens) == (100, 25)
    assert request["store"] is False
    assert request["system_instruction"] == "qoida"
    assert request["tools"][0]["name"] == "find_product"

    result = ToolResult("c1", "find_product", '{"x": 1}', is_error=True)
    _, second = generate(
        interaction(text="ok"),
        [UserText("a"), AssistantText("b"), UserText("c"), reply, result],
    )
    steps = second["input"]
    assert [step["type"] for step in steps[:3]] == ["user_input", "model_output", "user_input"]
    assert steps[3] is thought and steps[4] is call
    assert steps[5] == {
        "type": "function_result",
        "call_id": "c1",
        "name": "find_product",
        "result": '{"x": 1}',
        "is_error": True,
    }


def test_text_reply_without_usage():
    reply, _ = generate(interaction(text=" Salom \n", usage=None))
    assert (reply.text, reply.tool_calls, reply.input_tokens) == ("Salom", (), 0)


def test_sdk_error_is_wrapped_without_details():
    error = RuntimeError("maxfiy so'rov matni")
    error.status_code = 429
    with pytest.raises(LLMError) as caught:
        generate(error)
    assert str(caught.value) == "RuntimeError (status=429)"


class APITimeoutError(Exception):
    pass


class APIConnectionError(Exception):
    pass


@pytest.mark.parametrize("error", [APITimeoutError, APIConnectionError])
@pytest.mark.parametrize("failures", [1, 2])
def test_lost_request_is_retried_once(error, failures):
    client = FakeClient(None)
    results = [error()] * failures + [interaction(text="ok")]

    def create(**kwargs):
        client.calls.append(kwargs)
        result = results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    client.create = create
    model = GeminiModel(api_key="x", model="test-model", client=client)
    if failures < 2:
        assert model.generate(system="", messages=GREETING, tools=[]).text == "ok"
    else:
        with pytest.raises(LLMError, match=error.__name__):
            model.generate(system="", messages=GREETING, tools=[])
    assert len(client.calls) == 2


def test_unfinished_empty_reply_is_an_error():
    with pytest.raises(LLMError):
        generate(interaction(status="incomplete"))
