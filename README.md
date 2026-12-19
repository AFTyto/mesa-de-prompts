# Mesa de prompts

Una mesa de trabajo local para producir contenido con IA (imágenes, vídeo, voces) **antes del montaje**: todo organizado en un solo sitio, con cada pieza aprobada o corregida a ojo
y sin perder nada, para poder volver atrás cuando el montaje lo pida.

Está pensada para trabajar **junto a Claude**: Claude escribe los prompts, lanza las generaciones y mide lo que se puede medir; tú miras, apruebas y corriges en el navegador.

## Qué es

- Una **página local** (`http://127.0.0.1:8765`, no sube nada a ninguna nube) con una **tarjeta por pieza**: una imagen, una toma de vídeo, una voz, un escenario.
- Cada tarjeta guarda el original a clonar, el prompt en español (editable), las referencias, cada resultado generado y su estado.
- Claude lee los cambios que haces en cada tarjeta y los aplica en la siguiente generación. Puedes revisar todo en el navegador y darle después solo indicaciones generales.
- Es flexible (fases activables, aditivos y criterio propio por proyecto) pero tiene una estructura previsible: siempre sabes cuál es el siguiente paso.

## Cómo se trabaja

1. Claude **siembra las tarjetas** con su prompt y su razonamiento.
2. Tú **apruebas el prompt** (o lo editas).
3. Dices «lanza» y Claude genera. Antes de gastar, te dice el coste estimado; después, el real.
4. Tú **apruebas cada resultado mirándolo**. Una corrección crea una versión nueva; nada se borra.
5. Al aprobar un clip, la mesa lo **escala a 1080** y lo deja listo para montar en `APROBADOS_1080/` (ProRes). Si corriges una toma ya aprobada, la versión vieja pasa a `_retirados/`.

Las fases típicas (un menú, no una escalera): retratos, hojas de personaje, voces, escenarios, producto, tomas con swap de personaje, b-roll, tomas de vídeo, frames finales y voz en off a cámara.

## Qué aporta

- **Criterio para prompts potentes.** `REGLAS_PROMPT_OMNI.md` y las recetas de `docs/anexo_reglas/` recogen cómo se escribe un prompt de escena compleja (acting, miradas, objetos, producto, subtítulos…). Claude las carga siempre y se actualizan con la mesa. Cada editor puede añadir su propio criterio por proyecto sin que se pise al actualizar.
- **Herramientas de calidad** para toda la cadena: mapa de acciones del original, QC de voz contra el guion, color entre planos, escalado, subtítulos por sentido, recodificado para edición, comparativas.
- **Sin potencia local especial.** El escalador usa ONNX Runtime (DirectML: AMD, NVIDIA o Intel; cae a CPU). Los modelos se descargan solos cuando hacen falta.

## Requisitos

Windows 10/11, Python 3.10+, git, ffmpeg 7.x en el PATH, y las claves de las APIs que uses (Gemini obligatoria; ElevenLabs y Magnific recomendadas) en el `.env` de tu repo de trabajo. Nunca van en el chat ni en este repo.

## Instalar

Pega el enlace de este repo a tu Claude y pídele que instale la mesa. Él sigue [`INSTALAR.md`](INSTALAR.md): clona el repo como `herramientas/` dentro de tu repo de trabajo, ejecuta
`python herramientas/mesa.py instalar` y comprueba que todo queda en verde.

## Uso diario

```powershell
python herramientas/mesa.py nuevo V700      # crea un proyecto desde la plantilla
python herramientas/mesa.py abrir V700      # abre la mesa de ese proyecto
python herramientas/mesa.py doctor          # comprueba la instalación
python herramientas/mesa.py actualizar      # trae código, reglas y modelos nuevos
```

La mesa avisa en la cabecera cuando hay una actualización («Nueva actualización vX.Y.Z»). Actualizar no toca los datos de tus proyectos.

## Qué hay en este repo

| Carpeta | Contenido |
|---|---|
| `artefactos/mesa_de_prompts/` | La mesa: servidor, página, scripts, plantilla de proyecto y documentación (`docs/`, empieza por `00_LEEME_PRIMERO.md`) |
| `escalado/escalador_portable/` | Escalador 360p -> 1080p con ONNX |
| `audio/`, `voz/`, `qc/` | Voces, separación de música y de stems (demucs), QC de transcripción contra el guion |
| `color/`, `imagen/`, `comparativa/`, `referencia/` | Color entre planos, integración de producto, comparativas, hojas del original |
| `premiere/`, `video/`, `omni/` | Subtítulos (también karaoke y cajas en .mov con alfa: subs_karaoke_mov.py, subs_cajas_mov.py, subs_original_caja_gris_mov.py, verificar_subs_cortes.py), color entre clips (igualar_color_clip.py, v735_fit_color.py, v735_pp_stats.py, v735_corte_diff.py), QC de voz por STT de tomas generadas (v735_qc_bloques.py; qc_clips_stt.py compara cada clip de habla con las frases de su prompt), placa final con alfa, recodificado para edición, generación de tomas |
| `exr/` | Placas EXR (de Premiere o Photoshop) listas para ComfyUI (relleno con Klein) y comprobación de lo generado |

El índice completo de herramientas, con su uso, está en [`INDICE_HERRAMIENTAS.md`](INDICE_HERRAMIENTAS.md).
