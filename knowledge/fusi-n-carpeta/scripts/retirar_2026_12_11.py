#!/usr/bin/env python3
"""Retirada controlada 2026-12-11 (aprobada por Lázaro López Paz: «Realizalo todo y qué quedé perfecto»).
Mueve de data/train.jsonl y data/val.jsonl a data/retirados.jsonl (par completo + motivo + fecha_retirada):
 a) licencia_restrictiva_grupo_c: helioatlas-helio3, quantumsynovia-metalub, glyd-qsense, omni-diagnostico-medico
 b) duplicado_o_plantilla_redundante: casi duplicados intra-split (Jaccard >= 0.85) que quedan tras (a),
    conservando la versión canónica (fuente vigente en el repo) y retirando plantillas vacías «Texto extraído automáticamente».
NUNCA toca data/test.jsonl (congelado por prerregistro; aborta si su sha256 cambia). Idempotente.
Autor: Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de IA. Licencia MIT."""
import hashlib, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import merge_pares as m

DATA = m.DATA; FECHA = "2026-12-11"
GRUPO_C = ("helioatlas-helio3", "quantumsynovia-metalub", "glyd-qsense", "omni-diagnostico-medico")
DECISION = "Lázaro López Paz 2026-12-11 («Realizalo todo y qué quedé perfecto»)"

def proyecto(src): p = src.split("/"); return p[1] if len(p) > 1 and p[0] == "knowledge" else ""

def canon_score(src):
    """Mayor = más canónica: existe en el repo, no es copia, no está bajo drive/, no es plantilla."""
    return (m.resolve_fuente(src) is not None, "Copia_de_" not in src, "/drive/" not in src, -len(src))

def es_plantilla(r):
    try: o = json.loads(r["response"])
    except Exception: return False
    return str(o.get("objetivo", "")).startswith("Texto extraído automáticamente") and "Proyecto_numero_" in r["source"]

def main():
    m.check_test()
    ret = m.load("retirados"); ya = {x.get("id_origen") for x in ret} | {(x.get("par") or {}).get("id") for x in ret}
    nuevos, resumen = [], {}
    for sp in ("train", "val"):
        rows = m.load(sp); keep = []; out = []
        for i, r in enumerate(rows, 1):
            if proyecto(r["source"]) in GRUPO_C:
                out.append((i, r, {"motivo": "licencia_restrictiva_grupo_c",
                                   "decision": DECISION + ": obra con licencia restrictiva (" + proyecto(r["source"]) + ") fuera de un dataset CC BY 4.0"}))
            else: keep.append((i, r))
        # (b) casi duplicados intra-split sobre lo que queda
        sh = {r["id"]: m.shingles(r["instruction"], r["response"]) for _, r in keep}
        drop = {}
        for a in range(len(keep)):
            for b in range(a + 1, len(keep)):
                ra, rb = keep[a][1], keep[b][1]
                A, B = sh[ra["id"]], sh[rb["id"]]
                if min(len(A), len(B)) / max(len(A), len(B)) < m.NEAR_DUP: continue
                j = m.jaccard(A, B)
                if j < m.NEAR_DUP: continue
                if es_plantilla(ra) and es_plantilla(rb):
                    for x, y in ((ra, rb), (rb, ra)):
                        drop.setdefault(x["id"], {"motivo": "duplicado_o_plantilla_redundante", "id_coincidente": y["id"], "jaccard": round(j, 4),
                            "decision": DECISION + ": plantilla vacía de extracción automática (sin contenido técnico, solo enlace de Drive); el documento conserva sus demás pares"})
                else:
                    loser, win = (ra, rb) if canon_score(ra["source"]) < canon_score(rb["source"]) else (rb, ra)
                    drop.setdefault(loser["id"], {"motivo": "duplicado_o_plantilla_redundante", "id_coincidente": win["id"], "jaccard": round(j, 4),
                        "decision": DECISION + ": duplicado redundante; se conserva la versión canónica " + win["source"]})
        final = []
        for i, r in keep:
            if r["id"] in drop: out.append((i, r, drop[r["id"]]))
            else: final.append(r)
        for i, r, info in out:
            if r["id"] in ya: continue
            e = {"archivo": f"data/{sp}.jsonl", "linea": i, "motivo": info["motivo"], "id_origen": r["id"]}
            if "id_coincidente" in info: e.update({"id_coincidente": info["id_coincidente"], "split_coincidente": sp, "jaccard": info["jaccard"]})
            e.update({"decision": info["decision"], "fecha_retirada": FECHA, "par": r})
            nuevos.append(e)
        resumen[sp] = {"antes": len(rows), "retirados": len(out), "despues": len(final),
                       "licencia_restrictiva_grupo_c": sum(1 for _, _, x in out if x["motivo"] == "licencia_restrictiva_grupo_c"),
                       "duplicado_o_plantilla_redundante": sum(1 for _, _, x in out if x["motivo"] == "duplicado_o_plantilla_redundante")}
        (DATA / f"{sp}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in final))
    with open(DATA / "retirados.jsonl", "a") as fh:
        fh.write("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in nuevos))
    m.check_test()
    print(json.dumps({"resumen": resumen, "retirados_nuevos": len(nuevos)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
