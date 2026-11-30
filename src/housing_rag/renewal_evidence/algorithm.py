from .contracts import RenewalEvidence
from collections import Counter
from math import fsum, log1p


def calculate(request: RenewalEvidence) -> dict:
    allowed_bulletins = request.allowed_bulletins
    focus = request.focus
    lookup_limit = request.lookup_limit
    if lookup_limit < 1 or lookup_limit > 30:
        raise ValueError("invalid retrieval limit")
    query = Counter(char for char in focus["question"] if char.isalnum())
    documents = [
        (notice, Counter(char for char in notice["text"] if char.isalnum()))
        for notice in allowed_bulletins
    ]
    frequencies = Counter(term for _, words in documents for term in words if term in query)
    weights = {
        term: log1p((len(documents) - frequencies[term] + 0.5) / (frequencies[term] + 0.5))
        for term in query
    }
    maximum = fsum(query[term] * weights[term] for term in sorted(query))
    results = []
    for notice, words in documents:
        covered = words & query
        overlap = sum(covered.values())
        exact = notice["part"] in focus["topics"]
        if not exact:
            continue
        similarity = (
            fsum(covered[term] * weights[term] for term in sorted(covered)) / maximum
            if maximum
            else 0
        )
        results.append(
            {
                "notice": notice,
                "topic": notice["part"],
                "rank_score": round(3 + similarity, 8),
                "overlap": overlap,
            }
        )
    ranked = sorted(
        results,
        key=lambda row: (-row["rank_score"], -row["notice"]["revision"], row["notice"]["id"]),
    )
    return {"evidence_pool": ranked[:lookup_limit]}


def review(request: RenewalEvidence, output: dict) -> dict:
    if not (all(row["topic"] in request.focus["topics"] for row in output["evidence_pool"])):
        raise ValueError("renewal_evidence" + " 结果无法与业务输入对账")
    result = {
        "retrieved_renewal_passages": len(output["evidence_pool"]),
        "matched_required_topics": len({row["topic"] for row in output["evidence_pool"]}),
        "maximum_character_overlap": max(
            (row["overlap"] for row in output["evidence_pool"]), default=0
        ),
    }
    return result
