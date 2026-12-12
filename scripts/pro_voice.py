"""Generate paid voice candidates explicitly; install only a reviewed complete pack."""
from pathlib import Path
import argparse, hashlib, json, os, re, shutil, subprocess, sys, urllib.request, urllib.error
from voice_texts import load_texts
def sha(x): return hashlib.sha256(x).hexdigest()
def digest(s): return sha(s.encode("utf-8"))
def verify_audio(path):
    if not 1000 < path.stat().st_size <= 8_000_000: raise ValueError("Invalid audio size: "+path.name)
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-f","null","-"],check=True,stdout=subprocess.DEVNULL)
def save_json(path, obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def install(root, src):
    if not src.exists(): print("No approved voice pack; experimental audio only"); return
    texts=load_texts(root)
    m=json.loads((src/"manifest.json").read_text(encoding="utf-8"))
    if m.get("approved") is not True or m.get("commercial_rights_confirmed") is not True or not m.get("reviewer") or not m.get("review_date"):
        raise ValueError("Human listening review and commercial rights required")
    if set(m["clips"])!=set(texts): raise ValueError("Complete current catalogue required")
    if m.get("provider") not in ("ElevenLabs","Azure","Human"): raise ValueError("Unknown voice provider")
    for id, text in texts.items():
        p=src/(id+".mp3")
        c=m["clips"][id]
        if c.get("reviewed") is not True or c["text_sha256"]!=digest(text) or c["audio_sha256"]!=sha(p.read_bytes()):
            raise ValueError("Review or hash mismatch: "+id)
        verify_audio(p)
    out=root/"audio-neural"
    out.mkdir(exist_ok=True)
    for id in texts: shutil.copyfile(src/(id+".mp3"),out/(id+".mp3"))
    h=root/"index.html"
    raw=h.read_text(encoding="utf-8")
    match=re.search(r'(<script type="application/json" id="data">)(.*?)(</script>)',raw,re.S)
    data=json.loads(match.group(2))
    data["approvedVoice"]={"revision":sha((src/"manifest.json").read_bytes())[:16]}
    h.write_text(raw[:match.start(2)]+json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")+raw[match.end(2):],encoding="utf-8")
    print("Approved complete audio pack installed:",len(texts))
def generate(root,out,mode,budget):
    texts=load_texts(root)
    ids=["home","L03-learn","L09-concept","L16-example","L19-check","M01-question","A01-story","P01-guide"] if mode=="sample" else list(texts)
    chars=sum(len(texts[i]) for i in ids)
    print(f"{mode}: {len(ids)} clips, {chars} characters; character ceiling={budget}",flush=True)
    if chars>budget: raise ValueError("Explicit character ceiling exceeded; no requests made")
    key=os.environ.get("ELEVENLABS_API_KEY","")
    voice=os.environ.get("ELEVENLABS_VOICE_ID","")
    if not key or not re.fullmatch(r"[A-Za-z0-9_-]{10,100}",voice): raise ValueError("Provider key and authorized voice ID required")
    out.mkdir(parents=True,exist_ok=True)
    clips={}
    for id in ids:
        text=texts[id]
        req=urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/"+voice+"?output_format=mp3_44100_128",data=json.dumps({"text":text,"model_id":"eleven_v3","language_code":"fa"},ensure_ascii=False).encode("utf-8"),headers={"xi-api-key":key,"Content-Type":"application/json","Accept":"audio/mpeg"},method="POST")
        try:
            with urllib.request.urlopen(req,timeout=90) as r:
                if not r.headers.get("Content-Type","").startswith("audio/"): raise ValueError("Unexpected content type")
                data=r.read(8_000_001)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Voice provider HTTP {e.code}; stopped without retrying paid request") from None
        p=out/(id+".mp3");p.write_bytes(data);verify_audio(p)
        clips[id]={"text_sha256":digest(text),"audio_sha256":sha(data),"reviewed":False}
        save_json(out/"manifest.json",{"provider":"ElevenLabs","model":"eleven_v3","voice_id":voice,"approved":False,"commercial_rights_confirmed":False,"reviewer":"","review_date":"","clips":clips})
    save_json(out/"transcripts.json",{id:texts[id] for id in ids})
    print("Candidate files only. Do not publish without listening and rights review.")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["plan","sample","full","install"])
    p.add_argument("root",type=Path)
    p.add_argument("--out",type=Path,default=Path("voice-candidates"))
    p.add_argument("--budget",type=int,default=0)
    a=p.parse_args()
    if a.mode=="plan":
        t=load_texts(a.root)
        print(f"{len(t)} clips; {sum(map(len,t.values()))} characters; no network requests")
    elif a.mode=="install": install(a.root,a.out)
    else: generate(a.root,a.out,a.mode,a.budget)
if __name__=="__main__":main()
