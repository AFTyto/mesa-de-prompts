r"""Convierte el modelo de escalado (.safetensors/.pth de ComfyUI) a ONNX para escalar.py. Solo hace falta una vez.
Uso:  python convertir_modelo.py <modelo.safetensors> [salida.onnx]
Necesita:  pip install torch spandrel onnx   (en un entorno aparte; el escalador en si no lo necesita)
Por defecto escribe modelos/<mismo nombre>.onnx junto a este fichero y comprueba que el ONNX da lo mismo que el original."""
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from spandrel import ModelLoader

src = Path(sys.argv[1])
dst = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent / "modelos" / (src.stem + ".onnx")
dst.parent.mkdir(parents=True, exist_ok=True)
m = ModelLoader().load_from_file(str(src))
print("arquitectura:", m.architecture.name, "factor:", m.scale)
net = m.model.eval().float()
x = torch.rand(1, 3, 360, 640)
torch.onnx.export(net, x, str(dst), input_names=["entrada"], output_names=["salida"],
                  dynamic_axes={"entrada": {2: "h", 3: "w"}, "salida": {2: "H", 3: "W"}}, opset_version=17, dynamo=False)
s = ort.InferenceSession(str(dst), providers=["CPUExecutionProvider"])
xx = torch.rand(1, 3, 180, 320)
with torch.no_grad():
    ref = net(xx).numpy()
print("diferencia maxima con el original:", float(np.abs(s.run(None, {"entrada": xx.numpy()})[0] - ref).max()), "->", dst)
