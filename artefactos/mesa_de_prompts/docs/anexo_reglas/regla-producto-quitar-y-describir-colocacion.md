---
name: regla-producto-quitar-y-describir-colocacion
description: "REGLA aprobada por Anton (V648, 26 nov): cuando fallan los packs en un fotograma, eliminar TODOS los paquetes y describir dónde va cada uno, a tamaño real único; 18 EN 1 y SOFTGEL legibles en el plano principal"
metadata:
  node_type: memory
  type: feedback
  originSessionId: add3d369-f913-48e1-bd38-17a144404f1d
  modified: 2026-11-26T16:38:00.639Z
---

Método de Anton (V648, 26 nov 2026) para sustituir producto en un fotograma: **1)** quitar con una edición todos los envases del original (mesa/mano vacías, misma luz); **2)** sobre esa imagen limpia, pasar el packshot (`trabajo/videos/V565/ENV/paquete_selvia.png`) y **describir dónde va cada pack** (a la izquierda de la mano, grupo de tres a la derecha, el delantero sin nada que tape el texto...). Funcionó a la segunda (la sustitución directa de botella por pack falló).

**Reglas:** el producto tiene un solo tamaño real (~13 x 20 cm, alto como su mano): nunca un pack pequeño; en mano, el pack NO cabe en la palma, la mano agarra solo el tercio inferior. En el plano principal deben leerse **18 EN 1** y **SOFTGEL**; el texto pequeño no importa. Se pide en el prompt el texto exacto del pack. Evitar «marca de agua» en prompts (el filtro de Gemini bloquea).

**Escala (V648, 26 nov, corregido por Anton):** el pack real es ~15 x 25 cm (casi una botella de litro; ancho ~1,7 palmas, alto ~1,4 manos); en mano ocupa 55-65 % del cuadro. Pasar siempre como refs de escala `trabajo/videos/V650/TOMAS/MX/T04_mx_v3.png` y `trabajo/EMPAQUE_NUEVO/Packagae-etiquete.jpg`. Con 13x20 cm y 35-45 % del cuadro salía «de gomitas». En mesas/cajas: packs en fila SIN solaparse, cada uno entero, y la caja a escala (~45 cm).
**Mujeres mexicanas:** el prompt de texto «mujer mexicana» no cambia a la persona; generar antes una cara por mujer (retrato, rasgos mestizos explícitos) y hacer el swap con esa cara como segunda referencia. Si la mujer sale «pegada» (sticker, T11), no encadenar ediciones: un solo paso desde el fotograma ORIGINAL (swap + paquete + cápsula a la vez, cara como ref 2); salió integrada.

**Why:** Anton corrigió T04/T19 de V648 (textos de 18 EN 1 y SOFTGEL fallaban; pack chico en la mano). **How to apply:** cualquier toma con paquete. Ver [[regla-paquete-en-mano-escala-y-enfoque]], [[referencia-empaque-selvia]].
