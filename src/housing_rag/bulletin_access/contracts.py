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


POLICY = "在候选检索前裁剪辖区、角色和有效日，并对相同标识选最新可见修订。"
STAGE = "bulletin_access"


class BulletinsRow(TypedDict):
    district: StrictStr
    ends: StrictInt
    id: StrictStr
    part: StrictStr
    revision: StrictInt
    role: StrictStr
    starts: StrictInt
    text: StrictStr


class BulletinAccess(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    focus: dict[str, JsonValue]
    roles: list[StrictStr]
    day: StrictInt
    bulletins: list[BulletinsRow]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(not item["id"] or not item["district"] for item in self.bulletins):
            raise ValueError("续租通知须带公告号及辖区")
        if self.day < 0:
            raise ValueError("资格日不能早于业务日历")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> BulletinAccess:
    try:
        return BulletinAccess.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = BulletinAccess.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
