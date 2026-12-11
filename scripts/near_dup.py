"""Detector de duplicados exactos y casi-duplicados (TF-IDF de 5-gramas de caracteres, coseno).

Autoría: Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de IA. Licencia MIT.
Evidencia: E3 software (herramienta probada); los hallazgos son E1 (análisis textual), no prueban plagio.

    python scripts/near_dup.py [--threshold 0.85] [--quarantine] [--out reports/near_dup_FECHA]
"""
import argparse, hashlib, json, re, sys, unicodedata, warnings
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "knowledge/fusi-n-carpeta/data"
TEST_SHA = "0937f06c329f1744f22570dab347aca26fa487c771356027b9bdead33e6f8ef5"
EXTRA = [Path("/workspace/p003/pares_lora.jsonl")]


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKC", t).lower()
    return re.sub(r"\s+", " ", t).strip()


def content_key(instruction: str) -> str:
    """Contenido propio de la instrucción, sin plantilla ni metadatos de fuente y sin espacios/puntuación.

    Motivo (fuga b6d4ab22, 2026-10-21): el mismo documento llegó por dos rutas (docs/*.docx.md y
    drive/*.md) con cabecera distinta y espaciado roto de PDF («Lóp ez»); el coseno TF-IDF del par
    completo daba 0.77 < 0.85 y no se detectaba. Aquí se ignoran espacios, puntuación y comentarios.
    """
    t = instruction.split("NOTA:", 1)[1] if "NOTA:" in instruction else instruction
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"^>.*$", " ", t, flags=re.M)  # líneas de cita con metadatos de extracción
    return re.sub(r"[\W_]+", "", norm(t))


def shingles(t: str, k: int = 20) -> set:
    return {t[i:i + k] for i in range(max(1, len(t) - k + 1))} if t else set()


def containment_leaks(items, threshold=0.8, min_len=200):
    """Contención de shingles de 20 caracteres (sin espacios) entre contenido no-test y test."""
    tests = [(it, shingles(it["content"])) for it in items if it["split"] == "test" and len(it["content"]) >= min_len]
    out = []
    for it in items:
        if it["split"] == "test" or len(it["content"]) < min_len:
            continue
        A = shingles(it["content"])
        best = None
        for t, B in tests:
            c = len(A & B) / min(len(A), len(B))
            if c >= threshold and (best is None or c > best[0]):
                best = (c, t)
        if best:
            out.append({"tipo": "contencion", "similitud": round(best[0], 4),
                        **{k: it[k] for k in ("split", "file", "line", "id")},
                        "test_id": best[1]["id"], "test_line": best[1]["line"]})
    return out


