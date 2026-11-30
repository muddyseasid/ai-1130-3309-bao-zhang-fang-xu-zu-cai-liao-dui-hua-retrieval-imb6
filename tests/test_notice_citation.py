from copy import deepcopy

import pytest
from housing_rag.notice_citation.service import execute, inspect, schema
from housing_rag.notice_citation.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "evidence_pool": [
        {
            "notice": {
                "district": "东港",
                "ends": 140,
                "id": "E-A",
                "part": "材料",
                "revision": 2,
                "role": "public",
                "starts": 100,
                "text": "材料：提交租赁合同和家庭收入证明。",
            },
            "topic": "材料",
            "rank_score": 3.13467792,
            "overlap": 3,
        }
    ]
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_notice_citation_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "citation_fragments.0.quote") == "提交租赁合同和家庭收入证明。"
    assert value_at(payload, "citation_fragments.0.start") == 3


def test_leading_space_keeps_citation_offsets_valid(inputs):
    amendment = {
        "evidence_pool": [
            {
                "topic": "材料",
                "notice": {"id": "E-A", "revision": 2, "text": "材料：\u3000租约。其他。"},
            }
        ]
    }
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "citation_fragments.0.quote") == "租约。"
    assert value_at(payload, "citation_fragments.0.start") == 4
    assert value_at(payload, "citation_fragments.0.end") == 7


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "notice_citation"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["evidence_pool"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "evidence_pool"
    assert "evidence_pool" in schema()["required"]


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
