from pathlib import Path
import json, re, subprocess, sys, tempfile, wave
from piper import PiperVoice

root=Path(sys.argv[1])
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
assert len(texts)==230, len(texts)
voice=PiperVoice.load(sys.argv[2])
out=root/"audio"
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as td:
    for key,text in texts.items():
        assert re.fullmatch(r"[A-Za-z0-9-]+",key) and text.strip()
        wav=Path(td)/"speech.wav"
        text=text.replace("AI","هوش مصنوعی").replace("Scratch","اسکرچ")
        with wave.open(str(wav),"wb") as w:
            voice.synthesize_wav(text,w)
        dest=out/(key+".mp3")
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(wav),"-codec:a","libmp3lame","-b:a","48k",str(dest)],check=True)
        assert dest.stat().st_size>1000
print(f"PASS: {len(texts)} Persian MP3 clips")
