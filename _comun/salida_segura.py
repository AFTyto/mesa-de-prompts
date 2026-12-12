"""Ruta de salida que nunca sobrescribe (regla de Anton, V729: un clip que ya esta en la secuencia de Premiere se corrompe si se reescribe).
Uso:  from salida_segura import libre ; out = libre("V729_ES_subs_cajas.mov")  # -> V729_ES_subs_cajas.mov, o _v2, _v3... si ya existe
Importable desde cualquier script de herramientas/ (anade _comun al path)."""
import pathlib


def libre(ruta):
    p = pathlib.Path(ruta)
    if not p.exists():
        return p
    n = 2
    while True:
        q = p.with_name(f"{p.stem}_v{n}{p.suffix}")
        if not q.exists():
            print(f"[salida_segura] {p.name} ya existe: se guarda como {q.name} (no se sobrescribe)")
            return q
        n += 1
