from pathlib import Path
import json, re, subprocess, sys, tempfile, wave
import hashlib, functools, unicodedata
import numpy as np
import onnxruntime as ort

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

# Persian G2P and TTS: adapted from tiny-ava/demo/worker.js (Apache-2.0).
# Pinned model commit 188fd27c7df8a3672f06ccc172885916256b87e6; CC BY 4.0.
model=Path(sys.argv[2])
config=json.loads((model/"tiny-ava-v2.json").read_text())
symbols=config["symbols"]
sid={s:i for i,s in enumerate(symbols)}
vowels=set(symbols[46:])
phones=set(symbols[17:])
repr1={"a":"a","A":"ɑ","e":"e","o":"o","i":"i","u":"u","p":"p","b":"b","t":"t","d":"d","k":"k","g":"ɡ","q":"q","?":"ʔ","f":"f","v":"v","s":"s","z":"z","S":"ʃ","Z":"ʒ",";":"ʒ","x":"x","h":"h","C":"tʃ","j":"dʒ","m":"m","n":"n","l":"l","r":"r","y":"j"}
so=ort.SessionOptions()
so.intra_op_num_threads=2
so.inter_op_num_threads=1
enc=ort.InferenceSession(str(model/"g2p_encoder.onnx"),sess_options=so,providers=["CPUExecutionProvider"])
dec=ort.InferenceSession(str(model/"g2p_decoder.onnx"),sess_options=so,providers=["CPUExecutionProvider"])
tts=ort.InferenceSession(str(model/"tiny-ava-v2.onnx"),sess_options=so,providers=["CPUExecutionProvider"])
ones=["صفر","یک","دو","سه","چهار","پنج","شش","هفت","هشت","نه","ده","یازده","دوازده","سیزده","چهارده","پانزده","شانزده","هفده","هجده","نوزده"]
tens=["","","بیست","سی","چهل","پنجاه","شصت","هفتاد","هشتاد","نود"]
def num(n):
    if n<20:return ones[n]
    if n<100:return tens[n//10]+(" و "+ones[n%10] if n%10 else "")
    return " ".join(ones[int(c)] for c in str(n))
emoji={"🔴":"قرمز","🔵":"آبی","🟡":"زرد","🟩":"سبز","🟨":"زرد","🟥":"قرمز","⭐":"ستاره","🌙":"ماه","☀":"خورشید","⚽":"توپ فوتبال","🏀":"توپ بسکتبال","🎾":"توپ تنیس","🔺":"مثلث","❔":"علامت سؤال","→":"راست","←":"چپ","↑":"بالا","↓":"پایین"}
def normalize(text):
    text=unicodedata.normalize("NFC",text).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩يك","01234567890123456789یک"))
    text=text.replace("AI","هوش مصنوعی").replace("Scratch","اسکرچ").replace("+"," به اضافه ").replace("="," برابر است با ").replace("−"," منهای ").replace("%"," درصد ").replace("·","، ").replace("،",",").replace("؛",";").replace("؟","?")
    for k,v in emoji.items():text=text.replace(k," "+v+" ")
    text=re.sub(r"\d+",lambda m:num(int(m.group())),text)
    text=re.sub(r"[^\u0600-\u06FF\u200c\s,.?!;:]", " ",text)
    return re.sub(r"\s+"," ",text).strip()
@functools.lru_cache(maxsize=4096)
def g2p(clause):
    ids=np.array([[b+3 for b in clause.encode("utf-8")]+[1]],dtype=np.int64)
    attn=np.ones_like(ids)
    hidden=enc.run(["encoder_hidden_states"],{"input_ids":ids,"attention_mask":attn})[0]
    out=[0]
    for _ in range(256):
        logits=dec.run(["logits"],{"decoder_input_ids":np.array([out],dtype=np.int64),"encoder_hidden_states":hidden,"encoder_attention_mask":attn})[0]
        token=int(logits[0,-1].argmax())
        if token==1:break
        out.append(token)
    return bytes(x-3 for x in out[1:] if 3<=x<=258).decode("utf-8",errors="replace").strip()
def phonemize(text):
    syms=["<bos>"];stress=[0]
    for part in re.split(r"([,.?!;:])",text):
        part=part.strip()
        if not part:continue
        if part in ",.?!;:":
            syms.append(part);stress.append(0);continue
        for word in g2p(part).split():
            ez=""
            if word.endswith("-ye"):word,ez=word[:-3],"ye"
            elif word.endswith("-e"):word,ez=word[:-2],"e"
            word=word.replace("-","")
            if len(word)>=2 and word[0]=="?" and word[1] in "aAeoiu":word=word[1:]
            phon=[];i=0
            while i<len(word):
                if word[i:i+2]=="zh":phon.append("ʒ");i+=2;continue
                if word[i] in repr1:phon.append(repr1[word[i]])
                i+=1
            if not phon:continue
            st=[0]*len(phon)
            for i in range(len(phon)-1,-1,-1):
                if phon[i] in vowels:st[i]=1;break
            for c in ez:
                if c in repr1:phon.append(repr1[c]);st.append(2 if repr1[c] in vowels else 0)
            if syms[-1] in phones:syms.append("<sp>");stress.append(0)
            syms.extend(phon);stress.extend(st)
    syms.append("<eos>");stress.append(0)
    if not any(s in phones for s in syms):raise ValueError("No phonemes")
    return np.array([[sid.get(s,sid["<unk>"]) for s in syms]],dtype=np.int64),np.array([stress],dtype=np.int64)
def chunks(text):
    text=normalize(text)
    out=[]
    for segment in re.split(r"(?<=[.!?;,])\s+",text):
        words=segment.split();buf=""
        for w in words:
            if len(buf)+len(w)>95 and buf:out.append(buf);buf=w
            else:buf=(buf+" "+w).strip()
        if buf:out.append(buf)
    return [s if s[-1] in ".?!;," else s+"." for s in out if s]
def render_chunk(tokens,stress,voice):
    a=tts.run(["audio"],{"tokens":tokens,"stress":stress,"voice":np.array([voice],dtype=np.int64),"speed":np.array([0.95],dtype=np.float32),"pitch_shift":np.array([0.0],dtype=np.float32),"pitch_range":np.array([1.05],dtype=np.float32)})[0].reshape(-1)
    if not np.isfinite(a).all() or len(a)<2400 or float(np.max(np.abs(a)))<0.0001:raise ValueError("Invalid generated audio")
    peak=float(np.max(np.abs(a)))
    if peak>0.95:a=a*(0.95/peak)
    return a
assert normalize("۳+۴=۸")=="سه به اضافه چهار برابر است با هشت"
assert "هوش مصنوعی" in normalize("AI")
with tempfile.TemporaryDirectory() as td:
    for key,text in texts.items():
        assert re.fullmatch(r"[A-Za-z0-9-]+",key) and text.strip()
        parts=[phonemize(s) for s in chunks(text)]
        assert parts,key
        for name,voice in [("audio",2),("audio-alt",0)]:
            out=root/name;out.mkdir(exist_ok=True)
            waves=[render_chunk(tokens,stress,voice) for tokens,stress in parts]
            combined=np.concatenate([np.concatenate((w,np.zeros(4800,dtype=np.float32))) for w in waves])
            wav=Path(td)/"speech.wav"
            with wave.open(str(wav),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000)
                w.writeframes((np.clip(combined,-1,1)*32767).astype("<i2").tobytes())
            dest=out/(key+".mp3")
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(wav),"-codec:a","libmp3lame","-b:a","64k",str(dest)],check=True)
            assert dest.stat().st_size>1000
        if key in ("home","L01-learn"):print("Generated sample",key,flush=True)
print(f"PASS: {len(texts)*2} Persian MP3 clips, two voices; listening review still required")
