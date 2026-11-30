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


POLICY = "各主题必须有唯一一致的正式措辞。主题冲突或证据不足时抑制自动告知。"
STAGE = "desk_reply"


class CitationFragmentsRow(TypedDict):
    end: NotRequired[StrictInt]
    quote: StrictStr
    revision: NotRequired[StrictInt]
    source: StrictStr
    start: NotRequired[StrictInt]
    topic: StrictStr


class DeskReply(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    focus: dict[str, JsonValue]
    citation_fragments: list[CitationFragmentsRow]
    minimum_coverage: StrictInt
    withheld_bulletins: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if self.withheld_bulletins < 0:
            raise ValueError("裁剪来源计数不能为负")
        if any(not excerpt.get("source") for excerpt in self.citation_fragments):
            raise ValueError("告知引用必须可定位来源")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> DeskReply:
    try:
        return DeskReply.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = DeskReply.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
