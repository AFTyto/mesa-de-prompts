---
name: regla-artefactos-pantalla-completa
description: Todo artefacto con imagenes o videos lleva boton de pantalla completa en cada uno; y los videos/imagenes se suben SIN comprimir (originales, tal cual salieron)
metadata:
  node_type: memory
  type: feedback
  originSessionId: 071bfcbf-813f-4e1d-9977-936cf2ff989f
  modified: 2026-11-19T15:10:18.835Z
---

Todo artefacto que muestre imagenes o videos debe llevar, en cada uno, un boton para verlo a pantalla completa (requestFullscreen con fallback tolerante).

**Why:** Anton revisa a ojo calidad y detalle (escalado, texto del paquete, miradas) y necesita ver cada pieza grande. Si el material es local, no se recomprime ni se baja de calidad para meterlo en el artefacto (en las pruebas de escalado: 1080 sin tocar).

**How to apply:** en artefactos nuevos, boton "Pantalla completa" bajo cada imagen/video. Los artefactos ya publicados de V561 (imagenes y clips) no lo tienen: anadirlo a las plantillas `template.html` y `template_clips.html` si Anton lo pide (las plantillas de skills las edita Lino; proponerlo). Relacionado: [[regla-no-reescalar-paquetes-1080]].


**Sin compresion (regla del 19 nov 2026):** los videos del artefacto son los originales (stream copy), no recodificados a 360 px; asi la pantalla completa se ve en HD. Limite del artefacto: 15 MB por fichero; si una toma lo supera, avisar a Anton. `construir_artefacto_clips.py` ya copia la toma tal cual y corta la referencia a su resolucion nativa (crf 14).
