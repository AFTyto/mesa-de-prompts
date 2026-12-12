r"""Mesa de prompts - lista los PEDIDOS que Anton dejo a Claude con los botones «Pedir a Claude» de las tarjetas de video.
Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\artefactos\mesa_de_prompts\pedidos.py
Imprime una linea por tarjeta con pedido_motor (seedance | omni), su duracion, ruta, estado del prompt y si ya tiene clip. Quien genera es Claude, a mano:
  seedance -> generar_seedance.py <id>      omni -> generar_tomas.py --ids <id>   (luego se vacia pedido_motor de la tarjeta)"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import json
import pathlib

for p in sorted((pathlib.Path(".") / "_mesa_local" / "items").glob("V_*.json"), key=lambda x: int("".join(c for c in x.stem if c.isdigit()) or 0)):
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("pedido_motor"):
        clips = [r for r in d.get("resultados", []) if str(r.get("path", "")).endswith(".mp4")]
        print(f"{p.stem}\t{d['pedido_motor']}\t{d.get('duracion')} s\tprompt {d.get('estado')}\t{len(clips)} clip(s)")
