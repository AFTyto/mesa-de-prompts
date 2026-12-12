"""Separa un audio en los 4 stems de demucs (vocals, drums, bass, other) y arma mezclas de «musica» para elegir de oido.
uso (desde la raiz del repo, con el python del venv de demucs):
  trabajo/_tools/venv_demucs/Scripts/python.exe herramientas/audio/separar_stems_demucs.py <audio_o_video> <carpeta_salida> [--modelo htdemucs_ft] [--prefijo V569]
Deja en <carpeta_salida>: <prefijo>_stem_vocals/drums/bass/other.wav, y las mezclas
  <prefijo>_musica_A_bass+other.wav            (sin bateria: quita golpes y efectos, pierde la percusion de la propia musica)
  <prefijo>_musica_B_bass+other+drums.wav      (con bateria: conserva el ritmo, pero se cuelan efectos secos)
La mezcla A suele ser la mas limpia. Sin GPU tambien funciona, mas lento. Pesos de demucs: se bajan solos la primera vez."""
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from demucs.apply import apply_model
from demucs.pretrained import get_model

src, out = Path(sys.argv[1]), Path(sys.argv[2])
modelo = next((sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--modelo"), "htdemucs_ft")
pref = next((sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--prefijo"), "audio")
out.mkdir(parents=True, exist_ok=True)
wavin = out / f"{pref}_entrada_44k.wav"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", str(wavin)], check=True)

model = get_model(modelo)
model.eval()
y, sr = sf.read(str(wavin), always_2d=True)
wav = torch.from_numpy(y.T.astype(np.float32))
ref = wav.mean(0)
wav = (wav - ref.mean()) / (ref.std() + 1e-8)
dev = "cuda" if torch.cuda.is_available() else "cpu"
print("demucs", modelo, "en", dev, flush=True)
with torch.no_grad():
    fuentes = apply_model(model, wav[None], device=dev, split=True, overlap=0.25, progress=True)[0]
fuentes = fuentes * (ref.std() + 1e-8) + ref.mean()
st = {n: fuentes[i].cpu().numpy().T for i, n in enumerate(model.sources)}
for n, a in st.items():
    sf.write(str(out / f"{pref}_stem_{n}.wav"), a, sr, subtype="PCM_16")
A = st["bass"] + st["other"]
B = A + st["drums"]
for nombre, m in (("A_bass+other", A), ("B_bass+other+drums", B)):
    pico = np.abs(m).max()
    if pico > 0.98:
        m = m * (0.98 / pico)
    sf.write(str(out / f"{pref}_musica_{nombre}.wav"), m, sr, subtype="PCM_16")
rms = lambda a: 20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-9)
print("FIN", " | ".join(f"{n} {rms(a):.1f} dB" for n, a in st.items()))
