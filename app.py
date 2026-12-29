import json, mimetypes, threading, uuid, shutil, webbrowser, os
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from engine import scan, duration, export
from importer import validate_url, download

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"workspace"; DATA.mkdir(exist_ok=True)
JOBS={}; SOURCES={}
class Handler(BaseHTTPRequestHandler):
    def reply(self,obj,code=200):
        b=json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",len(b)); self.end_headers(); self.wfile.write(b)
    def serve(self,p):
        if not p.is_file(): return self.reply({"error":"Not found"},404)
        size=p.stat().st_size; start=0; end=size-1; code=200
        if self.headers.get("Range","").startswith("bytes="):
            try:
                a,b=self.headers["Range"][6:].split("-",1)
                if not a: start=max(0,size-int(b))
                else: start=int(a); end=min(end,int(b)) if b else end
                if start>end or start<0: raise ValueError()
                code=206
            except ValueError: self.send_response(416); self.end_headers(); return
        self.send_response(code); self.send_header("Content-Type",mimetypes.guess_type(p)[0] or "application/octet-stream"); self.send_header("Accept-Ranges","bytes"); self.send_header("Content-Length",max(0,end-start+1))
        if code==206: self.send_header("Content-Range",f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with p.open("rb") as f:
                f.seek(start); left=end-start+1
                while left>0:
                    b=f.read(min(left,1024*1024))
                    if not b: break
                    self.wfile.write(b); left-=len(b)
        except (BrokenPipeError,ConnectionResetError): pass
    def do_GET(self):
        parts=urlparse(self.path).path.strip("/").split("/")
        if parts[0]=="job": return self.reply(JOBS.get(parts[-1],{"state":"missing"}))
        if parts[0]=="source" and parts[-1] in SOURCES: return self.serve(SOURCES[parts[-1]])
        if parts[0]=="output" and len(parts)==2 and parts[1] in JOBS and JOBS[parts[1]].get("state")=="done": 
            p=DATA/(parts[1]+".mp4")
            if p.exists(): return self.serve(p)
        if parts[0] in ("","app.js","style.css"): return self.serve(ROOT/"web"/(parts[0] or "index.html"))
        self.reply({"error":"Not found"},404)
    def do_POST(self):
        if self.headers.get("Host") != "127.0.0.1:8765": return self.reply({"error":"Local host required"},403)
        origin=self.headers.get("Origin")
        if origin and origin!=f"http://{self.headers.get('Host')}": return self.reply({"error":"Origin forbidden"},403)
        try:
            n=int(self.headers.get("Content-Length",0)); action=urlparse(self.path).path
            if action=="/upload":
                if n<=0 or n>20*1024**3: raise ValueError("Video size must be between 1 byte and 20 GB")
                ident=uuid.uuid4().hex; suffix=self.headers.get("X-Extension",".mp4").lower()
                if suffix not in (".mp4",".mkv",".mov",".webm",".avi"): raise ValueError("Unsupported extension")
                p=DATA/(ident+suffix)
                try:
                    with p.open("wb") as f:
                        left=n
                        while left:
                            chunk=self.rfile.read(min(left,1024*1024))
                            if not chunk: raise ValueError("Upload incomplete")
                            f.write(chunk); left-=len(chunk)
                    d=duration(p)
                    if d<=0: raise ValueError("Invalid video")
                except Exception:
                    p.unlink(missing_ok=True); raise
                SOURCES[ident]=p
                return self.reply({"id":ident,"duration":d})
            if n>65536: raise ValueError("Request too large")
            data=json.loads(self.rfile.read(n))
            if action=="/import":
                if data.get("authorized") is not True: raise ValueError("Confirmá que tenés permiso para descargar y editar el video.")
                url=validate_url(data.get("url","")); ident=uuid.uuid4().hex
                JOBS[ident]={"state":"running","message":"Conectando con la plataforma…"}
                def import_task():
                    folder=DATA/("import-"+ident)
                    try:
                        def progress(percent,message): JOBS[ident]={"state":"running","percent":percent,"message":message}
                        p,title=download(url,folder,progress); d=duration(p)
                        if d<=0: raise ValueError("El archivo no tiene una duración válida.")
                        SOURCES[ident]=p; JOBS[ident]={"state":"done","id":ident,"duration":d,"title":title}
                    except Exception as e:
                        shutil.rmtree(folder,ignore_errors=True); JOBS[ident]={"state":"error","error":str(e)}
                threading.Thread(target=import_task,daemon=True).start()
                return self.reply({"job":ident})
            p=SOURCES[data["source"]]; ident=uuid.uuid4().hex
            JOBS[ident]={"state":"running"}
            def task():
                try:
                    if action=="/scan": result=scan(p,max(5,min(120,int(data.get("length",30)))),max(1,min(20,int(data.get("count",5))))); JOBS[ident]={"state":"done","clips":result}
                    else:
                        export(p,DATA/(ident+".mp4"),float(data["start"]),float(data["end"]),data.get("layout","fit"),bool(data.get("captions")),data.get("language","auto"))
                        JOBS[ident]={"state":"done","url":"/output/"+ident}
                except Exception as e: JOBS[ident]={"state":"error","error":str(e)}
            if action not in ("/scan","/export"): return self.reply({"error":"Unknown action"},404)
            threading.Thread(target=task,daemon=True).start(); self.reply({"job":ident})
        except Exception as e: self.reply({"error":str(e)},400)
if __name__=="__main__":
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): raise SystemExit("Install FFmpeg and add it to PATH first.")
    server=ThreadingHTTPServer(("127.0.0.1",8765),Handler)
    url="http://127.0.0.1:8765"; print("OpenReclip Studio: "+url)
    if not os.environ.get("OPENRECLIP_NO_BROWSER"): webbrowser.open(url)
    server.serve_forever()
