import json, sys, glob
sys.path.insert(0, sys.argv[1] + "/shared")
from nych3.eval.compact import parse_sentence
gold = {json.loads(l)["id"]: json.loads(l) for l in open(sys.argv[1] + "/tests/nych3/gold/gold_v1.jsonl")}
blind = {}
for f in glob.glob(sys.argv[2] + "/*.jsonl"):
    for l in open(f):
        r = json.loads(l); blind[r["id"]] = r
def fix(s):
    out=[]
    for loop in s.split("||"):
        head, sep, rest = loop.partition(";")
        if ":" not in head:
            m = re.match(r"\s*([^@]+?)\s*(@.*)?$", head)
            head = " " + m.group(1).strip() + ": " + (m.group(2) or "") + " "
        out.append(head + sep + rest)
    return "||".join(out)
import re
def acts(s):
    s = fix(s) if s.strip() != "-" else s
    return sorted(l["action"] for l in parse_sentence(s)) if s.strip() != "-" else []
stats = {"rows": 0, "exact": 0, "loopness": 0, "actions": 0}
rows = []
for i, g in gold.items():
    b = blind[i]; stats["rows"] += 1
    ga, ba = acts(g["gold"]), acts(b["gold"])
    ex = g["gold"].strip() == b["gold"].strip() or (g["gold"].strip()!="-" and b["gold"].strip()!="-" and parse_sentence(fix(g["gold"])) == parse_sentence(fix(b["gold"])))
    lo = bool(ga) == bool(ba); ac = ga == ba
    stats["exact"] += ex; stats["loopness"] += lo; stats["actions"] += ac
    if not ac:
        kind = "loop vs no loop" if not lo else "different actions"
    elif not ex: kind = "same actions, details differ"
    else: kind = "agree"
    rows.append({"id": i, "domain": g["domain"], "sentence": g["sentence"], "earlier": g["gold"], "blind": b["gold"],
                 "blind_confidence": b["confidence"], "blind_note": b.get("note", ""), "kind": kind})
from collections import Counter
print(json.dumps(stats)); print(Counter(r["kind"] for r in rows))
print(Counter((r["domain"], r["kind"]) for r in rows if r["kind"] != "agree"))
json.dump(rows, open(sys.argv[3], "w"), ensure_ascii=False, indent=1)
