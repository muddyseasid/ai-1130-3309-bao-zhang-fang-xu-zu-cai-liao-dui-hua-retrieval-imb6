from .contracts import BulletinAccess


def calculate(request: BulletinAccess) -> dict:
    focus = request.focus
    roles = request.roles
    day = request.day
    bulletins = request.bulletins
    current = {}
    blocked = 0
    for row in bulletins:
        if row["ends"] <= row["starts"]:
            raise ValueError("bulletin range")
        if (
            row["district"] != focus["district"]
            or row["role"] not in roles
            or not row["starts"] <= day < row["ends"]
        ):
            blocked += 1
            continue
        previous = current.get(row["id"])
        if previous and previous["revision"] == row["revision"] and previous != row:
            raise ValueError("conflicting notice revision")
        if not previous or previous["revision"] < row["revision"]:
            current[row["id"]] = row
    return {
        "allowed_bulletins": [current[key] for key in sorted(current)],
        "withheld_bulletins": blocked,
    }


def review(request: BulletinAccess, output: dict) -> dict:
    if not (
        all(
            row["role"] in request.roles and row["district"] == request.focus["district"]
            for row in output["allowed_bulletins"]
        )
    ):
        raise ValueError("bulletin_access" + " 结果无法与业务输入对账")
    result = {
        "district_allowed_sources": len(output["allowed_bulletins"]),
        "embargoed_source_rows": output["withheld_bulletins"],
        "available_source_revisions": len({row["revision"] for row in output["allowed_bulletins"]}),
    }
    return result
