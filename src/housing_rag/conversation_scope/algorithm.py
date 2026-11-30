from .contracts import ConversationScope
import unicodedata as ud


def calculate(request: ConversationScope) -> dict:
    turns = request.turns
    districts = request.districts
    active = None
    ambiguous = False
    latest = ""
    for turn in turns:
        if turn["speaker"] != "tenant":
            continue
        latest = ud.normalize("NFKC", turn["text"]).strip()
        matches = sorted(district for district in set(districts) if district in latest)
        if matches:
            ambiguous = len(matches) != 1
            active = matches[0] if not ambiguous else None
    intents = [label for label in ("材料", "预约", "期限") if label in latest]
    return {
        "focus": {"district": active, "ambiguous": ambiguous, "topics": intents, "question": latest}
    }


def review(request: ConversationScope, output: dict) -> dict:
    if not (not output["focus"]["ambiguous"] or output["focus"]["district"] is None):
        raise ValueError("conversation_scope" + " 结果无法与业务输入对账")
    result = {
        "questions_in_dialogue": sum(row["speaker"] == "tenant" for row in request.turns),
        "detected_renewal_topics": len(output["focus"]["topics"]),
        "explicit_district": output["focus"]["district"] is not None,
    }
    active_district = output["focus"]["district"]
    if active_district:
        word = active_district
        mentions = [
            index
            for index, entry in enumerate(request.turns)
            if entry["speaker"] == "tenant" and word in entry["text"]
        ]
        result["district_anchored_turn"] = mentions[-1] if mentions else None
    else:
        result["district_anchored_turn"] = None
    result["active_question_length"] = len(output["focus"]["question"])
    return result
