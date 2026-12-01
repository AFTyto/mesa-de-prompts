r"""Mesa de prompts - VERIFICA que esta PC tiene todo lo necesario para usar la mesa y el sistema local de analisis. No instala ni descarga nada; dice que hay, que falta y como arreglarlo.
Nunca imprime el valor de una clave: solo si esta definida.

Uso:  python <repo>\herramientas\artefactos\mesa_de_prompts\verificar_instalacion.py [--proyecto trabajo\videos\V565]
Sale con codigo 0 si no falta nada OBLIGATORIO. Ver docs/05_INSTALAR_EN_OTRA_PC.md."""
import importlib
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[3]
HERR = REPO / "trabajo" / "_tools"
MODELOS = [  # (ruta relativa a trabajo/_tools, bytes esperados aprox., que es)
    ("modelos/qwen3vl-8b/Qwen3VL-8B-Instruct-Q4_K_M.gguf", 5027784800, "Qwen3-VL 8B Q4_K_M (segunda opinión, modo rápido)"),
    ("modelos/qwen3vl-8b/mmproj-Qwen3VL-8B-Instruct-F16.gguf", 1159029824, "mmproj del 8B"),
    ("modelos/qwen3vl-32b/Qwen3VL-32B-Instruct-Q4_K_M.gguf", 19762150432, "Qwen3-VL 32B Q4_K_M (modelo principal; 24 GB de VRAM)"),
    ("modelos/qwen3vl-32b/mmproj-Qwen3VL-32B-Instruct-F16.gguf", 1196795040, "mmproj del 32B"),
    ("modelos/whisper/large-v3-turbo.pt", 1617941637, "Whisper large-v3-turbo (transcripción local)"),
]
estado = {"ok": 0, "falta": 0, "opcional": 0}


def ok(m):
    estado["ok"] += 1
    print(f"  [OK]        {m}")


def falta(m, ayuda):
    estado["falta"] += 1
    print(f"  [FALTA]     {m}\n              -> {ayuda}")


def opc(m, ayuda):
    estado["opcional"] += 1
    print(f"  [OPCIONAL]  {m}\n              -> {ayuda}")


def var_definida(nombre):
    if os.environ.get(nombre):
        return True
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return bool(winreg.QueryValueEx(k, nombre)[0])
    except Exception:
        return False


print(f"Repo: {REPO}\n")
print("PYTHON Y PAQUETES")
if sys.version_info >= (3, 10):
    ok(f"Python {sys.version.split()[0]}")
else:
    falta(f"Python {sys.version.split()[0]}", "hace falta Python 3.10 o superior")
for mod, pip, obligatorio in (("PIL", "pillow", True), ("cv2", "opencv-python", True), ("numpy", "numpy", True), ("scipy", "scipy", False), ("skimage", "scikit-image", False),
                              ("soundfile", "soundfile", False), ("requests", "requests", False), ("whisper", "openai-whisper", True)):
    try:
        importlib.import_module(mod)
        ok(f"paquete {pip}")
    except Exception:
        (falta if obligatorio else opc)(f"paquete {pip}", f"pip install {pip}   (o pip install -r requirements_mesa.txt)")

print("\nPROGRAMAS")
for exe in ("ffmpeg", "ffprobe"):
    (ok if shutil.which(exe) else falta)(*( [f"{exe} en el PATH"] if shutil.which(exe) else [f"{exe} no está en el PATH", "instalar ffmpeg 7.x (gyan.dev en Windows) y añadirlo al PATH"]))
try:
    g = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], capture_output=True, text=True, timeout=15).stdout.strip()
    ok(f"GPU NVIDIA: {g}") if g else opc("GPU NVIDIA", "sin GPU NVIDIA el sistema local con Qwen3-VL no es práctico; la mesa y la generación por API sí funcionan")
except Exception:
    opc("GPU NVIDIA (nvidia-smi)", "sin GPU NVIDIA el sistema local con Qwen3-VL no es práctico; la mesa y la generación por API sí funcionan")

