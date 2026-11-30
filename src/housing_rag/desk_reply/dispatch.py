from .contracts import DeskReply


def handoff(request: DeskReply, outcome: dict) -> dict:
    """转成可发给住户的告知文本，所有具体材料均逐条列出来源版本和原文范围。"""
    if outcome["decision"] == "ASK_WHICH_DISTRICT":
        return {
            "can_read_to_tenant": False,
            "script": "请说一下房屋所属街道。",
            "staff_tasks": ["确认属地"],
        }
    if outcome["decision"] == "REFER_TO_COUNTER":
        return {
            "can_read_to_tenant": False,
            "script": "现有公告不足以确认，请交由街道窗口核对。",
            "staff_tasks": ["核对" + topic for topic in outcome["conflicting_topics"]]
            or ["检查现行公开公告"],
        }
    items = []
    for fragment in outcome["citations"]:
        items.append(
            {
                "topic": fragment["topic"],
                "read_verbatim": fragment["quote"],
                "reference": fragment["source"],
                "revision": fragment.get("revision"),
                "original_span": [fragment.get("start"), fragment.get("end")],
            }
        )
    return {
        "can_read_to_tenant": True,
        "district": outcome["district"],
        "read_out": items,
        "staff_tasks": [],
    }
