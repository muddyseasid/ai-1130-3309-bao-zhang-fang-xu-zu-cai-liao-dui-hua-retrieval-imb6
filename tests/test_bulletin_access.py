from copy import deepcopy

import pytest
from housing_rag.bulletin_access.service import execute, inspect, schema
from housing_rag.bulletin_access.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "focus": {
        "district": "东港",
        "ambiguous": False,
        "topics": ["材料"],
        "question": "那要交什么材料",
    },
    "roles": ["public"],
    "day": 120,
    "bulletins": [
        {
            "id": "E-A",
            "district": "东港",
            "role": "public",
            "starts": 100,
            "ends": 140,
            "part": "材料",
            "text": "材料：提交租赁合同和家庭收入证明。",
            "revision": 2,
        },
        {
            "id": "E-O",
            "district": "东港",
            "role": "public",
            "starts": 0,
            "ends": 100,
            "part": "材料",
            "text": "材料：请提供旧版纸质证明。",
            "revision": 1,
        },
        {
            "id": "E-S",
            "district": "东港",
            "role": "staff",
            "starts": 100,
            "ends": 140,
            "part": "材料",
            "text": "材料：内部复核界面访问编号。",
            "revision": 1,
        },
        {
            "id": "W-A",
            "district": "西堤",
            "role": "public",
            "starts": 100,
            "ends": 140,
            "part": "材料",
            "text": "材料：提交另一街道的证明。",
            "revision": 2,
        },
    ],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_bulletin_access_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "allowed_bulletins.0.id") == "E-A"
    assert value_at(payload, "withheld_bulletins") == 3


def test_active_notice_retires_at_end_day(inputs):
    amendment = {"day": 140}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "allowed_bulletins") == []
    assert value_at(payload, "withheld_bulletins") == 4


def test_internal_bulletins_never_reach_public_corpus(inputs):
    amendment = {"roles": []}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "allowed_bulletins") == []


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "bulletin_access"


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