def sha(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def load_pairs():
    items = []
    srcs = [("train", DATA / "train.jsonl"), ("val", DATA / "val.jsonl"), ("test", DATA / "test.jsonl")]
    for p in sorted((ROOT / "knowledge").rglob("*.jsonl")):
        if DATA in p.parents:
            continue
        srcs.append(("agente", p))
    srcs += [("p003", p) for p in EXTRA if p.exists()]
    for split, p in srcs:
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "instruction" not in r:
                continue
            txt = norm(f"{r.get('instruction','')} {r.get('response','')}")
            items.append({"split": split, "file": str(p.relative_to(ROOT)) if ROOT in p.parents else str(p),
                          "line": i + 1, "id": str(r.get("id", "")), "text": txt, "sha": sha(txt),
                          "content": content_key(str(r.get("instruction", "")))})
    return items


def motor_similitud() -> str:
    """'sklearn_tfidf' si scikit-learn está disponible; si no, 'fallback_conteos' (coseno de conteos
    de 5-gramas sin TF-IDF sublineal), que puntúa más alto y da casi-duplicados espurios."""
    try:
        import sklearn  # noqa: F401
        return "sklearn_tfidf"
    except (ImportError, OSError):
        return "fallback_conteos"


def cosine_pairs(texts, threshold):
    if len(texts) < 2:
        return []
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        X = TfidfVectorizer(analyzer="char_wb", ngram_range=(5, 5), sublinear_tf=True, min_df=1).fit_transform(texts)
        matrix = cosine_similarity(X, X)
    except (ImportError, OSError):
        warnings.warn("near_dup: scikit-learn no disponible; coseno de conteos sin TF-IDF "
                      "(resultados no comparables, posibles falsos positivos). Usá un Python con scikit-learn.",
                      RuntimeWarning, stacklevel=2)
        from collections import Counter
        vectors = [Counter(text[i:i + 5] for i in range(len(text) - 4)) for text in texts]
        norms = [(sum(v * v for v in vector.values())) ** 0.5 for vector in vectors]
        matrix = []
        for i, left in enumerate(vectors):
            row = []
            for j, right in enumerate(vectors):
                dot = sum(value * right.get(shingle, 0) for shingle, value in left.items())
                denominator = norms[i] * norms[j]
                row.append(dot / denominator if denominator else 0.0)
            matrix.append(row)
    out = []
    step = 500
    for a in range(0, len(texts), step):
        S = matrix[a:a + step] if isinstance(matrix, list) else matrix[a:a + step]
        for r, row in enumerate(S):
            i = a + r
            indices = range(len(row)) if isinstance(row, list) else (row > threshold - 1e-9).nonzero()[0]
            for j in indices:
                value = row[j]
                if value <= threshold - 1e-9:
                    continue
                if j > i:
                    out.append((i, int(j), float(value)))
    return out


def analyse_pairs(items, threshold):
    exact, near = [], []
    by = {}
    for k, it in enumerate(items):
        by.setdefault(it["sha"], []).append(k)
    for h, ks in by.items():
        if len(ks) > 1:
            exact.append({"sha256": h, "items": [{k2: items[k][k2] for k2 in ("split", "file", "line", "id")} for k in ks]})
    for i, j, s in cosine_pairs([it["text"] for it in items], threshold):
        if items[i]["sha"] == items[j]["sha"]:
            continue
        near.append({"similitud": round(s, 4),
                     "a": {k: items[i][k] for k in ("split", "file", "line", "id")},
                     "b": {k: items[j][k] for k in ("split", "file", "line", "id")}})
    return exact, near


def leaks(exact, near, items):
    """Pares de train/val/agente/p003 que coinciden (exacto o >=umbral) con test."""
    out = []
    for e in exact:
        sp = {x["split"] for x in e["items"]}
        if "test" in sp and len(sp) > 1:
            for x in e["items"]:
                if x["split"] != "test":
                    out.append({"tipo": "exacto", "similitud": 1.0, **x})
    for n in near:
        a, b = n["a"], n["b"]
        if (a["split"] == "test") != (b["split"] == "test"):
            other = b if a["split"] == "test" else a
            test = a if a["split"] == "test" else b
            out.append({"tipo": "casi", "similitud": n["similitud"], **other, "test_id": test["id"], "test_line": test["line"]})
    seen = {(o["file"], o["line"]) for o in out}
    out += [c for c in containment_leaks(items) if (c["file"], c["line"]) not in seen]
    return out


def analyse_docs(threshold):
    docs = []
    for p in sorted((ROOT / "knowledge").rglob("*.md")):
        t = norm(p.read_text(encoding="utf-8", errors="ignore"))
        if len(t) >= 200:
            docs.append((str(p.relative_to(ROOT)), t))
    by = {}
    for f, t in docs:
        by.setdefault(sha(t), []).append(f)
    exact = [{"sha256": h, "files": fs} for h, fs in by.items() if len(fs) > 1]
    near = [{"similitud": round(s, 4), "a": docs[i][0], "b": docs[j][0]}
            for i, j, s in cosine_pairs([t for _, t in docs], threshold) if sha(docs[i][1]) != sha(docs[j][1])]
    return len(docs), exact, near


def quarantine(leak_list):
    """Mueve a data/cuarentena_leak.jsonl las copias de train/val que filtran a test. Nunca toca test."""
    targets = {}
    for l in leak_list:
        if l["split"] in ("train", "val"):
            targets.setdefault(l["split"], set()).add(l["line"])
    moved = []
    for split, lines in targets.items():
        p = DATA / f"{split}.jsonl"
        rows = p.read_text(encoding="utf-8").splitlines()
        keep = [r for i, r in enumerate(rows) if i + 1 not in lines]
        q = [r for i, r in enumerate(rows) if i + 1 in lines]
        with (DATA / "cuarentena_leak.jsonl").open("a", encoding="utf-8") as fh:
            for r in q:
                fh.write(json.dumps({"split_origen": split, "motivo": "filtracion_a_test", "par": json.loads(r)}, ensure_ascii=False) + "\n")
        p.write_text("\n".join(keep) + "\n", encoding="utf-8")
        moved.append({"split": split, "movidos": len(q)})
    return moved


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=float, default=0.85)
    ap.add_argument("--quarantine", action="store_true")
    ap.add_argument("--out", default=str(ROOT / f"reports/near_dup_{date.today().isoformat()}"))
    ap.add_argument("--permitir-fallback", action="store_true",
                    help="permite correr sin scikit-learn (resultados no comparables con los informes TF-IDF)")
    a = ap.parse_args(argv)
    motor = motor_similitud()
    if motor != "sklearn_tfidf" and not a.permitir_fallback:
        print("ERROR near_dup: falta scikit-learn; sin él el coseno no usa TF-IDF y da falsos positivos. "
              "Ejecutá con un Python que tenga scikit-learn (p. ej. el .venv de despliegue: ../.venv/bin/python scripts/near_dup.py) o pasá --permitir-fallback.",
              file=sys.stderr)
        return 2
    test_sha = hashlib.sha256((DATA / "test.jsonl").read_bytes()).hexdigest()
    items = load_pairs()
    exact, near = analyse_pairs(items, a.threshold)
    lk = leaks(exact, near, items)
    ndocs, dexact, dnear = analyse_docs(a.threshold)
    within = lambda xs: sum(1 for n in xs if n["a"]["split"] == n["b"]["split"])
    counts = {}
    for it in items:
        counts[it["split"]] = counts.get(it["split"], 0) + 1
    moved = quarantine(lk) if a.quarantine and lk else []
    rep = {
        "meta": {"fecha": date.today().isoformat(), "autor": "Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de IA",
                 "licencia": "CC BY 4.0", "metodo": "sha256 de texto normalizado + coseno TF-IDF char 5-gramas + contención shingles 20 car. sin espacios (contenido vs test, >=0.8)",
                 "umbral": a.threshold, "motor_similitud": motor, "evidencia": "E1_analisis_textual", "herramienta": "scripts/near_dup.py (E3 software)"},
        "test_sha256": test_sha, "test_intacto": test_sha == TEST_SHA,
        "pares_por_split": counts,
        "pares": {"exactos_grupos": len(exact), "casi_total": len(near), "casi_mismo_split": within(near),
                  "casi_entre_splits": len(near) - within(near), "filtraciones_a_test": len(lk)},
        "filtraciones_a_test": lk, "cuarentena": moved,
        "docs": {"analizados": ndocs, "exactos_grupos": len(dexact), "casi": len(dnear)},
        "pares_exactos": exact, "pares_casi": near[:500], "docs_exactos": dexact, "docs_casi": dnear[:500],
    }
    Path(a.out + ".json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    md = [f"# Casi-duplicados y originalidad — {rep['meta']['fecha']}", "",
          f"Autoría: {rep['meta']['autor']}. Licencia CC BY 4.0. Evidencia de los hallazgos: E1 (análisis textual).", "",
          f"- Método: {rep['meta']['metodo']}, umbral {a.threshold}",
          f"- test.jsonl sha256 `{test_sha[:8]}…{test_sha[-5:]}` intacto: {rep['test_intacto']}",
          f"- Pares por fuente: {counts}",
          f"- Pares: grupos exactos {len(exact)}, casi-duplicados {len(near)} (mismo split {within(near)}, entre splits {len(near)-within(near)})",
          f"- **Filtraciones a test: {len(lk)}**; cuarentena: {moved or 'ninguna'}",
          f"- Docs knowledge (*.md ≥200 car.): {ndocs}; grupos exactos {len(dexact)}; casi {len(dnear)}", "",
          "## Filtraciones a test"] + [f"- {l['tipo']} {l['similitud']} {l['file']}:{l['line']}" for l in lk[:100]] + \
         ["", "## Docs casi-duplicados (top 50)"] + [f"- {d['similitud']} `{d['a']}` ~ `{d['b']}`" for d in sorted(dnear, key=lambda d: -d['similitud'])[:50]] + \
         ["", "## Docs exactos"] + [f"- {', '.join(d['files'])}" for d in dexact] + \
         ["", "Nota: similitud alta indica texto repetido (plantillas, copias internas), no plagio de terceros; revisión humana PENDIENTE DE VERIFICACIÓN."]
    Path(a.out + ".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"pares": rep["pares"], "docs": rep["docs"], "test_intacto": rep["test_intacto"], "cuarentena": moved}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
