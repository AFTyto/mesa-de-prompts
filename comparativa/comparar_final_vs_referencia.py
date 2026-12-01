#!/usr/bin/env python3
"""Comparativa side by side POR CLIP del video final (derecha) contra la referencia/original (izquierda), alineada por tiempo con DTW aunque un lado vaya mas rapido o lento.
Adaptacion local (Windows) de .claude/skills/comparativa-side-by-side/compare.py (el skill no se toca): rutas por JSON, fuente de Windows, sin pod.
uso (desde la raiz del repo): python herramientas/comparativa/comparar_final_vs_referencia.py <config.json>
config.json = {"V": "V561", "ref": "<ruta del original>", "fin": "<ruta del final>", "out": "<carpeta de salida>", "LL": "ORIGINAL", "LR": "FINAL", "scene": 0.3}
Salida en <out>: clips/<V>_clipNNN.mp4, <V>_comparacion.mp4 (todos unidos, sin audio), <V>_manifest.json y list.txt.
Cada clip: 1080x1020 a 25 fps (izquierda 540x960 | derecha 540x960 + cabecera de 60 px) con duracion de cada lado y ratio; el lado corto congela su ultimo frame.
El DTW compara miniaturas: donde el contenido es otro (otros actores, otro b-roll) la pareja puede ser dudosa; mira siempre una hoja de contactos antes de afirmar que encaja."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
V, REF, FIN, OUT = cfg["V"], cfg["ref"], cfg["fin"], Path(cfg["out"])
LL, LR = cfg.get("LL", "ORIGINAL"), cfg.get("LR", "FINAL")
SCENE = float(cfg.get("scene", 0.3))
(OUT / "clips").mkdir(parents=True, exist_ok=True)
FONT = "C\\:/Windows/Fonts/arialbd.ttf"
FPS = 8
TW, TH = 24, 42
MINLEN = 0.5


def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode().strip())


def cuts(f):
    r = subprocess.run(["ffmpeg", "-nostdin", "-i", f, "-an", "-vf", f"scale=320:-2,select='gt(scene,{SCENE})',showinfo", "-f", "null", "-"], capture_output=True, text=True)
    ts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    d = dur(f)
    out = [0.0]
    for t in ts:
        if t - out[-1] >= MINLEN and d - t >= MINLEN:
            out.append(t)
    out.append(d)
    return out


def thumbs(f):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", f, "-an", "-vf", f"fps={FPS},scale={TW}:{TH}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8)
    n = len(a) // (TW * TH * 3)
    return a[: n * TW * TH * 3].reshape(n, TH, TW, 3).astype(np.float32) / 255.0


def dtw_map(tr, tf):
    st = 2  # 4 fps
    A = tr[::st].reshape(-1, TH * TW * 3)
    B = tf[::st].reshape(-1, TH * TW * 3)
    A = A - A.mean(1, keepdims=True)
    B = B - B.mean(1, keepdims=True)
    n, m = len(A), len(B)
    C = np.zeros((n, m), np.float32)
    for i in range(n):
        C[i] = np.abs(B - A[i]).mean(1)
    INF = 1e9
    D = np.full((n, m), INF)
    P = np.zeros((n, m), np.int8)
    band = 0.30
    D[0, 0] = C[0, 0]
    for i in range(n):
        lo = max(0, int((i / n - band) * m))
        hi = min(m, int((i / n + band) * m) + 1)
        for j in range(lo, hi):
            if i == 0 and j == 0:
                continue
            best, k = INF, -1
            if i > 0 and j > 0 and D[i - 1, j - 1] + C[i, j] < best:
                best, k = D[i - 1, j - 1] + C[i, j], 0
            if i > 0 and j > 1 and D[i - 1, j - 2] + C[i, j] + C[i, j - 1] < best:
                best, k = D[i - 1, j - 2] + C[i, j] + C[i, j - 1], 1
            if i > 1 and j > 0 and D[i - 2, j - 1] + C[i, j] + C[i - 1, j] < best:
                best, k = D[i - 2, j - 1] + C[i, j] + C[i - 1, j], 2
            D[i, j] = best
            P[i, j] = k
    i, j = n - 1, m - 1
    path = [(i, j)]
    while (i, j) != (0, 0):
        k = P[i, j]
        if k == 0:
            i, j = i - 1, j - 1
        elif k == 1:
            path.append((i, j - 1))
            i, j = i - 1, j - 2
        elif k == 2:
            path.append((i - 1, j))
            i, j = i - 2, j - 1
        else:
            break
        path.append((i, j))
    path = np.array(path[::-1], float) * st / FPS  # (t_ref, t_fin)
    tr_, tf_ = path[:, 0], path[:, 1]

    def mk(x, y):
        ux = np.unique(x)
        uy = np.array([y[x == u].mean() for u in ux])
        uy = np.maximum.accumulate(uy)
        return lambda t: np.interp(t, ux, uy)

    return mk(tf_, tr_), mk(tr_, tf_)  # fin->ref , ref->fin


def plan(cr, cf, f2r, r2f, dF):
    bs = set(cf)
    for c in cr:
        bs.add(float(r2f(c)))
    bs = sorted(t for t in bs if 0 <= t <= dF)
    out = [0.0]
    for t in bs:
        if t - out[-1] >= MINLEN:
            out.append(t)
    if dF - out[-1] < MINLEN and len(out) > 1:
        out[-1] = dF
    else:
        out.append(dF)
    return [(float(f2r(a)), float(f2r(b)), a, b) for a, b in zip(out[:-1], out[1:])]


def txt(s):
    return s.replace(":", r"\:").replace("'", "")


def render(k, tot, rs, re_, fs, fe):
    dr_, df_ = re_ - rs, fe - fs
    d = max(dr_, df_, 0.2)
    ratio = (df_ / dr_) if dr_ and df_ else 0
    lab = f"{V}  clip {k}/{tot}   {LL} {dr_:.2f}s   {LR} {df_:.2f}s" + (f"   x{ratio:.2f}" if ratio else "   SIN PAR")
    side = lambda ix, tag: f"[{ix}:v]fps=25,scale=540:960:force_original_aspect_ratio=decrease,pad=540:960:(ow-iw)/2:(oh-ih)/2,setsar=1,tpad=stop_mode=clone:stop_duration={d:.3f}[{tag}]"
    fc = (f"{side(0, 'a')};{side(1, 'b')};[a][b]hstack,pad=1080:1020:0:60:black,"
          f"drawtext=fontfile='{FONT}':text='{txt(lab)}':fontcolor=white:fontsize=26:x=(w-text_w)/2:y=15,"
          f"drawtext=fontfile='{FONT}':text='{LL}':fontcolor=yellow:fontsize=22:x=10:y=1000,"
          f"drawtext=fontfile='{FONT}':text='{LR}':fontcolor=cyan:fontsize=22:x=550:y=1000[o]")
    out = OUT / "clips" / f"{V}_clip{k:03d}.mp4"
    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", f"{rs:.3f}", "-t", f"{max(dr_, 0.05):.3f}", "-i", REF, "-ss", f"{fs:.3f}", "-t", f"{max(df_, 0.05):.3f}", "-i", FIN,
           "-filter_complex", fc, "-map", "[o]", "-t", f"{d:.3f}", "-r", "25", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-an", str(out)]
    row = dict(clip=k, ref=[rs, re_], fin=[fs, fe], ref_dur=dr_, fin_dur=df_, ratio=ratio, file=out.name)
    if out.exists() and out.stat().st_size > 0:  # reanudar: clip ya terminado (se escribe a .tmp y se renombra al acabar)
        return row
    tmp = out.with_name(out.stem + ".tmp.mp4")
    cmd[-1] = str(tmp)
    for intento in (1, 2):  # un ffmpeg colgado no bloquea la tanda: timeout y un reintento
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            print("TIMEOUT clip", k, "intento", intento, flush=True)
            continue
        if r.returncode:
            print("FALLO clip", k, r.stderr[-300:], flush=True)
            return None
        tmp.replace(out)
        return row
    return None


cr, cf = cuts(REF), cuts(FIN)
print(V, "ref", round(cr[-1], 1), "s,", len(cr) - 1, "cortes | final", round(cf[-1], 1), "s,", len(cf) - 1, "cortes", flush=True)
tr, tf = thumbs(REF), thumbs(FIN)
f2r, r2f = dtw_map(tr, tf)
segs = plan(cr, cf, f2r, r2f, cf[-1])
print("clips a renderizar:", len(segs), flush=True)
rows = []
for k, (rs, re_, fs, fe) in enumerate(segs, 1):
    r = render(k, len(segs), rs, re_, fs, fe)
    if r:
        rows.append(r)
    if k % 20 == 0:
        print("  clip", k, "/", len(segs), flush=True)
(OUT / f"{V}_manifest.json").write_text(json.dumps(dict(video=V, ref_cuts=cr, fin_cuts=cf, clips=rows), indent=1), encoding="utf-8")
(OUT / "list.txt").write_text("".join(f"file 'clips/{r['file']}'\n" for r in rows), encoding="utf-8")
subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(OUT / "list.txt"), "-c", "copy", str(OUT / f"{V}_comparacion.mp4")], check=True)
print(V, "OK", len(rows), "clips", flush=True)
