"""Quita tramos de un wav (los cortes que tiene la secuencia respecto al video original) para que la musica quede alineada con el timeline.
uso (con el entorno de demucs): trabajo/_tools/venv_demucs/Scripts/python.exe herramientas/audio/alinear_musica.py <entrada.wav> <salida.wav> --quitar=70-72[,desde-hasta ...]
Los tiempos son del original, en segundos. En cada union se aplica un fundido cruzado corto (20 ms) para que no haga clic.
Imprime tambien el nivel medio por tramos de 20 s del resultado, para ver si la musica es continua."""
import sys

import numpy as np
import soundfile as sf

ent, sal = sys.argv[1], sys.argv[2]
quitar = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--quitar=")), "")
y, sr = sf.read(ent, always_2d=True)
cortes = sorted((float(a), float(b)) for a, b in (t.split("-") for t in quitar.split(",") if t))
trozos, pos = [], 0.0
for a, b in cortes:
    trozos.append(y[int(pos * sr):int(a * sr)])
    pos = b
trozos.append(y[int(pos * sr):])
f = int(0.02 * sr)
res = trozos[0]
for t in trozos[1:]:
    w = np.linspace(0, 1, f)[:, None]
    mezcla = res[-f:] * (1 - w) + t[:f] * w
    res = np.concatenate([res[:-f], mezcla, t[f:]])
sf.write(sal, res, sr, subtype="PCM_16")
rms = lambda a: 20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-9)
print(f"entrada {len(y) / sr:.2f}s -> salida {len(res) / sr:.2f}s")
print(" | ".join(f"{a // 60}:{a % 60:02d} {rms(res[a * sr:(a + 20) * sr]):.0f}dB" for a in range(0, int(len(res) / sr) - 1, 20)))
