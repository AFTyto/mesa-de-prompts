# Prompt de arranque: reemplazar producto o ingrediente en un video EDITS (copia 1:1)

Pegar en un chat nuevo, cambiando `VNUM` (p. ej. V740). Salió de V739; recoge lo que se corrigió por el camino.

---

HACEMOS EL VIDEO VNUM. Es una COPIA 1:1: solo se reemplaza lo que muestra algo que Selvia no ofrece. No sugieras ni cambies nada más, y no toques clips que no hagan falta.

DÓNDE
- Carpeta de trabajo: `I:\Project Brand Builders\EDITS\VNUM` (NO `trabajo/`, NO se ejecuta la Mesa).
- La secuencia de Premiere `VNUM_ES_ANTON` tiene los cortes finales: es la fuente de verdad de los cortes (Premiere MCP: `list_sequences` sin `expected_cep_target`).
- Base: `02_BASE\VNUM_ES_base.mp4`. Guion: `00_BRIEF\Guion - VNUM.docx` (sección GUION).

PASOS (síguelos tal cual; no copies el flujo de otro vídeo sin preguntarme)
1. Identifica los cortes que muestran producto de la competencia (bolsa, frasco, marca).
2. Identifica los cortes con un ingrediente que Selvia no lleva. Selvia lleva ajenjo, nuez negra, clavo, semilla de calabaza y orégano. Lo demás se sustituye (p. ej. comino negro por semilla de calabaza). Lo que no es producto ni ingrediente (billetes, medalla de garantía) se queda como está. Dame la lista (corte, tiempos, qué muestra, qué se cambia) y espera mi OK.
3. IMÁGENES primero. No generes ningún vídeo hasta que yo apruebe las imágenes.
   - Una sola imagen por corte (la de inicio o el fotograma más representativo). Nada de inicio-fin.
   - Todo con Nano Banana 2.1 (`gemini-nano-banana-2.1`), sin excepción. Prohibido pegar o componer: se ve como un sticker.
   - Método: guía de tamaño (rectángulo magenta sobre la huella de la bolsa original, como imagen 3) + packshot de Selvia (`trabajo/videos/V565/ENV/paquete_selvia.png`) + bloque de texto del paquete. Gemini escribe el prompt y critica, y se mide el tamaño de la bolsa nueva contra la original (tolerancia 20 %). El NB ignora las medidas escritas en el prompt; la guía visual sí funciona. Scripts: `herramientas/_archivo/V739/bucle_integracion.py` y `lanzar_bucle.py`.
   - Misma escala, enfoque, luz, grano y sombra de contacto que el original. Si en el original la bolsa se ve de canto o tapada por la mano, la nueva igual. La cara y la escena no cambian.
   - Enséñame hojas original | nuevo a tamaño legible (no miniaturas) y espera mi aprobación.
4. ANIMAR, solo tras aprobar. Omni 1.2 Flash, 720p, 3 s, una imagen por corte, prompt corto con el movimiento del original. Incluye: el paquete mantiene tamaño, forma y texto; no cae nada ni aparece nada nuevo. Dime el coste antes (≈ 0,07 USD/s) y reporta el real. Revisa tiras de fotogramas de cada clip y avísame de defectos.
5. COLOCAR en Premiere. Copias sin audio (`ffmpeg -an`), importar y `overwrite_clip` en V2 al inicio de cada corte (nunca insert; V1 y el audio no se tocan). Recorta cada clip a la duración exacta del corte y escala 150 (720 a 1080). Si el clip dura más que el corte y hay otro detrás, marca antes in/out del ítem (`set_item_in_out`) para no pisar al siguiente. Lee la estructura tras cada tanda.
6. Si un corte no encaja con lo que dice la voz: usa mi marcador o el cabezal para saber cuál es, busca b-roll en Drive (ASSETS, `conocimiento/broll/library.json`, ruta `G:` con barras de Windows), enséñame candidatos en tira y colócalo cuando yo diga.
7. SUBS. Antes de generarlos, pídeme el JSON/SRT de Premiere (lo dejo en `02_BASE`).
   - El texto es el del guion; la transcripción de Premiere solo da los tiempos.
   - Minúsculas. Cortes por sentido a mano: 3 a 6 palabras, 1 a 6 s, ningún cue acaba en conector, ningún cue de una palabra, cambios clavados en los cortes.
   - Flujo: `subs_karaoke_mov.py` solo para sacar `x_cues.txt` y `x_cortes.txt`, luego `subs_cajas_mov.py` para `VNUM_ES_subs_cajas.mov` (caja blanca; sin cajas rojas salvo que lo pida una referencia).
   - Importa el `.mov` a Premiere SIN colocarlo. Comprueba 4 a 6 fotogramas compuestos.

REGLAS
- Nada de gastar sin decirme el coste antes.
- No toques clips de Premiere: versiones nuevas con nombre nuevo, nunca sobrescribas.
- No hagas commits.
- Herramientas nuevas, al repo en `herramientas/<área>/`; los scripts de un solo lote, en `herramientas/_archivo/VNUM/`, e indexados en `herramientas/INDICE_HERRAMIENTAS.md`.
- Juzga las imágenes y los clips mirándolos a tamaño real contra el original, no por la nota de Gemini.
- Si dudas de algo o te ves repitiendo un flujo de otro vídeo, pregúntame antes.
