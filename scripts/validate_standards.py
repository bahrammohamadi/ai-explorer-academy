from pathlib import Path
import json,re,sys
h=Path(sys.argv[1]).read_text(encoding="utf-8")
d=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',h,re.S).group(1))
ids={l["id"] for l in d["lessons"]}
assert len(ids)==24 and set(d["standards"])==ids
assert {x["dimension"] for x in d["standards"].values()}=={"human","ethics","techniques","design"}
assert {x["level"] for x in d["standards"].values()}=={"understand","apply","create"}
assert {x["bigIdea"] for x in d["standards"].values()}=={"perception","reasoning","learning","interaction","society"}
assert all(x["evidence"] and x["offline"] for x in d["standards"].values())
assert all(sum(q["lesson_id"]==i for q in d["questions"])>=2 for i in ids)
assert all(any(q["lesson_id"]==i for q in d["quiz"]) for i in ids)
assert all(i+"-"+s in d["narration"] for i in ids for s in ("learn","example","task","check"))
print("PASS: curriculum map, coverage and narration references; not certification")
