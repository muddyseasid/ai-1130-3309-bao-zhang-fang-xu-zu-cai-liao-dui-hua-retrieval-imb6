from copy import deepcopy

import pytest
from housing_rag.conversation_scope.service import execute, inspect, schema
from housing_rag.conversation_scope.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "turns": [
        {"speaker": "tenant", "text": "东港 低收入家庭续租"},
        {"speaker": "clerk", "text": "已查到续租"},
        {"speaker": "tenant", "text": "那要交什么材料"},
    ],
    "districts": ["东港", "西堤"],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_conversation_scope_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "focus.district") == "东港"
    assert value_at(payload, "focus.topics") == ["材料"]


def test_clerk_turn_must_not_be_reused_as_tenant_scope(inputs):
    amendment = {
        "turns": [{"speaker": "clerk", "text": "西堤"}, {"speaker": "tenant", "text": "材料"}]
    }
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "focus.district") == None


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "conversation_scope"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["turns"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "turns"
    assert "turns" in schema()["required"]


def test_stage_observations_are_present_and_stable(inputs):
    stage_record = inspect(inputs)
    assert stage_record["observations"]
    assert stage_record["observations"] == inspect(inputs)["observations"]


def test_stage_never_mutates_the_request(inputs):
    pristine = deepcopy(inputs)
    first = execute(inputs)
    second = execute(inputs)
    assert inputs == pristine
    assert first == second
    assert first is not second
