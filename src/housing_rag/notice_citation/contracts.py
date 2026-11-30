from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    JsonValue,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import NotRequired, TypedDict


POLICY = "只引用带主题前缀的原始条款句子，来源记录以字符切片复查。"
STAGE = "notice_citation"


class EvidencePoolRow(TypedDict):
    notice: dict[str, JsonValue]
    overlap: NotRequired[StrictInt]
    rank_score: NotRequired[float]
    topic: StrictStr


class NoticeCitation(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    evidence_pool: list[EvidencePoolRow]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(not hit["topic"] or not hit["notice"].get("id") for hit in self.evidence_pool):
            raise ValueError("引文须定位到具体主题和正式公告")
        if len(self.evidence_pool) > 30:
            raise ValueError("请先缩短坐席待引用候选")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> NoticeCitation:
    try:
        return NoticeCitation.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = NoticeCitation.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
