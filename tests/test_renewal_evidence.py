from copy import deepcopy

import pytest
from housing_rag.renewal_evidence.service import execute, inspect, schema
from housing_rag.renewal_evidence.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "allowed_bulletins": [
        {
            "district": "东港",
            "ends": 140,
            "id": "E-A",
            "part": "材料",
            "revision": 2,
            "role": "public",
            "starts": 100,
            "text": "材料：提交租赁合同和家庭收入证明。",
        }
    ],
    "focus": {
        "district": "东港",
        "ambiguous": False,
        "topics": ["材料"],
        "question": "那要交什么材料",
    },
    "lookup_limit": 3,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_renewal_evidence_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "evidence_pool.0.notice.id") == "E-A"
    assert value_at(payload, "evidence_pool.0.topic") == "材料"


def test_empty_candidate_pool_never_produces_a_fake_answer(inputs):
    amendment = {"allowed_bulletins": []}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "evidence_pool") == []


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "renewal_evidence"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["allowed_bulletins"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "allowed_bulletins"
    assert "allowed_bulletins" in schema()["required"]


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
