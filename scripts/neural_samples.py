from pathlib import Path
import json, os, re, sys, urllib.request, xml.sax.saxutils as xml, time
root=Path(sys.argv[1])
data=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',(root/"index.html").read_text(encoding="utf-8"),re.S).group(1))
key=os.environ.get("AZURE_SPEECH_KEY","")
region=os.environ.get("AZURE_SPEECH_REGION","")
if not key or not re.fullmatch(r"[a-z0-9]{2,30}",region):sys.exit("Azure Speech credentials not configured")
# Sample only; no learner records. No cloud requests during child use.
samples={i:data["narration"][i] for i in ("home","L03-learn","L16-example","L19-check")}
out=root/"neural-samples";out.mkdir(exist_ok=True)
for voice in ("fa-IR-FaridNeural","fa-IR-DilaraNeural"):
    for id,text in samples.items():
        ssml='<speak version="1.0" xml:lang="fa-IR"><voice name="'+voice+'"><prosody rate="-8%">'+xml.escape(text)+'</prosody></voice></speak>'
        req=urllib.request.Request("https://"+region+".tts.speech.microsoft.com/cognitiveservices/v1",data=ssml.encode(),headers={"Ocp-Apim-Subscription-Key":key,"Content-Type":"application/ssml+xml","X-Microsoft-OutputFormat":"audio-24khz-48kbitrate-mono-mp3","User-Agent":"AI-Explorer-Academy"},method="POST")
        with urllib.request.urlopen(req,timeout=30) as resp:payload=resp.read(2_000_001)
        if not 1000<len(payload)<=2_000_000:raise ValueError("Invalid sample size")
        (out/(voice+"-"+id+".mp3")).write_bytes(payload)
        time.sleep(0.3)
print("8 samples generated for manual listening approval; no deployment")
