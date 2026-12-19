"""Transcribe clips con ElevenLabs STT (scribe_v1, es) y los casa con las frases del guion.
Uso: python herramientas/qc/transcribir_clips_vs_guion.py <carpeta_clips> <guion.docx> [salida.json]
La clave se lee de la variable de usuario ELEVENLABS_API_KEY (o .env) en el momento de usarla. Cuesta unos centavos."""
import sys, os, re, json, zipfile, glob, difflib, subprocess, tempfile, unicodedata, urllib.request, uuid
from pathlib import Path
def clave():
    k=os.environ.get("ELEVENLABS_API_KEY")
    if k: return k
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,"Environment") as h: return winreg.QueryValueEx(h,"ELEVENLABS_API_KEY")[0]
    except Exception: pass
    for l in Path(".env").read_text(encoding="utf8").splitlines():
        if l.startswith("ELEVENLABS_API_KEY="): return l.split("=",1)[1].strip().strip('"')
def frases(docx):
    x=zipfile.ZipFile(docx).read("word/document.xml").decode()
    ps=[''.join(re.findall(r'<w:t[^>]*>(.*?)</w:t>',p)) for p in re.findall(r'<w:p[ >].*?</w:p>',x,flags=re.S)]
    ps=[p.replace("&amp;","&").replace("&gt;",">") for p in ps if p.strip()]
    i=ps.index("GUION")+1; j=ps.index("GUION PARA ELEVENLABS")
    return ps[i:j]
def norm(s):
    s=unicodedata.normalize("NFD",s.lower()); s=''.join(c for c in s if unicodedata.category(c)!="Mn")
    return re.findall(r"[a-z0-9]+",s)
def stt(mp4,key):
    wav=tempfile.mktemp(suffix=".mp3"); subprocess.run(["ffmpeg","-v","error","-y","-i",mp4,"-vn","-ac","1","-b:a","64k",wav],check=True)
    b=uuid.uuid4().hex; data=open(wav,"rb").read(); os.remove(wav)
    body=b""
    for k,v in (("model_id","scribe_v1"),("language_code","spa")): body+=f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body+=f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode()+data+f"\r\n--{b}--\r\n".encode()
    r=urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text",body,{"xi-api-key":key,"Content-Type":f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(r,timeout=300))["text"]
if __name__=="__main__":
    carpeta,docx=sys.argv[1],sys.argv[2]; salida=sys.argv[3] if len(sys.argv)>3 else "transcripciones.json"
    key=clave(); F=frases(docx); res={}
    for f in sorted(glob.glob(os.path.join(carpeta,"*.mp4"))):
        n=os.path.basename(f); t=stt(f,key); res[n]=t; print(n,"->",t,flush=True)
    json.dump({"frases":F,"clips":res},open(salida,"w",encoding="utf8"),ensure_ascii=False,indent=1)
