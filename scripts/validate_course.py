from pathlib import Path
import json,re,sys
h=Path(sys.argv[1]).read_text(encoding="utf-8")
d=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',h,re.S).group(1))
ids={l["id"] for l in d["lessons"]}
assert len(d["quiz"])==96 and len({q["id"] for q in d["quiz"]})==96
assert set(d["course"])==ids
for id,c in d["course"].items():
    assert sum(q["lesson_id"]==id for q in d["quiz"])==4
    for k in ("concept","worked","transfer","misconception","hint"):
        assert c[k] and d["narration"][id+"-"+k]==c[k]
    for k in ("learn","example","task","check"):
        assert d["narration"][id+"-"+k]==d["child"][id][k]
for q in d["quiz"]:
    assert len(set(q["options"]))==4 and 0<=q["correct"]<4 and q["feedback"]
assert len(d["assessment"])==5
assert all(len(s)==4 and len(s[3])==2 for s in d["studios"]["samples"]+d["studios"]["unseen"])
print("PASS: 24 expanded lessons, 96 challenges, 120 enrichment texts, 5 paired transfer assessments")

missions=[m for g in d["adventureGroups"] for m in g["missions"]]
assert len(d["adventureGroups"])==6 and len(missions)==36 and len({m["id"] for m in missions})==36
assert {g["bigIdea"] for g in d["adventureGroups"]}=={"perception","reasoning","learning","interaction","society"}
for m in missions:
    assert m["title"] and m["story"] and m["task"] and m["prompt"] and m["feedback"]
    assert len(set(m["options"]))==4 and 0<=m["correct"]<4
    for suffix in ("story","question","feedback"):
        assert d["narration"][m["id"]+"-"+suffix]
assert len(d["cards"])==48 and len({f["id"] for f in d["cards"]})==48
assert set(d["projectGuides"])=={p["id"] for p in d["projects"]}
assert all(len(g["steps"])==3 and g["materials"] and g["check"] for g in d["projectGuides"].values())
print("PASS: 36 discovery missions, 48 glossary cards and 12 project guides")