print("\nREPO Y MESA")
for ruta, que in ((REPO / ".claude/skills/drama-ad-machine/scripts/gemini_run.py", "motor de imágenes y Omni (skill drama-ad-machine, está en git: clona el repo creative)"),
                  (REPO / ".claude/skills/drama-ad-machine/scripts/qc.py", "QC de voz de la skill"),
                  (REPO / "herramientas/artefactos/mesa_de_prompts/servidor_local.py", "servidor de la mesa (viene en el paquete de herramientas)"),
                  (REPO / "herramientas/artefactos/mesa_de_prompts/index_local.html", "la página de la mesa")):
    ok(que) if ruta.exists() else falta(f"{ruta.relative_to(REPO)}", f"{que}: copiar desde el paquete de herramientas o clonar el repo")
try:
    s = socket.socket()
    s.settimeout(1)
    libre = s.connect_ex(("127.0.0.1", 8765)) != 0
    s.close()
    ok("puerto 8765 libre (la mesa no está arrancada)") if libre else ok("puerto 8765 en uso: la mesa ya está arrancada")
except Exception:
    pass

print("\nCLAVES (solo se comprueba que existan; nunca se imprimen)")
env = REPO / ".env"
tiene_gemini = False
if env.exists():
    for linea in env.read_text(encoding="utf-8", errors="ignore").splitlines():
        if linea.startswith("GEMINI_API_KEY=") and linea.split("=", 1)[1].strip():
            tiene_gemini = True
tiene_gemini = tiene_gemini or var_definida("GEMINI_API_KEY")
ok("GEMINI_API_KEY definida") if tiene_gemini else falta("GEMINI_API_KEY", "ponerla en .env (raíz del repo) o como variable de usuario; ver .env.example")
for v, para in (("ELEVENLABS_API_KEY", "transcripciones (STT), QC de voz y voice changer"), ("MAGNIFIC_API_KEY", "Seedance 2.5 Pro")):
    ok(f"{v} definida") if var_definida(v) else opc(f"{v}", f"para {para}: setx {v} \"<clave>\" (variable de usuario; nunca en el chat ni en ficheros)")

print("\nSISTEMA LOCAL DE ANÁLISIS (llama.cpp + modelos)")
srv = HERR / "llama.cpp" / "llama-server.exe"
ok("llama.cpp (llama-server.exe) en trabajo/_tools/llama.cpp") if srv.exists() else opc("llama.cpp", "descargar la build de Windows con CUDA de github.com/ggml-org/llama.cpp (releases) a trabajo/_tools/llama.cpp")
for rel, tam, que in MODELOS:
    p = HERR / rel
    if p.exists() and abs(p.stat().st_size - tam) < tam * 0.02:
        ok(que)
    elif p.exists():
        opc(f"{que}: tamaño distinto del esperado ({p.stat().st_size} B)", "comprobar que la descarga terminó (curl -C - reanuda)")
    else:
        opc(que, f"falta trabajo/_tools/{rel} (ver docs/05_INSTALAR_EN_OTRA_PC.md, sección de descargas)")

print("\nCOMFYUI (solo para escalar a 1080 y para mirada)")
api = os.environ.get("COMFY_API", "http://127.0.0.1:8188")
try:
    urllib.request.urlopen(api + "/system_stats", timeout=3).read()
    ok(f"ComfyUI responde en {api}")
except Exception:
    opc(f"ComfyUI no responde en {api}", "ábrelo antes de aprobar clips de 360p (escalado Nomos); modelo 2xNomosUni_span_multijpg_ldl.safetensors en models/upscale_models")

print(f"\nRESUMEN: {estado['ok']} bien, {estado['falta']} OBLIGATORIOS que faltan, {estado['opcional']} opcionales sin instalar")
sys.exit(1 if estado["falta"] else 0)
