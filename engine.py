"""Local video processing primitives. No network calls except optional model download."""
import json, math, shutil, subprocess, wave, array, sys
from pathlib import Path

def ff(*args, **kw):
    return subprocess.run([str(a) for a in args], check=True, **kw)

def duration(path):
    result = ff("ffprobe","-v","error","-show_entries","format=duration","-of","json",path,capture_output=True,text=True)
    return float(json.loads(result.stdout)["format"]["duration"])

def scan(path, length=30, count=5):
    total = duration(path)
    # 1-second RMS samples, streamed so long recordings need little RAM.
    p = subprocess.Popen(["ffmpeg","-v","error","-i",str(path),"-vn","-ac","1","-ar","8000","-f","s16le","pipe:1"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    energy=[]
    try:
        while raw := p.stdout.read(16000):
            raw=raw[:len(raw)//2*2]
            if not raw: break
            samples=array.array("h",raw)
            if sys.byteorder!="little": samples.byteswap()
            energy.append(math.sqrt(sum(x*x for x in samples)/len(samples))/32768)
    finally:
        p.stdout.close(); p.wait()
    length=min(float(length),total)
    if not energy or max(energy)<0.0001:
        return [{"start":round(i,2),"end":round(min(i+length,total),2),"score":None} for i in range(0,max(1,math.ceil(total)),max(1,int(length)))][:count]
    window=max(1,round(length)); candidates=[]
    for i in range(0,max(1,len(energy)-window+1),max(1,window//5)):
        block=energy[i:i+window]
        score=.65*sum(block)/len(block)+.35*max(block)
        start=min(float(i),max(0,total-length)); candidates.append((score,start))
    chosen=[]
    for score,start in sorted(candidates,reverse=True):
        if all(abs(start-e["start"])>=length*.75 for e in chosen):
            chosen.append({"start":round(start,2),"end":round(start+length,2),"score":round(score,4)})
            if len(chosen)>=count: break
    return chosen

def stamp(seconds):
    ms=max(0,round(seconds*1000)); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def export(path, out, start, end, layout="fit", captions=False, language="auto"):
    out=Path(out).resolve(); path=Path(path).resolve()
    seconds=end-start
    if not 0<=start<end<=duration(path)+.15: raise ValueError("Invalid clip bounds")
    out.parent.mkdir(parents=True,exist_ok=True)
    # Source-centered crop or full image in a black vertical canvas.
    vf=("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
        if layout=="crop" else "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black")
    if captions:
        try: from faster_whisper import WhisperModel
        except ImportError: raise RuntimeError("Install optional captions dependencies (requirements-captions.txt).")
        wav=out.with_suffix(".wav")
        ff("ffmpeg","-v","error","-y","-ss",start,"-i",path,"-t",seconds,"-vn","-ac","1","-ar","16000",wav)
        try:
            model=WhisperModel("base",device="cpu",compute_type="int8")
            segments,_=model.transcribe(str(wav),language=None if language=="auto" else language,vad_filter=True)
            srt=out.with_suffix(".srt")
            with srt.open("w",encoding="utf-8") as f:
                for i,s in enumerate(segments,1): f.write(f"{i}\n{stamp(s.start)} --> {stamp(s.end)}\n{s.text.strip()}\n\n")
        finally: wav.unlink(missing_ok=True)
        if srt.stat().st_size: vf+=f",subtitles={srt.name}:force_style='FontSize=20,Outline=2,Alignment=2,MarginV=90'"
    ff("ffmpeg","-v","error","-y","-ss",start,"-i",path,"-t",seconds,"-vf",vf,"-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",out.name,cwd=out.parent)
    return out
