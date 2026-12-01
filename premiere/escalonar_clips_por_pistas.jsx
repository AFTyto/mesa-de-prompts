#target premiere
/*
escalonar_clips_por_pistas.jsx — Deja cada clip de la secuencia ACTIVA de Premiere en su propia pista,
escalón: cada clip se mueve a una pista nueva distinta, SIN tocar su segundo de inicio. Así todos los
clips quedan uno por pista y se puede usar «Coincidencia automática de pistas» (Auto Match Tracks)
seleccionándolos todos de una vez.

Qué hace, en orden:
 1. Desvincula todos los clips vinculados (vídeo+audio van juntos) para poder separar vídeo y audio.
 2. Cuenta los clips de vídeo y de audio de la secuencia.
 3. Crea al final tantas pistas nuevas de vídeo como clips de vídeo haya, y de audio como clips de audio.
 4. Mueve cada clip de vídeo a su propia pista V nueva y cada clip de audio a su propia pista A nueva,
    conservando su posición exacta en el tiempo.
 5. Las pistas originales quedan vacías (se pueden borrar a mano desde el encabezado de pista si molestan).

Uso: en Premiere, con la secuencia abierta y activa: Archivo > Guiones > Ejecutar archivo de guion...
Salida: resumen por pantalla. No recorta, no mueve el tiempo ni toca el contenido de los clips: solo cambia de pista.
Prueba recomendada: Archivo > Guardar antes de lanzarlo (o trabajar sobre una copia de la secuencia).
*/
(function () {
    var seq = app.project.activeSequence;
    if (!seq) { alert("No hay ninguna secuencia abierta y activa en Premiere."); return; }

    var vT = seq.videoTracks, aT = seq.audioTracks;
    var t, i, clip, startSec, intentos;
    var avisos = [];

    // 1) Desvincular todo: vídeo y audio se mueven por separado
    for (t = 0; t < vT.numTracks; t++) {
        for (i = 0; i < vT[t].clips.numItems; i++) {
            try { vT[t].clips[i].setLinked(false); } catch (e) {}
        }
    }
    for (t = 0; t < aT.numTracks; t++) {
        for (i = 0; i < aT[t].clips.numItems; i++) {
            try { aT[t].clips[i].setLinked(false); } catch (e) {}
        }
    }

    // 2) Contar clips
    var nV = 0, nA = 0;
    for (t = 0; t < vT.numTracks; t++) nV += vT[t].clips.numItems;
    for (t = 0; t < aT.numTracks; t++) nA += aT[t].clips.numItems;
    if (nV === 0 && nA === 0) { alert("La secuencia activa no tiene clips."); return; }

    // 3) Crear las pistas nuevas que hagan falta, al final de la pila
    var vBase = vT.numTracks, aBase = aT.numTracks;
    if (nV > 0 && !seq.insertVideoTrack(vBase - 1, nV)) { alert("No se pudieron crear pistas de vídeo nuevas."); return; }
    if (nA > 0 && !seq.insertAudioTrack(aBase - 1, nA)) { alert("No se pudieron crear pistas de audio nuevas."); return; }

    // 4) Mover cada clip a su propia pista nueva, sin cambiar su inicio
    var movV = 0, movA = 0, fallidos = 0;
    var nextV = vBase, nextA = aBase;

    for (t = 0; t < vBase; t++) {
        if (!vT[t].isAvailable) { avisos.push("Pista V" + (t + 1) + " bloqueada: se salta."); continue; }
        intentos = vT[t].clips.numItems + 1; // guarda contra bucles infinitos
        while (vT[t].clips.numItems > 0 && intentos-- > 0) {
            clip = vT[t].clips[0];
            startSec = clip.start.seconds;
            if (clip.moveSequenceItem(startSec, nextV)) { movV++; nextV++; }
            else {
                fallidos++;
                avisos.push("No se pudo mover un clip de V" + (t + 1) + " (¿transición pegada a un clip o pista bloqueada?).");
                break;
            }
        }
    }

    for (t = 0; t < aBase; t++) {
        if (!aT[t].isAvailable) { avisos.push("Pista A" + (t + 1) + " bloqueada: se salta."); continue; }
        intentos = aT[t].clips.numItems + 1;
        while (aT[t].clips.numItems > 0 && intentos-- > 0) {
            clip = aT[t].clips[0];
            startSec = clip.start.seconds;
            if (clip.moveSequenceItem(startSec, nextA)) { movA++; nextA++; }
            else {
                fallidos++;
                avisos.push("No se pudo mover un clip de A" + (t + 1) + ".");
                break;
            }
        }
    }

    var msg = "Escalonado: " + movV + " clips de vídeo en V" + (vBase + 1) + "–V" + (nextV - 1) +
              " y " + movA + " clips de audio en A" + (aBase + 1) + "–A" + (nextA - 1) +
              ", cada uno en su propia pista y en su mismo segundo. Las pistas originales quedan vacías." +
              (fallidos ? " Sin mover: " + fallidos + "." : "");
    if (avisos.length) msg += "\n\n" + avisos.join("\n");
    alert(msg);
})();
