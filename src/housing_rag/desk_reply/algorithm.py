from .contracts import DeskReply
from collections import defaultdict
from .dispatch import handoff


def calculate(request: DeskReply) -> dict:
    focus = request.focus
    citation_fragments = request.citation_fragments
    minimum_coverage = request.minimum_coverage
    withheld_bulletins = request.withheld_bulletins
    if minimum_coverage < 1:
        raise ValueError("minimum coverage")
    by_topic = defaultdict(list)
    for citation in citation_fragments:
        by_topic[citation["topic"]].append(citation)
    conflicted = []
    selected = []
    for topic in focus["topics"]:
        rows = by_topic[topic]
        if len({item["quote"] for item in rows}) > 1:
            conflicted.append(topic)
        elif rows:
            selected.append(rows[0])
    if focus["district"] is None:
        decision = "ASK_WHICH_DISTRICT"
    elif conflicted or len(selected) < max(minimum_coverage, len(focus["topics"])):
        decision = "REFER_TO_COUNTER"
    else:
        decision = "ISSUE_CITED_NOTICE"
    outcome = {
        "decision": decision,
        "district": focus["district"],
        "citations": selected if decision == "ISSUE_CITED_NOTICE" else [],
        "conflicting_topics": conflicted,
        "withheld_sources": withheld_bulletins,
    }
    outcome["handoff"] = handoff(request, outcome)
    return outcome


def review(request: DeskReply, output: dict) -> dict:
    if not (output["decision"] == "ISSUE_CITED_NOTICE" or not output["citations"]):
        raise ValueError("desk_reply" + " 结果无法与业务输入对账")
    result = {
        "answered_topics": len(output["citations"]),
        "conflicted_renewal_topics": len(output["conflicting_topics"]),
        "caller_has_a_routing_district": output["district"] is not None,
    }
    return result
