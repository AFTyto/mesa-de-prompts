"""Aisla la MUSICA del audio de un video de referencia: quita voces y efectos (SFX).
uso (desde la raiz del repo, con el entorno de demucs): trabajo/_tools/venv_demucs/Scripts/python.exe herramientas/audio/separar_musica.py <video_o_audio> <carpeta_salida> [--margen=4]
Entorno: se crea con herramientas/audio/instalar_demucs.ps1 (demucs, librosa, soundfile, torch; aparte del Python del sistema y del de ComfyUI).
Pasos: 1) extrae el audio a wav 44,1 kHz estereo; 2) demucs htdemucs (API, sin torchaudio) separa voces / resto;
3) del resto (musica + efectos) se queda la parte armonica con librosa HPSS (margen percusivo --margen, por defecto 4): golpes, pasos, cubiertos y chasquidos van fuera.
Salida en <carpeta_salida>: audio.wav, vocals.wav, no_vocals.wav (musica + efectos), musica.wav (solo musica) y efectos.wav (lo que se quito del resto, para revisar).
Limite: la separacion no es perfecta. Un efecto tonal o una risa pueden quedar en la musica, y las notas percusivas de la musica (bombo, palmas) pueden irse a efectos."""
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
from demucs.apply import apply_model
from demucs.pretrained import get_model

src, out = Path(sys.argv[1]), Path(sys.argv[2])
margen = float(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--margen=")), 4))
out.mkdir(parents=True, exist_ok=True)
audio = out / "audio.wav"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", str(audio)], check=True)

model = get_model("htdemucs")
model.eval()
y, sr = sf.read(str(audio), always_2d=True)
wav = torch.from_numpy(y.T.astype(np.float32))
ref = wav.mean(0)
wav = (wav - ref.mean()) / (ref.std() + 1e-8)
dev = "cuda" if torch.cuda.is_available() else "cpu"
print("demucs en", dev, flush=True)
with torch.no_grad():
    fuentes = apply_model(model, wav[None], device=dev, split=True, overlap=0.25, progress=True)[0]
fuentes = fuentes * (ref.std() + 1e-8) + ref.mean()
voc = fuentes[model.sources.index("vocals")]
resto = fuentes.sum(0) - voc
sf.write(str(out / "vocals.wav"), voc.cpu().numpy().T, sr, subtype="PCM_16")
sf.write(str(out / "no_vocals.wav"), resto.cpu().numpy().T, sr, subtype="PCM_16")

y2 = resto.cpu().numpy().T
mus = np.zeros_like(y2)
for c in range(y2.shape[1]):
    h, _ = librosa.effects.hpss(y2[:, c].astype(np.float32), margin=(1.0, margen))
    mus[:, c] = h
sf.write(str(out / "musica.wav"), mus, sr, subtype="PCM_16")
sf.write(str(out / "efectos.wav"), y2 - mus, sr, subtype="PCM_16")
rms = lambda a: 20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-9)
print(f"FIN dur {len(y2) / sr:.1f}s | nivel no_vocals {rms(y2):.1f} dB | musica {rms(mus):.1f} dB | efectos {rms(y2 - mus):.1f} dB")
