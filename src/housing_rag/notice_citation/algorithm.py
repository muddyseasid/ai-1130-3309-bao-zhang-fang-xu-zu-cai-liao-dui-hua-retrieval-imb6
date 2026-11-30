from .contracts import NoticeCitation
import re


def calculate(request: NoticeCitation) -> dict:
    evidence_pool = request.evidence_pool
    quotes = []
    seen = set()
    for hit in evidence_pool:
        notice = hit["notice"]
        split = re.search(r"[：:]", notice["text"])
        if not split or notice["text"][: split.start()].strip() != hit["topic"]:
            continue
        tail = notice["text"][split.end() :]
        leading = len(tail) - len(tail.lstrip())
        point = split.end() + leading
        text = tail.strip()
        ending = re.search(r"[。！？]", text)
        quote = text[: ending.end()] if ending else text
        symbol = (hit["topic"], quote)
        if not quote or symbol in seen:
            continue
        seen.add(symbol)
        quotes.append(
            {
                "topic": hit["topic"],
                "quote": quote,
                "start": point,
                "end": point + len(quote),
                "source": notice["id"],
                "revision": notice["revision"],
            }
        )
    return {"citation_fragments": quotes}


def review(request: NoticeCitation, output: dict) -> dict:
    if not (
        all(row["end"] - row["start"] == len(row["quote"]) for row in output["citation_fragments"])
    ):
        raise ValueError("notice_citation" + " 结果无法与业务输入对账")
    result = {
        "extracted_notice_phrases": len(output["citation_fragments"]),
        "published_source_count": len({row["source"] for row in output["citation_fragments"]}),
        "total_citation_characters": sum(len(row["quote"]) for row in output["citation_fragments"]),
    }
    return result
