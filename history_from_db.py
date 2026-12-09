"""Turn a guide's saved progress (its artifact database) into a history file for build.py --history.

Each published guide saves one document per question type in an owner-only `progress`
collection. Claude reads it with the claude-artifacts `db_query` tool (slug of the guide,
collection "progress"), saves the tool output to a text file, then runs:

    python history_from_db.py DUMP.txt --key STORAGE_KEY --title "Calc 1 Exam 3" [--course MA16300] -o OUT.json

Any line of the dump that is a JSON object whose `data` (or the object itself) has a string
`k` and a numeric `t` is taken as one record. The output has the same shape as the file the
guide's "Export progress" button saves, so either can go in the Study History folder.
"""
import argparse
import json
import sys
from datetime import datetime, timezone


def records(text):
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        d = obj.get("data", obj) if isinstance(obj, dict) else None
        if isinstance(d, dict) and isinstance(d.get("k"), str) and isinstance(d.get("t"), (int, float)):
            yield d


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dump")
    ap.add_argument("--key", required=True, help="the guide's COURSE.storageKey")
    ap.add_argument("--title", required=True)
    ap.add_argument("--course", default="")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args(argv[1:])
    types = {}
    for d in records(open(a.dump, encoding="utf-8").read()):
        d = dict(d)
        k = d.pop("k")
        if k not in types or d["t"] > types[k]["t"]:
            types[k] = d
    out = {
        "format": "practice-progress", "v": 2,
        "guide": {"key": a.key, "title": a.title, "course": a.course,
                  "exported": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        "types": types,
    }
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    m = sum(1 for r in types.values() if r.get("m"))
    print(f"wrote {a.out}: {len(types)} question types ({m} mastered)")
    return 0 if types else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
