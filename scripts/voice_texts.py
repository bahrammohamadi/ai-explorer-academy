from pathlib import Path
import json, re

def load_texts(root):
    html=(root/"index.html").read_text(encoding="utf-8")
    data=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',html,re.S).group(1))
    texts={"home":"سلام کاوشگر! برای شروع روی مأموریت بزن. با بازی و آزمایش، هوش مصنوعی را کشف کن.","game":"ربات را با فلش‌ها به ستاره برسان. مراقب دیوارها باش. اول مسیر را حدس بزن، بعد امتحان کن.","lessons":"از دنیای یادگیری یک مأموریت انتخاب کن.","projects":"در کارگاه اختراع، چیزهای تازه بساز."}
    for l in data["lessons"]:
        for k in ("learn","example","task","check"):
            texts[l["id"]+"-"+k]=data["child"][l["id"]][k]
    for q in data["quiz"]:
        texts[q["id"]+"-question"]=q["prompt"]+"، گزینه‌ها: "+"، ".join(q["options"])
        texts[q["id"]+"-feedback"]=q["feedback"]
    for p in data["projects"]:
        texts[p["id"]]=p["title"]+"، "+p["deliverable"]+"، "+p["acceptance"]
    for g in data["games"]:
        texts["game-"+g["id"]]=g["intro"]
        for r in g["rounds"]:
            texts[r["id"]]=r["prompt"]+"، گزینه‌ها: "+"، ".join(r["options"])
    for f in data["cards"]:
        texts[f["id"]]=f["fa"]+"، "+f["definition"]
    texts["lab"]="به آزمایشگاه خوش آمدی. یک بازی انتخاب کن و با آرامش تمرین کن."
    texts["cards"]="یک کارت را برگردان و معنی واژه را یاد بگیر."
    for id,icon,title,intro in data["studios"]["labs"]:
        texts["studio-"+id]=intro
    for i,c in enumerate(data["studios"]["claims"]):
        texts["claim-"+str(i)]=c[0]+" مدرک: "+c[1]
    for id,c in data["course"].items():
        for k in ("concept","worked","transfer","misconception","hint"):
            texts[id+"-"+k]=c[k]
    for g in data["adventureGroups"]:
        for m in g["missions"]:
            for suffix in ("story","question","feedback"):
                texts[m["id"]+"-"+suffix]=data["narration"][m["id"]+"-"+suffix]
    for id,g in data["projectGuides"].items():
        texts[id+"-guide"]=data["narration"][id+"-guide"]
    assert set(data["narration"]) <= set(texts)
    texts.update(data["narration"])
    assert len(texts)==633, len(texts)
    return texts
