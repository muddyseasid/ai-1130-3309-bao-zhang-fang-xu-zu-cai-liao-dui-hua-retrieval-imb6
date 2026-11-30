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


POLICY = "只继承租户明确提过的辖区。末轮寻找续租材料、预约或期限，辖区同时出现时追问。"
STAGE = "conversation_scope"


class TurnsRow(TypedDict):
    speaker: StrictStr
    text: StrictStr


class ConversationScope(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    turns: list[TurnsRow]
    districts: list[StrictStr]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if len(self.turns) > 80:
            raise ValueError("窗口最多处理最近80条对话")
        if any(not district.strip() for district in self.districts):
            raise ValueError("街道词表不得有空条目")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> ConversationScope:
    try:
        return ConversationScope.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = ConversationScope.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
