from copy import deepcopy

import pytest
from housing_rag.desk_reply.service import execute, inspect, schema
from housing_rag.desk_reply.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "focus": {
        "district": "东港",
        "ambiguous": False,
        "topics": ["材料"],
        "question": "那要交什么材料",
    },
    "citation_fragments": [
        {
            "topic": "材料",
            "quote": "提交租赁合同和家庭收入证明。",
            "start": 3,
            "end": 17,
            "source": "E-A",
            "revision": 2,
        }
    ],
    "minimum_coverage": 1,
    "withheld_bulletins": 3,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_desk_reply_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "decision") == "ISSUE_CITED_NOTICE"
    assert value_at(payload, "citations.0.source") == "E-A"


def test_conflicting_official_text_suppresses_automatic_notice(inputs):
    amendment = {
        "citation_fragments": [
            {"topic": "材料", "quote": "提交旧版", "source": "E-A"},
            {"topic": "材料", "quote": "提交新版", "source": "E-B"},
        ]
    }
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "decision") == "REFER_TO_COUNTER"
    assert value_at(payload, "conflicting_topics") == ["材料"]
    assert value_at(payload, "citations") == []


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "desk_reply"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["focus"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "focus"
    assert "focus" in schema()["required"]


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
