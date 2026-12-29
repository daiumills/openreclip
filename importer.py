"""Import a single authorized, non-live video using the optional yt-dlp library."""
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import re, shutil

MAX_BYTES=20*1024**3
def validate_url(url):
    u=urlparse(str(url).strip())
    if u.scheme!="https" or u.username or u.password or u.port not in (None,443):
        raise ValueError("Pegá una URL HTTPS válida.")
    host=(u.hostname or "").lower()
    path=u.path.rstrip("/")
    if host in ("youtube.com","www.youtube.com","m.youtube.com") and ((path=="/watch" and re.fullmatch(r"[\w-]{11}",parse_qs(u.query).get("v",[""])[0])) or re.fullmatch(r"/(?:shorts|live)/[\w-]{11}",path)): return u.geturl()
    if host=="youtu.be" and re.fullmatch(r"/[\w-]{11}",path): return u.geturl()
    if host in ("twitch.tv","www.twitch.tv","m.twitch.tv") and re.fullmatch(r"/(?:videos/\d+|[\w-]+/clip/[\w-]+)",path): return u.geturl()
    if host=="clips.twitch.tv" and re.fullmatch(r"/[\w-]+",path): return u.geturl()
    if host in ("kick.com","www.kick.com") and (re.fullmatch(r"/(?:video|videos)/[\w-]+",path) or re.fullmatch(r"/[\w-]+/(?:video|videos|clips)/[\w-]+",path) or (re.fullmatch(r"/[\w-]+",path) and parse_qs(u.query).get("clip"))): return u.geturl()
    raise ValueError("Usá el link directo de un video, VOD o clip de Twitch, Kick o YouTube; no canales ni listas.")

def download(url, folder, progress):
    url=validate_url(url)
    try: import yt_dlp
    except ImportError: raise RuntimeError("Instalá la integración: py -3 -m pip install -r requirements-import.txt")
    folder=Path(folder).resolve(); folder.mkdir(exist_ok=False)
    try:
        def hook(d):
            if d.get("status")=="downloading":
                done=d.get("downloaded_bytes",0); total=d.get("total_bytes") or d.get("total_bytes_estimate")
                if done>MAX_BYTES or (total and total>MAX_BYTES): raise RuntimeError("El video supera el límite de 20 GB.")
                progress(round(100*done/total,1) if total else None,"Descargando video…")
            elif d.get("status")=="finished": progress(None,"Preparando archivo…")
        def check(info,*,incomplete=False):
            if info.get("is_live") or info.get("live_status") in ("is_live","is_upcoming"): return "Esperá a que termine el directo y esté disponible el VOD."
            if info.get("_type") in ("playlist","multi_video"): return "Importá un único video."
            if info.get("has_drm"): return "El video tiene protección DRM."
            return None
        opts={"noplaylist":True,"quiet":True,"no_warnings":True,"format":"bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/b[height<=1080]","merge_output_format":"mp4","outtmpl":str(folder/"source.%(ext)s"),"progress_hooks":[hook],"match_filter":check,"max_filesize":MAX_BYTES,"socket_timeout":30,"retries":2,"fragment_retries":2,"restrictfilenames":True}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info=ydl.extract_info(url,download=True)
        files=[p for p in folder.iterdir() if p.name in ("source.mp4","source.mkv","source.webm","source.mov") and p.stat().st_size>0]
        if len(files)!=1: raise RuntimeError("No se pudo importar. Puede estar restringido, borrado o seguir en directo.")
        if files[0].stat().st_size>MAX_BYTES: raise RuntimeError("El video supera el límite de 20 GB.")
        return files[0],str((info or {}).get("title") or "Video importado")
    except Exception:
        shutil.rmtree(folder,ignore_errors=True); raise
