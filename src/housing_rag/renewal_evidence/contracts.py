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


POLICY = "以主题精确路与问题字符覆盖路联合召回。短问句不要求重复历史主体。"
STAGE = "renewal_evidence"


class AllowedBulletinsRow(TypedDict):
    district: StrictStr
    ends: StrictInt
    id: StrictStr
    part: StrictStr
    revision: StrictInt
    role: StrictStr
    starts: StrictInt
    text: StrictStr


class RenewalEvidence(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    allowed_bulletins: list[AllowedBulletinsRow]
    focus: dict[str, JsonValue]
    lookup_limit: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(not row["text"].strip() for row in self.allowed_bulletins):
            raise ValueError("有效公告缺少原文")
        if len(set(self.focus["topics"])) > 3:
            raise ValueError("窗口单次告知最多区分三类咨询")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> RenewalEvidence:
    try:
        return RenewalEvidence.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = RenewalEvidence.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
